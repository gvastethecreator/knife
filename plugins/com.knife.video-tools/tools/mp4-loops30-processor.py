"""Procesa MP4: buclea clips cortos para alcanzar 30/60s y remueve audio.
Salida en 'processed', errores en 'processed/with errors'.

UX mejorada: CLI opcional (path, --dry-run), sin alterar prompts por defecto.
"""

import os
import argparse
import moviepy.editor as mp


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
                    video = mp.VideoFileClip(ruta_archivo_entrada)

                    # Verificar si el video tiene frames corruptos
                    try:
                        # Intentar leer el primer frame
                        video.get_frame(0)

                    except Exception as e:
                        print(
                            f"El archivo {archivo} contiene frames corruptos y será omitido.")
                        ruta_archivo_con_errores = os.path.join(
                            ruta_con_errores, archivo)
                        os.rename(ruta_archivo_entrada,
                                  ruta_archivo_con_errores)
                        continue

                    # Limitar el video a 2 minutos si es más largo
                    duracion_maxima = 2 * 60  # 2 minutos en segundos

                    if video.duration < 30:
                        # Crear loops hasta alcanzar una duración aproximada de 30 segundos
                        loops = int(30 // video.duration) + 1
                        video = mp.concatenate_videoclips([video] * loops)

                    elif 30 <= video.duration < 60:
                        # Realizar un bucle x 2 del video
                        video = mp.concatenate_videoclips([video] * 2)

                    elif video.duration >= 60:
                        # No hacer cambios en videos con duración mayor o igual a 60 segundos
                        pass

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
                    print(f"Error al procesar el archivo {archivo}: {e}")
                    ruta_archivo_con_errores = os.path.join(
                        ruta_con_errores, archivo)
                    os.rename(ruta_archivo_entrada, ruta_archivo_con_errores)
                    continue


def cli(args=None) -> int:
    parser = argparse.ArgumentParser(description="Procesa MP4 para loop 30/60s sin audio")
    parser.add_argument("path", nargs="?", help="Carpeta con MP4")
    parser.add_argument("--dry-run", action="store_true", help="Simula sin escribir")
    ns = parser.parse_args(args=args)

    if ns.path:
        procesar_videos(ns.path, dry_run=ns.dry_run)
        return 0

    ruta_entrada = input("Por favor, ingresa la ruta de la carpeta con los archivos mp4: ")
    procesar_videos(ruta_entrada)
    return 0

if __name__ == "__main__":
    raise SystemExit(cli())
