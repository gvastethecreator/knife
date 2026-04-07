"""GUI for com.knife.extract-audio — extrae audio de video usando FFmpeg."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import gradio as gr


PLUGIN_DIR = Path(__file__).resolve().parent


def extract_audio(video_path: str, output_format: str) -> tuple[str, str]:
    if not video_path or not video_path.strip():
        raise gr.Error("Selecciona un archivo de video primero.")

    path = Path(video_path).resolve()
    if not path.exists():
        raise gr.Error(f"Archivo no encontrado: {path}")

    output_path = path.with_suffix(f".{output_format}")

    command = ["ffmpeg", "-y", "-i", str(path), str(output_path)]
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        errors="replace",
    )

    log_lines = [f"$ {subprocess.list2cmdline(command)}"]
    if result.stdout.strip():
        log_lines.append(f"\n[stdout]\n{result.stdout.strip()}")
    if result.stderr.strip():
        log_lines.append(f"\n[stderr]\n{result.stderr.strip()}")
    log_lines.append(f"\nExit code: {result.returncode}")
    log = "\n".join(log_lines)

    if result.returncode == 0:
        return str(output_path), log
    else:
        raise gr.Error(f"FFmpeg falló con código {result.returncode}. Revisa el log.")


with gr.Blocks(title="Knife Extract Audio") as demo:
    gr.Markdown("# Knife Extract Audio\nExtrae el audio de un archivo de video con FFmpeg.")
    video_input = gr.Textbox(
        label="Ruta del video",
        value=os.environ.get("KNIFE_FILE_PATH", ""),
        placeholder="Ruta absoluta del archivo de video",
    )
    format_selector = gr.Dropdown(
        choices=["mp3", "wav", "aac", "flac", "ogg", "m4a"],
        value="mp3",
        label="Formato de salida",
    )
    run_button = gr.Button("Extraer Audio", variant="primary")
    output_path = gr.Textbox(label="Archivo de salida")
    run_log = gr.Textbox(label="Log FFmpeg", lines=12)
    run_button.click(
        extract_audio,
        inputs=[video_input, format_selector],
        outputs=[output_path, run_log],
    )

if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1", server_port=7871, inbrowser=True)
