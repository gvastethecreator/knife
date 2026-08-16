"""Procesa MP4: buclea clips cortos para alcanzar 30/60s y remueve audio.
Salida en 'processed', errores en 'processed/with errors'.

UX mejorada: CLI opcional (path, --dry-run), sin alterar prompts por defecto.
"""

import os
import argparse
from moviepy import VideoFileClip, concatenate_videoclips


def procesar_videos(ruta_entrada, dry_run: bool = False):
    ruta_salida = os.path.join(ruta_entrada, "processed")
    ruta_con_errores = os.path.join(ruta_salida, "with errors")

    if not os.path.exists(ruta_salida):
        os.makedirs(ruta_salida)
    if not os.path.exists(ruta_con_errores):
        os.makedirs(ruta_con_errores)

    archivos_procesados = []  # Lista para almacenar los nombres de archivos procesados

    for directorio, _, archivos in os.walk(ruta_entrada):
        for archivo in archivos:
            _, extension = os.path.splitext(archivo)
            if extension.lower() == ".mp4" and archivo not in archivos_procesados:
                ruta_archivo_entrada = os.path.join(directorio, archivo)
                ruta_archivo_salida = os.path.join(ruta_salida, archivo)

                try:
                    # Intentar cargar el video
                    video = VideoFileClip(ruta_archivo_entrada)

                    # Verificar si el video tiene frames corruptos
                    try:
                        # Intentar leer el primer frame
                        video.get_frame(0)

                    except Exception as e:
                        print(
                            f"File {archivo} contains corrupt frames and will be skipped.")
                        ruta_archivo_con_errores = os.path.join(
                            ruta_con_errores, archivo)
                        os.rename(ruta_archivo_entrada,
                                  ruta_archivo_con_errores)
                        continue

                    if video.duration < 30:
                        # Crear loops hasta alcanzar una duración aproximada de 30 segundos
                        loops = int(30 // video.duration) + 1
                        video = concatenate_videoclips([video] * loops)

                    elif 30 <= video.duration < 60:
                        # Realizar un bucle x 2 del video
                        video = concatenate_videoclips([video] * 2)

                    # Eliminar el audio para reducir el tamaño del archivo
                    video = video.without_audio()

                    if not dry_run:
                        # Guardar el video procesado
                        video.write_videofile(
                            ruta_archivo_salida,
                            codec="libx264",
                            audio_codec="aac",
                            temp_audiofile="temp-audio.m4a",
                            remove_temp=True,
                        )

                    # Agregar el archivo a la lista de procesados
                    archivos_procesados.append(archivo)

                except Exception as e:
                    print(f"Could not process {archivo}: {e}")
                    ruta_archivo_con_errores = os.path.join(
                        ruta_con_errores, archivo)
                    os.rename(ruta_archivo_entrada, ruta_archivo_con_errores)
                    continue


def cli(args=None) -> int:
    parser = argparse.ArgumentParser(description="Loop short MP4 clips to 30 or 60 seconds and remove audio")
    parser.add_argument("path", nargs="?", help="Folder containing MP4 files")
    parser.add_argument("--dry-run", action="store_true", help="Preview without writing files")
    ns = parser.parse_args(args=args)

    if ns.path:
        procesar_videos(ns.path, dry_run=ns.dry_run)
        return 0

    ruta_entrada = input("Enter the folder containing the MP4 files: ")
    procesar_videos(ruta_entrada)
    return 0

if __name__ == "__main__":
    raise SystemExit(cli())
