#!/usr/bin/env python3
"""Animate generate.lua grids from successive checkpoints as a GIF, one frame per checkpoint.

Usage:
  make_progress_gif.py --out progress.gif 25:landscape_025.png 50:landscape_050.png ...
"""

from __future__ import annotations

import argparse

from PIL import Image, ImageDraw

BAR = 28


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
    parser.add_argument("--tiles", type=int, default=6, help="tiles per side, from the top-left corner")
    parser.add_argument("--ms", type=int, default=350, help="milliseconds per frame")
    parser.add_argument("--hold", type=int, default=3000, help="milliseconds on the last frame")
    parser.add_argument("--prefix", default="epoch ", help="text before each label")
    args = parser.parse_args()

    side = args.tile * args.tiles
    frames = []
    for item in args.grids:
        label, path = item.split(":", 1)
        grid = Image.open(path).convert("RGB").crop((0, 0, side, side))
        frame = Image.new("RGB", (side, side + BAR), "white")
        frame.paste(grid, (0, 0))
        frame.paste(caption(args.prefix + label, side), (0, side))
        frames.append(
            frame.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        )

    durations = [args.ms] * (len(frames) - 1) + [args.hold]
    frames[0].save(
        args.out,
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
        disposal=1,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
