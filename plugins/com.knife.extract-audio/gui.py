"""GUI for com.knife.extract-audio — extract audio from video with FFmpeg."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import gradio as gr


PLUGIN_DIR = Path(__file__).resolve().parent


def extract_audio(video_path: str, output_format: str) -> tuple[str, str]:
    if not video_path or not video_path.strip():
        raise gr.Error("Select a video file first.")

    path = Path(video_path).resolve()
    if not path.exists():
        raise gr.Error(f"File not found: {path}")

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
        raise gr.Error(f"FFmpeg failed with code {result.returncode}. Check the log.")


with gr.Blocks(title="Knife Extract Audio") as demo:
    gr.Markdown("# Knife Extract Audio\nExtract audio from a video file with FFmpeg.")
    video_input = gr.Textbox(
        label="Video path",
        value=os.environ.get("KNIFE_FILE_PATH", ""),
        placeholder="Absolute path of the video file",
    )
    format_selector = gr.Dropdown(
        choices=["mp3", "wav", "aac", "flac", "ogg", "m4a"],
        value="mp3",
        label="Output format",
    )
    run_button = gr.Button("Extract audio", variant="primary")
    output_path = gr.Textbox(label="Output file")
    run_log = gr.Textbox(label="Log FFmpeg", lines=12)
    run_button.click(
        extract_audio,
        inputs=[video_input, format_selector],
        outputs=[output_path, run_log],
    )

if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1", server_port=7871, inbrowser=True)
