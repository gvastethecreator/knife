# SynthID tools for Knife

Local integration with reverse-SynthID to:

- detect whether an image appears to contain a SynthID watermark
- remove it with the upstream V3 bypass
- write a JSON report of what happened

## How to run

- From Knife / the context menu: `python main.py <image>` through manifest.json
- From the GUI: `python gui.py` or launch_gui.bat

On first run, if auto_download_repo is on, the plugin tries to download an upstream ZIP into vendor/reverse-SynthID.

## Important files

- main.py: CLI entry for the Knife overlay
- gui.py: local panel for paths and detect/bypass
- synthid_service.py: shared download, run, and report logic
- config.json: persistent settings

## Requirements

- Python on the system
- `pip install -r requirements.txt`
- Upstream repo or network if you want automatic download
- Valid codebooks:
  - detector: artifacts/codebook/robust_codebook.pkl
  - bypass: artifacts/spectral_codebook_v3.npz

## Outputs

Next to the input, depending on mode:

- *_desynthid.<ext>: image from bypass V3
- *_synthid_report.json: report with stdout/stderr, basic parse, and pipeline metadata

## Modes

- detect_only
- remove_only
- detect_and_remove

Default is detect_and_remove. The plugin skips bypass if the detector says there is no SynthID.

## Legal note

The upstream reverse-SynthID project is research/education and non-commercial. This plugin keeps that limit. Do not use it to fool provenance systems or to misrepresent AI-generated content.
