from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from .layout import Hex

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff", ".gif", ".heic", ".heif"}
SS = 4  # supersampling factor for smooth hexagon edges

try:  # optional HEIC support
    import pillow_heif

    pillow_heif.register_heif_opener()
except ImportError:
    pass


def list_images(folder: Path) -> list[Path]:
    return sorted(
        (p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXT and not p.name.startswith(".")),
        key=lambda p: p.name.lower(),
    )


def load_cover(path: Path, w: int, h: int) -> Image.Image:
    """Load an image and crop/resize it to exactly w x h (like CSS object-fit: cover)."""
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        return ImageOps.fit(im, (w, h), Image.LANCZOS, centering=(0.5, 0.5))


def render_page(
    cells: list[Hex],
    images: list[Path],
    page_px: tuple[int, int],
    px_per_mm: float,
    apothem: float,
    flat_top: bool,
    background: str,
) -> Image.Image:
    page = Image.new("RGB", page_px, background)
    for cell, path in zip(cells, images):
        pts = cell.points(apothem, flat_top)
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
        page.paste(load_cover(path, w, h), (x0, y0), mask)
    return page
