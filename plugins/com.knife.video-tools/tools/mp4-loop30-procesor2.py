"""Procesa MP4: verifica corrupción, remueve audio y buclea clips cortos.

Reglas:
- <30s: repetir hasta ~30s; 30-60s: duplicar; >=60s: sin cambios.
- Salida en subcarpeta 'processed', errores en 'processed/with errors'.
"""

import os
import sys
import argparse
from tqdm import tqdm
from termcolor import colored
import moviepy.editor as mp

def procesar_videos(ruta_entrada, dry_run: bool = False):
    ruta_salida = os.path.join(ruta_entrada, "processed")
    ruta_con_errores = os.path.join(ruta_salida, "with errors")

    if not os.path.exists(ruta_salida):
        os.makedirs(ruta_salida)
        print(colored(f"Directorio '{ruta_salida}' creado.", "green"))
    if not os.path.exists(ruta_con_errores):
        os.makedirs(ruta_con_errores)
        print(colored(f"Directorio '{ruta_con_errores}' creado.", "green"))

    archivos_procesados = []
    archivos_totales = sum([len(files) for _, _, files in os.walk(ruta_entrada)])

    try:
        for directorio, _, archivos in os.walk(ruta_entrada):
            for archivo in tqdm(archivos, total=archivos_totales, unit="archivo", desc="Procesando", ncols=80):
                _, extension = os.path.splitext(archivo)
                if extension.lower() == ".mp4" and archivo not in archivos_procesados:
                    ruta_archivo_entrada = os.path.join(directorio, archivo)
                    ruta_archivo_salida = os.path.join(ruta_salida, archivo)

                    try:
                        video = mp.VideoFileClip(ruta_archivo_entrada)

                        try:
                            video.get_frame(0)
                        except Exception as e:
                            print(colored(f"El archivo '{archivo}' contiene frames corruptos y será omitido.", "yellow"))
                            ruta_archivo_con_errores = os.path.join(ruta_con_errores, archivo)
                            os.rename(ruta_archivo_entrada, ruta_archivo_con_errores)
                            continue

                        duracion_maxima = 2 * 60

                        if video.duration < 30:
                            loops = int(30 // video.duration) + 1
                            video = mp.concatenate_videoclips([video] * loops)
                            print(colored(f"Se crearon {loops} loops para '{archivo}' para alcanzar los 30 segundos.", "yellow"))

                        elif 30 <= video.duration < 60:
                            video = mp.concatenate_videoclips([video] * 2)
                            print(colored(f"Se duplicó '{archivo}' para alcanzar los 60 segundos.", "yellow"))

                        elif video.duration >= 60:
                            pass

                        video = video.without_audio()

                        if not dry_run:
                            video.write_videofile(
                                ruta_archivo_salida,
                                codec="libx264",
                                audio_codec="aac",
                                temp_audiofile="temp-audio.m4a",
                                remove_temp=True,
                            )

                        archivos_procesados.append(archivo)
                        print(colored(f"Archivo '{archivo}' procesado y guardado correctamente.", "green"))

                    except Exception as e:
                        print(colored(f"Error al procesar el archivo '{archivo}': {e}", "red"))
                        ruta_archivo_con_errores = os.path.join(ruta_con_errores, archivo)
                        os.rename(ruta_archivo_entrada, ruta_archivo_con_errores)

    except Exception as e:
        print(colored(f"Error inesperado: {e}", "red"))

    print(colored("Procesamiento completado.", "green"))

if __name__ == "__main__":
    if sys.version_info < (3, 6):
        print(colored("Este script requiere Python 3.6 o superior.", "red"))
        sys.exit(1)

    try:
        from tqdm import tqdm
    except ImportError:
        print(colored("Instalando la biblioteca 'tqdm' para la barra de progreso...", "yellow"))
        os.system("pip install tqdm")
        from tqdm import tqdm

    try:
        from termcolor import colored
    except ImportError:
        print(colored("Instalando la biblioteca 'termcolor' para los colores de terminal...", "yellow"))
        os.system("pip install termcolor")
        from termcolor import colored

    ruta_entrada = input(colored("Por favor, ingresa la ruta de la carpeta con los archivos mp4: ", "blue"))
    procesar_videos(ruta_entrada)

def cli(args=None) -> int:
    parser = argparse.ArgumentParser(description="Procesa MP4: valida, quita audio y buclea hasta 30/60s")
    parser.add_argument("path", nargs="?", help="Carpeta con MP4")
    parser.add_argument("--dry-run", action="store_true", help="Simula sin escribir")
    ns = parser.parse_args(args=args)

    if ns.path:
        procesar_videos(ns.path, dry_run=ns.dry_run)
        return 0
    return 0