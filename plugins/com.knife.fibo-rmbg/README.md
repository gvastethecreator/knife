# Remove background with the RMBG suite

This plugin is a small background-removal suite with several models and two modes:

- CLI: from Knife or `python main.py <image>`
- GUI: `python gui.py` or `launch_gui.bat`

## Models

- BRIA Fibo-Edit-RMBG
- BRIA RMBG-2.0
- BEN2

The layout can take more models inspired by ComfyUI-RMBG.

## Requirements

- Python on the system.
- For BRIA models: Hugging Face access and an accepted license.
- Set HF_TOKEN in a local ignored `.env` if you do not already have a Hugging Face login.
- Install with `pip install -r requirements.txt`

## Result

On an image, it writes `*_nobg.png` next to the input using the model in `config.json`.

## GUI panels

- Configuration: model, device, suffix, and backend parameters.
- Run: pick an image, run removal, see preview and log.

## Important files

- config.json: persistent plugin settings
- gui.py: local Gradio panel
- rmbg_service.py: shared CLI/GUI logic
- model_catalog.py: supported models

## License note

BRIA models (Fibo-Edit-RMBG, RMBG-2.0) are available for non-commercial use under the BRIA AI license. BEN2 has its own license and external dependency. Check the selected model license before distribution or commercial use.
