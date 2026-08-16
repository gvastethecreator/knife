"""Extrae stems (canales) de archivos .vdjstems a m4a usando ffmpeg.

Genera archivos en subcarpeta 'extracted' y envía el original a la papelera.
Requiere: ffmpeg en PATH, send2trash

Modos de uso:
- Interactivo (por defecto): pide path y extrae todos los .vdjstems.
- CLI opcional: --path [--dest DIR] [--dry-run] (sin alterar el comportamiento base).
"""

import os
import subprocess
import argparse
from termcolor import colored

try:
    import send2trash
except ImportError:
    send2trash = None


def extract_vdjstems(path: str, dest: str | None = None, dry_run: bool = False) -> None:
    """Recorre `path` buscando .vdjstems y extrae sus flujos de audio.

    - Crea `dest` (por defecto `path/extracted`) si no existe (no en dry-run).
    - Ejecuta ffmpeg con copy (sin recodificar) para cada pista de audio 0..4.
    - Si send2trash está disponible, mueve el .vdjstems original a papelera.
    - En dry-run, sólo muestra comandos que se ejecutarían.
    """
    if not os.path.exists(path):
        print(colored("Invalid path.", 'red'))
        return
    dest_path = dest or os.path.join(path, 'extracted')
    if not dry_run and not os.path.exists(dest_path):
        os.makedirs(dest_path)

    found = 0
    for root, dirs, files in os.walk(path):
        for file in files:
            if file.endswith(".vdjstems"):
                found += 1
                file_path = os.path.join(root, file)
                base = os.path.join(dest_path, os.path.splitext(file)[0])
                cmd = [
                    'ffmpeg', '-y', '-i', file_path,
                    '-map', '0:a:0', '-c', 'copy', f'{base}_VOCAL.m4a',
                    '-map', '0:a:1', '-c', 'copy', f'{base}_HITHAT.m4a',
                    '-map', '0:a:2', '-c', 'copy', f'{base}_Bass.m4a',
                    '-map', '0:a:3', '-c', 'copy', f'{base}_instruments.m4a',
                    '-map', '0:a:4', '-c', 'copy', f'{base}_Kick.m4a'
                ]
                if dry_run:
                    print(colored(f"DRY-RUN would extract stems from: {file_path}", 'cyan'))
                    continue
                try:
                    subprocess.run(cmd, check=True)
                    print(colored(f"File: {file}", 'green'))
                    print(colored("Audio streams extracted in M4A format", 'green'))
                    if send2trash is not None:
                        send2trash.send2trash(file_path)
                        print(colored(f"Moved {file} to the Recycle Bin", 'green'))
                    else:
                        print(colored("send2trash is unavailable; the file was not moved to the Recycle Bin", 'yellow'))
                except FileNotFoundError:
                    print(colored("ffmpeg is not available on PATH.", 'red'))
                    return
                except subprocess.CalledProcessError as e:
                    print(colored(f"ffmpeg failed for {file}: {e}", 'red'))
                except Exception as e:
                    print(colored(f"Could not inspect {file}: {str(e)}", 'red'))

    if found == 0:
        print(colored("No .vdjstems files were found", 'yellow'))


def cli(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Extract stems from .vdjstems files with ffmpeg")
    parser.add_argument("--path", help="Base directory to process")
    parser.add_argument("--dest", help="Destination for M4A files; defaults to an 'extracted' folder under the source path")
    parser.add_argument("--dry-run", action="store_true", help="Preview without running ffmpeg or moving files to the Recycle Bin")
    args = parser.parse_args(argv)

    if args.path:
        extract_vdjstems(args.path, dest=args.dest, dry_run=args.dry_run)
        return 0

    # Modo interactivo por defecto
    path = input("Enter the path: ")
    extract_vdjstems(path, dest=None, dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(cli())
