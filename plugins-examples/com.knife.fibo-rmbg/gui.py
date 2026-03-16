from __future__ import annotations

from pathlib import Path

import gradio as gr
from PIL import Image

from model_catalog import MODEL_SPECS, labels_map
from plugin_config import load_config, save_config
from rmbg_service import plugin_dir_from_env, remove_background


PLUGIN_DIR = plugin_dir_from_env()
MODEL_LABELS = labels_map()


def _status_for_config(config: dict) -> str:
    spec = MODEL_SPECS[config["model"]]
    lines = [
        f"**Modelo actual:** {spec.label}",
        f"**Device:** {config['device']}",
        f"**Suffix:** `{config['output_suffix']}`",
        f"**Pasos Fibo:** {config['num_inference_steps']}",
        f"**Guidance Fibo:** {config['guidance_scale']}",
        f"**Resolución RMBG-2.0:** {config['process_res']}",
        f"**Refine foreground (BEN2):** {config['refine_foreground']}",
        f"**GUI:** http://{config['launch_host']}:{config['launch_port']}",
        "",
        spec.description,
    ]
    return "\n".join(lines)


def load_form_values():
    config = load_config(PLUGIN_DIR)
    return (
        config["model"],
        config["device"],
        config["output_suffix"],
        config["num_inference_steps"],
        config["guidance_scale"],
        config["process_res"],
        config["refine_foreground"],
        config["launch_host"],
        config["launch_port"],
        config["share"],
        _status_for_config(config),
    )


def save_form_values(
    model: str,
    device: str,
    output_suffix: str,
    num_inference_steps: int,
    guidance_scale: float,
    process_res: int,
    refine_foreground: bool,
    launch_host: str,
    launch_port: int,
    share: bool,
):
    config = {
        "model": model,
        "device": device,
        "output_suffix": output_suffix,
        "num_inference_steps": int(num_inference_steps),
        "guidance_scale": float(guidance_scale),
        "process_res": int(process_res),
        "refine_foreground": bool(refine_foreground),
        "launch_host": launch_host.strip() or "127.0.0.1",
        "launch_port": int(launch_port),
        "share": bool(share),
    }
    path = save_config(PLUGIN_DIR, config)
    return _status_for_config(config), f"Configuración guardada en `{path}`"


def run_from_gui(image_path: str | None):
    if not image_path:
        raise gr.Error("Selecciona una imagen primero.")

    config = load_config(PLUGIN_DIR)
    progress_events: list[str] = []

    def on_progress(value: int, status: str) -> None:
        progress_events.append(f"[{value}%] {status}")

    output_path = remove_background(Path(image_path), config=config, progress=on_progress)
    preview = Image.open(output_path).convert("RGBA")
    return preview, str(output_path), "\n".join(progress_events), _status_for_config(config)


with gr.Blocks(title="Knife RMBG Suite") as demo:
    gr.Markdown("# Knife RMBG Suite\nConfigura el plugin y ejecútalo en modo visual.")
    with gr.Tabs():
        with gr.Tab("Configuración"):
            with gr.Row():
                with gr.Column():
                    model = gr.Dropdown(
                        choices=[(spec.label, spec.key) for spec in MODEL_SPECS.values()],
                        label="Modelo",
                    )
                    device = gr.Dropdown(
                        choices=[("Auto", "auto"), ("CUDA", "cuda"), ("CPU", "cpu")],
                        label="Device",
                    )
                    output_suffix = gr.Textbox(label="Sufijo del archivo de salida")
                    num_inference_steps = gr.Slider(1, 30, value=10, step=1, label="Pasos de inferencia (Fibo)")
                    guidance_scale = gr.Slider(0.0, 10.0, value=1.0, step=0.1, label="Guidance scale (Fibo)")
                    process_res = gr.Slider(512, 2048, value=1024, step=128, label="Resolución de proceso (RMBG-2.0)")
                    refine_foreground = gr.Checkbox(label="Refinar foreground (BEN2)")
                    launch_host = gr.Textbox(label="Host de la GUI")
                    launch_port = gr.Number(label="Puerto de la GUI", precision=0)
                    share = gr.Checkbox(label="Compartir públicamente con Gradio")
                    save_button = gr.Button("Guardar configuración", variant="primary")
                    load_button = gr.Button("Recargar desde config.json")
                with gr.Column():
                    config_summary = gr.Markdown()
                    save_status = gr.Markdown()

            save_button.click(
                save_form_values,
                inputs=[
                    model,
                    device,
                    output_suffix,
                    num_inference_steps,
                    guidance_scale,
                    process_res,
                    refine_foreground,
                    launch_host,
                    launch_port,
                    share,
                ],
                outputs=[config_summary, save_status],
            )
            load_button.click(
                load_form_values,
                inputs=None,
                outputs=[
                    model,
                    device,
                    output_suffix,
                    num_inference_steps,
                    guidance_scale,
                    process_res,
                    refine_foreground,
                    launch_host,
                    launch_port,
                    share,
                    config_summary,
                ],
            )

        with gr.Tab("Ejecución GUI"):
            with gr.Row():
                with gr.Column():
                    image_input = gr.Image(type="filepath", label="Imagen de entrada")
                    run_button = gr.Button("Remover fondo", variant="primary")
                    output_path = gr.Textbox(label="Ruta de salida")
                with gr.Column():
                    image_output = gr.Image(type="pil", label="Vista previa PNG")
                    run_log = gr.Textbox(label="Log", lines=10)
                    runtime_summary = gr.Markdown()

            run_button.click(
                run_from_gui,
                inputs=[image_input],
                outputs=[image_output, output_path, run_log, runtime_summary],
            )

    demo.load(
        load_form_values,
        inputs=None,
        outputs=[
            model,
            device,
            output_suffix,
            num_inference_steps,
            guidance_scale,
            process_res,
            refine_foreground,
            launch_host,
            launch_port,
            share,
            config_summary,
        ],
    )


if __name__ == "__main__":
    config = load_config(PLUGIN_DIR)
    demo.launch(
        server_name=config.get("launch_host", "127.0.0.1"),
        server_port=int(config.get("launch_port", 7860)),
        share=bool(config.get("share", False)),
        inbrowser=True,
    )
