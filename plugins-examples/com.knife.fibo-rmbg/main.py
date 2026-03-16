from __future__ import annotations

import os
import sys
from pathlib import Path
from rmbg_service import emit_cli_progress, remove_background


def main() -> int:
    if len(sys.argv) < 2:
        print("KNIFE_ERROR:Missing input path", flush=True)
        return 1

    input_path = Path(sys.argv[1]).resolve()
    if not input_path.exists():
        print(f"KNIFE_ERROR:Input file not found: {input_path}", flush=True)
        return 1

    output_dir = Path(os.environ.get("KNIFE_OUTPUT_DIR", str(input_path.parent))).resolve()

    try:
        output_path = remove_background(input_path, output_dir=output_dir, progress=emit_cli_progress)
    except Exception as error:  # pragma: no cover - depends on environment
        print(f"KNIFE_ERROR:{error}", flush=True)
        return 1

    print(f"KNIFE_SUCCESS:{output_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
