"""CLI entrypoint for com.knife.file-organizers.

Usage:
    python main.py <file_or_dir>              # ejecuta la herramienta por defecto
    python main.py <file_or_dir> --tool <key>  # ejecuta una herramienta específica
    python main.py --list-tools                # lista herramientas disponibles
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "_shared"))

from tool_cli_runner import cli_main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(cli_main())
