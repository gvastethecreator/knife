from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Callable, Iterable

from model_catalog import MODEL_SPECS
from plugin_config import load_config


MODEL_CACHE: dict[tuple[str, str], Any] = {}
ALPHA_PROMPT = {
    "edit_instruction": (
        "Generate a detailed grayscale alpha matte. Map the opaque foreground to white "
        "and the background to black. Produce soft, anti-aliased grayscale gradients "
        "at the edges of the subject to represent fine details and transparency."
    )
}

ProgressCallback = Callable[[int, str], None]


def emit_cli_progress(value: int, status: str) -> None:
    print(f"KNIFE_PROGRESS:{value}", flush=True)
    print(f"KNIFE_STATUS:{status}", flush=True)


def candidate_env_files(start_dir: Path) -> Iterable[Path]:
    current = start_dir.resolve()
    yield current / ".env"
    for parent in current.parents:
        yield parent / ".env"


def load_env_file(start_dir: Path) -> None:
    for env_file in candidate_env_files(start_dir):
        if not env_file.exists():
            continue

        for raw_line in env_file.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue

            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))
        break


def resolve_hf_token() -> str | None:
    return (
        os.environ.get("HF_TOKEN")
        or os.environ.get("HUGGINGFACE_HUB_TOKEN")
        or os.environ.get("HUGGING_FACE_HUB_TOKEN")
    )


def resolve_device(device_preference: str) -> tuple[str, Any]:
    import torch

    normalized = (device_preference or "auto").lower()
    if normalized == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("Se solicitó CUDA pero no hay GPU CUDA disponible.")

    if normalized == "cuda" or (normalized == "auto" and torch.cuda.is_available()):
        return "cuda", torch.bfloat16

    return "cpu", torch.float32


def plugin_dir_from_env() -> Path:
    return Path(os.environ.get("KNIFE_PLUGIN_DIR", Path(__file__).resolve().parent)).resolve()


def load_runtime_config(plugin_dir: Path | None = None) -> dict[str, Any]:
    return load_config(plugin_dir or plugin_dir_from_env())


def output_path_for(input_path: Path, config: dict[str, Any], output_dir: Path | None = None) -> Path:
    resolved_output_dir = (output_dir or input_path.parent).resolve()
    resolved_output_dir.mkdir(parents=True, exist_ok=True)
    suffix = str(config.get("output_suffix", "_nobg")).strip() or "_nobg"
    return resolved_output_dir / f"{input_path.stem}{suffix}.png"


def remove_background(
    input_path: str | Path,
    config: dict[str, Any] | None = None,
    output_dir: str | Path | None = None,
    progress: ProgressCallback | None = None,
) -> Path:
    plugin_dir = plugin_dir_from_env()
    load_env_file(plugin_dir)
    cfg = dict(load_runtime_config(plugin_dir) if config is None else config)
    callback = progress or (lambda value, status: None)

    source_path = Path(input_path).resolve()
    if not source_path.exists():
        raise FileNotFoundError(f"No existe la imagen: {source_path}")

    model_key = cfg.get("model", "bria_fibo_edit_rmbg")
    if model_key not in MODEL_SPECS:
        raise ValueError(f"Modelo no soportado: {model_key}")

    output_path = output_path_for(source_path, cfg, Path(output_dir).resolve() if output_dir else None)
    callback(5, f"Preparando modelo {MODEL_SPECS[model_key].label}")

    if model_key == "bria_fibo_edit_rmbg":
        return _run_fibo_edit_rmbg(source_path, output_path, cfg, callback)
    if model_key == "bria_rmbg_2_0":
        return _run_bria_rmbg_2_0(source_path, output_path, cfg, callback)
    if model_key == "ben2":
        return _run_ben2(source_path, output_path, cfg, callback)

    raise ValueError(f"Backend no implementado para {model_key}")


def _cache_key(model_key: str, device: str) -> tuple[str, str]:
    return model_key, device


def _run_fibo_edit_rmbg(input_path: Path, output_path: Path, config: dict[str, Any], progress: ProgressCallback) -> Path:
    import torch
    from diffusers import BriaFiboEditPipeline
    from PIL import Image

    token = resolve_hf_token()
    device, dtype = resolve_device(str(config.get("device", "auto")))
    cache_key = _cache_key("bria_fibo_edit_rmbg", device)

    progress(15, f"Cargando BRIA Fibo-Edit-RMBG en {device}")
    if cache_key not in MODEL_CACHE:
        MODEL_CACHE[cache_key] = BriaFiboEditPipeline.from_pretrained(
            "briaai/Fibo-Edit-RMBG",
            torch_dtype=dtype,
            token=token,
        ).to(device)

    pipe = MODEL_CACHE[cache_key]
    image = Image.open(input_path).convert("RGB")

    progress(60, "Generando alpha matte")
    with torch.no_grad():
        mask = pipe(
            image=image,
            prompt=ALPHA_PROMPT,
            num_inference_steps=int(config.get("num_inference_steps", 10)),
            guidance_scale=float(config.get("guidance_scale", 1.0)),
        ).images[0]

    alpha = mask.convert("L").resize(image.size)
    rgba = image.copy()
    rgba.putalpha(alpha)
    rgba.save(output_path, format="PNG")
    progress(100, f"PNG generado: {output_path.name}")
    return output_path


def _run_bria_rmbg_2_0(input_path: Path, output_path: Path, config: dict[str, Any], progress: ProgressCallback) -> Path:
    import torch
    from PIL import Image
    from torchvision import transforms
    from transformers import AutoModelForImageSegmentation

    token = resolve_hf_token()
    device, _dtype = resolve_device(str(config.get("device", "auto")))
    process_res = int(config.get("process_res", 1024))
    cache_key = _cache_key("bria_rmbg_2_0", device)

    progress(15, f"Cargando BRIA RMBG-2.0 en {device}")
    if cache_key not in MODEL_CACHE:
        MODEL_CACHE[cache_key] = AutoModelForImageSegmentation.from_pretrained(
            "briaai/RMBG-2.0",
            trust_remote_code=True,
            token=token,
        ).eval().to(device)

    model = MODEL_CACHE[cache_key]
    image = Image.open(input_path).convert("RGB")
    transform_image = transforms.Compose(
        [
            transforms.Resize((process_res, process_res)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ]
    )
    input_tensor = transform_image(image).unsqueeze(0).to(device)

    progress(60, "Calculando máscara con RMBG-2.0")
    with torch.no_grad():
        preds = model(input_tensor)[-1].sigmoid().cpu()

    pred = preds[0].squeeze()
    pred_pil = transforms.ToPILImage()(pred).resize(image.size)
    rgba = image.copy()
    rgba.putalpha(pred_pil)
    rgba.save(output_path, format="PNG")
    progress(100, f"PNG generado: {output_path.name}")
    return output_path


def _run_ben2(input_path: Path, output_path: Path, config: dict[str, Any], progress: ProgressCallback) -> Path:
    import torch
    from PIL import Image
    from ben2 import BEN_Base

    device_name, _dtype = resolve_device(str(config.get("device", "auto")))
    cache_key = _cache_key("ben2", device_name)

    progress(15, f"Cargando BEN2 en {device_name}")
    if cache_key not in MODEL_CACHE:
        device = torch.device(device_name)
        MODEL_CACHE[cache_key] = BEN_Base.from_pretrained("PramaLLC/BEN2").to(device).eval()

    model = MODEL_CACHE[cache_key]
    image = Image.open(input_path).convert("RGB")

    progress(60, "Aplicando BEN2")
    foreground = model.inference(
        image,
        refine_foreground=bool(config.get("refine_foreground", True)),
    )
    foreground.save(output_path, format="PNG")
    progress(100, f"PNG generado: {output_path.name}")
    return output_path
