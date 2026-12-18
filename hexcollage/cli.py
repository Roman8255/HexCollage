from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

from .layout import compute_grid
from .render import list_images, render_page

PAPERS = {  # portrait (width, height) in mm
    "A3": (297, 420), "A4": (210, 297), "A5": (148, 210), "A6": (105, 148),
    "LETTER": (215.9, 279.4), "LEGAL": (215.9, 355.6),
}
ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    p = argparse.ArgumentParser(prog="hexcollage", description="Hexagon photo collage -> PNG pages")
    p.add_argument("-i", "--input", type=Path, default=ROOT / "input", help="folder with images (default: ./input)")
    p.add_argument("-o", "--output", type=Path, default=ROOT / "output", help="output folder (default: ./output)")
    p.add_argument("--paper", default="A4", help=f"paper name {sorted(PAPERS)} (default A4)")
    p.add_argument("--width", type=float, help="paper width in mm (overrides --paper)")
    p.add_argument("--height", type=float, help="paper height in mm (overrides --paper)")
    p.add_argument("--portrait", action="store_true", help="portrait instead of landscape (default landscape 297x210)")
    p.add_argument("--hex-size", type=float, default=40, help="hexagon size = diameter of inscribed circle, mm (default 40)")
    p.add_argument("--gap", type=float, default=1, help="gap between hexagons, mm (default 1)")
    p.add_argument("--margin", type=float, default=5, help="page margin, mm (default 5)")
    p.add_argument("--dpi", type=int, default=300, help="output resolution (default 300)")
    p.add_argument("--flat-top", action="store_true", help="flat-top hexagons (default pointy-top)")
    p.add_argument("--background", default="white", help="background colour (default white)")
    p.add_argument("--fill", action="store_true", help="repeat images so every hexagon on every page is filled")
    a = p.parse_args()

    if a.width and a.height:
        w, h = a.width, a.height
    else:
        key = a.paper.upper()
        if key not in PAPERS:
            sys.exit(f"Unknown paper '{a.paper}'. Use one of {sorted(PAPERS)} or --width/--height.")
        short, long_ = sorted(PAPERS[key])
        w, h = (short, long_) if a.portrait else (long_, short)  # default landscape 297x210

    if not a.input.is_dir():
        sys.exit(f"Input folder not found: {a.input}")
    images = list_images(a.input)
    if not images:
        sys.exit(f"No images in {a.input}")

    cells = compute_grid(w, h, a.hex_size, a.gap, a.margin, a.flat_top)
    if not cells:
        sys.exit("Hexagon does not fit on the page - reduce --hex-size or --margin.")

    per_page = len(cells)
    pages = math.ceil(len(images) / per_page)
    px_per_mm = a.dpi / 25.4
    page_px = (round(w * px_per_mm), round(h * px_per_mm))
    a.output.mkdir(parents=True, exist_ok=True)

    print(f"{len(images)} images, paper {w:g}x{h:g} mm, {per_page} hexagons/page, {pages} page(s)")
    for n in range(pages):
        chunk = images[n * per_page:(n + 1) * per_page]
        if a.fill and len(chunk) < per_page:
            chunk = [images[(n * per_page + i) % len(images)] for i in range(per_page)]
        img = render_page(cells, chunk, page_px, px_per_mm, a.hex_size / 2, a.flat_top, a.background)
        out = a.output / f"page_{n + 1:03d}.png"
        img.save(out, dpi=(a.dpi, a.dpi))
        print(f"  wrote {out}")
