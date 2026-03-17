"""Renombra subdirectorios capitalizando la primera letra de cada palabra.

Ejemplo: "mi carpeta ejemplo" -> "Mi Carpeta Ejemplo".
"""

import os
import re
import argparse

def rename_directories(path, dry_run: bool = False):
    """Recorre directorios en 'path' y aplica capitalización palabra a palabra."""
    # Recorremos las carpetas del directorio especificado
    for directory in os.listdir(path):
        # Si el elemento es una carpeta (y no un archivo), obtenemos su nombre y lo renombramos
        if os.path.isdir(os.path.join(path, directory)):
            # Obtenemos el nombre actual de la carpeta
            current_name = directory
            # Creamos una expresión regular para buscar las palabras en el nombre de la carpeta
            pattern = re.compile(r'\b\w')
            # Reemplazamos cada palabra por la primera letra en mayúsculas
            new_name = pattern.sub(lambda x: x.group().upper(), current_name)
            # Si el nombre ha cambiado, renombramos la carpeta
            if current_name != new_name:
                if not dry_run:
                    os.rename(os.path.join(path, current_name), os.path.join(path, new_name))
                # Añadimos el nombre de la carpeta a la lista de carpetas que han cambiado de nombre
                changed_directories.append(current_name)

def cli(args=None) -> int:
    parser = argparse.ArgumentParser(description="Renombra subdirectorios capitalizando cada palabra")
    parser.add_argument("path", nargs="?", help="Ruta a procesar")
    parser.add_argument("--dry-run", action="store_true", help="Simula sin renombrar")
    ns = parser.parse_args(args=args)

    global changed_directories
    changed_directories = []

    if ns.path:
        rename_directories(ns.path, dry_run=ns.dry_run)
        print("Las siguientes carpetas han cambiado de nombre:")
        print(changed_directories)
        return 0

    # Flujo original interactivo por defecto
    path = input("Introduce el path: ")
    rename_directories(path)
    print("Las siguientes carpetas han cambiado de nombre:")
    print(changed_directories)
    return 0

if __name__ == "__main__":
    raise SystemExit(cli())
