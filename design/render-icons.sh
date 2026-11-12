#!/usr/bin/env bash
# Makes the raster icons in assets/brand from the SVGs that design/generate.py writes.
# Needs Inkscape and ImageMagick 7.
set -euo pipefail
cd "$(dirname "$0")/.."
brand=assets/brand
cream='#F4E9D7'
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

# png <svg> <png> <size>; Inkscape's chatter goes to a log that is shown only when it fails
png() {
  inkscape "$1" --export-type=png --export-filename="$2" -w "$3" -h "$3" >/dev/null 2>"$tmp/inkscape.log" \
    || { cat "$tmp/inkscape.log" >&2; exit 1; }
}

# favicon.ico: the favicon in its light colours at 16, 32 and 48 px, transparent
sed 's/class="ink"/fill="#251A06"/; s/class="dot"/fill="#08888C"/' "$brand/favicon.svg" > "$tmp/favicon-light.svg"
for s in 16 32 48; do
  png "$tmp/favicon-light.svg" "$tmp/favicon-$s.png" "$s"
done
magick "$tmp/favicon-16.png" "$tmp/favicon-32.png" "$tmp/favicon-48.png" "$brand/favicon.ico"

# apple-touch-icon.png (180 px) and avatar.png (512 px): the crest at three quarters of the
# square, on cream
png "$brand/taihei-framework-crest.svg" "$tmp/crest-136.png" 136
magick -size 180x180 "xc:$cream" "$tmp/crest-136.png" -gravity center -composite -depth 8 -strip "$brand/apple-touch-icon.png"
png "$brand/taihei-framework-crest.svg" "$tmp/crest-384.png" 384
magick -size 512x512 "xc:$cream" "$tmp/crest-384.png" -gravity center -composite -depth 8 -strip "$brand/avatar.png"
