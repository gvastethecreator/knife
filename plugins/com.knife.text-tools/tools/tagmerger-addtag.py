"""Añade un tag arbitrario después de la primera coma en todos los .txt.

Formato resultante (solo primer reemplazo):
  original: "foo,bar,baz" -> "foo,<tag>,bar,baz"

UX mejorada: salida más clara, validaciones y CLI opcional sin alterar el flujo interactivo por defecto.
"""

import os
import sys
import argparse
from typing import Optional

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.text import Text
    from rich.table import Table
    from rich.box import ROUNDED
    console = Console()
except Exception:  # fallback mínimo si Rich no está disponible
    Console = None  # type: ignore
    console = None  # type: ignore


def info(msg: str):
    if console:
        console.print(msg)
    else:
        print(msg)


def add_tag_to_files(path: str, tag: str, dry_run: bool = False, quiet: bool = False) -> int:
    """Agrega un tag a los archivos .txt en el directorio especificado.

    Reemplaza la primera coma en cada archivo con una coma seguida del tag.
    Retorna la cantidad de archivos procesados.
    """
    count = 0
    for root, _dirs, files in os.walk(path):
        for filename in files:
            if filename.endswith(".txt"):
                filepath = os.path.join(root, filename)
                with open(filepath, "r", encoding="utf-8") as f:
                    content = f.read()
                new_content = content.replace(",", f",{tag},", 1)
                if not dry_run:
                    with open(filepath, "w", encoding="utf-8") as f:
                        f.write(new_content)
                count += 1
                if not quiet:
                    info(f"[green]✔[/] {filename}")
    return count


def interactive_flow():
    # Flujo original: entradas por input()
    path = input("Enter the path to the directory: ")
    tag = input("Enter the tag to add: ")
    processed = add_tag_to_files(path, tag)
    info(f"[bold green]Done[/] ({processed} archivos)")


def cli(args: Optional[list] = None) -> int:
    parser = argparse.ArgumentParser(description="Añade un tag tras la primera coma en archivos .txt")
    parser.add_argument("path", nargs="?", help="Ruta del directorio a procesar")
    parser.add_argument("tag", nargs="?", help="Tag a insertar tras la primera coma")
    parser.add_argument("--dry-run", action="store_true", help="No escribe cambios; solo reporta")
    parser.add_argument("--quiet", action="store_true", help="Menos salida (solo totales)")
    ns = parser.parse_args(args=args)

    if ns.path and ns.tag:
        if not os.path.isdir(ns.path):
            info(f"[red]Directorio no válido:[/] {ns.path}")
            return 2
        processed = add_tag_to_files(ns.path, ns.tag, dry_run=ns["dry_run"] if isinstance(ns, dict) else ns.dry_run, quiet=ns.quiet)
        if ns.quiet:
            info(f"Procesados: {processed}")
        else:
            info(f"[bold green]Listo[/] ({processed} archivos)")
        return 0

    # Si no se pasan argumentos, mantener el comportamiento original interactivo
    interactive_flow()
    return 0


def main():
    try:
        sys.exit(cli())
    except KeyboardInterrupt:
        info("[yellow]Cancelado por el usuario[/]")


if __name__ == "__main__":
    main()
