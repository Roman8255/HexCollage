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
Settings: paper, orientation, margin, hexagon size, gap, **photo rotation inside the hexagon**, **photo position (%)**, **outline thickness (px) + colour**, **PPI**, background, repeat images.

**Per-photo tweaks:** click a hexagon in the preview to select its photo, drag it to move the photo inside the hexagon, and use the *Selected photo* panel to rotate it or type exact values. Untouched values follow the defaults above; *Reset* returns the photo to the defaults. Tweaks are stored per file name in `settings.json` (`overrides`) and are used by the CLI too.

**Deleting a photo:** with a photo selected, *Vymazať fotku z input/* moves the file out of `input/` (into the Trash on macOS, or the project's `trash/` folder if the Trash is not accessible) and all following photos shift up into the freed hexagon. The preview is a cheaper, cached render for speed; the PNG pages from *Generate* are always rendered in full quality at the PPI you set.

## CLI

Put images in `input/`, then:

```bash
uv run hexcollage
```

Options:

```bash
uv run hexcollage --hex-size 30 --gap 1 --paper A3 --dpi 300
uv run hexcollage --rotation 30 --margin 10 --background black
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
| `--rotation` | `0` | rotation of the photo inside its hexagon: 0 = photo bottom at a corner, 30 = bottom on an edge |
| `--position-x` / `--position-y` | `50` | which part of the photo is shown, % (50 = centre; y 25 = more of the top) |
| `--border` | `0` | outline thickness in px (drawn inside the hexagon) |
| `--border-color` | `#000000` | outline colour |
| `--ppi` | `300` | output resolution (PPI) |
| `--background` | `white` | page colour |
| `--fill` | off | cycle images to fill every hexagon |

The `input/` and `output/` folders are kept in git (via `.gitkeep`), their contents are ignored.

## License

MIT
