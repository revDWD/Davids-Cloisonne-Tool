#!/bin/bash
# usage: run.sh <id> [variant]  -> compose, harness, render. Output in out/<id>[_v<variant>]/
set -e
D=/tmp/claude-0/s/847422254891/scratchpad/dct; S=$D/phase3/style_minimalist; PY=$D/venv/bin/python
ID=$1; V=${2:-1}; N=$ID; [ "$V" != "1" ] && N=${ID}_v$V
cd $S && $PY -I compose.py $ID $V
O=$S/out/$N
(cd $D/gallery/render && npx tsx run.mjs --ink $O/plate_ink.png --size 300x300 --level 1.0 --name plate --out $O/h >/dev/null)
$PY -I $D/gallery/render/render_cloisonne.py --harness $O/h/plate --source $D/phase3/scenes/$ID/source.png --out $O/r --mode palette --palette minimal --overrides $O/_plan.json --px 1600 >/dev/null
cp $O/r_render.png $O/plate_render.png; cp $O/r_wire.png $O/plate_wire.png
$PY -I $S/stats.py $N
