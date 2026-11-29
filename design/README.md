# design

Where the crest in `assets/brand/` comes from.

The crest is three interlocking circles and a teal dot inside an open, brushed ensō. The ensō is
not drawn by hand and not traced from any image: `generate.py` computes it from a centreline, a
width profile (a landing at the upper right where the ink pools into a round bulb that flows into
the full width, then a steady release as the ink runs out) and a dry tail of bristle bands that
open up and run out one by one. Seeded noise keeps the edges alive and makes the output the same
on every run.

To change the crest, edit the parameters in `generate.py` (`CREST`, and `FAVICON` for the
simplified favicon), then run from the repository root:

```sh
python3 design/generate.py assets/brand   # the SVGs
design/render-icons.sh                    # the rasters, from those SVGs
```

They write these files to `assets/brand/`:

| File | What it is |
|---|---|
| `taihei-framework-crest.svg` | the crest on light: dark ink, teal dot |
| `taihei-framework-crest-on-dark.svg` | the crest on dark: cream ink, light teal dot |
| `taihei-framework-crest-mono.svg` | the crest in one colour, the dark ink |
| `taihei-framework-crest-1024.png` | the crest on light, 1024 px, transparent |
| `favicon.svg` | the simplified favicon, following the light or dark colour scheme |
| `favicon-16.svg` | the favicon in its light colours, 16 px |
| `favicon-16.png`, `favicon-32.png` | the same, 16 and 32 px, transparent |
| `favicon.ico` | the same at 16, 32 and 48 px |
| `apple-touch-icon.svg`, `.png` | the crest at three quarters of a cream square, 180 px |
| `avatar.svg`, `.png` | the same, 512 px |

The site serves the crest on light and on dark, `favicon.svg`, `favicon.ico`,
`apple-touch-icon.png` and `avatar.png`; `hugo.toml` keeps the other variants out of the build.
They are there for the organisation's community repository, which copies `assets/brand/` as it is.

`render-icons.sh` needs Inkscape and ImageMagick 7 and runs from any directory. Like the rest of
this site's design, the crest and every file generated from it belong to Innovenso BV (see
`/legal/`).
