@echo off
setlocal
if defined KNIFE_VENV_PYTHON (
	"%KNIFE_VENV_PYTHON%" gui.py
) else (
	python gui.py
)
