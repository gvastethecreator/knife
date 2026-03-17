# Herramientas de Video 🎬

Scripts para procesamiento, análisis y organización de videos MP4.

## Scripts incluidos

### `media-extractframe.py`

Extrae 4 frames aleatorios de cada video MP4/GIF.

- **Entrada**: Carpeta con videos
- **Salida**: PNG en subcarpeta `extract/`
- **Dependencias**: `opencv-python`, `tqdm`, `termcolor`

### `mp4-aspect-ratio-organizer.py` / `mp4-aspect-ratio.py`

Organiza videos en carpetas según aspect ratio.

- **Categorías**: 16:9 (≥1.78), 1:1 (≥1.05), Vertical (<1.05)
- **Entrada**: Directorio con MP4
- **Dependencias**: `moviepy`, `colorama`

### `mp4-bw-organizer.py`

Analiza videos y añade tags [bn] o [color] al nombre del archivo.

- **Heurística**: Colores únicos en escala de grises ≤ tolerancia = B/N
- **Entrada**: Directorio + tolerancia numérica
- **Dependencias**: `opencv-python`, `moviepy`, `colorama`

### `mp4-loop30-procesor2.py` / `mp4-loops30-processor.py`

Procesa videos creando loops y removiendo audio.

- **Reglas**:
  - <30s: repetir hasta ~30s
  - 30-60s: duplicar
  - ≥60s: sin cambios
- **Salida**: Carpeta `processed/`, errores en `processed/with errors/`
- **Dependencias**: `moviepy`, `tqdm`, `termcolor`

## Uso rápido

```bash
# Instalar dependencias
pip install opencv-python moviepy tqdm termcolor colorama

# Ejecutar cualquier script
python video-tools/script_name.py
```
