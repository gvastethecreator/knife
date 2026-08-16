"""GUI for com.knife.echo — inspect metadata for the selected file."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import gradio as gr


PLUGIN_DIR = Path(__file__).resolve().parent


def analyze_file(file_path: str) -> str:
    if not file_path or not file_path.strip():
        raise gr.Error("Select a file first.")

    path = Path(file_path).resolve()
    if not path.exists():
        raise gr.Error(f"File not found: {path}")

    payload = {
        "input": str(path),
        "plugin": PLUGIN_DIR.name,
        "size_bytes": path.stat().st_size,
        "extension": path.suffix,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


with gr.Blocks(title="Knife Echo") as demo:
    gr.Markdown("# Knife Echo\nInspect basic metadata for the selected file.")
    file_input = gr.Textbox(
        label="File path",
        value=os.environ.get("KNIFE_FILE_PATH", ""),
        placeholder="Absolute path of the file to inspect",
    )
    run_button = gr.Button("Inspect", variant="primary")
    output = gr.Code(label="Metadata JSON", language="json")
    run_button.click(analyze_file, inputs=[file_input], outputs=[output])

if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1", server_port=7870, inbrowser=True)
