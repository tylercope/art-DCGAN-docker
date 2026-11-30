#!/usr/bin/env python3
"""Export one WikiArt genre from huggan/wikiart into Barrat folder layout.

Layout written:
  <output_dir>/images/*.jpg

Train with:
  DATA_ROOT=<output_dir> dataset=folder ...

Dataset: https://huggingface.co/datasets/huggan/wikiart
(~81k images; genre label includes landscape, portrait, etc.)
Non-commercial research use only (WikiArt / huggan terms).
"""

from __future__ import annotations

import argparse
import hashlib
import io
import sys
from pathlib import Path

DEFAULT_REPO = "huggan/wikiart"
DEFAULT_REVISION = "d559852d2b232e0fcf195e775866964f0564f2b5"

GENRES = [
    "abstract_painting",
    "cityscape",
    "genre_painting",
    "illustration",
    "landscape",
    "nude_painting",
    "portrait",
    "religious_painting",
    "sketch_and_study",
    "still_life",
    "Unknown Genre",
]


def genre_name(value, names: list[str] | None = None) -> str:
    names = names or GENRES
    if isinstance(value, str):
        return value
    # ClassLabel may arrive as int (streaming often leaves decode off)
    if isinstance(value, int) and 0 <= value < len(names):
        return names[value]
    return str(value)


def main() -> int:
    # Line-buffer stdout when piped (e.g. tee) so progress is visible
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except Exception:
        pass

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--genre",
        default="landscape",
        choices=GENRES,
        help="Genre class to export (default: landscape)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("work/data/landscape"),
        help="DATA_ROOT path (images/ created underneath)",
    )
    parser.add_argument(
        "--max-images",
        type=int,
        default=0,
        help="Stop after N saved images (0 = all matching)",
    )
    parser.add_argument(
        "--repo",
        default=DEFAULT_REPO,
        help="Hugging Face dataset id",
    )
    parser.add_argument(
        "--revision",
        default=None,
        help=f"Dataset commit on the Hub (default for {DEFAULT_REPO}: {DEFAULT_REVISION[:12]})",
    )
    args = parser.parse_args()

    try:
        from datasets import load_dataset
        from PIL import Image
    except ImportError:
        print(
            "Missing deps. Install with:\n"
            "  pip install -r scripts/requirements-data.txt",
            file=sys.stderr,
        )
        return 1

    out_images = args.output_dir / "images"
    out_images.mkdir(parents=True, exist_ok=True)

    revision = args.revision or (DEFAULT_REVISION if args.repo == DEFAULT_REPO else None)
    print(
        f"streaming {args.repo}@{revision or 'main'} train split; keeping genre={args.genre!r}",
        flush=True,
    )
    print(f"writing JPEGs under {out_images.resolve()}", flush=True)

    ds = load_dataset(args.repo, split="train", streaming=True, revision=revision)
    genre_names = GENRES
    try:
        # Prefer the dataset's own ClassLabel names when present
        feat = ds.features.get("genre") if hasattr(ds, "features") and ds.features else None
        if feat is not None and getattr(feat, "names", None):
            genre_names = list(feat.names)
            print(f"genre ClassLabel names ({len(genre_names)}): {genre_names}", flush=True)
    except Exception as e:
        print(f"note: could not read genre feature names ({e}); using built-in list", flush=True)

    saved = 0
    seen = 0
    skipped = 0
    manifest = hashlib.sha256()
    try:
        for row in ds:
            seen += 1
            if genre_name(row["genre"], genre_names) != args.genre:
                continue

            img = row["image"]
            if not isinstance(img, Image.Image):
                img = Image.open(io.BytesIO(img["bytes"] if isinstance(img, dict) else img))
            if img.mode != "RGB":
                img = img.convert("RGB")

            path = out_images / f"{args.genre}_{saved:06d}.jpg"
            try:
                img.save(path, format="JPEG", quality=95)
            except OSError as e:
                skipped += 1
                print(f"skip save error: {e}", file=sys.stderr, flush=True)
                continue

            # Reject non-JPEG payloads that somehow wrote
            data = path.read_bytes()
            if data[:3] != b"\xff\xd8\xff":
                path.unlink(missing_ok=True)
                skipped += 1
                continue
            manifest.update(f"{hashlib.sha256(data).hexdigest()}  {path.name}\n".encode())

            saved += 1
            if saved % 100 == 0:
                print(f"  saved={saved} scanned={seen} skipped={skipped}", flush=True)
            if args.max_images and saved >= args.max_images:
                break
    except Exception as e:
        print(f"ERROR mid-stream after saved={saved} scanned={seen}: {e}", file=sys.stderr, flush=True)
        raise

    print(f"done. saved={saved} scanned={seen} skipped={skipped}", flush=True)
    # same value as: cd images && ls | LC_ALL=C sort | xargs sha256sum | sha256sum
    print(f"corpus sha256: {manifest.hexdigest()}", flush=True)
    print(f"DATA_ROOT={args.output_dir.resolve()}", flush=True)
    return 0 if saved else 2


if __name__ == "__main__":
    raise SystemExit(main())
