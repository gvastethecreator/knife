"""GUI for com.knife.echo — visualiza metadata del archivo seleccionado."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import gradio as gr


PLUGIN_DIR = Path(__file__).resolve().parent


def analyze_file(file_path: str) -> str:
    if not file_path or not file_path.strip():
        raise gr.Error("Selecciona un archivo primero.")

    path = Path(file_path).resolve()
    if not path.exists():
        raise gr.Error(f"Archivo no encontrado: {path}")

    payload = {
        "input": str(path),
        "plugin": PLUGIN_DIR.name,
        "size_bytes": path.stat().st_size,
        "extension": path.suffix,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


with gr.Blocks(title="Knife Echo") as demo:
    gr.Markdown("# Knife Echo\nMuestra metadata básica del archivo seleccionado.")
    file_input = gr.Textbox(
        label="Ruta del archivo",
        value=os.environ.get("KNIFE_FILE_PATH", ""),
        placeholder="Ruta absoluta del archivo a analizar",
    )
    run_button = gr.Button("Analizar", variant="primary")
    output = gr.Code(label="Metadata JSON", language="json")
    run_button.click(analyze_file, inputs=[file_input], outputs=[output])

if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1", server_port=7870, inbrowser=True)
