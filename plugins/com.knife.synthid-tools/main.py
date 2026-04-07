from __future__ import annotations

import argparse
import sys
from pathlib import Path

from plugin_config import load_config
from synthid_service import SynthIDPluginError, emit_cli_progress, plugin_dir_from_env, run_pipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Knife SynthID Tools")
    parser.add_argument("input_path", help="Ruta de la imagen a analizar")
    parser.add_argument(
        "--mode",
        choices=["detect_only", "remove_only", "detect_and_remove"],
        help="Modo de ejecución. Si no se indica, usa config.json.",
    )
    parser.add_argument(
        "--strength",
        choices=["gentle", "moderate", "aggressive", "maximum"],
        help="Fuerza del bypass V3. Si no se indica, usa config.json.",
    )
    parser.add_argument("--output-dir", help="Carpeta de salida para imagen limpia y reporte")
    parser.add_argument("--repo-dir", help="Ruta local a reverse-SynthID")
    parser.add_argument("--detect-codebook", help="Ruta al robust_codebook.pkl")
    parser.add_argument("--bypass-codebook", help="Ruta al spectral_codebook_v3.npz")
    parser.add_argument("--force-download", action="store_true", help="Vuelve a descargar reverse-SynthID")
    return parser


def configure_stdio() -> None:
    for stream_name in ("stdout", "stderr"):
        stream = getattr(sys, stream_name, None)
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="replace")


def main() -> int:
    configure_stdio()
    args = build_parser().parse_args()
    plugin_dir = plugin_dir_from_env()
    config = load_config(plugin_dir)

    if args.repo_dir:
        config["repo_dir"] = args.repo_dir
    if args.detect_codebook:
        config["detect_codebook_path"] = args.detect_codebook
    if args.bypass_codebook:
        config["bypass_codebook_path"] = args.bypass_codebook

    try:
        result = run_pipeline(
            Path(args.input_path),
            plugin_dir=plugin_dir,
            config=config,
            mode=args.mode,
            strength=args.strength,
            output_dir=Path(args.output_dir).resolve() if args.output_dir else None,
            progress=emit_cli_progress,
            force_download=bool(args.force_download),
        )
    except SynthIDPluginError as error:
        print(f"KNIFE_ERROR:{error}", flush=True)
        return 1
    except Exception as error:  # pragma: no cover - defensa extra
        print(f"KNIFE_ERROR:{error}", flush=True)
        return 1

    print(f"KNIFE_STATUS:Reporte JSON: {result.report_path}", flush=True)
    for warning in result.warnings:
        print(f"KNIFE_STATUS:Advertencia: {warning}", flush=True)
    if result.output_path:
        print(f"KNIFE_SUCCESS:{result.output_path}", flush=True)
    else:
        print(f"KNIFE_SUCCESS:{result.report_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())