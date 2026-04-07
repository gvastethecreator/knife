"""Lightweight CLI runner for catalog-based Knife plugins.

This module does NOT depend on Gradio. It reads ``tool_catalog.json``,
builds the command for a given tool, executes it, and emits the
``KNIFE_*`` protocol lines that ``knife-cli`` expects.

Usage from a plugin's ``main.py``::

    from tool_cli_runner import cli_main
    raise SystemExit(cli_main())
"""
from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any


def _load_catalog(plugin_dir: Path) -> dict[str, Any]:
    path = plugin_dir / "tool_catalog.json"
    if not path.exists():
        return {"tools": []}
    return json.loads(path.read_text(encoding="utf-8"))


def _render_args(template: str, input_path: str, plugin_dir: Path) -> str:
    resolved = input_path.strip()
    input_dir = str(Path(resolved).resolve().parent) if resolved else str(plugin_dir)
    return (
        template
        .replace("{{input_path}}", resolved)
        .replace("{{input_dir}}", input_dir)
        .replace("{{plugin_dir}}", str(plugin_dir))
    )


def _build_command(
    plugin_dir: Path,
    tool: dict[str, Any],
    input_path: str,
) -> list[str]:
    script_path = str(plugin_dir / tool["script"])
    command_type = tool.get("command_type", "python")

    rendered = _render_args(tool.get("default_args", ""), input_path, plugin_dir)
    args = shlex.split(rendered, posix=os.name != "nt") if rendered.strip() else []

    if command_type == "python":
        python = sys.executable or "python"
        return [python, script_path, *args]
    else:
        return [script_path, *args]


def list_tools(plugin_dir: Path) -> int:
    catalog = _load_catalog(plugin_dir)
    title = catalog.get("title", plugin_dir.name)
    desc = catalog.get("description", "")
    tools = catalog.get("tools", [])

    print(f"# {title}")
    if desc:
        print(f"  {desc}\n")
    for tool in tools:
        mode = tool.get("recommended_mode", "captured")
        print(f"  {tool['key']:30s} {tool['label']:30s} [{mode}]")
        if tool.get("description"):
            print(f"    {tool['description']}")
    return 0


def run_tool(plugin_dir: Path, tool_key: str, input_path: str) -> int:
    catalog = _load_catalog(plugin_dir)
    tools = catalog.get("tools", [])
    mapping = {t["key"]: t for t in tools}

    if tool_key not in mapping:
        available = ", ".join(mapping.keys())
        print(f"KNIFE_ERROR:Tool '{tool_key}' no encontrada. Disponibles: {available}", flush=True)
        return 1

    tool = mapping[tool_key]
    command = _build_command(plugin_dir, tool, input_path)

    print(f"KNIFE_STATUS:Ejecutando {tool['label']}", flush=True)
    print("KNIFE_PROGRESS:10", flush=True)

    result = subprocess.run(command, cwd=plugin_dir)

    if result.returncode == 0:
        print("KNIFE_PROGRESS:100", flush=True)
        print(f"KNIFE_SUCCESS:{tool['label']} completado", flush=True)
    else:
        print(f"KNIFE_ERROR:{tool['label']} fallo con codigo {result.returncode}", flush=True)

    return result.returncode


def cli_main(plugin_dir: Path | None = None) -> int:
    """Entry-point meant to be called from each plugin's ``main.py``.

    ``plugin_dir`` defaults to the parent of the calling script
    (``sys.argv[0]``).
    """
    # Ensure clean UTF-8 output on Windows
    if sys.stdout and hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    if sys.stderr and hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[union-attr]

    if plugin_dir is None:
        plugin_dir = Path(sys.argv[0]).resolve().parent

    catalog = _load_catalog(plugin_dir)
    tools = catalog.get("tools", [])
    default_tool = tools[0]["key"] if tools else None

    # Minimal arg parsing (no external deps)
    args = sys.argv[1:]

    if "--list-tools" in args:
        return list_tools(plugin_dir)

    tool_key = default_tool
    input_file = ""

    i = 0
    positional_consumed = False
    while i < len(args):
        if args[i] == "--tool" and i + 1 < len(args):
            tool_key = args[i + 1]
            i += 2
            continue
        if args[i] in ("--list-tools",):
            i += 1
            continue
        if not args[i].startswith("--") and not positional_consumed:
            input_file = args[i]
            positional_consumed = True
            i += 1
            continue
        i += 1

    if not tool_key:
        print("KNIFE_ERROR:No hay herramientas en el catalogo", flush=True)
        return 1

    return run_tool(plugin_dir, tool_key, input_file)
