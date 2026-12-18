from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import settings as st
from .core import INPUT_DIR, OUTPUT_DIR, generate


def main() -> None:
    d = st.load()  # defaults come from the settings saved by the UI
    p = argparse.ArgumentParser(
        prog="hexcollage",
        description="Hexagon photo collage -> PNG pages (defaults = settings saved in the UI; see also: hexcollage-ui)",
    )
    p.add_argument("-i", "--input", type=Path, default=INPUT_DIR, help="folder with images (default: ./input)")
    p.add_argument("-o", "--output", type=Path, default=OUTPUT_DIR, help="output folder (default: ./output)")
    p.add_argument("--paper", help=f"paper name {list(st.PAPERS)} (default {d['paper']})")
    p.add_argument("--width", type=float, help="custom paper width in mm (use with --height)")
    p.add_argument("--height", type=float, help="custom paper height in mm (use with --width)")
    p.add_argument("--portrait", action="store_true", help="portrait instead of landscape")
    p.add_argument("--hex-size", type=float, help=f"diameter of inscribed circle, mm (default {d['hex_size']:g})")
    p.add_argument("--gap", type=float, help=f"gap between hexagons, mm (default {d['gap']:g})")
    p.add_argument("--margin", type=float, help=f"page margin, mm (default {d['margin']:g})")
    p.add_argument("--rotation", type=float, help=f"rotate the honeycomb, degrees (default {d['rotation']:g})")
    p.add_argument("--auto-rotation", action="store_true", help="choose the hexagon placement that fits the most")
    p.add_argument("--no-auto-rotation", action="store_true", help="use --rotation as given")
    p.add_argument("--photo-rotation", type=float, help=f"photo angle inside its hexagon, degrees (default {d['photo_rotation']:g}; 30 = bottom on a hexagon edge)")
    p.add_argument("--ppi", "--dpi", dest="dpi", type=int, help=f"output resolution in PPI (default {d['dpi']})")
    p.add_argument("--border", type=int, dest="border_width", help=f"outline thickness in px (default {d['border_width']})")
    p.add_argument("--border-color", dest="border_color", help=f"outline colour (default {d['border_color']})")
    p.add_argument("--flat-top", action="store_true", help="flat-top hexagons (= rotation + 30)")
    p.add_argument("--background", help=f"background colour (default {d['background']})")
    p.add_argument("--fill", action="store_true", help="repeat images so every hexagon on every page is filled")
    a = p.parse_args()

    raw = dict(d)
    if a.paper:
        raw["paper"] = a.paper
    if a.width and a.height:
        raw.update(paper="Custom", custom_width=a.width, custom_height=a.height)
    if a.portrait:
        raw["orientation"] = "portrait"
    for key in ("hex_size", "gap", "margin", "rotation", "dpi", "border_width", "border_color", "background"):
        if getattr(a, key) is not None:
            raw[key] = getattr(a, key)
    if a.flat_top:
        raw["rotation"] = raw["rotation"] + 30
        raw["auto_rotation"] = False
    if a.auto_rotation:
        raw["auto_rotation"] = True
    if a.rotation is not None and not a.auto_rotation:
        raw["auto_rotation"] = False  # an explicit --rotation means manual placement
    if a.no_auto_rotation:
        raw["auto_rotation"] = False
    if a.photo_rotation is not None:
        raw["photo_rotation"] = a.photo_rotation
    if a.fill:
        raw["fill"] = True
    s = st.sanitize(raw)
    if a.paper and s["paper"].lower() != a.paper.lower() and not (a.width and a.height):
        sys.exit(f"Unknown paper '{a.paper}'. Use one of {list(st.PAPERS)} or --width/--height.")

    try:
        generate(s, a.input, a.output)
    except ValueError as e:
        sys.exit(str(e))
