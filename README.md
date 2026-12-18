# HexCollage

Turns a folder of photos into printable **hexagon collages** (honeycomb layout) as PNG pages.

- Paper size: default A4 landscape, 297 × 210 mm (`--paper`, `--width/--height`, `--portrait`)
- Hexagon size = diameter of the **inscribed circle** (flat-to-flat), default 40 mm
- Gap between hexagons: default 1 mm
- Images are taken from `input/`, cropped to fill each hexagon, and written to `output/` as `page_001.png`, `page_002.png`, … (as many pages as needed)

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

(Optional HEIC support: `.venv/bin/pip install pillow-heif`)

## Usage

Put images in `input/`, then:

```bash
.venv/bin/python -m hexcollage
```

Options:

```bash
.venv/bin/python -m hexcollage --hex-size 30 --gap 1 --paper A3 --dpi 300
.venv/bin/python -m hexcollage --flat-top --margin 10 --background black
.venv/bin/python -m hexcollage --fill   # repeat images so the last page is full too
```

| Option | Default | Meaning |
|---|---|---|
| `--paper` | `A4` | A3, A4, A5, A6, Letter, Legal |
| `--width` / `--height` | – | custom paper in mm |
| `--portrait` | off | landscape by default |
| `--hex-size` | `40` | inscribed circle diameter, mm |
| `--gap` | `1` | gap between hexagons, mm |
| `--margin` | `5` | page margin, mm |
| `--dpi` | `300` | output resolution |
| `--flat-top` | off | flat-top instead of pointy-top hexagons |
| `--background` | `white` | page colour |
| `--fill` | off | cycle images to fill every hexagon |

The `input/` and `output/` folders are kept in git (via `.gitkeep`), their contents are ignored.

## License

MIT
