from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any


DEFAULT_CONFIG: dict[str, Any] = {
    "repo_dir": "",
    "repo_zip_url": "https://github.com/aloshdenny/reverse-SynthID/archive/refs/heads/main.zip",
    "auto_download_repo": True,
    "detect_codebook_path": "",
    "bypass_codebook_path": "",
    "default_mode": "detect_and_remove",
    "skip_bypass_when_not_detected": True,
    "bypass_strength": "aggressive",
    "output_suffix": "_desynthid",
    "report_suffix": "_synthid_report",
    "launch_host": "127.0.0.1",
    "launch_port": 7862,
    "share": False,
}


def config_path(plugin_dir: Path) -> Path:
    return plugin_dir / "config.json"


def load_config(plugin_dir: Path) -> dict[str, Any]:
    path = config_path(plugin_dir)
    if not path.exists():
        save_config(plugin_dir, deepcopy(DEFAULT_CONFIG))
        return deepcopy(DEFAULT_CONFIG)

    data = json.loads(path.read_text(encoding="utf-8"))
    merged = deepcopy(DEFAULT_CONFIG)
    merged.update(data)
    return merged


def save_config(plugin_dir: Path, config: dict[str, Any]) -> Path:
    path = config_path(plugin_dir)
    path.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    return path