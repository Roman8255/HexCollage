from __future__ import annotations

import colorsys
import math
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageOps

from .layout import Hex

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff", ".gif", ".heic", ".heif"}
SS = 4  # supersampling factor for smooth hexagon edges

try:  # optional HEIC support
    import pillow_heif

    pillow_heif.register_heif_opener()
except ImportError:
    pass

Item = Path | tuple  # an image file, or an (r, g, b) placeholder colour


def list_images(folder: Path) -> list[Path]:
    if not folder.is_dir():
        return []
    return sorted(
        (p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXT and not p.name.startswith(".")),
        key=lambda p: p.name.lower(),
    )


def placeholder(i: int, total: int) -> tuple[int, int, int]:
    r, g, b = colorsys.hsv_to_rgb(i / max(total, 1), 0.35, 0.95)
    return int(r * 255), int(g * 255), int(b * 255)


def load_cover(item: Item, w: int, h: int) -> Image.Image:
    """Load an image and crop/resize it to exactly w x h (like CSS object-fit: cover)."""
    if isinstance(item, tuple):
        return Image.new("RGB", (w, h), item)
    with Image.open(item) as im:
        m = max(w, h)
        im.draft("RGB", (m, m))  # fast down-scaled JPEG decode; no-op for other formats
        im = ImageOps.exif_transpose(im).convert("RGB")
        return ImageOps.fit(im, (w, h), Image.LANCZOS, centering=(0.5, 0.5))


def cover_geometry(aspect: float, circ: float, photo_rotation: float):
    """Smallest photo (pw, ph) that covers a hexagon of circumradius circ, plus the half-extents
    (maxx, maxy) of the hexagon in the photo's own frame. Units are those of circ."""
    xs, ys = [], []
    for k in range(6):
        phi = math.radians(30 - photo_rotation + 60 * k)
        xs.append(abs(circ * math.cos(phi)))
        ys.append(abs(circ * math.sin(phi)))
    maxx, maxy = max(xs), max(ys)
    ph = 2 * max(maxy, maxx / aspect)
    return ph * aspect, ph, maxx, maxy


@lru_cache(maxsize=2048)
def _aspect(path: str, mtime: float) -> float:
    with Image.open(path) as im:
        w, h = im.size
        if im.getexif().get(0x0112) in (5, 6, 7, 8):  # EXIF says the photo is turned 90 degrees
            w, h = h, w
    return w / h


def image_aspect(path: Path) -> float:
    return _aspect(str(path), path.stat().st_mtime)


@lru_cache(maxsize=96)
def _decoded_small(path: str, mtime: float, m: int) -> Image.Image:
    """Down-scaled, upright copy of a photo - cached because previews reuse the same photos a lot."""
    with Image.open(path) as im:
        im.draft("RGB", (m, m))  # fast down-scaled JPEG decode; no-op for other formats
        return ImageOps.exif_transpose(im).convert("RGB")


def place_photo(item, w, h, cell, x0, y0, px_per_mm, apothem, rotation, photo_rotation, background,
                pos_x=0.5, pos_y=0.5, fast=False):
    """Photo for one hexagon, as a w x h canvas (hexagon bounding box).

    The photo is fixed to its hexagon: it turns with the hexagon on the page and is additionally
    turned by photo_rotation inside it. It is scaled as little as possible (no crop beyond what
    is needed) so that it still covers the whole hexagon. pos_x / pos_y (0..1, like CSS
    object-position) choose which part of the photo is visible: 0.5 = centred, 0.25 on y = more
    of the top of the photo is shown.
    """
    if isinstance(item, tuple):
        return Image.new("RGB", (w, h), item)
    angle = rotation + photo_rotation  # clockwise on the page
    circ = apothem * 2 / math.sqrt(3) * px_per_mm
    m = int(2 * circ) + 2
    if fast:  # preview: cached decode (size rounded up so slightly different sizes share one entry)
        im = _decoded_small(str(item), item.stat().st_mtime, -(-m // 256) * 256)
    else:
        with Image.open(item) as im:
            im.draft("RGB", (m, m))  # fast down-scaled JPEG decode; no-op for other formats
            im = ImageOps.exif_transpose(im).convert("RGB")
    aspect = im.width / im.height
    _, ph, maxx, maxy = cover_geometry(aspect, circ, photo_rotation)
    ph = math.ceil(ph) + 2
    pw = math.ceil(ph * aspect)
    # spare photo beyond the hexagon window (photo frame); shift the photo to pick the visible part
    dx = (pw - 2 * maxx) * (0.5 - pos_x)
    dy = (ph - 2 * maxy) * (0.5 - pos_y)
    a = math.radians(angle)
    sx = dx * math.cos(a) - dy * math.sin(a)
    sy = dx * math.sin(a) + dy * math.cos(a)
    im = im.resize((pw, ph), Image.BILINEAR if fast else Image.LANCZOS, reducing_gap=2.0 if fast else None)
    if angle % 360:
        im = im.rotate(-angle, Image.BILINEAR if fast else Image.BICUBIC, expand=True, fillcolor=background)
    canvas = Image.new("RGB", (w, h), background)
    cx = cell.cx * px_per_mm - x0 + sx
    cy = cell.cy * px_per_mm - y0 + sy
    canvas.paste(im, (round(cx - im.width / 2), round(cy - im.height / 2)))
    return canvas


def page_items(images: list[Path], n: int, per_page: int, fill: bool) -> list[Path]:
    chunk = images[n * per_page:(n + 1) * per_page]
    if fill and chunk and len(chunk) < per_page:
        chunk = [images[(n * per_page + i) % len(images)] for i in range(per_page)]
    return chunk


def render_page(
    cells,
    items: list[Item],
    page_px: tuple[int, int],
    px_per_mm: float,
    apothem: float,
    rotation: float,
    background: str,
    border_px: float = 0,
    border_color: str = "#000000",
    item_opts: list | None = None,
    fast: bool = False,
) -> Image.Image:
    """fast=True is for on-screen previews only (cheaper resampling); files are always rendered with fast=False."""
    ss = 2 if fast else SS
    page = Image.new("RGB", page_px, background)
    # item_opts[i] = (photo_rotation, pos_x 0..1, pos_y 0..1) for items[i]
    item_opts = item_opts or [(0.0, 0.5, 0.5)] * len(items)
    for cell, item, (photo_rotation, pos_x, pos_y) in zip(cells, items, item_opts):
        pts = cell.points(apothem, rotation)
        xs = [p[0] * px_per_mm for p in pts]
        ys = [p[1] * px_per_mm for p in pts]
        x0, y0 = int(min(xs)), int(min(ys))
        x1, y1 = int(max(xs)) + 1, int(max(ys)) + 1
        w, h = x1 - x0, y1 - y0

        mask = Image.new("L", (w * ss, h * ss), 0)
        ImageDraw.Draw(mask).polygon(
            [((x - x0) * ss, (y - y0) * ss) for x, y in zip(xs, ys)], fill=255
        )
        mask = mask.resize((w, h), Image.LANCZOS)
        photo = place_photo(item, w, h, cell, x0, y0, px_per_mm, apothem, rotation, photo_rotation, background,
                             pos_x, pos_y, fast)
        page.paste(photo, (x0, y0), mask)

        inner_apo = apothem - border_px / px_per_mm
        if border_px > 0 and inner_apo > 0:
            # outline drawn inside the hexagon: outer shape minus the shrunken shape
            ipts = cell.points(inner_apo, rotation)
            inner = Image.new("L", (w * ss, h * ss), 0)
            ImageDraw.Draw(inner).polygon(
                [((x * px_per_mm - x0) * ss, (y * px_per_mm - y0) * ss) for x, y in ipts], fill=255
            )
            outer = Image.new("L", (w * ss, h * ss), 0)
            ImageDraw.Draw(outer).polygon(
                [((x - x0) * ss, (y - y0) * ss) for x, y in zip(xs, ys)], fill=255
            )
            ring = ImageChops.subtract(outer, inner).resize((w, h), Image.LANCZOS)
            page.paste(border_color, (x0, y0), ring)
    return page
