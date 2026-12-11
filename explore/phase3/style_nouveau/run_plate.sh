#!/bin/bash
# usage: run_plate.sh <id> [jars]
ID=$1; J=${2:-10}; SUB=${3:-}
D=/tmp/claude-0/s/847422254891/scratchpad/dct
OUT=$D/phase3/style_nouveau/out/$ID${SUB:+/$SUB}
mkdir -p $OUT/h
(cd $D/gallery/render && npx tsx run.mjs --ink $OUT/plate_ink.png --size 300x300 --level 1.5 --name plate --out $OUT/h > $OUT/h/log.txt 2>&1)
$D/venv/bin/python -I $D/gallery/render/render_cloisonne.py --harness $OUT/h/plate --source $OUT/plate_cmap.png --out $OUT/r --mode sample --jars $J --px 1600 > $OUT/r_log.txt 2>&1
cp $OUT/r_render.png $OUT/plate_render.png; cp $OUT/r_wire.png $OUT/plate_wire.png
tail -3 $OUT/h/log.txt
cat $OUT/h/plate.json | head -c 700
