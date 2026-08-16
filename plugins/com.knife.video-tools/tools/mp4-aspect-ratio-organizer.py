"""Organiza videos MP4 en subcarpetas por categoría de aspect ratio.

Categorías: 16:9 (>=1.78), 1:1 (>=1.05 y <1.78), Vertical (<1.05).
Requisitos: moviepy, colorama
"""

from moviepy import VideoFileClip
import os
import shutil
import argparse
from colorama import init, Fore, Style

def get_aspect_ratio_category(aspect_ratio):
    threshold_16_9 = 1.78  # 16:9 (aprox)
    threshold_1_1 = 1.05   # 1:1 (aprox)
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
        print_color_message(f"Directory '{directory}' does not exist.", Fore.RED)
        return

    print_color_message("Inspecting MP4 files and organizing them by aspect ratio...\n", Fore.CYAN)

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
            print_color_message(f"Moved '{filename}' with aspect ratio {aspect_ratio:.2f} to '{aspect_ratio_category}'.", Fore.GREEN)

    print_color_message("\nCompleted. MP4 files are organized by aspect ratio.", Fore.CYAN)

def cli(args=None) -> int:
    init(autoreset=True)
    parser = argparse.ArgumentParser(description="Organize MP4 files by aspect ratio")
    parser.add_argument("path", nargs="?", help="Directory containing MP4 files")
    parser.add_argument("--dry-run", action="store_true", help="Preview without moving files")
    ns = parser.parse_args(args=args)

    if ns.path:
        organize_by_aspect_ratio(ns.path, dry_run=ns.dry_run)
        return 0

    video_directory = input("Enter the directory containing the MP4 files: ")
    organize_by_aspect_ratio(video_directory)
    return 0

if __name__ == "__main__":
    raise SystemExit(cli())
