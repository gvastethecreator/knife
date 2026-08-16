from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any

import gradio as gr


DEFAULT_CONFIG = {
    "python_command": sys.executable or "python",
    "default_working_directory": "",
    "default_terminal_mode": False,
    "launch_host": "127.0.0.1",
    "launch_port": 7861,
    "share": False,
}


def load_json(path: Path, fallback: dict[str, Any]) -> dict[str, Any]:
    if not path.exists():
        path.write_text(json.dumps(fallback, ensure_ascii=False, indent=2), encoding="utf-8")
        return dict(fallback)
    data = json.loads(path.read_text(encoding="utf-8"))
    merged = dict(fallback)
    merged.update(data)
    return merged


def save_json(path: Path, data: dict[str, Any]) -> str:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return str(path)


def load_catalog(plugin_dir: Path) -> dict[str, Any]:
    return json.loads((plugin_dir / "tool_catalog.json").read_text(encoding="utf-8"))


def normalize_options(plugin_dir: Path):
    catalog = load_catalog(plugin_dir)
    config = load_json(plugin_dir / "config.json", DEFAULT_CONFIG)
    tools = catalog.get("tools", [])
    mapping = {tool["key"]: tool for tool in tools}
    return catalog, config, tools, mapping


def render_arg_template(template: str, input_path: str, plugin_dir: Path) -> str:
    resolved_input = input_path.strip()
    input_dir = str(Path(resolved_input).resolve().parent) if resolved_input else str(plugin_dir)
    return (
        template.replace("{{input_path}}", resolved_input)
        .replace("{{input_dir}}", input_dir)
        .replace("{{plugin_dir}}", str(plugin_dir))
    )


def build_command(
    plugin_dir: Path,
    tool: dict[str, Any],
    config: dict[str, Any],
    input_path: str,
    extra_args: str,
):
    executable = config.get("python_command") or sys.executable or "python"
    script_path = plugin_dir / tool["script"]
    command_type = tool.get("command_type", "python")

    rendered_default = render_arg_template(tool.get("default_args", ""), input_path, plugin_dir)
    rendered_extra = render_arg_template(extra_args or "", input_path, plugin_dir)
    arg_string = " ".join(part for part in [rendered_default, rendered_extra] if part.strip()).strip()
    args = shlex.split(arg_string, posix=os.name != "nt") if arg_string else []

    if command_type == "python":
        command = [executable, str(script_path), *args]
    elif command_type == "batch":
        command = [str(script_path), *args]
    else:
        command = [str(script_path), *args]

    return command, script_path


def tool_details(mapping: dict[str, Any], tool_key: str) -> str:
    tool = mapping[tool_key]
    lines = [
        f"## {tool['label']}",
        "",
        tool.get("description", "No description."),
        "",
        f"- Script: `{tool['script']}`",
        f"- Recommended mode: `{tool.get('recommended_mode', 'captured')}`",
    ]
    if tool.get("example_args"):
        lines.append(f"- Example arguments: `{tool['example_args']}`")
    if tool.get("notes"):
        lines.append(f"- Note: {tool['notes']}")
    return "\n".join(lines)


def run_tool(
    plugin_dir: Path,
    mapping: dict[str, Any],
    config: dict[str, Any],
    tool_key: str,
    input_path: str,
    extra_args: str,
    run_in_terminal: bool,
):
    tool = mapping[tool_key]
    command, _script_path = build_command(plugin_dir, tool, config, input_path, extra_args)
    working_dir = Path(config.get("default_working_directory") or plugin_dir).resolve()

    if run_in_terminal:
        joined = subprocess.list2cmdline(command)
        if os.name == "nt":
            subprocess.Popen(
                [
                    "cmd",
                    "/C",
                    "start",
                    "pwsh",
                    "-NoExit",
                    "-Command",
                    f"Set-Location '{working_dir}'; {joined}",
                ],
                cwd=working_dir,
            )
        else:
            subprocess.Popen(["sh", "-lc", joined], cwd=working_dir)
        return "The tool opened in a separate terminal.", joined

    result = subprocess.run(
        command,
        cwd=working_dir,
        capture_output=True,
        text=True,
        errors="replace",
    )
    log = []
    log.append(f"$ {subprocess.list2cmdline(command)}")
    if result.stdout.strip():
        log.append("\n[stdout]\n" + result.stdout.strip())
    if result.stderr.strip():
        log.append("\n[stderr]\n" + result.stderr.strip())
    log.append(f"\nExit code: {result.returncode}")
    return "\n".join(log), subprocess.list2cmdline(command)


def build_app(plugin_dir: Path, selected_file: str | None = None):
    catalog, config, tools, mapping = normalize_options(plugin_dir)
    default_tool = tools[0]["key"] if tools else ""
    default_file = selected_file or os.environ.get("KNIFE_FILE_PATH", "")

    def reload_state():
        _catalog, current_config, current_tools, current_mapping = normalize_options(plugin_dir)
        current_tool = current_tools[0]["key"] if current_tools else ""
        return (
            gr.Dropdown(choices=[(tool["label"], tool["key"]) for tool in current_tools], value=current_tool),
            current_config["python_command"],
            current_config["default_working_directory"],
            current_config["default_terminal_mode"],
            current_config["launch_host"],
            current_config["launch_port"],
            current_config["share"],
            tool_details(current_mapping, current_tool) if current_tool else "",
        )

    def save_config_values(python_command, default_working_directory, default_terminal_mode, launch_host, launch_port, share):
        new_config = {
            "python_command": python_command.strip() or sys.executable or "python",
            "default_working_directory": default_working_directory.strip(),
            "default_terminal_mode": bool(default_terminal_mode),
            "launch_host": launch_host.strip() or "127.0.0.1",
            "launch_port": int(launch_port),
            "share": bool(share),
        }
        path = save_json(plugin_dir / "config.json", new_config)
        return f"Configuration saved to `{path}`"

    def run_selected(tool_key, input_path, extra_args, run_in_terminal):
        _catalog, current_config, _tools, current_mapping = normalize_options(plugin_dir)
        log, command = run_tool(plugin_dir, current_mapping, current_config, tool_key, input_path or "", extra_args or "", bool(run_in_terminal))
        return log, f"`{command}`", tool_details(current_mapping, tool_key)

    with gr.Blocks(title=catalog.get("title", plugin_dir.name)) as demo:
        gr.Markdown(f"# {catalog.get('title', plugin_dir.name)}\n\n{catalog.get('description', '')}")
        with gr.Tabs():
            with gr.Tab("Configuration"):
                tool_info = gr.Markdown(tool_details(mapping, default_tool) if default_tool else "")
                tool_selector = gr.Dropdown(
                    choices=[(tool["label"], tool["key"]) for tool in tools],
                    value=default_tool,
                    label="Tool",
                )
                python_command = gr.Textbox(label="Python command", value=config["python_command"])
                default_working_directory = gr.Textbox(label="Default working directory", value=config["default_working_directory"])
                default_terminal_mode = gr.Checkbox(label="Open in a terminal by default", value=config["default_terminal_mode"])
                launch_host = gr.Textbox(label="Host GUI", value=config["launch_host"])
                launch_port = gr.Number(label="GUI port", value=config["launch_port"], precision=0)
                share = gr.Checkbox(label="Public Gradio share", value=config["share"])
                save_button = gr.Button("Save configuration", variant="primary")
                reload_button = gr.Button("Reload configuration")
                save_status = gr.Markdown()

                tool_selector.change(lambda key: tool_details(mapping, key), inputs=[tool_selector], outputs=[tool_info])
                save_button.click(
                    save_config_values,
                    inputs=[python_command, default_working_directory, default_terminal_mode, launch_host, launch_port, share],
                    outputs=[save_status],
                )
                reload_button.click(
                    reload_state,
                    inputs=None,
                    outputs=[tool_selector, python_command, default_working_directory, default_terminal_mode, launch_host, launch_port, share, tool_info],
                )

            with gr.Tab("Run"):
                exec_tool = gr.Dropdown(
                    choices=[(tool["label"], tool["key"]) for tool in tools],
                    value=default_tool,
                    label="Tool to run",
                )
                input_path = gr.Textbox(label="Input path (optional)", value=default_file, placeholder="File or folder, depending on the tool")
                extra_args = gr.Textbox(label="Extra arguments", lines=3, placeholder="Use {{input_path}} to insert the path manually")
                run_in_terminal = gr.Checkbox(label="Open in a separate terminal", value=config["default_terminal_mode"])
                run_button = gr.Button("Run", variant="primary")
                last_command = gr.Markdown()
                run_log = gr.Textbox(label="Output", lines=18)
                runtime_tool_info = gr.Markdown(tool_details(mapping, default_tool) if default_tool else "")
                exec_tool.change(lambda key: tool_details(mapping, key), inputs=[exec_tool], outputs=[runtime_tool_info])
                run_button.click(
                    run_selected,
                    inputs=[exec_tool, input_path, extra_args, run_in_terminal],
                    outputs=[run_log, last_command, runtime_tool_info],
                )

    return demo, config


def cli_run(plugin_dir: Path, tool_key: str, input_path: str, extra_args: str) -> int:
    """Run a tool in CLI mode without the GUI and emit the KNIFE_* protocol."""
    _catalog, config, _tools, mapping = normalize_options(plugin_dir)

    if tool_key not in mapping:
        available = ", ".join(mapping.keys())
        print(f"KNIFE_ERROR:Tool '{tool_key}' was not found. Available: {available}", flush=True)
        return 1

    tool = mapping[tool_key]
    command, _script_path = build_command(plugin_dir, tool, config, input_path, extra_args)
    working_dir = Path(config.get("default_working_directory") or plugin_dir).resolve()

    print(f"KNIFE_STATUS:Running {tool['label']}", flush=True)
    print(f"KNIFE_PROGRESS:10", flush=True)

    result = subprocess.run(
        command,
        cwd=working_dir,
        capture_output=False,
        text=True,
        errors="replace",
    )

    if result.returncode == 0:
        print("KNIFE_PROGRESS:100", flush=True)
        print(f"KNIFE_SUCCESS:{tool['label']} completed", flush=True)
    else:
        print(f"KNIFE_ERROR:{tool['label']} failed with code {result.returncode}", flush=True)

    return result.returncode


def cli_list_tools(plugin_dir: Path) -> int:
    """List the tools available in the plugin catalog."""
    catalog, _config, tools, _mapping = normalize_options(plugin_dir)
    print(f"# {catalog.get('title', plugin_dir.name)}")
    print(f"{catalog.get('description', '')}\n")
    for tool in tools:
        mode = tool.get("recommended_mode", "captured")
        print(f"  {tool['key']:30s} {tool['label']:30s} [{mode}]")
        if tool.get("description"):
            print(f"    {tool['description']}")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Shared launcher for Knife utility plugins (GUI and CLI)")
    parser.add_argument("--plugin-dir", required=True, help="Plugin directory")
    parser.add_argument("--selected-file", default="", help="File preselected by Knife")

    # CLI mode
    parser.add_argument("--cli-run", metavar="TOOL_KEY", default=None,
                        help="Run a tool in CLI mode without the GUI")
    parser.add_argument("--cli-args", default="", help="Extra arguments for CLI mode")
    parser.add_argument("--list-tools", action="store_true", help="List available tools and exit")

    args = parser.parse_args()
    plugin_dir = Path(args.plugin_dir).resolve()

    if args.list_tools:
        raise SystemExit(cli_list_tools(plugin_dir))

    if args.cli_run:
        raise SystemExit(cli_run(plugin_dir, args.cli_run, args.selected_file, args.cli_args))

    demo, config = build_app(plugin_dir, selected_file=args.selected_file)
    demo.launch(
        server_name=config.get("launch_host", "127.0.0.1"),
        server_port=int(config.get("launch_port", 7861)),
        share=bool(config.get("share", False)),
        inbrowser=True,
    )


if __name__ == "__main__":
    main()
