#!/bin/sh
set -eu

if [ "$#" -ne 2 ]; then
  echo 'Usage: render.sh LETTER|transparent-glyph.png output.png' >&2
  exit 2
fi

assets=$(cd "$(dirname "$0")/../assets" && pwd)
case "$2" in
  *.png) ;;
  *) echo 'Choose a .png output file.' >&2; exit 2 ;;
esac
set -C
case "$1" in
  A|B|M|V|S|T) cat "$assets/$1.png" > "$2" ;;
  *)
    [ -f "$1" ] || { echo 'Supply an existing transparent glyph PNG for this letter.' >&2; exit 2; }
    temp=$(mktemp)
    trap 'unlink "$temp"' EXIT
    magick "$assets/grid.png" "(" "$1" -trim +repage -resize 800x580 -channel RGB -evaluate set 100% +channel ")" -gravity center -composite "png:$temp"
    cat "$temp" > "$2" ;;
esac
