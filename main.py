#!/usr/bin/env python3
"""Write the entry image for make.fun bounty news-image-20261205.

The picture of Saturday 5 December 2026's world news was drawn by
tools/render.py (Pillow) and is held in this repository as entry.png, so this
program is deterministic and needs nothing but the standard library: it copies
those exact bytes to $MAKEFUN_OUTPUT_DIR (or /output) as entry.png.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def output_dir() -> Path:
    return Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")


def main() -> int:
    source = Path(__file__).resolve().parent / "entry.png"
    data = source.read_bytes()
    if not data.startswith(PNG_MAGIC):
        print(f"{source} is not a PNG", file=sys.stderr)
        return 1

    target_dir = output_dir()
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / "entry.png"
    target.write_bytes(data)
    print(f"wrote {target} ({len(data)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
