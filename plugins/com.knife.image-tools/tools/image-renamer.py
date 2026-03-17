"""Renombrador masivo de imágenes según metadata/EXIF.

Estrategia:
- Intenta extraer un "prompt" (parámetros) de EXIF UserComment o de metadata
    tipo 'parameters' (p.ej. Stable Diffusion / PNGInfo).
- Construye nombre: YYYY-MM-DD <carpeta_padre> #### - <prompt_sanitizado> [modelo]
- Evita colisiones manteniendo un conjunto de nombres ya usados.

Advertencias:
- Decodificación de EXIF UserComment asume UTF-16; algunos archivos pueden variar.
- MAX_FILENAME_LENGTH controla la longitud del nombre base (sin extensión).
"""

import os
import re
import argparse
from PIL import Image, ExifTags
from datetime import datetime
from termcolor import colored
import unicodedata
from colorama import init, Fore, Style

# Inicializa colorama para la compatibilidad con Windows
init(autoreset=True)

# Colores para el efecto arcoíris
RAINBOW_COLORS = [Fore.RED, Fore.YELLOW, Fore.GREEN, Fore.CYAN, Fore.BLUE, Fore.MAGENTA]

# Limitar a 170 caracteres para el nombre del archivo sin extensión
MAX_FILENAME_LENGTH = 200

def extract_metadata(file_path):
    """Devuelve (prompt, model_name) sanitizados o (None, None) si falla."""
    try:
        img = Image.open(file_path)
        metadata = img.info if isinstance(img.info, dict) else {}
        exif = {}  # Inicializar la variable exif como un diccionario vacío
        exif_data = img._getexif()

        prompt = None
        model_name = None

        if exif_data:
            exif = {ExifTags.TAGS.get(k, k): v for k, v in exif_data.items()}
            # Extraer el prompt desde 'UserComment' si está presente
            user_comment = exif.get('UserComment')
            if user_comment:
                user_comment_str = user_comment.decode('utf-16', errors='ignore')
                prompt = re.search(r'rendering of .+?\(.*?\)', user_comment_str)
                prompt = prompt.group(0) if prompt else "no-data"

                # Extraer model name o hash si están presentes
                model_name_match = re.search(r'Model:\s*([^\s,]+)', user_comment_str)
                if model_name_match:
                    model_name = model_name_match.group(1)
                else:
                    model_hash_match = re.search(r'Model hash:\s*([^\s,]+)', user_comment_str)
                    if model_hash_match:
                        model_name = model_hash_match.group(1)

        # Si no se encuentra en UserComment, usar métodos previos
        if not prompt:
            prompt = metadata.get('parameters', '').split('Steps:')[0].strip()

        if not model_name:
            model_name = metadata.get('model') or exif.get('Model') or exif.get('Software')

        return sanitize_filename(prompt), model_name
    except Exception as e:
        print(colored(f"Error extracting metadata from {file_path}: {e}", "red"))
        return None, None  # Asegurar siempre devolver dos valores

def sanitize_filename(name):
    """Normaliza y limpia una cadena para uso como nombre de archivo."""
    if not name:
        return "no-data"
    # Normaliza el nombre para eliminar caracteres diacríticos y similares
    name = unicodedata.normalize('NFKD', name)
    name = name.encode('ascii', 'ignore').decode('ascii')  # Elimina caracteres no ASCII
    name = re.sub(r'[^\w\s\-\.\(\)]', '', name)  # Solo permite caracteres alfanuméricos, guiones, paréntesis y puntos
    name = re.sub(r'\(\s*\)', '', name)  # Elimina paréntesis vacíos
    name = re.sub(r'\s+', ' ', name).strip()  # Remueve espacios redundantes y espacios al inicio/final
    if not name:  # Si el nombre está vacío después de la sanitización
        name = "no-data"
    return name

def generate_unique_name(dir_name, base_name, extension, existing_names):
    """Genera un nombre único en dir_name evitando colisiones locales."""
    base_name = base_name[:MAX_FILENAME_LENGTH]  # Limitar a 170 caracteres
    counter = 1
    new_name = f"{base_name}{extension}"
    while new_name in existing_names or os.path.exists(os.path.join(dir_name, new_name)):
        new_name = f"{base_name[:MAX_FILENAME_LENGTH-5]} ({counter}){extension}"  # Ajustar longitud si se añade el contador
        counter += 1
    return new_name

def rename_file(file_path, base_name, extension, existing_names, line_color, dry_run: bool = False):
    try:
        dir_name = os.path.dirname(file_path)
        new_name = generate_unique_name(dir_name, base_name, extension, existing_names)
        new_path = os.path.join(dir_name, new_name)
        if not dry_run:
            os.rename(file_path, new_path)
        existing_names.add(new_name)  # Añade el nuevo nombre al conjunto de nombres existentes
        print(line_color + f"👽 Renamed to: {new_name}")
    except Exception as e:
        print(colored(f"❌ Error renaming {file_path}: {e}", "red"))

def process_files(directory, dry_run: bool = False):
    no_prompt_counter = 1
    total_files = sum([len(files) for r, d, files in os.walk(directory)])
    processed_files = 0
    existing_names = set()  # Para rastrear nombres de archivo únicos

    for root, dirs, files in os.walk(directory):
        for i, file in enumerate(files):
            if file.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp')):
                file_path = os.path.join(root, file)
                metadata, model_name = extract_metadata(file_path)

                if metadata is None and model_name is None:
                    print(colored(f"⚠️ No metadata found for {file_path}, skipping file.", "yellow"))
                    continue  # Salta el archivo si no se encontró metadata

                # Obtiene la fecha de modificación del archivo como fecha de generación si no hay metadata específica
                timestamp = os.path.getmtime(file_path)
                date_str = datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d')

                # Nombre de la carpeta padre inmediata
                parent_folder_name = os.path.basename(root)
                parent_folder_name = sanitize_filename(parent_folder_name)  # Sanitiza el nombre de la carpeta

                # Ajuste del espacio para incluir el modelo
                if model_name and model_name != "no-data":
                    model_name = sanitize_filename(model_name)
                    model_str = f" [{model_name}]"
                else:
                    model_str = ""

                # Calcula el espacio disponible para el prompt
                space_for_prompt = MAX_FILENAME_LENGTH - (len(date_str) + len(parent_folder_name) + len(model_str) + 10)
                base_name = f"{date_str} {parent_folder_name} {processed_files + 1:04d} - {metadata[:space_for_prompt]}{model_str}"

                # Selecciona un color del arcoíris basado en el índice de archivo
                line_color = RAINBOW_COLORS[i % len(RAINBOW_COLORS)]

                rename_file(file_path, base_name, os.path.splitext(file_path)[1], existing_names, line_color, dry_run=dry_run)
                processed_files += 1
                print(line_color + f"👽 Processed {processed_files} of {total_files}")

    print(colored("🏁 Renaming process completed.", "cyan"))

def cli(args=None) -> int:
    parser = argparse.ArgumentParser(description="Renombrador masivo de imágenes por metadata")
    parser.add_argument("path", nargs="?", help="Ruta del directorio a procesar")
    parser.add_argument("--dry-run", action="store_true", help="No aplica cambios, solo simula")
    ns = parser.parse_args(args=args)

    if ns.path:
        if os.path.isdir(ns.path):
            print(colored(f"Processing files in: {ns.path}", "cyan"))
            process_files(ns.path, dry_run=ns.dry_run)
            return 0
        else:
            print(colored("❌ Invalid directory path. Please try again.", "red"))
            return 2

    # Flujo original interactivo por defecto
    while True:
        directory_path = input(colored("Enter the directory path to process: ", "cyan")).strip()
        if os.path.isdir(directory_path):
            print(colored(f"Processing files in: {directory_path}", "cyan"))
            process_files(directory_path)
            break
        else:
            print(colored("❌ Invalid directory path. Please try again.", "red"))
    return 0

if __name__ == "__main__":
    raise SystemExit(cli())
