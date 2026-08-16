"""Rename files by capitalizing every word except the first.

Keep the original extension and avoid collisions with a numeric suffix.
Write the new names, without extensions, to ``renamed_files.txt``.
"""

"""Rename files in a folder by capitalizing every word except the first.

Modes:
- Interactive (default): ask for a folder and rename its files.
- CLI: <path> [--dry-run] to preview changes without writing them.
"""

import os
import argparse

def capitalize_except_first(word):
    """Capitaliza palabra salvo si empieza con dígito (para conservar numeración)."""
    return word if len(word) == 0 or word[0].isdigit() else word.capitalize()

def generate_unique_filename(used_names, new_name):
    """Evita duplicados añadiendo _<n> si ya existe en used_names."""
    counter = 1
    while new_name in used_names:
        new_name = f"{new_name}_{counter}"
        counter += 1
    return new_name

def run(folder_path: str, dry_run: bool = False) -> set[str]:
    """Procesa los archivos de `folder_path`.

    - Reemplaza guiones bajos por espacios y capitaliza cada palabra menos la primera.
    - Evita colisiones con `generate_unique_filename`.
    - Si `dry_run` es True, solo imprime las acciones.
    """
    renamed_files: set[str] = set()
    for filename in os.listdir(folder_path):
        old_file_path = os.path.join(folder_path, filename)

        # Split the filename into words using underscores and spaces
        words = filename.replace("_", " ").split(" ")

        # Capitalize all words except the first one
        new_words = [capitalize_except_first(word) for word in words]

        # Join the words back together with spaces and remove the file extension
        new_filename = " ".join(new_words)
        new_filename, file_extension = os.path.splitext(new_filename)

        # Generate a unique new filename
        new_filename = generate_unique_filename(renamed_files, new_filename)
        renamed_files.add(new_filename)

        new_file_path = os.path.join(folder_path, new_filename + file_extension)
        # Log de acción
        print(f"Renaming '{filename}' to '{new_filename + file_extension}'")
        if not dry_run:
            os.rename(old_file_path, new_file_path)

    if not dry_run:
        with open("renamed_files.txt", "w") as file:
            for renamed_file in renamed_files:
                file.write(renamed_file + "\n")

    print("Rename completed.")
    return renamed_files


def cli(args=None) -> int:
    parser = argparse.ArgumentParser(description="Rename files by capitalizing every word except the first")
    parser.add_argument("path", nargs="?", help="Folder to process")
    parser.add_argument("--dry-run", action="store_true", help="Preview without renaming or writing a report")
    ns = parser.parse_args(args=args)

    if ns.path:
        run(ns.path, dry_run=ns.dry_run)
        return 0

    folder_path = input("Enter the folder path: ")
    run(folder_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(cli())
