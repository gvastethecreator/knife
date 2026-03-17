"""Analiza videos MP4 y agrega tag [bn] o [color] al nombre según detección.

Heurística: número de colores únicos (en escala de grises) por frame inicial <= tolerancia
=> se considera blanco y negro.
Dependencias: opencv-python, moviepy, colorama
"""

import cv2  # Importar OpenCV
from moviepy.editor import VideoFileClip
import os
import argparse
from colorama import init, Fore, Style

def es_blanco_y_negro(frame, tolerancia):
    gray_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    colores_unicos = len(set(gray_frame.flatten()))

    return colores_unicos <= tolerancia

def obtener_tag_color_video(ruta_archivo, tolerancia):
    clip = VideoFileClip(ruta_archivo)

    frame = clip.get_frame(0)

    if es_blanco_y_negro(frame, tolerancia):
        clip.close()
        return "[bn] - "
    else:
        clip.close()
        return "[color] - "

def imprimir_mensaje_color(mensaje, color=Fore.WHITE, estilo=Style.NORMAL):
    print(f"{estilo}{color}{mensaje}{Style.RESET_ALL}")

def agregar_tag_color_a_nombre_archivo(carpeta_videos, tolerancia, dry_run: bool = False):
    if not os.path.exists(carpeta_videos):
        imprimir_mensaje_color(f"El directorio '{carpeta_videos}' no existe.", Fore.RED)
        return

    imprimir_mensaje_color("Analizando archivos MP4 y agregando/corrigiendo tags en los nombres...\n", Fore.CYAN)

    archivos_mp4 = [nombre_archivo for nombre_archivo in os.listdir(carpeta_videos) if nombre_archivo.endswith(".mp4")]
    total_archivos = len(archivos_mp4)
    progreso_actual = 0

    for nombre_archivo in archivos_mp4:
        ruta_archivo = os.path.join(carpeta_videos, nombre_archivo)
        tag_color = obtener_tag_color_video(ruta_archivo, tolerancia)

        # Corregir el nombre si ya tiene un tag
        nuevo_nombre_archivo = nombre_archivo.replace("[bn] - ", "").replace("[color] - ", "")

        # Agregar el tag al principio del nombre del archivo
        nuevo_nombre_archivo = tag_color + nuevo_nombre_archivo
        nueva_ruta_archivo = os.path.join(carpeta_videos, nuevo_nombre_archivo)

        # Solo renombrar si el nombre ha cambiado
        if nuevo_nombre_archivo != nombre_archivo and not dry_run:
            os.rename(ruta_archivo, nueva_ruta_archivo)
            imprimir_mensaje_color(f"Archivo '{nombre_archivo}' renombrado/corregido a '{nuevo_nombre_archivo}'.", Fore.GREEN)

        progreso_actual += 1
        progreso_porcentaje = int(progreso_actual / total_archivos * 100)
        print(f"\rProgreso: [{progreso_porcentaje}%] ", end="")

    imprimir_mensaje_color("\n\nProceso completado. Los archivos MP4 han sido renombrados/corregidos con tags de color.", Fore.CYAN)

def cli(args=None) -> int:
    init(autoreset=True)
    parser = argparse.ArgumentParser(description="Taggea MP4 como [bn] o [color] según heurística")
    parser.add_argument("path", nargs="?", help="Directorio con MP4")
    parser.add_argument("--tolerance", type=int, default=32, help="Tolerancia para BN (default 32)")
    parser.add_argument("--dry-run", action="store_true", help="Simula sin renombrar")
    ns = parser.parse_args(args=args)

    if ns.path:
        agregar_tag_color_a_nombre_archivo(ns.path, ns.tolerance, dry_run=ns.dry_run)
        return 0

    carpeta_videos = input("Ingrese el directorio que contiene los archivos MP4 a analizar: ")
    tolerancia = int(input("Ingrese la tolerancia para la detección de blanco y negro (valor numérico mayor a 0): "))
    agregar_tag_color_a_nombre_archivo(carpeta_videos, tolerancia)
    return 0

if __name__ == "__main__":
    raise SystemExit(cli())
