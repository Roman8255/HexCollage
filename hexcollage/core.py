"""Glue between settings, layout and rendering - used by both CLI and UI."""
from __future__ import annotations

import json
import math
import shutil
import sys
from collections import OrderedDict
from pathlib import Path

from .layout import best_layout
from .render import cover_geometry, image_aspect, list_images, page_items, placeholder, render_page
from .settings import ROOT, page_size

INPUT_DIR = ROOT / "input"
OUTPUT_DIR = ROOT / "output"
MAX_PIXELS = 250_000_000


def plan(s: dict, n_images: int) -> dict:
    w, h = page_size(s)
    cells, rotation = best_layout(w, h, s["hex_size"], s["gap"], s["margin"])  # layout: always the best fit
    per_page = len(cells)
    return {
        "width": w, "height": h, "cells": cells, "per_page": per_page, "rotation": rotation,
        "pages": max(1, math.ceil(n_images / per_page)) if per_page else 0,
    }


def item_opts(s: dict, item) -> tuple[float, float, float]:
    """(photo_rotation, pos_x, pos_y) for one photo: global settings plus that photo's own tweaks."""
    o = s["overrides"].get(item.name, {}) if isinstance(item, Path) else {}
    return (
        o.get("photo_rotation", s["photo_rotation"]),
        o.get("position_x", s["position_x"]) / 100,
        o.get("position_y", s["position_y"]) / 100,
    )


def _render(s: dict, p: dict, items, dpi: float, fast: bool = False):
    px_per_mm = dpi / 25.4
    page_px = (round(p["width"] * px_per_mm), round(p["height"] * px_per_mm))
    if page_px[0] * page_px[1] > MAX_PIXELS:
        raise ValueError("Output would be too large - lower the DPI or paper size.")
    border = s["border_width"] * dpi / s["dpi"]  # keep the same physical thickness in previews
    return render_page(p["cells"], items, page_px, px_per_mm, s["hex_size"] / 2, p["rotation"],
                       s["background"], border, s["border_color"], [item_opts(s, i) for i in items], fast)


_PREVIEWS: OrderedDict = OrderedDict()  # finished previews, so flipping back and forth is instant


def _stamp(items) -> tuple:
    return tuple((i.name, i.stat().st_mtime_ns) if isinstance(i, Path) else i for i in items)


def preview(s: dict, page: int, input_dir: Path = INPUT_DIR, dpi: float = 100):
    """On-screen preview: same layout as the output but rendered cheaply. Files from generate() are full quality."""
    images = list_images(input_dir)
    p = plan(s, len(images))
    if not p["per_page"]:
        raise ValueError("Hexagon does not fit on the page.")
    if images:
        page = min(max(page, 1), p["pages"])
        items = page_items(images, page - 1, p["per_page"], s["fill"])
    else:
        items = [placeholder(i, p["per_page"]) for i in range(p["per_page"])]
    key = (json.dumps(s, sort_keys=True), page, dpi, _stamp(items))
    if key in _PREVIEWS:
        _PREVIEWS.move_to_end(key)
        return _PREVIEWS[key]
    img = _render(s, p, items, dpi, fast=True)
    _PREVIEWS[key] = img
    while len(_PREVIEWS) > 12:
        _PREVIEWS.popitem(last=False)
    return img


def delete_image(name: str, input_dir: Path = INPUT_DIR) -> Path:
    """Take one photo out of the input folder; it is moved to the Trash (or trash/), so it can be restored."""
    path = input_dir / name
    if Path(name).name != name or path not in list_images(input_dir):
        raise ValueError("Fotka sa v input/ nenašla.")
    # Never delete for good: the system Trash if we may write there, else a "trash/" folder in the project.
    targets = [Path.home() / ".Trash"] if sys.platform == "darwin" else []
    targets.append(ROOT / "trash")
    for trash in targets:
        try:
            trash.mkdir(exist_ok=True)
            dest = trash / name
            k = 1
            while dest.exists():
                k += 1
                dest = trash / f"{path.stem} {k}{path.suffix}"
            shutil.move(str(path), str(dest))
            return dest
        except OSError:
            continue
    raise ValueError("Fotku sa nepodarilo presunúť do koša.")



def generate(s: dict, input_dir: Path = INPUT_DIR, output_dir: Path = OUTPUT_DIR, log=print) -> list[Path]:
    images = list_images(input_dir)
    if not images:
        raise ValueError(f"No images in {input_dir}")
    p = plan(s, len(images))
    if not p["per_page"]:
        raise ValueError("Hexagon does not fit on the page - reduce hex size or margin.")
    output_dir.mkdir(parents=True, exist_ok=True)
    for old in output_dir.glob("page_[0-9][0-9][0-9].png"):  # stale pages of earlier runs
        old.unlink()
    log(f"{len(images)} images, paper {p['width']:g}x{p['height']:g} mm, "
        f"{p['per_page']} hexagons/page, {p['pages']} page(s)")
    written = []
    for n in range(p["pages"]):
        img = _render(s, p, page_items(images, n, p["per_page"], s["fill"]), s["dpi"])
        out = output_dir / f"page_{n + 1:03d}.png"
        img.save(out, dpi=(s["dpi"], s["dpi"]))
        log(f"  wrote {out}")
        written.append(out)
    return written


def layout_info(s: dict, page: int, input_dir: Path = INPUT_DIR) -> dict:
    """Hexagon outlines (mm) of one page with everything the UI needs to move/rotate a photo."""
    images = list_images(input_dir)
    p = plan(s, len(images))
    out = {"width": p["width"], "height": p["height"], "cells": []}
    if not p["per_page"] or not images:
        return out
    page = min(max(page, 1), p["pages"])
    apo = s["hex_size"] / 2
    circ = apo * 2 / math.sqrt(3)
    for cell, item in zip(p["cells"], page_items(images, page - 1, p["per_page"], s["fill"])):
        rot, px, py = item_opts(s, item)
        pw, ph, maxx, maxy = cover_geometry(image_aspect(item), circ, rot)
        out["cells"].append({
            "name": item.name,
            "points": [[round(x, 3), round(y, 3)] for x, y in cell.points(apo, p["rotation"])],
            "angle": p["rotation"] + rot,          # photo angle on the page, clockwise
            "ox": pw - 2 * maxx, "oy": ph - 2 * maxy,  # spare photo (mm) that can be moved
            "photo_rotation": rot, "position_x": px * 100, "position_y": py * 100,
        })
    return out
