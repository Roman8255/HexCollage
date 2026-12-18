# HexCollage

Turns a folder of photos into printable **hexagon collages** (honeycomb layout) as PNG pages.

- Paper size: default A4 landscape, 297 × 210 mm (`--paper`, `--width/--height`, `--portrait`)
- Hexagon size = diameter of the **inscribed circle** (flat-to-flat), default 40 mm
- Gap between hexagons: default 1 mm
- Images are taken from `input/`, cropped to fill each hexagon, and written to `output/` as `page_001.png`, `page_002.png`, … (as many pages as needed; old `page_NNN.png` files are replaced on each run)

## Setup

Uses [uv](https://docs.astral.sh/uv/):

```bash
uv sync            # optional HEIC support: uv sync --extra heic
```

## UI (easiest)

```bash
uv run hexcollage-ui
```

Opens a local page in your browser (http://127.0.0.1:8765) with all settings, a live preview and a **Generate PNG** button.
Settings are saved automatically to `settings.json` and restored next time (the CLI uses them as defaults too).
Settings: paper, orientation, margin, hexagon size, gap, **rotation**, **outline thickness (px) + colour**, **PPI**, background, repeat images.

## CLI

Put images in `input/`, then:

```bash
uv run hexcollage
```

Options:

```bash
uv run hexcollage --hex-size 30 --gap 1 --paper A3 --dpi 300
uv run hexcollage --flat-top --margin 10 --background black
uv run hexcollage --fill   # repeat images so the last page is full too
```

| Option | Default | Meaning |
|---|---|---|
| `--paper` | `A4` | A3, A4, A5, A6, Letter, Legal |
| `--width` / `--height` | – | custom paper in mm |
| `--portrait` | off | landscape by default |
| `--hex-size` | `40` | inscribed circle diameter, mm |
| `--gap` | `1` | gap between hexagons, mm |
| `--margin` | `5` | page margin, mm |
| `--rotation` | `0` | placement of the hexagons on the page, degrees (used when auto is off) |
| `--auto-rotation` | on | place the hexagons at the angle that fits the most per page |
| `--photo-rotation` | `30` | photo angle inside its hexagon (photo is fixed to the hexagon; 0 = bottom on a corner, 30 = bottom on an edge) |
| `--no-auto-rotation` | off | use `--rotation` as given instead of the best fit |
| `--border` | `0` | outline thickness in px (drawn inside the hexagon) |
| `--border-color` | `#000000` | outline colour |
| `--ppi` | `300` | output resolution (PPI) |
| `--flat-top` | off | same as rotation +30° |
| `--background` | `white` | page colour |
| `--fill` | off | cycle images to fill every hexagon |

The `input/` and `output/` folders are kept in git (via `.gitkeep`), their contents are ignored.

## License

MIT
