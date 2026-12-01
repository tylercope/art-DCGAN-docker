#!/usr/bin/env python3
"""Compare generate.lua grids rendered from the same noise with a reference grid.

Prints one line per grid: the mean absolute pixel difference from the reference, the mean
saturation and the fine detail, all on a 0-255 scale. Detail is the mean difference between
the grey image and a 3x3 box blur of it.

Usage:
  measure_grids.py REFERENCE.png LABEL:PATH [LABEL:PATH ...]
"""

from __future__ import annotations

import argparse

from PIL import Image, ImageChops, ImageFilter, ImageStat


def measure(image: Image.Image, reference: Image.Image) -> tuple[float, float, float]:
    change = sum(ImageStat.Stat(ImageChops.difference(reference, image)).mean) / 3
    saturation = ImageStat.Stat(image.convert("HSV")).mean[1]
    grey = image.convert("L")
    detail = ImageStat.Stat(ImageChops.difference(grey, grey.filter(ImageFilter.BoxBlur(1)))).mean[0]
    return change, saturation, detail


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("reference")
    parser.add_argument("grids", nargs="+", metavar="LABEL:PATH")
    args = parser.parse_args()

    reference = Image.open(args.reference).convert("RGB")
    items = [("reference", args.reference)] + [tuple(item.split(":", 1)) for item in args.grids]
    width = max(len(label) for label, _ in items)
    print(f"{'grid':<{width}}  change  saturation  detail")
    for label, path in items:
        change, saturation, detail = measure(Image.open(path).convert("RGB"), reference)
        print(f"{label:<{width}}  {change:6.1f}  {saturation:10.1f}  {detail:6.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
