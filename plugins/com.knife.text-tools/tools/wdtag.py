"""Unifica múltiples .txt en un sólo archivo, normalizando saltos y limpiando nombre.

Crea un archivo con nombre basado en la carpeta actual y elimina duplicados.

UX mejorada: CLI opcional (--dry-run/--quiet), mensajes Rich cuando disponible; por defecto mantiene el flujo interactivo.
"""

import os
import argparse
from typing import Optional, Iterable
from tqdm import tqdm
try:
    from rich.console import Console
    console = Console()
except Exception:
    console = None  # type: ignore


def info(msg: str):
    if console:
        console.print(msg)
    else:
        print(msg)


def unir_saltos_de_linea(contenido):
    """Une los saltos de línea en una sola línea."""
    return ' '.join(contenido.split())

def limpiar_nombre(nombre):
    """Reemplaza guiones bajos por guiones medios y elimina caracteres |, $, %."""
    nombre = nombre.replace('_', '-')
    for char in '|$%':
        nombre = nombre.replace(char, '')
    return nombre

def unificar_archivos_txt(path: str, dry_run: bool = False) -> tuple[int, int, str]:
    if not os.path.exists(path):
        info("[red]❌ El directorio no existe.[/]")
        return 0, 0, ""

    archivos_txt = [archivo for archivo in os.listdir(path) if archivo.endswith(".txt")]

    if not archivos_txt:
        info("[yellow]⚠️ No hay archivos TXT en el directorio.[/]")
        return 0, 0, ""

    nombre_carpeta = os.path.basename(os.path.normpath(path))
    nombre_archivo_unificado = limpiar_nombre(nombre_carpeta) + ".txt"
    archivo_unificado = os.path.join(path, nombre_archivo_unificado)
    lineas_unicas = set()

    info("[blue]🔄 Iniciando la unificación de archivos...[/]")

    with tqdm(total=len(archivos_txt), desc="Unificando archivos", unit="archivo") as pbar:
        for archivo in archivos_txt:
            ruta_archivo = os.path.join(path, archivo)
            with open(ruta_archivo, "r", encoding="utf-8") as archivo_txt:
                contenido = archivo_txt.read()
                contenido_sin_saltos = unir_saltos_de_linea(contenido)
                lineas_unicas.add(contenido_sin_saltos)
            pbar.update(1)

    if not dry_run:
        with open(archivo_unificado, "w", encoding="utf-8") as archivo_final:
            archivo_final.write('\n'.join(lineas_unicas))

    info(f"[green]✅ Archivos unificados y líneas duplicadas eliminadas con éxito en {archivo_unificado}.[/]")
    info(f"[cyan]📄 Total de archivos procesados: {len(archivos_txt)}[/]")
    info(f"[cyan]📄 Total de líneas únicas: {len(lineas_unicas)}[/]")
    return len(archivos_txt), len(lineas_unicas), archivo_unificado


def interactive_flow():
    path_usuario = input("Por favor, ingresa la ruta del directorio: ")
    unificar_archivos_txt(path_usuario)


def cli(args: Optional[list] = None) -> int:
    parser = argparse.ArgumentParser(description="Unifica múltiples .txt en uno solo")
    parser.add_argument("path", nargs="?", help="Ruta del directorio a procesar")
    parser.add_argument("--dry-run", action="store_true", help="No escribe archivo de salida")
    parser.add_argument("--quiet", action="store_true", help="Salida mínima")
    ns = parser.parse_args(args=args)

    if ns.path:
        total, unicas, out = unificar_archivos_txt(ns.path, dry_run=ns.dry_run)
        if ns.quiet:
            info(str(out))
        else:
            info(f"[bold]Salida:[/] {out}")
        return 0

    interactive_flow()
    return 0


if __name__ == "__main__":
    raise SystemExit(cli())