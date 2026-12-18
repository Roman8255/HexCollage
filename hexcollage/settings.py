"""Settings shared by the CLI and the UI. Persisted to settings.json in the project root."""
from __future__ import annotations

import json
import math
from pathlib import Path

from PIL import ImageColor

ROOT = Path(__file__).resolve().parent.parent
SETTINGS_FILE = ROOT / "settings.json"

PAPERS = {  # portrait (short, long) in mm
    "A3": (297, 420), "A4": (210, 297), "A5": (148, 210), "A6": (105, 148),
    "Letter": (215.9, 279.4), "Legal": (215.9, 355.6),
}

DEFAULTS = {
    "paper": "A4",
    "orientation": "landscape",
    "custom_width": 297.0,
    "custom_height": 210.0,
    "hex_size": 40.0,    # diameter of the inscribed circle, mm
    "gap": 1.0,          # mm
    "margin": 5.0,       # mm
    "dpi": 300,          # PPI of the output
    "photo_rotation": 0.0,    # photo angle inside its hexagon: 0 = bottom at a corner, 30 = bottom on an edge
    "position_x": 50.0,  # which part of the photo is shown, % (50 = centre, 25 = more of the left)
    "position_y": 50.0,  # % (50 = centre, 25 = more of the top)
    "border_width": 0,   # outline thickness in output pixels (drawn inside the hexagon)
    "border_color": "#000000",
    "background": "#ffffff",
    "fill": False,
    "overrides": {},     # per-photo tweaks by file name: {"a.jpg": {"photo_rotation":.., "position_x":.., "position_y":..}}
}

RANGES = {
    "custom_width": (20, 1000), "custom_height": (20, 1000),
    "hex_size": (5, 500), "gap": (0, 50), "margin": (0, 100),
    "dpi": (10, 1200), "photo_rotation": (-360, 360), "position_x": (0, 100), "position_y": (0, 100), "border_width": (0, 500),
}


def _num(value, default, lo, hi):
    try:
        f = float(value)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(f):
        return default
    return min(max(f, lo), hi)


def sanitize(raw) -> dict:
    """Return a complete, validated settings dict (unknown/bad values fall back to defaults)."""
    s = dict(DEFAULTS)
    s["overrides"] = {}
    if not isinstance(raw, dict):
        return s
    paper = str(raw.get("paper", s["paper"]))
    for name in [*PAPERS, "Custom"]:
        if name.lower() == paper.lower():
            s["paper"] = name
    if raw.get("orientation") in ("landscape", "portrait"):
        s["orientation"] = raw["orientation"]
    for key, (lo, hi) in RANGES.items():
        s[key] = _num(raw.get(key), s[key], lo, hi)
    s["dpi"] = int(s["dpi"])
    s["border_width"] = int(s["border_width"])
    for key in ("background", "border_color"):
        c = raw.get(key)
        if isinstance(c, str) and len(c) <= 32:
            try:
                ImageColor.getrgb(c)
                s[key] = c
            except ValueError:
                pass
    for key in ("fill",):
        if isinstance(raw.get(key), bool):
            s[key] = raw[key]
    ov = raw.get("overrides")
    if isinstance(ov, dict):
        for name, v in list(ov.items())[:5000]:
            if not (isinstance(name, str) and len(name) <= 255 and isinstance(v, dict)):
                continue
            o = {}
            for key in ("photo_rotation", "position_x", "position_y"):
                if key in v:
                    val = _num(v[key], None, *RANGES[key])
                    if val is not None:
                        o[key] = val
            if o:
                s["overrides"][name] = o
    return s


def page_size(s: dict) -> tuple[float, float]:
    """(width, height) in mm. Default is A4 landscape = 297 x 210."""
    if s["paper"] == "Custom":
        return s["custom_width"], s["custom_height"]
    short, long_ = sorted(PAPERS[s["paper"]])
    return (short, long_) if s["orientation"] == "portrait" else (long_, short)


def load() -> dict:
    try:
        return sanitize(json.loads(SETTINGS_FILE.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return sanitize({})


def save(s: dict) -> None:
    SETTINGS_FILE.write_text(json.dumps(s, indent=2), encoding="utf-8")
