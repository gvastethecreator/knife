"""Divide archivos TXT en trozos de 100 líneas y genera una TUI mínima.

Notas:
- Crea subcarpeta 'processed' junto al archivo original.
- Interfaz basada en curses para seleccionar qué archivo procesar.

UX mejorada: CLI opcional para procesar directamente un archivo (--dry-run), manteniendo la TUI por defecto.
"""

import os
import sys
import argparse
import curses
from termcolor import colored
try:
    from rich.console import Console
    console = Console()
except Exception:
    console = None  # type: ignore

def split_and_process(file_path, dry_run: bool = False):
    """Genera archivos processed_#.txt con bloques de 100 líneas cada uno."""
    with open(file_path, 'r', encoding='utf-8') as file:
        lines = file.readlines()

    chunk_size = 100
    chunks = [lines[i:i + chunk_size] for i in range(0, len(lines), chunk_size)]

    processed_dir = os.path.join(os.path.dirname(file_path), 'processed')
    os.makedirs(processed_dir, exist_ok=True)

    for i, chunk in enumerate(chunks):
        output_file_path = os.path.join(processed_dir, f'processed_{i+1}.txt')
        if not dry_run:
            with open(output_file_path, 'w', encoding='utf-8') as output_file:
                output_file.writelines(chunk)
        print(f"Archivo {colored(output_file_path, 'yellow')} creado.")

    print(colored("Archivos procesados y separados exitosamente.", 'green'))

def tui_main(stdscr):
    stdscr.clear()

    curses.curs_set(0)  # Hide cursor
    curses.init_pair(1, curses.COLOR_CYAN, curses.COLOR_BLACK)
    curses.init_pair(2, curses.COLOR_YELLOW, curses.COLOR_BLACK)
    curses.init_pair(3, curses.COLOR_GREEN, curses.COLOR_BLACK)
    curses.init_pair(4, curses.COLOR_RED, curses.COLOR_BLACK)

    stdscr.addstr(0, 0, "Bienvenido al procesador de archivos TXT.", curses.color_pair(1))

    stdscr.addstr(2, 0, "Por favor, ingresa la ruta del directorio: ", curses.color_pair(1))
    stdscr.refresh()
    curses.echo()  # Enable text input
    path = stdscr.getstr(2, len("Por favor, ingresa la ruta del directorio: "))
    curses.noecho()  # Disable text input

    path = path.decode('utf-8')
    if not os.path.exists(path):
        stdscr.addstr(4, 0, "El directorio no existe.", curses.color_pair(4))
        stdscr.refresh()
        stdscr.getch()
        return

    txt_files = [f for f in os.listdir(path) if f.endswith('.txt')]
    if not txt_files:
        stdscr.addstr(4, 0, "No se encontraron archivos TXT en el directorio.", curses.color_pair(4))
        stdscr.refresh()
        stdscr.getch()
        return

    stdscr.addstr(4, 0, "Archivos TXT en el directorio:", curses.color_pair(1))
    for i, txt_file in enumerate(txt_files):
        stdscr.addstr(5 + i, 0, f"{i+1}. {txt_file}", curses.color_pair(2))

    choice = 0
    selected_file = None

    while True:
        key = stdscr.getch()

        if key == curses.KEY_DOWN:
            if choice < len(txt_files) - 1:
                choice += 1
        elif key == curses.KEY_UP:
            if choice > 0:
                choice -= 1
        elif key == 10:  # Enter key
            selected_file = txt_files[choice]
            break

        stdscr.clear()
        stdscr.addstr(0, 0, "Bienvenido al procesador de archivos TXT.", curses.color_pair(1))
        stdscr.addstr(2, 0, "Por favor, ingresa la ruta del directorio: ", curses.color_pair(1))
        stdscr.addstr(2, len("Por favor, ingresa la ruta del directorio: "), path)
        stdscr.addstr(4, 0, "Archivos TXT en el directorio:", curses.color_pair(1))
        for i, txt_file in enumerate(txt_files):
            if i == choice:
                stdscr.addstr(5 + i, 0, f"> {i+1}. {txt_file}", curses.color_pair(2))
            else:
                stdscr.addstr(5 + i, 0, f"  {i+1}. {txt_file}", curses.color_pair(2))

    if selected_file:
        file_path = os.path.join(path, selected_file)
        stdscr.addstr(5 + len(txt_files), 0, f"Procesando archivo {selected_file}...", curses.color_pair(1))
        split_and_process(file_path)
        stdscr.addstr(6 + len(txt_files), 0, "Presiona cualquier tecla para salir.", curses.color_pair(3))
        stdscr.refresh()
        stdscr.getch()


def cli(args=None) -> int:
    parser = argparse.ArgumentParser(description="Divide archivos TXT en bloques de 100 líneas")
    parser.add_argument("file", nargs="?", help="Ruta del archivo .txt a procesar directamente")
    parser.add_argument("--dry-run", action="store_true", help="No escribe los archivos resultantes")
    ns = parser.parse_args(args=args)

    if ns.file:
        if not os.path.isfile(ns.file):
            if console:
                console.print(f"[red]No existe el archivo:[/] {ns.file}")
            else:
                print(f"No existe el archivo: {ns.file}")
            return 2
        split_and_process(ns.file, dry_run=ns.dry_run)
        return 0

    # Por defecto mantiene la TUI original
    curses.wrapper(tui_main)
    return 0


if __name__ == "__main__":
    raise SystemExit(cli())
