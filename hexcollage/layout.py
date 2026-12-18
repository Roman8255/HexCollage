"""Hexagon grid geometry (all values in millimetres)."""
from __future__ import annotations

import math
from dataclasses import dataclass

SQRT3 = math.sqrt(3)


@dataclass(frozen=True)
class Hex:
    cx: float
    cy: float

    def points(self, apothem: float, flat_top: bool) -> list[tuple[float, float]]:
        """Corner points of a hexagon with the given inscribed-circle radius."""
        r = apothem * 2 / SQRT3  # circumradius
        start = 0 if flat_top else 30
        return [
            (
                self.cx + r * math.cos(math.radians(start + 60 * i)),
                self.cy + r * math.sin(math.radians(start + 60 * i)),
            )
            for i in range(6)
        ]


def compute_grid(
    page_w: float,
    page_h: float,
    hex_d: float,
    gap: float,
    margin: float,
    flat_top: bool = False,
) -> list[Hex]:
    """Return centres of all hexagons that fit fully inside the printable area.

    hex_d  -- diameter of the inscribed circle (flat-to-flat distance)
    gap    -- distance between the flat sides of neighbouring hexagons
    """
    if flat_top:
        # Build the pointy-top grid on a transposed page, then swap x/y back.
        return [Hex(h.cy, h.cx) for h in compute_grid(page_h, page_w, hex_d, gap, margin, False)]

    apo = hex_d / 2
    circ = apo * 2 / SQRT3
    pitch_x = hex_d + gap                 # distance between neighbours in a row
    pitch_y = pitch_x * SQRT3 / 2         # distance between rows

    avail_w = page_w - 2 * margin
    avail_h = page_h - 2 * margin
    if avail_w < hex_d or avail_h < 2 * circ:
        return []

    # Try both row offsets; keep the one that fits more hexagons.
    best: list[Hex] = []
    for first_row_shifted in (False, True):
        rows = int((avail_h - 2 * circ) // pitch_y) + 1
        # per-row count depends on shift; compute the total extent first
        row_counts = []
        for r in range(rows):
            shifted = (r % 2 == 1) != first_row_shifted
            usable = avail_w - (pitch_x / 2 if shifted else 0)
            row_counts.append(int((usable - hex_d) // pitch_x) + 1 if usable >= hex_d else 0)
        if not any(row_counts):
            continue
        max_x_extent = max(
            (n - 1) * pitch_x + hex_d + (pitch_x / 2 if ((r % 2 == 1) != first_row_shifted) else 0)
            for r, n in enumerate(row_counts) if n
        )
        grid_h = (rows - 1) * pitch_y + 2 * circ
        x0 = margin + (avail_w - max_x_extent) / 2 + apo
        y0 = margin + (avail_h - grid_h) / 2 + circ
        cells: list[Hex] = []
        for r, n in enumerate(row_counts):
            shifted = (r % 2 == 1) != first_row_shifted
            for c in range(n):
                cells.append(Hex(x0 + c * pitch_x + (pitch_x / 2 if shifted else 0), y0 + r * pitch_y))
        if len(cells) > len(best):
            best = cells
    return best
