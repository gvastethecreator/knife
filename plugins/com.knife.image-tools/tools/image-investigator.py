"""Analizador/curador de imágenes.

Funcionalidad principal:
- Recorre un directorio recursivamente, detecta imágenes corruptas y clasifica PNG
    según si tienen metadata con "Model hash" (útil en flujos IA/StableDiffusion).
- Permite mover, enviar a papelera o dejar en sitio cada grupo de archivos.
- Opción para mostrar metadata PNG tEXt/zTXt simple.

Requisitos:
- pillow, pypng, send2trash, tqdm, colorama, prompt_toolkit

Limitaciones:
- Solo inspecciona claves tEXt/zTXt planas; no descomprime iTXt compleja.
"""

import os
import shutil
import png
from PIL import Image
from send2trash import send2trash
from tqdm import tqdm
from colorama import init, Fore, Style
from prompt_toolkit import prompt
from prompt_toolkit.completion import WordCompleter

init(autoreset=True)  # Inicializa colorama

def is_image_corrupt(image_path):
    """Devuelve True si PIL no puede verificar/abrir la imagen."""
    try:
        with Image.open(image_path) as img:
            img.verify()
        return False
    except (IOError, SyntaxError):
        return True

def get_png_metadata(image_path):
    """Extrae metadatos tEXt/zTXt sencillos de un PNG en un dict.

    Nota: se ignoran otros chunks no textuales.
    """
    metadata = {}
    try:
        reader = png.Reader(filename=image_path)
        chunks = reader.chunks()
        for chunk_type, chunk_data in chunks:
            if chunk_type == b'tEXt' or chunk_type == b'zTXt':
                try:
                    key, value = chunk_data.split(b'\0', 1)
                    metadata[key.decode('utf-8', errors='ignore')] = value.decode('utf-8', errors='ignore')
                except:
                    pass
    except:
        pass
    return metadata

def has_model_hash(image_path):
    """Heurística: busca cadena "Model hash" en valores de metadata PNG."""
    if image_path.lower().endswith('.png'):
        metadata = get_png_metadata(image_path)
        return any("Model hash" in value for value in metadata.values())
    return False

def analyze_images(directory):
    """Recorre 'directory' clasificando imágenes por estado/metadata.

    Returns:
        (corruptas, sin_model_hash, con_model_hash): listas de rutas.
    """
    corrupt_images = []
    no_model_hash_images = []
    with_model_hash_images = []
    total_images = sum(1 for root, _, files in os.walk(directory)
                       for file in files
                       if file.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff', '.webp')))

    with tqdm(total=total_images, desc="Inspecting images", unit="image") as pbar:
        for root, _, files in os.walk(directory):
            for file in files:
                if file.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff', '.webp')):
                    file_path = os.path.join(root, file)
                    if is_image_corrupt(file_path):
                        corrupt_images.append(file_path)
                    elif file_path.lower().endswith('.png'):
                        if has_model_hash(file_path):
                            with_model_hash_images.append(file_path)
                        else:
                            no_model_hash_images.append(file_path)
                    else:
                        no_model_hash_images.append(file_path)
                    pbar.update(1)
    return corrupt_images, no_model_hash_images, with_model_hash_images

def handle_images(images, image_type):
    """Interfaz interactiva para operar sobre un conjunto de imágenes."""
    if not images:
        print(Fore.GREEN + f"No {image_type} images were found.")
        return

    print(Fore.YELLOW + f"Found {len(images)} {image_type} images.")

    options = ["move", "trash", "keep", "exit", "show_metadata"]
    option_completer = WordCompleter(options)

    while True:
        choice = prompt(
            Fore.CYAN + f"What should happen to the {image_type} images? (move/trash/keep/exit/show_metadata): ",
            completer=option_completer
        ).lower()

        if choice == "move":
            destination = input(Fore.CYAN + f"Enter the folder where the {image_type} images should be moved: ")
            os.makedirs(destination, exist_ok=True)
            for img in tqdm(images, desc="Moving images", unit="image"):
                try:
                    shutil.move(img, os.path.join(destination, os.path.basename(img)))
                except Exception as e:
                    print(Fore.RED + f"Could not move {img}: {str(e)}")
            print(Fore.GREEN + f"The {image_type} images were moved to {destination}.")
            break
        elif choice == "trash":
            for img in tqdm(images, desc="Moving images to the Recycle Bin", unit="image"):
                try:
                    send2trash(img)
                except Exception as e:
                    print(Fore.RED + f"Could not move {img} to the Recycle Bin: {str(e)}")
            print(Fore.GREEN + f"The {image_type} images were moved to the Recycle Bin.")
            break
        elif choice == "keep":
            print(Fore.BLUE + f"The {image_type} images were left in place.")
            break
        elif choice == "show_metadata":
            for img in images:
                if img.lower().endswith('.png'):
                    metadata = get_png_metadata(img)
                    print(Fore.YELLOW + f"\nMetadata for {img}:")
                    for key, value in metadata.items():
                        print(Fore.CYAN + f"{key}: {value}")
            continue
        elif choice == "exit":
            print(Fore.RED + "Operation canceled.")
            break
        else:
            print(Fore.RED + "Invalid option. Choose one of the available actions.")

def main():
    print(Fore.CYAN + Style.BRIGHT + "Welcome to Image Investigator")
    while True:
        directory = input(Fore.YELLOW + "Enter the directory to inspect, or 'q' to exit: ")
        if directory.lower() == 'q':
            break
        if os.path.isdir(directory):
            corrupt_images, no_model_hash_images, with_model_hash_images = analyze_images(directory)
            handle_images(corrupt_images, "corrupt")
            handle_images(no_model_hash_images, "without 'Model hash'")
            handle_images(with_model_hash_images, "with 'Model hash'")
        else:
            print(Fore.RED + "The supplied path is not a valid directory.")
    print(Fore.CYAN + Style.BRIGHT + "Thanks for using Image Investigator!")

if __name__ == "__main__":
    main()
