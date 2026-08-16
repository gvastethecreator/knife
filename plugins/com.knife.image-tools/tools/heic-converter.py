"""Conversor recursivo de imágenes HEIC a JPG.

Requisitos:
- Pillow (PIL): pip install pillow

Uso:
- Ejecutar el script y proporcionar la ruta de una carpeta. Buscará .heic de forma
  recursiva y creará un .jpg junto al archivo original.

Nota: no borra el archivo HEIC original; solamente crea el JPG.

UX mejorada: CLI opcional (ruta, --dry-run) sin alterar el flujo interactivo por defecto.
"""

import os
import argparse
from PIL import Image

def convertir_heic_a_jpg(archivo_heic, dry_run: bool = False):
    """Convierte un archivo .heic a .jpg junto al original.

    Args:
        archivo_heic: Ruta completa del archivo HEIC.
    """
    try:
        imagen = Image.open(archivo_heic)
        nombre_sin_extension = os.path.splitext(archivo_heic)[0]
        if not dry_run:
            imagen.save(f"{nombre_sin_extension}.jpg", "JPEG")
        print(f"Converted: {archivo_heic} -> {nombre_sin_extension}.jpg")
    except Exception as e:
        print(f"Error in {archivo_heic}: {e}")

def convertir_todas_las_imagenes(path, dry_run: bool = False):
    """Busca .heic recursivamente en 'path' y los convierte a JPG.

    Args:
        path: Directorio raíz donde iniciar la búsqueda.
    """
    archivos_heic = []
    for root, _, files in os.walk(path):
        for file in files:
            if file.lower().endswith('.heic'):
                archivos_heic.append(os.path.join(root, file))

    total_archivos = len(archivos_heic)
    if total_archivos == 0:
        print("No HEIC files were found in the selected directory.")
        return

    progress = 0
    for archivo in archivos_heic:
        progress += 1
        convertir_heic_a_jpg(archivo, dry_run=dry_run)
        print(f"Progress: {progress}/{total_archivos}")
    print("Conversion complete.")

def cli(args=None) -> int:
    parser = argparse.ArgumentParser(description="Recursively convert HEIC images to JPG")
    parser.add_argument("path", nargs="?", help="Directory path to process")
    parser.add_argument("--dry-run", action="store_true", help="Preview without writing files")
    ns = parser.parse_args(args=args)

    if ns.path:
        if os.path.isdir(ns.path):
            convertir_todas_las_imagenes(ns.path, dry_run=ns.dry_run)
            return 0
        else:
            print("The supplied path is not a valid directory.")
            return 2

    # Flujo original interactivo por defecto
    path = input("Enter the directory containing the HEIC images: ")
    if os.path.isdir(path):
        convertir_todas_las_imagenes(path)
    else:
        print("The supplied path is not a valid directory.")
    return 0

if __name__ == "__main__":
    raise SystemExit(cli())
