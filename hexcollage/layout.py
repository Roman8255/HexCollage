"""Hexagon grid geometry (all values in millimetres)."""
from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

SQRT3 = math.sqrt(3)
EPS = 1e-6


@dataclass(frozen=True)
class Hex:
    cx: float
    cy: float

    def points(self, apothem: float, rotation: float = 0.0) -> list[tuple[float, float]]:
        """Corner points of a hexagon with the given inscribed-circle radius.

        rotation 0 = pointy-top, 30 = flat-top (degrees, clockwise on the page).
        """
        r = apothem * 2 / SQRT3  # circumradius
        return [
            (
                self.cx + r * math.cos(math.radians(30 + rotation + 60 * i)),
                self.cy + r * math.sin(math.radians(30 + rotation + 60 * i)),
            )
            for i in range(6)
        ]


@lru_cache(maxsize=32)
def compute_grid(
    page_w: float,
    page_h: float,
    hex_d: float,
    gap: float,
    margin: float,
    rotation: float = 0.0,
    samples: int = 4,
) -> tuple[Hex, ...]:
    """Return centres of all hexagons that fit fully inside the printable area.

    hex_d    -- diameter of the inscribed circle (flat-to-flat distance)
    gap      -- distance between the flat sides of neighbouring hexagons
    rotation -- rotation of the whole honeycomb in degrees (0 = pointy-top rows)
    """
    apo = hex_d / 2
    circ = apo * 2 / SQRT3
    pitch_x = hex_d + gap
    pitch_y = pitch_x * SQRT3 / 2

    left, right = margin, page_w - margin
    top, bottom = margin, page_h - margin
    if right - left < hex_d or bottom - top < hex_d:
        return ()

    cx, cy = page_w / 2, page_h / 2
    reach = math.hypot(page_w, page_h) / 2 + circ
    nrows = int(reach / pitch_y) + 2
    ncols = int(reach / pitch_x) + 2
    th = math.radians(rotation)
    cos_t, sin_t = math.cos(th), math.sin(th)
    corners = [
        (circ * math.cos(math.radians(30 + rotation + 60 * k)),
         circ * math.sin(math.radians(30 + rotation + 60 * k)))
        for k in range(6)
    ]

    best: list[tuple[float, float]] = []
    # The lattice repeats every (pitch_x, 2*pitch_y): try several phases and keep the best.
    for a in range(samples):
        for b in range(samples):
            ox, oy = pitch_x * a / samples, 2 * pitch_y * b / samples
            cells: list[tuple[float, float]] = []
            for i in range(-nrows, nrows + 1):
                for j in range(-ncols, ncols + 1):
                    lx = (j + 0.5 * (i % 2)) * pitch_x + ox
                    ly = i * pitch_y + oy
                    x = cx + lx * cos_t - ly * sin_t
                    y = cy + lx * sin_t + ly * cos_t
                    if x < left or x > right or y < top or y > bottom:
                        continue
                    if all(
                        left - EPS <= x + dx <= right + EPS and top - EPS <= y + dy <= bottom + EPS
                        for dx, dy in corners
                    ):
                        cells.append((x, y))
            if len(cells) > len(best):
                best = cells

    if not best:
        return ()
    # Centre the used area inside the printable rectangle.
    min_x = min(x + dx for x, y in best for dx, _ in corners)
    max_x = max(x + dx for x, y in best for dx, _ in corners)
    min_y = min(y + dy for x, y in best for _, dy in corners)
    max_y = max(y + dy for x, y in best for _, dy in corners)
    sx = (left + right) / 2 - (min_x + max_x) / 2
    sy = (top + bottom) / 2 - (min_y + max_y) / 2
    # Reading order on the page (top to bottom, left to right), also when rotated.
    placed = sorted(((x + sx, y + sy) for x, y in best), key=lambda c: (round((c[1] - top) / pitch_y), c[0]))
    return tuple(Hex(x, y) for x, y in placed)


@lru_cache(maxsize=32)
def best_rotation(page_w: float, page_h: float, hex_d: float, gap: float, margin: float) -> float:
    """Rotation (degrees) of the honeycomb that fits the most hexagons on the page.

    The lattice has 60-degree symmetry and the page is mirror-symmetric, so 0..30 covers everything.
    Ties prefer the smallest angle.
    """
    def count(a: float, samples: int) -> int:
        return len(compute_grid(page_w, page_h, hex_d, gap, margin, a, samples))

    coarse = {float(a): count(float(a), 4) for a in range(0, 31)}
    best = max(coarse, key=lambda a: (coarse[a], -a))
    fine = {a: count(a, 4) for a in (best + d * 0.25 for d in range(-4, 5)) if 0 <= a <= 30}
    return max(fine, key=lambda a: (fine[a], -a))


# --- Loose (sheared) row layouts ------------------------------------------------------------
# Neighbouring hexagons only have to keep at least `gap` between them; their edges do not have to
# be parallel. Rows of hexagons may therefore be shifted against each other by any amount, and the
# rows get closer the more they are shifted. This often fits one more hexagon than a honeycomb.

def _hex_corners(cx: float, cy: float, circ: float) -> list[tuple[float, float]]:
    return [
        (cx + circ * math.cos(math.radians(30 + 60 * i)), cy + circ * math.sin(math.radians(30 + 60 * i)))
        for i in range(6)
    ]


def _seg_dist(p, a, b) -> float:
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    t = ((p[0] - ax) * dx + (p[1] - ay) * dy) / (dx * dx + dy * dy)
    t = max(0.0, min(1.0, t))
    return math.hypot(p[0] - (ax + t * dx), p[1] - (ay + t * dy))


def _poly_distance(P, Q) -> float:
    """Distance between two convex polygons (0 when they overlap)."""
    for poly in (P, Q):
        for i in range(len(poly)):
            x1, y1 = poly[i]
            x2, y2 = poly[(i + 1) % len(poly)]
            nx, ny = y2 - y1, x1 - x2
            p = [nx * x + ny * y for x, y in P]
            q = [nx * x + ny * y for x, y in Q]
            if max(p) <= min(q) or max(q) <= min(p):
                break
        else:
            continue
        break
    else:
        return 0.0
    best = float("inf")
    for A, B in ((P, Q), (Q, P)):
        for pt in A:
            for i in range(len(B)):
                best = min(best, _seg_dist(pt, B[i], B[(i + 1) % len(B)]))
    return best


@lru_cache(maxsize=256)
def _row_pitch(circ: float, s: float, gap: float, t: float) -> float:
    """Smallest vertical distance between two rows whose hexagons are shifted by t sideways."""
    base = _hex_corners(0, 0, circ)

    def ok(v: float) -> bool:
        return all(_poly_distance(base, _hex_corners(t + k * s, v, circ)) >= gap - 1e-9 for k in (-1, 0))

    lo, hi = 0.0, 2 * circ + gap
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if ok(mid) else (mid, hi)
    return max(hi, (2 * circ + gap) / 2)


def _sheared(inner_w: float, inner_h: float, hex_d: float, gap: float) -> list[tuple[float, float]]:
    """Centres (relative to the printable area's top-left) of pointy-top rows with shifted rows."""
    circ = hex_d / SQRT3
    s = hex_d + gap
    n = int((inner_w + gap + EPS) // s)
    if n < 1 or inner_h < 2 * circ - EPS:
        return []
    slack = inner_w - (n * hex_d + (n - 1) * gap)
    best: list[tuple[float, float]] = []
    for k in range(9):
        t = min(slack, s / 2) * k / 8
        p = _row_pitch(circ, s, gap, round(t, 4))
        rows = 1 + int((inner_h - 2 * circ + EPS) // p)
        if rows * n <= len(best):
            continue
        off_y = (inner_h - (2 * circ + (rows - 1) * p)) / 2
        off_x = (inner_w - (n * hex_d + (n - 1) * gap) - t) / 2 if rows > 1 else slack / 2
        best = [
            (off_x + (r % 2) * t + hex_d / 2 + j * s, off_y + circ + r * p)
            for r in range(rows) for j in range(n)
        ]
    return best


@lru_cache(maxsize=32)
def best_layout(page_w: float, page_h: float, hex_d: float, gap: float, margin: float) -> tuple[tuple[Hex, ...], float]:
    """The arrangement with the most hexagons: (cells, layout rotation in degrees).

    Candidates: the honeycomb at its best rotation, and loose shifted rows in both orientations.
    A regular honeycomb wins ties.
    """
    rot = best_rotation(page_w, page_h, hex_d, gap, margin)
    best_cells = compute_grid(page_w, page_h, hex_d, gap, margin, rot)
    best_rot = rot
    iw, ih = page_w - 2 * margin, page_h - 2 * margin
    if iw < hex_d or ih < hex_d:
        return best_cells, best_rot
    pointy = _sheared(iw, ih, hex_d, gap)
    flat = [(x, y) for y, x in _sheared(ih, iw, hex_d, gap)]  # transposed page, hexagons turned by 30 degrees
    for pts, angle in ((pointy, 0.0), (flat, 30.0)):
        if len(pts) > len(best_cells):
            cells = sorted(pts, key=lambda c: (round(c[1], 3), c[0]))
            best_cells = tuple(Hex(margin + x, margin + y) for x, y in cells)
            best_rot = angle
    return best_cells, best_rot
