# Herramientas de Texto 📝

Scripts para procesamiento, fusión y manipulación de archivos de texto.

## Scripts incluidos

### `tagmerger-addtag.py`

Añade un tag después de la primera coma en archivos .txt.

- **Formato**: `"foo,bar,baz"` → `"foo,<tag>,bar,baz"`
- **Entrada**: Directorio + tag a insertar
- **Procesamiento**: Recursivo en todo el árbol de directorios
- **Dependencias**: `colorama`

### `tagmerger-blip2.py`

Fusiona captions de BLIP2 con archivos .txt existentes.

- **Requisitos**: Archivo `blip2_caption.csv` en el directorio
- **Formato**: `"<caption>, <contenido_txt_original>"`
- **Salida**: Archivos fusionados en subcarpeta `results/`
- **Dependencias**: `colorama`, `csv`

### `txt100.py`

Divide archivos TXT en chunks de 100 líneas con interfaz TUI.

- **Interfaz**: Curses (navegación con flechas, Enter para seleccionar)
- **Salida**: Archivos `processed_#.txt` en subcarpeta `processed/`
- **Dependencias**: `curses`, `termcolor`

### `wdtag.py`

Unifica múltiples archivos .txt en uno solo, eliminando duplicados.

- **Proceso**: Une saltos de línea, limpia nombre final, elimina duplicados
- **Salida**: Archivo con nombre basado en la carpeta actual
- **Limpieza**: Reemplaza `_` por `-`, elimina `|$%`
- **Dependencias**: `tqdm`, `colorama`

## Uso rápido

```bash
# Instalar dependencias
pip install colorama tqdm termcolor

# Ejecutar cualquier script
python text-tools/script_name.py
```

## Casos de uso típicos

- Preparación de datasets de texto para ML/AI
- Fusión de anotaciones con descripciones automáticas
- Normalización y limpieza de archivos de texto
- Gestión de tags/etiquetas en lotes
