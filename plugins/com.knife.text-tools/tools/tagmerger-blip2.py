"""Fusiona captions de blip2_caption.csv con .txt existentes.

Para cada imagen listada en el CSV, crea en results/ un .txt con:
    "<caption>, <contenido original del TXT>"

UX mejorada: CLI opcional, mensajes más claros, validaciones; se conserva el flujo interactivo por defecto.
"""

import os
import csv
import argparse
from typing import Optional

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.text import Text
    from rich.box import ROUNDED
    console = Console()
except Exception:
    Console = None  # type: ignore
    console = None  # type: ignore


def info(msg: str):
    if console:
        console.print(msg)
    else:
        print(msg)


def process(path: str, dry_run: bool = False, quiet: bool = False) -> int:
    # Validaciones
    if not os.path.exists(path):
        info(f"[red]Directory {path} does not exist.[/]")
        return 2

    csv_path = os.path.join(path, "blip2_caption.csv")
    if not os.path.exists(csv_path):
        info("[red]blip2_caption.csv does not exist in the selected directory.[/]")
        return 3

    # Comprobar PNG/JPG y su TXT
    for filename in os.listdir(path):
        if filename.lower().endswith((".png", ".jpg", ".jpeg")):
            txt_path = os.path.join(path, f"{os.path.splitext(filename)[0]}.txt")
            if not os.path.exists(txt_path):
                info(f"[red]Missing TXT for {filename} -> {txt_path}[/]")
                return 4

    results_folder_path = os.path.join(path, "results")
    os.makedirs(results_folder_path, exist_ok=True)

    created = 0
    with open(csv_path, newline='', encoding='utf-8') as f_csv:
        reader = csv.reader(f_csv)
        try:
            next(reader)  # encabezados
        except StopIteration:
            return 0
        for row in reader:
            if not row:
                continue
            filename = row[0]
            caption = row[1] if len(row) > 1 else ""

            txt_path = os.path.join(path, f"{os.path.splitext(filename)[0]}.txt")
            if not os.path.exists(txt_path):
                info(f"[yellow]Skipped[/] missing {txt_path}")
                continue

            with open(txt_path, "r", encoding="utf-8") as f_txt:
                txt_content = f_txt.read()

            out_path = os.path.join(results_folder_path, f"{filename}.txt")
            merged = f"{caption.strip()}, {txt_content}"
            if not dry_run:
                with open(out_path, "w", encoding="utf-8") as f_result_txt:
                    f_result_txt.write(merged)
            created += 1
            if not quiet:
                info(f"[green]✔[/] {out_path}")

    return created


def interactive_flow():
    info("[yellow]=== BLIP2 Caption ===[/]\n")
    path = input("Enter the directory path: ")
    result = process(path)
    if isinstance(result, int) and result >= 0:
        info(f"[bold green]Done[/] ({result} files)")


def cli(args: Optional[list] = None) -> int:
    parser = argparse.ArgumentParser(description="Merge blip2_caption.csv captions into existing TXT files")
    parser.add_argument("path", nargs="?", help="Directory to process")
    parser.add_argument("--dry-run", action="store_true", help="Preview without writing files")
    parser.add_argument("--quiet", action="store_true", help="Minimal output; totals only")
    ns = parser.parse_args(args=args)

    if ns.path:
        created = process(ns.path, dry_run=ns.dry_run, quiet=ns.quiet)
        if ns.quiet:
            info(str(created))
        else:
            info(f"[bold green]Done[/] ({created} files)")
        return 0

    interactive_flow()
    return 0


def main():
    try:
        return cli()
    except KeyboardInterrupt:
        info("[yellow]Canceled by user[/]")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
