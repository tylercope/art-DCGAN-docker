#!/usr/bin/env python3
"""Put generate.lua grids side by side with an arrow between them, to show one network before and after further training.

Usage:
  make_shift_figure.py --out shift.png "epoch 775:landscape_775.png" "+78 updates on abstract:abstract_full.png"
"""

from __future__ import annotations

import argparse

from PIL import Image, ImageDraw

BAR = 28
GAP = 96


def caption(text: str, width: int) -> Image.Image:
    # the default bitmap font is small; draw at half size and scale up
    small = Image.new("RGB", (width // 2, BAR // 2), "white")
    ImageDraw.Draw(small).text((4, 1), text, fill="black")
    return small.resize((width, BAR), Image.Resampling.NEAREST)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("grids", nargs="+", metavar="LABEL:PATH")
    parser.add_argument("--out", required=True)
    parser.add_argument("--tile", type=int, default=128, help="tile size in pixels")
    parser.add_argument("--tiles", type=int, default=4, help="tiles per side, from the top-left corner")
    args = parser.parse_args()

    side = args.tile * args.tiles
    count = len(args.grids)
    figure = Image.new("RGB", (side * count + GAP * (count - 1), side + BAR), "white")
    draw = ImageDraw.Draw(figure)
    for i, item in enumerate(args.grids):
        label, path = item.split(":", 1)
        left = i * (side + GAP)
        grid = Image.open(path).convert("RGB").crop((0, 0, side, side))
        figure.paste(grid, (left, 0))
        figure.paste(caption(label, side), (left, side))
        if i:
            # arrow in the gap to the left of this panel
            y = side // 2
            tip = left - 18
            draw.line((left - GAP + 18, y, tip - 14, y), fill="black", width=8)
            draw.polygon((tip, y, tip - 22, y - 16, tip - 22, y + 16), fill="black")
    figure.save(args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
