"""Organiza videos MP4 en subcarpetas por categoría de aspect ratio.

Categorías: 16:9 (>=1.78), 1:1 (>=1.05 y <1.78), Vertical (<1.05).
Requisitos: moviepy, colorama
"""

from moviepy.editor import VideoFileClip
import os
import shutil
import argparse
from colorama import init, Fore, Style

def get_aspect_ratio_category(aspect_ratio):
    threshold_16_9 = 1.78  # 16:9 (aprox)
    threshold_1_1 = 1.05   # 1:1 (aprox)
    threshold_vertical = 0.8  # Videos verticales

    if aspect_ratio >= threshold_16_9:
        return "Aspect_Ratio_16_9"
    elif aspect_ratio >= threshold_1_1:
        return "Aspect_Ratio_1_1"
    else:
        return "Vertical"

def get_aspect_ratio(filepath):
    clip = VideoFileClip(filepath)
    aspect_ratio = clip.w / clip.h
    clip.close()
    return aspect_ratio

def print_color_message(message, color=Fore.WHITE, style=Style.NORMAL):
    print(f"{style}{color}{message}{Style.RESET_ALL}")

def organize_by_aspect_ratio(directory, dry_run: bool = False):
    if not os.path.exists(directory):
        print_color_message(f"El directorio '{directory}' no existe.", Fore.RED)
        return

    print_color_message("Analizando archivos MP4 y organizando por aspect ratio...\n", Fore.CYAN)

    for filename in os.listdir(directory):
        if filename.endswith(".mp4"):
            filepath = os.path.join(directory, filename)
            aspect_ratio = get_aspect_ratio(filepath)
            aspect_ratio_category = get_aspect_ratio_category(aspect_ratio)
            aspect_ratio_folder = os.path.join(directory, aspect_ratio_category)

            if not os.path.exists(aspect_ratio_folder) and not dry_run:
                os.mkdir(aspect_ratio_folder)

            if not dry_run:
                shutil.move(filepath, os.path.join(aspect_ratio_folder, filename))
            print_color_message(f"Archivo '{filename}' con aspect ratio {aspect_ratio:.2f} movido a la carpeta '{aspect_ratio_category}'.", Fore.GREEN)

    print_color_message("\nProceso completado. Los archivos MP4 han sido organizados por aspect ratio.", Fore.CYAN)

def cli(args=None) -> int:
    init(autoreset=True)
    parser = argparse.ArgumentParser(description="Organiza MP4 por aspecto")
    parser.add_argument("path", nargs="?", help="Directorio con MP4")
    parser.add_argument("--dry-run", action="store_true", help="Simula sin mover")
    ns = parser.parse_args(args=args)

    if ns.path:
        organize_by_aspect_ratio(ns.path, dry_run=ns.dry_run)
        return 0

    video_directory = input("Ingrese el directorio que contiene los archivos MP4 a analizar: ")
    organize_by_aspect_ratio(video_directory)
    return 0

if __name__ == "__main__":
    raise SystemExit(cli())
