@echo off
setlocal
if defined KNIFE_VENV_PYTHON (
	"%KNIFE_VENV_PYTHON%" ..\_shared\tool_plugin_app.py --plugin-dir "%~dp0"
) else (
	python ..\_shared\tool_plugin_app.py --plugin-dir "%~dp0"
)
