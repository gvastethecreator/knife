"""Find files by keyword and move them into a matching subfolder.

Usage modes:
- Interactive (default): ask for a path and keywords; submit an empty keyword to stop.
- CLI: use --path with repeatable --keyword or --keywords-file, plus optional --dry-run.
"""

import os
import argparse
from typing import Iterable, List


def move_by_keyword(base_path: str, keywords: Iterable[str], dry_run: bool = False) -> None:
    """Mueve archivos que contengan cada `keyword` en su nombre.

    - Crea (o simula) una subcarpeta con Title Case para cada keyword.
    - Busca de forma recursiva; compara sobre el nombre de archivo sin la extensión,
      reemplazando puntos por espacios para ampliar coincidencias.
    - Con `dry_run=True`, solo imprime qué se movería.
    """
    base_path = os.path.abspath(base_path)
    if not os.path.exists(base_path):
        print("\033[31m🚫 Invalid path.\033[0m")
        return
    for kw in keywords:
        keyword = kw.strip().lower()
        if not keyword:
            continue
        dir_path = os.path.join(base_path, keyword.title())
        if not dry_run and not os.path.exists(dir_path):
            os.mkdir(dir_path)
        moved_files = 0
        for root, dirs, files in os.walk(base_path):
            for file in files:
                file_name, file_ext = os.path.splitext(file)
                if keyword in file_name.replace(".", " ").lower():
                    old_path = os.path.join(root, file)
                    new_path = os.path.join(dir_path, file)
                    if dry_run:
                        print(f"\033[36mDRY-RUN\033[0m would move '{old_path}' -> '{new_path}'")
                    else:
                        os.rename(old_path, new_path)
                    moved_files += 1
                    if not dry_run:
                        print("\033[32m📄 Moved file '{}' to directory '{}'\033[0m".format(
                            file, keyword.title()))
        print("\n")
        if moved_files > 0:
            if dry_run:
                print("\033[33m📂 (DRY-RUN) {} files would match '{}' -> '{}'\033[0m\n".format(
                    moved_files, keyword, keyword.title()))
            else:
                print("\033[33m📂 Moved {} files containing '{}' to directory '{}'\033[0m\n".format(
                    moved_files, keyword, keyword.title()))
        else:
            print("\033[31m🚫 No files containing '{}' were found\033[0m\n".format(
                keyword))


def cli(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Find files by keyword and move them into a matching subfolder")
    parser.add_argument("--path", help="Base directory to process")
    parser.add_argument("--keyword", action="append", help="Keyword to find; may be repeated")
    parser.add_argument("--keywords-file", help="File containing one keyword per line")
    parser.add_argument("--dry-run", action="store_true", help="Preview actions without moving files")
    args = parser.parse_args(argv)

    # Si se provee path y al menos una keyword vía CLI, correr sin interacción
    cli_keywords: List[str] = []
    if args.keyword:
        cli_keywords.extend(args.keyword)
    if args.keywords_file and os.path.exists(args.keywords_file):
        with open(args.keywords_file, "r", encoding="utf-8") as fh:
            cli_keywords.extend(line.strip() for line in fh)

    if args.path and cli_keywords:
        move_by_keyword(args.path, cli_keywords, dry_run=args.dry_run)
        print("\033[31m🏁 Script finished\033[0m")
        return 0

    # Modo interactivo (por defecto)
    while True:
        path = input("Enter the directory path: ")
        if os.path.exists(path):
            break
        print("\033[31m🚫 Invalid path. Enter a valid path.\033[0m")
    while True:
        keyword = input("🔎 Search: ")
        if not keyword:
            break
        move_by_keyword(path, [keyword], dry_run=args.dry_run)
    print("\033[31m🏁 Script finished\033[0m")
    return 0


if __name__ == "__main__":
    raise SystemExit(cli())
