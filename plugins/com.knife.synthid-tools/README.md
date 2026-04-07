# SynthID Tools para Knife

Este plugin añade una integración local con [`reverse-SynthID`](https://github.com/aloshdenny/reverse-SynthID) para poder:

- **detectar** si una imagen parece contener watermark SynthID,
- **removerlo** usando el bypass V3 del proyecto upstream,
- generar un **reporte JSON** con el detalle de lo que ocurrió.

## Cómo se usa

- **Desde Knife / menú contextual**: ejecuta `python main.py <imagen>` a través del `manifest.json`.
- **Desde GUI**: `python gui.py` o `launch_gui.bat`.

La primera vez, si `auto_download_repo` está activado, el plugin intenta descargar un ZIP del repo upstream dentro de `vendor/reverse-SynthID`.

## Archivos importantes

- `main.py`: entrada CLI para el overlay de Knife.
- `gui.py`: panel local para configurar rutas y lanzar detección/bypass.
- `synthid_service.py`: lógica compartida de descarga, ejecución y reportes.
- `config.json`: configuración persistente.

## Requisitos

- Python disponible en el sistema.
- Dependencias instaladas con `pip install -r requirements.txt`.
- Acceso al repo upstream o a Internet si quieres usar la descarga automática.
- Codebooks válidos:
  - detector: `artifacts/codebook/robust_codebook.pkl`
  - bypass: `artifacts/spectral_codebook_v3.npz`

Si esos artefactos no existen en tu checkout de `reverse-SynthID`, puedes apuntar a rutas manuales desde la GUI.

## Salidas

En el directorio del archivo de entrada se crean, según el modo:

- `*_desynthid.<ext>`: imagen procesada por bypass V3.
- `*_synthid_report.json`: reporte con stdout/stderr, parseo básico y metadata del pipeline.

## Modos disponibles

- `detect_only`
- `remove_only`
- `detect_and_remove`

Por defecto el plugin usa `detect_and_remove` y **omite el bypass** si el detector concluye que no hay SynthID.

## Nota legal importante

El proyecto upstream `reverse-SynthID` declara una licencia de uso **solo para investigación/educación y no comercial**. Este plugin conserva esa restricción de uso y no debería emplearse para engañar sistemas de procedencia o para tergiversar contenido generado por IA.
