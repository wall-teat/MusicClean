from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image

WINDOWS_ICON_SIZES = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)


def build_icon(source: Path, destination: Path) -> None:
    image = Image.open(source).convert("RGBA")
    if image.width != image.height:
        raise ValueError("Icon source must be square")
    if image.getextrema()[3][0] != 0:
        raise ValueError("Icon source must have transparent pixels")
    destination.parent.mkdir(parents=True, exist_ok=True)
    image.save(
        destination,
        format="ICO",
        sizes=[(size, size) for size in WINDOWS_ICON_SIZES],
        bitmap_format="png",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a multi-size Windows ICO")
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    build_icon(args.source.resolve(), args.destination.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
