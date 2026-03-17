from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any


DEFAULT_CONFIG: dict[str, Any] = {
    "model": "bria_fibo_edit_rmbg",
    "device": "auto",
    "output_suffix": "_nobg",
    "num_inference_steps": 10,
    "guidance_scale": 1.0,
    "process_res": 1024,
    "refine_foreground": True,
    "launch_host": "127.0.0.1",
    "launch_port": 7860,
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
