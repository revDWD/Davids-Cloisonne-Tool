#!/bin/bash
# usage: go.sh name letters
cd /tmp/claude-0/s/847422254891/scratchpad/dct/style_nouveau
../venv/bin/python -I -c "import sys; sys.path.insert(0,'.'); sys.argv=['x','$1','$2']; exec(open('run_one.py').read())" 2>&1 | tail -15
cd ../harness
for k in $(echo $2 | grep -o .); do (echo -n "$1 $k: "; timeout 300 npx tsx run.mjs --ink ../style_nouveau/ink/$1_$k.png --size 305 --out ../style_nouveau/out/$1_$k 2>&1 | tail -2); done
