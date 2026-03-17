# Herramientas de Imagen 🖼️

Scripts para procesamiento, análisis y organización de imágenes.

## Scripts incluidos

### `heic-converter.py`

Convierte recursivamente archivos HEIC a JPG.

- **Entrada**: Ruta de directorio
- **Salida**: Archivos JPG junto a los HEIC originales
- **Dependencias**: `pillow`

### `image-investigator.py`

Analiza imágenes detectando archivos corruptos y clasificando PNG por metadata.

- **Funciones**: Detectar corrupción, buscar "Model hash", mover/papelera/mostrar metadata
- **Entrada**: Directorio con imágenes
- **Dependencias**: `pillow`, `pypng`, `send2trash`, `tqdm`, `colorama`, `prompt_toolkit`

### `image-renamer.py`

Renombra masivamente imágenes usando metadata EXIF/PNG.

- **Formato**: `YYYY-MM-DD Carpeta #### - Prompt [Modelo].ext`
- **Entrada**: Directorio con imágenes
- **Dependencias**: `pillow`, `colorama`, `termcolor`

### `image-sorter.py`

Organiza imágenes por fecha en diferentes granularidades temporales.

- **Opciones**: Año, trimestre, 4/6 meses, mes, semana
- **Conversión**: JPG/PNG/original con preservación EXIF
- **Dependencias**: `pillow`, `piexif`, `colorama`, `tqdm`, `send2trash`, `inquirer`

## Uso rápido

```bash
# Instalar dependencias
pip install pillow pypng send2trash tqdm colorama prompt_toolkit inquirer piexif

# Ejecutar cualquier script
python image-tools/script_name.py
```
