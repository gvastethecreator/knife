# Knife plugins

This folder is the plugin catalog. Installed copies also live under %APPDATA%/Knife/plugins/.

## Layout

Each plugin can include:

- manifest.json (required)
- README.md
- requirements.txt
- config.json
- GUI (launch_gui.bat plus the shared launcher)
- tools/ for internal scripts
- icon.ico for the context menu

Python plugins get a .venv in the plugin folder. Knife does not version that folder.

## Current plugins

- com.knife.echo
- com.knife.extract-audio
- com.knife.fibo-rmbg
- com.knife.file-organizers
- com.knife.font-tools
- com.knife.github-tools
- com.knife.image-tools
- com.knife.social-tools
- com.knife.synthid-tools
- com.knife.text-tools
- com.knife.vdj-tools
- com.knife.video-tools
- com.knife.windows-tools

Shared helpers live in plugins/_shared/.

## Manifest

manifest.json tells the Hub how to install the tool and how the OS calls it. Typical fields:

- id, name, version, author, description
- context_menu.target, context_menu.label, context_menu.icon
- environment.type and environment.setup_command (python plugins use pip install -r requirements.txt)
- run.command, with {{file_path}} replaced by the absolute path from the OS

If environment.type is python, the Hub creates the virtual environment and runs setup_command, including model or library downloads.

The CLI watches stdout for KNIFE_PROGRESS:50 lines and updates the overlay.

