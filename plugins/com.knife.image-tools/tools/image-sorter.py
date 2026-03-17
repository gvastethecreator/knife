"""Organizador de imágenes por fecha en diferentes granulares.

Funciones:
- Conversión opcional de formato (jpg/png/original) preservando EXIF cuando es posible.
- Organización por carpetas Year, Quarter, 4-months, 6-months, Month o Week.
- Renombrado opcional (rename_only) manteniendo en la carpeta de trabajo.
- Copia de seguridad (backup/) automática de originales si falla.

Requisitos: pillow, piexif, tqdm, inquirer, colorama, send2trash
"""

import os
import shutil
import argparse
import send2trash
from datetime import datetime
from colorama import init, Fore
from PIL import Image
import inquirer
import tqdm
import piexif
import re

# Inicializamos colorama para utilizar colores en la consola
init(autoreset=True)

def create_folder(path, folder_name):
    """Crea (si no existe) una subcarpeta y devuelve su ruta."""
    folder_path = os.path.join(path, folder_name)
    os.makedirs(folder_path, exist_ok=True)
    return folder_path

def sanitize_filename(filename):
    """Reemplaza caracteres no permitidos en Windows por guión bajo."""
    # Reemplazar caracteres no permitidos en Windows por un guión bajo
    return re.sub(r'[<>:"/\\|?*]', '_', filename)

def copy_metadata(src_image, dest_image):
    """Intenta copiar EXIF de src_image hacia dest_image (Pillow+piexif)."""
    try:
        if not os.path.exists(dest_image.filename):
            print(f"{Fore.YELLOW}[Advertencia]{Fore.RESET} El archivo de destino no existe: {dest_image.filename}")
            return

        exif_dict = piexif.load(src_image.info.get("exif", b""))
        if not exif_dict:
            print(f"{Fore.YELLOW}[Advertencia]{Fore.RESET} No se encontraron metadatos EXIF en la imagen original")
            return

        exif_bytes = piexif.dump(exif_dict)
        dest_image.save(dest_image.filename, exif=exif_bytes)
        print(f"{Fore.GREEN}[Metadatos copiados]{Fore.RESET} Metadatos copiados exitosamente")
    except piexif.InvalidImageDataError:
        print(f"{Fore.YELLOW}[Advertencia]{Fore.RESET} No se pudieron copiar los metadatos: Datos de imagen inválidos")
    except ValueError as e:
        if "No exif attribute" in str(e):
            print(f"{Fore.YELLOW}[Advertencia]{Fore.RESET} La imagen no tiene atributos EXIF")
        else:
            print(f"{Fore.YELLOW}[Advertencia]{Fore.RESET} No se pudieron copiar los metadatos: {str(e)}")
    except Exception as e:
        print(f"{Fore.YELLOW}[Advertencia]{Fore.RESET} No se pudieron copiar los metadatos: {str(e)}")

def truncate_filename(filename, max_length=100):
    """Trunca el nombre del archivo si excede el máximo de caracteres permitido."""
    name, ext = os.path.splitext(filename)
    if len(name) > max_length:
        name = name[:max_length]
    return f"{name}{ext}"

def convert_image(file_path, output_format, dry_run: bool = False):
    """Convierte imagen a formato deseado y preserva EXIF cuando es posible."""
    try:
        with Image.open(file_path) as img:
            # Determinar la extensión de salida
            if output_format == 'original':
                return file_path  # No se necesita convertir si se elige "original"
            else:
                output_extension = f'.{output_format}'
                output_path = os.path.splitext(file_path)[0] + output_extension

                # Convertir a RGB si es necesario
                if img.mode not in ('RGB', 'L'):
                    img = img.convert('RGB')

                # Guardar la imagen
                if not dry_run:
                    if output_format.upper() == 'JPG':
                        img.save(output_path, 'JPEG', quality=95)
                    elif output_format.upper() == 'PNG':
                        img.save(output_path, 'PNG')
                    else:
                        img.save(output_path)

            # Copiar metadatos
            if not dry_run:
                with Image.open(output_path) as dest_img:
                    copy_metadata(img, dest_img)

            # Eliminar el archivo original
            if not dry_run:
                send2trash.send2trash(file_path)
            return output_path
    except Exception as e:
        print(f"{Fore.RED}[Error]{Fore.RESET} No se pudo convertir {file_path}: {str(e)}")
        return file_path

def get_week_of_month(date):
    """Calcula el número de semana dentro del mes (1..5 aprox)."""
    first_day = date.replace(day=1)
    dom = date.day
    adjusted_dom = dom + first_day.weekday()
    return (adjusted_dom - 1) // 7 + 1

def organize_image(file_path, working_folder, organization_type, output_format, backup_folder, rename_only, dry_run: bool = False):
    """Organiza una imagen específica a la carpeta destino según la fecha.

    Si rename_only=True, solo renombra en la carpeta raíz 'working_folder'.
    """
    try:
        # Convertir la imagen si es necesario
        converted_file_path = convert_image(file_path, output_format, dry_run=dry_run)

        # Obtener la fecha de modificación del archivo
        modification_time = os.path.getmtime(converted_file_path)
        date_modified = datetime.fromtimestamp(modification_time)

        # Crear la carpeta de destino basada en el tipo de organización
        if organization_type == "year":
            destination_folder = os.path.join(working_folder, str(date_modified.year))
        elif organization_type == "quarter":
            quarter = (date_modified.month - 1) // 3 + 1
            destination_folder = os.path.join(working_folder, f"{date_modified.year}-Q{quarter}")
        elif organization_type == "4-months":
            four_months_period = (date_modified.month - 1) // 4 + 1
            destination_folder = os.path.join(working_folder, f"{date_modified.year}-P{four_months_period}")
        elif organization_type == "6-months":
            half_year_period = (date_modified.month - 1) // 6 + 1
            destination_folder = os.path.join(working_folder, f"{date_modified.year}-H{half_year_period}")
        elif organization_type == "month":
            destination_folder = os.path.join(working_folder, f"{date_modified.year}-{date_modified.month:02d}")
        elif organization_type == "week":
            week_number = get_week_of_month(date_modified)
            destination_folder = os.path.join(working_folder, f"{date_modified.year}-{date_modified.month:02d}", f"Week {week_number}")

        if not dry_run:
            os.makedirs(destination_folder, exist_ok=True)

        # Agregar la fecha y el nombre de la carpeta al inicio del nombre del archivo
        folder_name = os.path.basename(working_folder)
        file_name = os.path.basename(converted_file_path)
        new_file_name = f"{folder_name}_{date_modified.strftime('%Y-%m-%d')} - {file_name}"
        new_file_name = truncate_filename(sanitize_filename(new_file_name))

        destination_path = os.path.join(destination_folder, new_file_name)

        # Comprobar si el archivo ya existe
        if os.path.exists(destination_path):
            # Evitar duplicados añadiendo un sufijo único
            base, ext = os.path.splitext(new_file_name)
            counter = 1
            while os.path.exists(destination_path):
                new_file_name = f"{base}_{counter}{ext}"
                destination_path = os.path.join(destination_folder, new_file_name)
                counter += 1

        if not dry_run:
            if rename_only:
                shutil.move(converted_file_path, os.path.join(working_folder, new_file_name))
            else:
                shutil.move(converted_file_path, destination_path)

        print(f"{Fore.GREEN}[Organizado]{Fore.RESET} {file_path} movido a {destination_path}")
    except Exception as e:
        print(f"{Fore.RED}[Error]{Fore.RESET} No se pudo organizar {file_path}: {str(e)}")
        if not dry_run:
            shutil.move(file_path, os.path.join(backup_folder, os.path.basename(file_path)))
            print(f"{Fore.GREEN}[Resguardado]{Fore.RESET} {file_path} movido a {backup_folder}")

def organize_images_by_date(src_folder, organization_type, output_format, rename_only, dry_run: bool = False):
    """Orquesta el recorrido y organización de todas las imágenes.

    Crea backup/ y muestra barra de progreso.
    """
    print(f"{Fore.CYAN}Buscando imágenes recursivamente en {src_folder}...{Fore.RESET}")
    image_files = []
    for root, dirs, files in os.walk(src_folder):
        for file in files:
            if file.lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".heic")):
                file_path = os.path.join(root, file)
                image_files.append(file_path)

    total_images = len(image_files)
    print(f"{Fore.GREEN}Se encontraron {total_images} imágenes.{Fore.RESET}")

    # Crear carpeta de backup
    backup_path = create_folder(src_folder, "backup")

    for file_path in tqdm.tqdm(image_files, desc="Organizando imágenes", unit="imagen", total=total_images):
        organize_image(file_path, src_folder, organization_type, output_format, backup_path, rename_only, dry_run=dry_run)

def cli(args=None) -> int:
    parser = argparse.ArgumentParser(description="Organiza imágenes por fecha con opciones de formato")
    parser.add_argument("path", nargs="?", help="Ruta del directorio a procesar")
    parser.add_argument("--organization", choices=['year','quarter','4-months','6-months','month','week'], help="Tipo de organización")
    parser.add_argument("--format", choices=['jpg','png','original'], help="Formato de salida")
    parser.add_argument("--rename-only", action="store_true", help="Sólo renombrar en carpeta raíz")
    parser.add_argument("--dry-run", action="store_true", help="Simula sin mover/convertir")
    ns = parser.parse_args(args=args)

    if ns.path and ns.organization and ns.format is not None:
        if not os.path.isdir(ns.path):
            print(f"{Fore.RED}Error: El directorio {ns.path} no existe.{Fore.RESET}")
            return 2
        organize_images_by_date(ns.path, ns.organization, ns.format, ns.rename_only, dry_run=ns.dry_run)
        return 0

    # Flujo original interactivo por defecto
    print(f"{Fore.CYAN}--- Inicio del Script ---{Fore.RESET}")
    working_path = input("Ingrese el path donde desea trabajar: ")
    if not os.path.isdir(working_path):
        print(f"{Fore.RED}Error: El directorio {working_path} no existe.{Fore.RESET}")
        return 2
    questions = [
        inquirer.List('organization_type', message="Seleccione el tipo de organización", choices=['year','quarter','4-months','6-months','month','week']),
        inquirer.List('output_format', message="Seleccione el formato de salida para las imágenes", choices=['jpg','png','original']),
        inquirer.Confirm('rename_only', message="¿Solo renombrar los archivos sin moverlos?", default=False),
    ]
    answers = inquirer.prompt(questions)
    organization_type = answers['organization_type']
    output_format = answers['output_format']
    rename_only = answers['rename_only']
    organize_images_by_date(working_path, organization_type, output_format, rename_only)
    print(f"{Fore.CYAN}--- Fin del Script ---{Fore.RESET}")
    return 0

if __name__ == "__main__":
    raise SystemExit(cli())
