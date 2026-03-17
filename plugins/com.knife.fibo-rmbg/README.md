# Remover Fondo con Suite RMBG

Este plugin ahora funciona como una pequeña suite de remoción de fondo con varios modelos y dos modos de uso:

- **CLI**: sigue funcionando desde Knife o con `python main.py <imagen>`
- **GUI**: con `python gui.py` o `launch_gui.bat`

## Modelos soportados actualmente

- `BRIA Fibo-Edit-RMBG`
- `BRIA RMBG-2.0`
- `BEN2`

La estructura quedó preparada para seguir sumando modelos inspirados en `ComfyUI-RMBG`.

## Requisitos

- Python disponible en el sistema.
- Para modelos de BRIA: acceso al modelo en Hugging Face y licencia aceptada.
- Token configurado en `d:\DEV\knife\.env` como `HF_TOKEN=...` si no tienes sesión iniciada en Hugging Face localmente.
- Dependencias instaladas con `pip install -r requirements.txt`

## Resultado

Al ejecutarlo sobre una imagen, crea un archivo `*_nobg.png` en el mismo directorio, usando el modelo configurado en `config.json`.

## Paneles GUI

La GUI local incluye dos pestañas:

- **Configuración**: elige modelo, device, suffix y parámetros por backend.
- **Ejecución GUI**: selecciona una imagen, ejecuta la remoción y ves preview + log.

## Archivos importantes

- `config.json`: configuración persistente del plugin
- `gui.py`: panel visual local con Gradio
- `rmbg_service.py`: lógica compartida entre CLI y GUI
- `model_catalog.py`: catálogo de modelos soportados

## Nota de licencia

Según las cards de los modelos:

- Los modelos BRIA (`Fibo-Edit-RMBG`, `RMBG-2.0`) están disponibles para uso no comercial bajo la licencia indicada por BRIA AI.
- `BEN2` usa su propia licencia/distribución y dependencia externa.

Revisa siempre la licencia específica del modelo seleccionado antes de distribuirlo o usarlo comercialmente.
