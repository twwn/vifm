#!/bin/sh
# mkfiles.sh: test files in $FILES, $GIFS and $BIG (needs ImageMagick 7; the
# plasma images are seeded, so their pixels are the same on every run)
. "$(dirname "$0")/env.sh"
mkdir -p "$FILES" "$GIFS" "$BIG" || exit 1
cd "$FILES" || exit 1
magick -size 1600x900 gradient:red-blue a.jpg
magick -seed 1 -size 1200x800 plasma:fractal b.png
magick -seed 2 -size 3000x2000 plasma:fractal big.png
magick -size 600x900 gradient:green-yellow c.png
echo text > t.txt
cp a.jpg "$GIFS"/
cd "$GIFS" || exit 1
magick -size 600x400 -delay 10 xc:red xc:orange xc:yellow xc:green xc:cyan \
	xc:blue xc:purple xc:magenta xc:white xc:gray -loop 0 anim.gif
# 50000 empty files for the dialogs-big scenario (best on tmpfs)
cd "$BIG" && seq -f 'f%05g' 1 50000 | xargs touch
ls -l "$FILES" "$GIFS"
