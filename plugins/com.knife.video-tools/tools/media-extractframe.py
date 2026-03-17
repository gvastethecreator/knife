"""Extrae 4 frames aleatorios de cada .mp4 o .gif en una carpeta.

Salida: crea una subcarpeta 'extract' junto al directorio elegido y guarda PNG.
Dependencias: opencv-python, tqdm, termcolor
"""

import os
import random
import argparse
from termcolor import colored
import cv2
from tqdm import tqdm


def extract_frames(path: str, count: int = 4, pattern: str = "{name}_{i}.png", dry_run: bool = False) -> int:
    file_list = [os.path.join(path, f) for f in os.listdir(path) if f.lower().endswith((".mp4", ".gif"))]

    print(colored("\nArchivos encontrados:", "yellow"))
    for file in file_list:
        print(colored(file, "green"))

    os.makedirs(os.path.join(path, "extract"), exist_ok=True)

    for file in tqdm(file_list, desc="Extrayendo frames"):
        cap = cv2.VideoCapture(file)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        for i in range(count):
            if frame_count <= 0:
                break
            random_frame_index = random.randint(0, max(0, frame_count - 1))
            cap.set(cv2.CAP_PROP_POS_FRAMES, random_frame_index)
            ret, frame = cap.read()
            if ret:
                name = os.path.splitext(os.path.basename(file))[0]
                frame_name = pattern.format(name=name, i=i)
                frame_path = os.path.join(path, "extract", frame_name)
                if not dry_run:
                    cv2.imwrite(frame_path, frame)
        cap.release()
    return len(file_list)


def cli(args=None) -> int:
    parser = argparse.ArgumentParser(description="Extrae frames aleatorios de videos en una carpeta")
    parser.add_argument("path", nargs="?", help="Carpeta con archivos mp4 o gif")
    parser.add_argument("--count", type=int, default=4, help="Frames a extraer por archivo (default: 4)")
    parser.add_argument("--pattern", default="{name}_{i}.png", help="Patrón de nombre de salida")
    parser.add_argument("--dry-run", action="store_true", help="No escribe archivos (simulación)")
    ns = parser.parse_args(args=args)

    if ns.path:
        if not os.path.isdir(ns.path):
            print(colored("Directorio no válido", "red"))
            return 2
        n = extract_frames(ns.path, count=ns.count, pattern=ns.pattern, dry_run=ns.dry_run)
        print(colored(f"\nExtracción finalizada. Procesados {n} archivos.", "green"))
        return 0

    # Flujo original interactivo por defecto
    path = input("Ingrese el path a la carpeta que contiene los archivos mp4 o gif: ")
    file_list = [f for f in os.listdir(path) if f.lower().endswith((".mp4", ".gif"))]
    print(colored("\nArchivos encontrados:", "yellow"))
    for file in file_list:
        print(colored(os.path.join(path, file), "green"))
    confirm = input(colored("\n¿Desea extraer 4 frames aleatorios de cada archivo? (S/N): ", "blue"))
    if confirm.lower() != "s":
        print(colored("\nOperación cancelada por el usuario.", "red"))
        return 0
    extract_frames(path, count=4)
    print(colored(f"Se han extraído 4 frames aleatorios de {len(file_list)} archivos.", "green"))
    return 0


if __name__ == "__main__":
    raise SystemExit(cli())
