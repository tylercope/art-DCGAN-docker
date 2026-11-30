#!/usr/bin/env python3
"""
WikiArt genre scraper using Barrat's defaults (landscape, 1000 pages),
based on the Gene Kogan fixed art-DCGAN/genre-scraper.py.

Adds a browser User-Agent (WikiArt returns 403 without one in 2026) and
mild rate limiting so parallel fetches are less likely to get blocked.
"""

from __future__ import annotations

import argparse
import itertools
import os
import random
import re
import time
import urllib.error
import urllib.request
from multiprocessing.dummy import Pool

from bs4 import BeautifulSoup

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)

GENRE_LIST = [
    "portrait",
    "landscape",
    "genre-painting",
    "abstract",
    "religious-painting",
    "cityscape",
    "sketch-and-study",
    "figurative",
    "illustration",
    "still-life",
    "design",
    "nude-painting-nu",
    "mythological-painting",
    "marina",
    "animal-painting",
    "flower-painting",
    "self-portrait",
]


def open_url(url: str, timeout: float = 60.0):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": UA,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    return urllib.request.urlopen(req, timeout=timeout)


def get_painting_list(count: int, typep: str, searchword: str, retries: int = 4):
    url = f"https://www.wikiart.org/en/paintings-by-{typep}/{searchword}/{count}"
    for attempt in range(retries):
        try:
            time.sleep(0.5 + 2.0 * random.random())
            with open_url(url) as resp:
                html = resp.read()
            soup = BeautifulSoup(html, "lxml")
            regex = r"https?://uploads[0-9]+[^/\s]+/\S+\.jpg"
            return re.findall(regex, str(soup.html()))
        except Exception as e:  # noqa: BLE001
            wait = 2 ** attempt + random.random()
            print(f"failed page {count} attempt {attempt+1}: {e}; sleep {wait:.1f}s")
            time.sleep(wait)
    print(f"giving up on page {count}: {url}")
    return None


def downloader(link, genre: str, output_dir: str, counters: dict):
    item, file = link
    filepath = file.split("/")
    # Barrat layout: <DATA_ROOT>/images/*.jpg  with DATA_ROOT=<genre>
    # ASCII-fold filenames so macOS/locale quirks don't break urllib/open.
    raw_name = filepath[-1].split("?")[0]
    safe_name = raw_name.encode("ascii", "ignore").decode("ascii") or f"img_{item}.jpg"
    savepath = os.path.join(output_dir, "images", safe_name)
    try:
        time.sleep(0.15 + 0.35 * random.random())
        # Percent-encode non-ASCII path segments for the HTTP request.
        from urllib.parse import urlsplit, urlunsplit, quote

        parts = urlsplit(file)
        req_url = urlunsplit(
            (parts.scheme, parts.netloc, quote(parts.path), parts.query, parts.fragment)
        )
        with open_url(req_url) as resp:
            data = resp.read()
        with open(savepath, "wb") as f:
            f.write(data)
        counters["ok"] += 1
        if counters["ok"] % 100 == 0:
            print(f"downloaded {counters['ok']} / {counters['total']}...")
    except Exception as e:  # noqa: BLE001
        counters["fail"] += 1
        print(f"failed downloading {file}: {e}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--genre", default="landscape", choices=GENRE_LIST)
    parser.add_argument(
        "--num_pages",
        type=int,
        default=1000,
        help="Barrat default: 1000 (effectively all pages)",
    )
    parser.add_argument(
        "--output_dir",
        required=True,
        help="DATA_ROOT path (will create images/ underneath)",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=4,
        help="parallelism (keep modest to avoid 403s; Barrat used cpu_count-1)",
    )
    args = parser.parse_args()

    out = args.output_dir
    img_dir = os.path.join(out, "images")
    os.makedirs(img_dir, exist_ok=True)

    print(
        f"Barrat-style scrape: genre={args.genre} num_pages={args.num_pages} "
        f"output={out} workers={args.workers}"
    )
    print("gathering links to images... this may take a few minutes")

    numbers = list(range(1, args.num_pages))
    pool = Pool(args.workers)
    pages = pool.starmap(
        get_painting_list,
        zip(numbers, itertools.repeat("genre"), itertools.repeat(args.genre)),
    )
    pool.close()
    pool.join()

    items = [u for page in pages if page for u in page]
    items = sorted(set(items))
    print(f"attempting to download {len(items)} unique images")

    counters = {"ok": 0, "fail": 0, "total": len(items)}
    pool = Pool(args.workers)
    pool.starmap(
        downloader,
        zip(
            enumerate(items),
            itertools.repeat(args.genre),
            itertools.repeat(out),
            itertools.repeat(counters),
        ),
    )
    pool.close()
    pool.join()
    print(f"done. ok={counters['ok']} fail={counters['fail']} dir={img_dir}")


if __name__ == "__main__":
    main()
