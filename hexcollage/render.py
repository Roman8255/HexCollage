from __future__ import annotations

import colorsys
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
    rotate_photos: bool = True,
) -> Image.Image:
    page = Image.new("RGB", page_px, background)
    for cell, item in zip(cells, items):
        pts = cell.points(apothem, rotation)
        xs = [p[0] * px_per_mm for p in pts]
        ys = [p[1] * px_per_mm for p in pts]
        x0, y0 = int(min(xs)), int(min(ys))
        x1, y1 = int(max(xs)) + 1, int(max(ys)) + 1
        w, h = x1 - x0, y1 - y0

        mask = Image.new("L", (w * SS, h * SS), 0)
        ImageDraw.Draw(mask).polygon(
            [((x - x0) * SS, (y - y0) * SS) for x, y in zip(xs, ys)], fill=255
        )
        mask = mask.resize((w, h), Image.LANCZOS)
        if rotate_photos and rotation % 360:
            # photo turns together with its hexagon: cover a square that contains the hexagon
            # in any orientation, rotate it, and centre it on the cell
            side = int(2 * apothem * 2 / 3 ** 0.5 * px_per_mm) + 2
            tile = load_cover(item, side, side).rotate(-rotation, Image.BICUBIC)
            photo = Image.new("RGB", (w, h), background)
            photo.paste(tile, (round(cell.cx * px_per_mm - x0 - side / 2), round(cell.cy * px_per_mm - y0 - side / 2)))
        else:
            photo = load_cover(item, w, h)
        page.paste(photo, (x0, y0), mask)

        inner_apo = apothem - border_px / px_per_mm
        if border_px > 0 and inner_apo > 0:
            # outline drawn inside the hexagon: outer shape minus the shrunken shape
            ipts = cell.points(inner_apo, rotation)
            inner = Image.new("L", (w * SS, h * SS), 0)
            ImageDraw.Draw(inner).polygon(
                [((x * px_per_mm - x0) * SS, (y * px_per_mm - y0) * SS) for x, y in ipts], fill=255
            )
            outer = Image.new("L", (w * SS, h * SS), 0)
            ImageDraw.Draw(outer).polygon(
                [((x - x0) * SS, (y - y0) * SS) for x, y in zip(xs, ys)], fill=255
            )
            ring = ImageChops.subtract(outer, inner).resize((w, h), Image.LANCZOS)
            page.paste(border_color, (x0, y0), ring)
    return page
