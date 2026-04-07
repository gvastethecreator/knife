from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from plugin_config import load_config


ProgressCallback = Callable[[int, str], None]

DEFAULT_REPO_DIRNAME = "reverse-SynthID"
DEFAULT_DETECT_CODEBOOK = Path("artifacts") / "codebook" / "robust_codebook.pkl"
DEFAULT_BYPASS_CODEBOOK = Path("artifacts") / "spectral_codebook_v3.npz"
REPO_MARKERS = (
    Path("src") / "extraction" / "robust_extractor.py",
    Path("src") / "extraction" / "synthid_bypass.py",
)


class SynthIDPluginError(RuntimeError):
    """Error específico del plugin SynthID."""


@dataclass
class CommandExecution:
    args: list[str]
    cwd: str
    returncode: int
    stdout: str
    stderr: str
    parsed: dict[str, Any]


@dataclass
class PipelineResult:
    input_path: str
    repo_dir: str
    mode: str
    strength: str
    skipped_bypass: bool
    detected_watermark: bool | None
    bypass_confirmed: bool | None
    warnings: list[str]
    output_path: str | None
    report_path: str
    detection: CommandExecution | None
    bypass: CommandExecution | None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def plugin_dir_from_env() -> Path:
    env_value = os.environ.get("KNIFE_PLUGIN_DIR")
    if env_value:
        return Path(env_value).resolve()
    return Path(__file__).resolve().parent


def emit_cli_progress(value: int, status: str) -> None:
    clamped = max(0, min(100, int(value)))
    print(f"KNIFE_PROGRESS:{clamped}", flush=True)
    print(f"KNIFE_STATUS:{status}", flush=True)


def _notify(progress: ProgressCallback | None, value: int, status: str) -> None:
    if progress is not None:
        progress(value, status)


def is_reverse_synthid_repo(repo_dir: Path) -> bool:
    return repo_dir.is_dir() and all((repo_dir / marker).exists() for marker in REPO_MARKERS)


def resolve_repo_dir(plugin_dir: Path, config: dict[str, Any]) -> Path:
    configured = str(config.get("repo_dir", "") or "").strip()
    if configured:
        return Path(configured).expanduser().resolve()
    return (plugin_dir / "vendor" / DEFAULT_REPO_DIRNAME).resolve()


def default_detect_codebook(repo_dir: Path, config: dict[str, Any]) -> Path:
    configured = str(config.get("detect_codebook_path", "") or "").strip()
    if configured:
        return Path(configured).expanduser().resolve()
    return (repo_dir / DEFAULT_DETECT_CODEBOOK).resolve()


def default_bypass_codebook(repo_dir: Path, config: dict[str, Any]) -> Path:
    configured = str(config.get("bypass_codebook_path", "") or "").strip()
    if configured:
        return Path(configured).expanduser().resolve()
    return (repo_dir / DEFAULT_BYPASS_CODEBOOK).resolve()


def ensure_reverse_synthid_repo(
    plugin_dir: Path,
    config: dict[str, Any],
    progress: ProgressCallback | None = None,
    force_download: bool = False,
) -> Path:
    repo_dir = resolve_repo_dir(plugin_dir, config)
    if is_reverse_synthid_repo(repo_dir) and not force_download:
        return repo_dir

    explicit_repo = str(config.get("repo_dir", "") or "").strip()
    if explicit_repo and not is_reverse_synthid_repo(repo_dir):
        raise SynthIDPluginError(
            "La ruta configurada en 'repo_dir' no apunta a un checkout válido de reverse-SynthID. "
            f"Esperaba encontrar {REPO_MARKERS[0]} y {REPO_MARKERS[1]} dentro de {repo_dir}."
        )

    if not bool(config.get("auto_download_repo", True)):
        raise SynthIDPluginError(
            "reverse-SynthID no está disponible localmente y 'auto_download_repo' está desactivado. "
            "Configura 'repo_dir' o activa la descarga automática desde la GUI."
        )

    repo_url = str(config.get("repo_zip_url", "") or "").strip()
    if not repo_url:
        raise SynthIDPluginError("Falta 'repo_zip_url' en la configuración del plugin.")

    vendor_dir = repo_dir.parent
    vendor_dir.mkdir(parents=True, exist_ok=True)
    temp_dir = Path(tempfile.mkdtemp(prefix="knife-synthid-"))
    archive_path = temp_dir / "reverse-synthid.zip"
    extracted_root: Path | None = None

    try:
        _notify(progress, 10, "Descargando reverse-SynthID…")
        with urllib.request.urlopen(repo_url) as response, archive_path.open("wb") as target:
            shutil.copyfileobj(response, target)

        _notify(progress, 18, "Extrayendo reverse-SynthID…")
        with zipfile.ZipFile(archive_path) as archive:
            archive.extractall(temp_dir)

        extracted_candidates = [path for path in temp_dir.iterdir() if path.is_dir() and path.name.startswith("reverse-SynthID")]
        if not extracted_candidates:
            raise SynthIDPluginError("No se pudo localizar el contenido extraído de reverse-SynthID.")

        extracted_root = extracted_candidates[0]
        if repo_dir.exists():
            shutil.rmtree(repo_dir)
        shutil.copytree(extracted_root, repo_dir)
    except Exception as error:  # pragma: no cover - depende de red/IO
        raise SynthIDPluginError(f"No se pudo descargar reverse-SynthID: {error}") from error
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

    if not is_reverse_synthid_repo(repo_dir):
        raise SynthIDPluginError(
            "Se descargó reverse-SynthID, pero el checkout resultante no contiene los scripts esperados."
        )

    _notify(progress, 25, f"reverse-SynthID listo en {repo_dir}")
    return repo_dir


def _decode_bool(value: str | None) -> bool | None:
    if value is None:
        return None
    lowered = value.strip().lower()
    if lowered in {"true", "yes", "1"}:
        return True
    if lowered in {"false", "no", "0"}:
        return False
    return None


def parse_detection_output(stdout: str, stderr: str) -> dict[str, Any]:
    text = "\n".join(part for part in [stdout, stderr] if part).strip()
    patterns: dict[str, tuple[str, Callable[[str], Any]]] = {
        "watermarked": (r"Watermarked:\s*(True|False)", lambda value: _decode_bool(value)),
        "confidence": (r"Confidence:\s*([0-9.]+)", float),
        "correlation": (r"Correlation:\s*([-+]?[0-9]*\.?[0-9]+)", float),
        "phase_match": (r"Phase Match:\s*([-+]?[0-9]*\.?[0-9]+)", float),
        "structure_ratio": (r"Structure:\s*([-+]?[0-9]*\.?[0-9]+)", float),
        "carrier_strength": (r"Carrier Str:\s*([-+]?[0-9]*\.?[0-9]+)", float),
        "multi_scale_consistency": (r"Multi-Scale:\s*([-+]?[0-9]*\.?[0-9]+)", float),
    }
    parsed: dict[str, Any] = {}
    for key, (pattern, caster) in patterns.items():
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            parsed[key] = caster(match.group(1))
    return parsed


def parse_bypass_output(stdout: str, stderr: str) -> dict[str, Any]:
    text = "\n".join(part for part in [stdout, stderr] if part).strip()
    patterns: dict[str, tuple[str, Callable[[str], Any]]] = {
        "success": (r"Success:\s*(True|False)", lambda value: _decode_bool(value)),
        "psnr": (r"PSNR:\s*([0-9.]+)\s*dB", float),
        "ssim": (r"SSIM:\s*([0-9.]+)", float),
        "saved_to": (r"Saved to:\s*(.+)", str),
        "profile_resolution": (r"profile_resolution:\s*(.+)", str),
        "exact_match": (r"exact_match:\s*(True|False)", lambda value: _decode_bool(value)),
    }
    parsed: dict[str, Any] = {}
    for key, (pattern, caster) in patterns.items():
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            parsed[key] = caster(match.group(1).strip())
    return parsed


def run_external_command(args: list[str], cwd: Path, parser: Callable[[str, str], dict[str, Any]]) -> CommandExecution:
    result = subprocess.run(
        args,
        cwd=cwd,
        capture_output=True,
        text=True,
        errors="replace",
        check=False,
    )
    return CommandExecution(
        args=args,
        cwd=str(cwd),
        returncode=result.returncode,
        stdout=result.stdout,
        stderr=result.stderr,
        parsed=parser(result.stdout, result.stderr),
    )


def ensure_required_path(path: Path, label: str) -> Path:
    if not path.exists():
        raise SynthIDPluginError(
            f"No se encontró {label} en {path}. Configura una ruta válida en la GUI del plugin."
        )
    return path


def user_facing_path(path: Path | str | None) -> str | None:
    if path is None:
        return None
    value = str(path)
    if os.name == "nt" and value.startswith("\\\\?\\"):
        return value[4:]
    return value


def build_report_path(input_path: Path, output_dir: Path, config: dict[str, Any]) -> Path:
    suffix = str(config.get("report_suffix", "") or "_synthid_report")
    return output_dir / f"{input_path.stem}{suffix}.json"


def build_output_path(input_path: Path, output_dir: Path, config: dict[str, Any]) -> Path:
    suffix = str(config.get("output_suffix", "") or "_desynthid")
    return output_dir / f"{input_path.stem}{suffix}{input_path.suffix}"


def write_report(report_path: Path, payload: dict[str, Any]) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def summarize_command(command: CommandExecution | None) -> str:
    if command is None:
        return "No ejecutado."
    lines = [f"$ {' '.join(command.args)}"]
    if command.stdout.strip():
        lines.append("\n[stdout]\n" + command.stdout.strip())
    if command.stderr.strip():
        lines.append("\n[stderr]\n" + command.stderr.strip())
    lines.append(f"\nExit code: {command.returncode}")
    return "\n".join(lines)


def run_pipeline(
    input_path: Path,
    plugin_dir: Path | None = None,
    config: dict[str, Any] | None = None,
    mode: str | None = None,
    strength: str | None = None,
    output_dir: Path | None = None,
    progress: ProgressCallback | None = None,
    force_download: bool = False,
) -> PipelineResult:
    plugin_root = (plugin_dir or plugin_dir_from_env()).resolve()
    config_data = dict(config or load_config(plugin_root))
    selected_mode = mode or str(config_data.get("default_mode", "detect_and_remove"))
    selected_strength = strength or str(config_data.get("bypass_strength", "aggressive"))

    input_file = input_path.resolve()
    if not input_file.exists():
        raise SynthIDPluginError(f"No existe el archivo de entrada: {input_file}")

    selected_output_dir = (output_dir or Path(os.environ.get("KNIFE_OUTPUT_DIR", str(input_file.parent)))).resolve()
    selected_output_dir.mkdir(parents=True, exist_ok=True)

    _notify(progress, 5, "Preparando integración SynthID…")
    repo_dir = ensure_reverse_synthid_repo(plugin_root, config_data, progress=progress, force_download=force_download)

    detect_codebook = default_detect_codebook(repo_dir, config_data)
    bypass_codebook = default_bypass_codebook(repo_dir, config_data)
    report_path = build_report_path(input_file, selected_output_dir, config_data)
    output_path = build_output_path(input_file, selected_output_dir, config_data)

    wants_detection = selected_mode in {"detect_only", "detect_and_remove"}
    wants_bypass = selected_mode in {"remove_only", "detect_and_remove"}

    detection_result: CommandExecution | None = None
    bypass_result: CommandExecution | None = None
    skipped_bypass = False
    detected_watermark: bool | None = None
    bypass_confirmed: bool | None = None
    warnings: list[str] = []

    if wants_detection:
        ensure_required_path(detect_codebook, "el codebook del detector")
        _notify(progress, 35, "Detectando SynthID…")
        detection_result = run_external_command(
            [
                sys.executable,
                str(repo_dir / "src" / "extraction" / "robust_extractor.py"),
                "detect",
                str(input_file),
                "--codebook",
                str(detect_codebook),
            ],
            cwd=repo_dir,
            parser=parse_detection_output,
        )
        if detection_result.returncode != 0:
            raise SynthIDPluginError(
                "La detección SynthID falló.\n\n" + summarize_command(detection_result)
            )
        detected_watermark = detection_result.parsed.get("watermarked")

    if wants_bypass:
        ensure_required_path(bypass_codebook, "el codebook spectral de bypass")
        should_skip = bool(config_data.get("skip_bypass_when_not_detected", True))
        if selected_mode == "detect_and_remove" and should_skip and detected_watermark is False:
            skipped_bypass = True
            warnings.append(
                "Se omitió el bypass porque el detector no encontró SynthID y la configuración así lo indica."
            )
            _notify(progress, 70, "La imagen no parece SynthID; se omite el bypass por configuración.")
        else:
            _notify(progress, 70, "Aplicando bypass V3…")
            args = [
                sys.executable,
                str(repo_dir / "src" / "extraction" / "synthid_bypass.py"),
                "bypass",
                str(input_file),
                str(output_path),
                "--version",
                "v3",
                "--strength",
                selected_strength,
                "--codebook",
                str(bypass_codebook),
            ]
            if detect_codebook.exists():
                args.extend(["--detector", str(detect_codebook)])

            bypass_result = run_external_command(args, cwd=repo_dir, parser=parse_bypass_output)
            if bypass_result.returncode != 0:
                raise SynthIDPluginError(
                    "El bypass SynthID falló.\n\n" + summarize_command(bypass_result)
                )
            bypass_confirmed = bypass_result.parsed.get("success")
            if bypass_confirmed is False:
                warnings.append(
                    "reverse-SynthID generó una imagen de salida, pero no confirmó la eliminación completa del watermark."
                )
            elif bypass_confirmed is None:
                warnings.append(
                    "reverse-SynthID terminó el bypass, pero no devolvió una confirmación clara sobre la eliminación del watermark."
                )

    report_payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "input_path": user_facing_path(input_file),
        "repo_dir": user_facing_path(repo_dir),
        "mode": selected_mode,
        "strength": selected_strength,
        "skipped_bypass": skipped_bypass,
        "detected_watermark": detected_watermark,
        "bypass_confirmed": bypass_confirmed,
        "warnings": warnings,
        "output_path": user_facing_path(output_path) if output_path.exists() else None,
        "report_path": user_facing_path(report_path),
        "license_notice": "reverse-SynthID se integra aquí únicamente con fines de investigación/educación y uso no comercial, según la licencia del proyecto original.",
        "detection": asdict(detection_result) if detection_result else None,
        "bypass": asdict(bypass_result) if bypass_result else None,
    }
    _notify(progress, 92, "Escribiendo reporte JSON…")
    write_report(report_path, report_payload)

    final_output = user_facing_path(output_path) if output_path.exists() else None
    result = PipelineResult(
        input_path=user_facing_path(input_file) or str(input_file),
        repo_dir=user_facing_path(repo_dir) or str(repo_dir),
        mode=selected_mode,
        strength=selected_strength,
        skipped_bypass=skipped_bypass,
        detected_watermark=detected_watermark,
        bypass_confirmed=bypass_confirmed,
        warnings=warnings,
        output_path=final_output,
        report_path=user_facing_path(report_path) or str(report_path),
        detection=detection_result,
        bypass=bypass_result,
    )
    _notify(progress, 100, "Pipeline SynthID completado.")
    return result