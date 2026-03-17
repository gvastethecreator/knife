"""Renombra archivos en una carpeta capitalizando todas las palabras excepto la primera.

Mantiene la extensión original y evita colisiones añadiendo sufijo numérico.
Genera un reporte 'renamed_files.txt' con los nuevos nombres (sin extensiones).
"""

"""Renombra archivos en una carpeta, capitalizando palabras (excepto la primera).

Modos:
- Interactivo (por defecto): pide carpeta y renombra.
- CLI: <path> [--dry-run] para simular sin escribir cambios.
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
        print(f"Renombrando '{filename}' a '{new_filename + file_extension}'")
        if not dry_run:
            os.rename(old_file_path, new_file_path)

    if not dry_run:
        with open("renamed_files.txt", "w") as file:
            for renamed_file in renamed_files:
                file.write(renamed_file + "\n")

    print("Proceso de renombrado completado.")
    return renamed_files


def cli(args=None) -> int:
    parser = argparse.ArgumentParser(description="Renombra archivos capitalizando palabras (excepto la primera)")
    parser.add_argument("path", nargs="?", help="Carpeta a procesar")
    parser.add_argument("--dry-run", action="store_true", help="Simula sin renombrar ni escribir reporte")
    ns = parser.parse_args(args=args)

    if ns.path:
        run(ns.path, dry_run=ns.dry_run)
        return 0

    folder_path = input("Introduce la ruta de la carpeta: ")
    run(folder_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(cli())
