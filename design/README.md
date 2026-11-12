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
python3 design/generate.py assets/brand   # taihei-framework-crest.svg, -on-dark.svg, favicon.svg
design/render-icons.sh                    # favicon.ico, apple-touch-icon.png, avatar.png
```

`render-icons.sh` needs Inkscape and ImageMagick 7 and runs from any directory. Like the rest of
this site's design, the crest belongs to Innovenso BV (see `/legal/`).
