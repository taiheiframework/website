#!/usr/bin/env bash
# Makes the raster icons in assets/brand from the SVGs that design/generate.py writes.
# Needs Inkscape and ImageMagick 7.
set -euo pipefail
cd "$(dirname "$0")/.."
brand=assets/brand
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

# png <svg> <png> <size>; Inkscape's chatter goes to a log that is shown only when it fails
png() {
  inkscape "$1" --export-type=png --export-filename="$2" -w "$3" -h "$3" >/dev/null 2>"$tmp/inkscape.log" \
    || { cat "$tmp/inkscape.log" >&2; exit 1; }
}

# favicon-16.png, favicon-32.png and favicon.ico (16, 32 and 48 px): the favicon in its light
# colours, transparent
for s in 16 32 48; do
  png "$brand/favicon-16.svg" "$tmp/favicon-$s.png" "$s"
done
magick "$tmp/favicon-16.png" -depth 8 -strip "$brand/favicon-16.png"
magick "$tmp/favicon-32.png" -depth 8 -strip "$brand/favicon-32.png"
magick "$tmp/favicon-16.png" "$tmp/favicon-32.png" "$tmp/favicon-48.png" "$brand/favicon.ico"

# taihei-framework-crest-1024.png: the crest on light, transparent
png "$brand/taihei-framework-crest.svg" "$tmp/crest-1024.png" 1024
magick "$tmp/crest-1024.png" -depth 8 -strip "$brand/taihei-framework-crest-1024.png"

# apple-touch-icon.png (180 px) and avatar.png (512 px): the crest at three quarters of a cream
# square, from their SVGs
png "$brand/apple-touch-icon.svg" "$tmp/apple-touch-icon.png" 180
magick "$tmp/apple-touch-icon.png" -depth 8 -strip "$brand/apple-touch-icon.png"
png "$brand/avatar.svg" "$tmp/avatar.png" 512
magick "$tmp/avatar.png" -depth 8 -strip "$brand/avatar.png"
