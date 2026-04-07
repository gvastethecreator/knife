from __future__ import annotations

import json
from pathlib import Path

import gradio as gr
from PIL import Image

from plugin_config import load_config, save_config
from synthid_service import (
    SynthIDPluginError,
    ensure_reverse_synthid_repo,
    plugin_dir_from_env,
    resolve_repo_dir,
    run_pipeline,
    summarize_command,
)


PLUGIN_DIR = plugin_dir_from_env()
MODES = [
    ("Detectar solamente", "detect_only"),
    ("Remover solamente", "remove_only"),
    ("Detectar y remover", "detect_and_remove"),
]
STRENGTHS = [
    ("Gentle", "gentle"),
    ("Moderate", "moderate"),
    ("Aggressive", "aggressive"),
    ("Maximum", "maximum"),
]


def _summary_markdown(config: dict) -> str:
    repo_dir = resolve_repo_dir(PLUGIN_DIR, config)
    lines = [
        "**Uso previsto:** investigación y educación, no comercial.",
        f"**Repo reverse-SynthID:** `{repo_dir}`",
        f"**Descarga automática:** `{config['auto_download_repo']}`",
        f"**Modo por defecto:** `{config['default_mode']}`",
        f"**Bypass strength:** `{config['bypass_strength']}`",
        f"**Omitir bypass si no se detecta:** `{config['skip_bypass_when_not_detected']}`",
        f"**Codebook detector:** `{config['detect_codebook_path'] or 'auto (repo/artifacts/codebook/robust_codebook.pkl)'}`",
        f"**Codebook bypass:** `{config['bypass_codebook_path'] or 'auto (repo/artifacts/spectral_codebook_v3.npz)'}`",
        f"**Sufijo salida:** `{config['output_suffix']}`",
        f"**Sufijo reporte:** `{config['report_suffix']}`",
        f"**GUI:** `http://{config['launch_host']}:{config['launch_port']}`",
    ]
    return "\n\n".join(lines)


def load_form_values():
    config = load_config(PLUGIN_DIR)
    return (
        config["repo_dir"],
        config["repo_zip_url"],
        config["auto_download_repo"],
        config["detect_codebook_path"],
        config["bypass_codebook_path"],
        config["default_mode"],
        config["skip_bypass_when_not_detected"],
        config["bypass_strength"],
        config["output_suffix"],
        config["report_suffix"],
        config["launch_host"],
        config["launch_port"],
        config["share"],
        _summary_markdown(config),
    )


def save_form_values(
    repo_dir: str,
    repo_zip_url: str,
    auto_download_repo: bool,
    detect_codebook_path: str,
    bypass_codebook_path: str,
    default_mode: str,
    skip_bypass_when_not_detected: bool,
    bypass_strength: str,
    output_suffix: str,
    report_suffix: str,
    launch_host: str,
    launch_port: int,
    share: bool,
):
    config = {
        "repo_dir": repo_dir.strip(),
        "repo_zip_url": repo_zip_url.strip(),
        "auto_download_repo": bool(auto_download_repo),
        "detect_codebook_path": detect_codebook_path.strip(),
        "bypass_codebook_path": bypass_codebook_path.strip(),
        "default_mode": default_mode,
        "skip_bypass_when_not_detected": bool(skip_bypass_when_not_detected),
        "bypass_strength": bypass_strength,
        "output_suffix": output_suffix.strip() or "_desynthid",
        "report_suffix": report_suffix.strip() or "_synthid_report",
        "launch_host": launch_host.strip() or "127.0.0.1",
        "launch_port": int(launch_port),
        "share": bool(share),
    }
    path = save_config(PLUGIN_DIR, config)
    return _summary_markdown(config), f"Configuración guardada en `{path}`"


def ensure_repo_from_gui(
    repo_dir: str,
    repo_zip_url: str,
    auto_download_repo: bool,
):
    config = load_config(PLUGIN_DIR)
    config.update(
        {
            "repo_dir": repo_dir.strip(),
            "repo_zip_url": repo_zip_url.strip(),
            "auto_download_repo": bool(auto_download_repo),
        }
    )
    events: list[str] = []

    def on_progress(value: int, status: str) -> None:
        events.append(f"[{value}%] {status}")

    try:
        repo_path = ensure_reverse_synthid_repo(PLUGIN_DIR, config, progress=on_progress)
    except SynthIDPluginError as error:
        raise gr.Error(str(error)) from error

    return str(repo_path), "\n".join(events) or "Repo ya estaba listo."


def run_from_gui(image_path: str | None, mode: str, strength: str, force_download: bool):
    if not image_path:
        raise gr.Error("Selecciona una imagen primero.")

    config = load_config(PLUGIN_DIR)
    events: list[str] = []

    def on_progress(value: int, status: str) -> None:
        events.append(f"[{value}%] {status}")

    try:
        result = run_pipeline(
            Path(image_path),
            plugin_dir=PLUGIN_DIR,
            config=config,
            mode=mode,
            strength=strength,
            progress=on_progress,
            force_download=bool(force_download),
        )
    except SynthIDPluginError as error:
        raise gr.Error(str(error)) from error

    preview = None
    if result.output_path:
        preview = Image.open(result.output_path).convert("RGB")

    result_dict = result.to_dict()
    detection_log = summarize_command(result.detection)
    bypass_log = summarize_command(result.bypass)
    combined_log = "\n\n".join(section for section in ["\n".join(events), detection_log, bypass_log] if section.strip())

    summary_lines = [
        f"**Modo:** `{result.mode}`",
        f"**Strength:** `{result.strength}`",
        f"**Repo:** `{result.repo_dir}`",
        f"**Reporte:** `{result.report_path}`",
        f"**Salida limpia:** `{result.output_path or 'no generada'}`",
        f"**Bypass omitido:** `{result.skipped_bypass}`",
        f"**SynthID detectado:** `{result.detected_watermark}`",
        f"**Bypass confirmado:** `{result.bypass_confirmed}`",
    ]
    detection = result_dict.get("detection") or {}
    bypass = result_dict.get("bypass") or {}
    if detection.get("parsed"):
        summary_lines.append(f"**Detección parseada:** `{detection['parsed']}`")
    if bypass.get("parsed"):
        summary_lines.append(f"**Bypass parseado:** `{bypass['parsed']}`")
    if result.warnings:
        warning_block = "\n".join(f"- {warning}" for warning in result.warnings)
        summary_lines.append(f"**Advertencias:**\n{warning_block}")

    return (
        preview,
        result.output_path or "",
        result.report_path,
        combined_log,
        json.dumps(result_dict, ensure_ascii=False, indent=2),
        "\n\n".join(summary_lines),
    )


with gr.Blocks(title="Knife SynthID Tools") as demo:
    gr.Markdown(
        "# Knife SynthID Tools\n\n"
        "Integra `reverse-SynthID` para **detectar** y **remover** watermark SynthID.\n\n"
        "> Nota legal: el proyecto upstream se licencia para **investigación/educación** y **uso no comercial**."
    )

    with gr.Tabs():
        with gr.Tab("Configuración"):
            with gr.Row():
                with gr.Column():
                    repo_dir = gr.Textbox(label="Ruta local de reverse-SynthID (opcional)")
                    repo_zip_url = gr.Textbox(label="ZIP URL para descarga automática")
                    auto_download_repo = gr.Checkbox(label="Descargar repo automáticamente si falta")
                    detect_codebook_path = gr.Textbox(label="Ruta manual al robust_codebook.pkl (opcional)")
                    bypass_codebook_path = gr.Textbox(label="Ruta manual al spectral_codebook_v3.npz (opcional)")
                    default_mode = gr.Dropdown(choices=MODES, label="Modo por defecto")
                    skip_bypass_when_not_detected = gr.Checkbox(label="Omitir bypass si el detector dice que no hay SynthID")
                    bypass_strength = gr.Dropdown(choices=STRENGTHS, label="Bypass strength por defecto")
                    output_suffix = gr.Textbox(label="Sufijo del archivo limpio")
                    report_suffix = gr.Textbox(label="Sufijo del reporte JSON")
                    launch_host = gr.Textbox(label="Host GUI")
                    launch_port = gr.Number(label="Puerto GUI", precision=0)
                    share = gr.Checkbox(label="Compartir públicamente con Gradio")
                    save_button = gr.Button("Guardar configuración", variant="primary")
                    ensure_button = gr.Button("Verificar / descargar reverse-SynthID")
                with gr.Column():
                    config_summary = gr.Markdown()
                    save_status = gr.Markdown()
                    resolved_repo = gr.Textbox(label="Repo resuelto")
                    ensure_log = gr.Textbox(label="Log de verificación", lines=12)

            save_button.click(
                save_form_values,
                inputs=[
                    repo_dir,
                    repo_zip_url,
                    auto_download_repo,
                    detect_codebook_path,
                    bypass_codebook_path,
                    default_mode,
                    skip_bypass_when_not_detected,
                    bypass_strength,
                    output_suffix,
                    report_suffix,
                    launch_host,
                    launch_port,
                    share,
                ],
                outputs=[config_summary, save_status],
            )
            ensure_button.click(
                ensure_repo_from_gui,
                inputs=[repo_dir, repo_zip_url, auto_download_repo],
                outputs=[resolved_repo, ensure_log],
            )

        with gr.Tab("Ejecución GUI"):
            with gr.Row():
                with gr.Column():
                    image_input = gr.Image(type="filepath", label="Imagen de entrada")
                    runtime_mode = gr.Dropdown(choices=MODES, value="detect_and_remove", label="Modo")
                    runtime_strength = gr.Dropdown(choices=STRENGTHS, value="aggressive", label="Bypass strength")
                    force_download = gr.Checkbox(label="Forzar re-descarga de reverse-SynthID")
                    run_button = gr.Button("Ejecutar pipeline", variant="primary")
                    output_path = gr.Textbox(label="Ruta imagen limpia")
                    report_path = gr.Textbox(label="Ruta reporte JSON")
                with gr.Column():
                    image_output = gr.Image(type="pil", label="Preview de salida")
                    run_log = gr.Textbox(label="Log", lines=18)
                    result_json = gr.Code(label="Resultado estructurado", language="json")
                    runtime_summary = gr.Markdown()

            run_button.click(
                run_from_gui,
                inputs=[image_input, runtime_mode, runtime_strength, force_download],
                outputs=[image_output, output_path, report_path, run_log, result_json, runtime_summary],
            )

    demo.load(
        load_form_values,
        inputs=None,
        outputs=[
            repo_dir,
            repo_zip_url,
            auto_download_repo,
            detect_codebook_path,
            bypass_codebook_path,
            default_mode,
            skip_bypass_when_not_detected,
            bypass_strength,
            output_suffix,
            report_suffix,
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
        server_port=int(config.get("launch_port", 7862)),
        share=bool(config.get("share", False)),
        inbrowser=True,
    )