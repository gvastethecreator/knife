from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) < 2:
        print("KNIFE_ERROR:Missing input path", flush=True)
        return 1

    input_path = Path(sys.argv[1]).resolve()
    output_dir = Path(os.environ.get("KNIFE_OUTPUT_DIR", str(input_path.parent))).resolve()
    plugin_dir = Path(os.environ.get("KNIFE_PLUGIN_DIR", ".")).resolve()
    output_path = output_dir / f"{input_path.stem}_knife.json"

    print("KNIFE_PROGRESS:10", flush=True)
    print("KNIFE_STATUS:Recolectando metadata", flush=True)

    payload = {
        "input": str(input_path),
        "plugin": plugin_dir.name,
        "size_bytes": input_path.stat().st_size,
        "extension": input_path.suffix,
        "output": str(output_path),
    }

    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print("KNIFE_PROGRESS:100", flush=True)
    print(f"KNIFE_SUCCESS:{output_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
