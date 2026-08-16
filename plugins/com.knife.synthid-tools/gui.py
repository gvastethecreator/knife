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
    ("Detect only", "detect_only"),
    ("Remove only", "remove_only"),
    ("Detect and remove", "detect_and_remove"),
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
        "**Intended use:** research and education, non-commercial.",
        f"**Repo reverse-SynthID:** `{repo_dir}`",
        f"**Automatic download:** `{config['auto_download_repo']}`",
        f"**Default mode:** `{config['default_mode']}`",
        f"**Bypass strength:** `{config['bypass_strength']}`",
        f"**Skip bypass when not detected:** `{config['skip_bypass_when_not_detected']}`",
        f"**Codebook detector:** `{config['detect_codebook_path'] or 'auto (repo/artifacts/codebook/robust_codebook.pkl)'}`",
        f"**Codebook bypass:** `{config['bypass_codebook_path'] or 'auto (repo/artifacts/spectral_codebook_v3.npz)'}`",
        f"**Output suffix:** `{config['output_suffix']}`",
        f"**Report suffix:** `{config['report_suffix']}`",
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
    return _summary_markdown(config), f"Configuration saved to `{path}`"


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

    return str(repo_path), "\n".join(events) or "The repository was already ready."


def run_from_gui(image_path: str | None, mode: str, strength: str, force_download: bool):
    if not image_path:
        raise gr.Error("Select an image first.")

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
        f"**Mode:** `{result.mode}`",
        f"**Strength:** `{result.strength}`",
        f"**Repo:** `{result.repo_dir}`",
        f"**Report:** `{result.report_path}`",
        f"**Clean output:** `{result.output_path or 'not generated'}`",
        f"**Bypass skipped:** `{result.skipped_bypass}`",
        f"**SynthID detected:** `{result.detected_watermark}`",
        f"**Bypass confirmed:** `{result.bypass_confirmed}`",
    ]
    detection = result_dict.get("detection") or {}
    bypass = result_dict.get("bypass") or {}
    if detection.get("parsed"):
        summary_lines.append(f"**Parsed detection:** `{detection['parsed']}`")
    if bypass.get("parsed"):
        summary_lines.append(f"**Parsed bypass:** `{bypass['parsed']}`")
    if result.warnings:
        warning_block = "\n".join(f"- {warning}" for warning in result.warnings)
        summary_lines.append(f"**Warnings:**\n{warning_block}")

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
        "Integrates `reverse-SynthID` to **detect** and **remove** SynthID watermarks.\n\n"
        "> Legal note: the upstream project is licensed for **research/education** and **non-commercial use**."
    )

    with gr.Tabs():
        with gr.Tab("Configuration"):
            with gr.Row():
                with gr.Column():
                    repo_dir = gr.Textbox(label="Local reverse-SynthID path (optional)")
                    repo_zip_url = gr.Textbox(label="ZIP URL for automatic download")
                    auto_download_repo = gr.Checkbox(label="Download the repository automatically when missing")
                    detect_codebook_path = gr.Textbox(label="Manual robust_codebook.pkl path (optional)")
                    bypass_codebook_path = gr.Textbox(label="Manual spectral_codebook_v3.npz path (optional)")
                    default_mode = gr.Dropdown(choices=MODES, label="Default mode")
                    skip_bypass_when_not_detected = gr.Checkbox(label="Skip bypass when the detector finds no SynthID")
                    bypass_strength = gr.Dropdown(choices=STRENGTHS, label="Default bypass strength")
                    output_suffix = gr.Textbox(label="Clean file suffix")
                    report_suffix = gr.Textbox(label="JSON report suffix")
                    launch_host = gr.Textbox(label="Host GUI")
                    launch_port = gr.Number(label="GUI port", precision=0)
                    share = gr.Checkbox(label="Share publicly with Gradio")
                    save_button = gr.Button("Save configuration", variant="primary")
                    ensure_button = gr.Button("Verify / download reverse-SynthID")
                with gr.Column():
                    config_summary = gr.Markdown()
                    save_status = gr.Markdown()
                    resolved_repo = gr.Textbox(label="Resolved repository")
                    ensure_log = gr.Textbox(label="Verification log", lines=12)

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

        with gr.Tab("GUI run"):
            with gr.Row():
                with gr.Column():
                    image_input = gr.Image(type="filepath", label="Input image")
                    runtime_mode = gr.Dropdown(choices=MODES, value="detect_and_remove", label="Mode")
                    runtime_strength = gr.Dropdown(choices=STRENGTHS, value="aggressive", label="Bypass strength")
                    force_download = gr.Checkbox(label="Force reverse-SynthID download")
                    run_button = gr.Button("Run pipeline", variant="primary")
                    output_path = gr.Textbox(label="Clean image path")
                    report_path = gr.Textbox(label="JSON report path")
                with gr.Column():
                    image_output = gr.Image(type="pil", label="Output preview")
                    run_log = gr.Textbox(label="Log", lines=18)
                    result_json = gr.Code(label="Structured result", language="json")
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
