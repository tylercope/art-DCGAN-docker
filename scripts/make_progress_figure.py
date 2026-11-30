#!/usr/bin/env python3
"""Stack the first row of several generate.lua grids into one figure, one row per checkpoint.

Usage:
  make_progress_figure.py --out progress.png 97:landscape_97_gen.png 194:landscape_194_gen.png ...
"""

from __future__ import annotations

import argparse

from PIL import Image, ImageDraw


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("grids", nargs="+", metavar="LABEL:PATH")
    parser.add_argument("--out", required=True)
    parser.add_argument("--tile", type=int, default=128, help="tile size in pixels")
    parser.add_argument("--tiles", type=int, default=6, help="tiles taken from the first row")
    parser.add_argument("--margin", type=int, default=56, help="width of the label column")
    args = parser.parse_args()

    rows = []
    for item in args.grids:
        label, path = item.split(":", 1)
        grid = Image.open(path).convert("RGB")
        rows.append((label, grid.crop((0, 0, args.tile * args.tiles, args.tile))))

    width = args.margin + args.tile * args.tiles
    figure = Image.new("RGB", (width, args.tile * len(rows)), "white")
    draw = ImageDraw.Draw(figure)
    for i, (label, row) in enumerate(rows):
        figure.paste(row, (args.margin, i * args.tile))
        draw.text((8, i * args.tile + args.tile // 2 - 5), label, fill="black")
    figure.save(args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
