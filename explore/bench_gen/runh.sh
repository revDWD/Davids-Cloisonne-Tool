#!/bin/bash
# usage: runh.sh pattern-glob  (runs harness on ink files)
cd /tmp/claude-0/s/847422254891/scratchpad/dct/harness
for f in /tmp/claude-0/s/847422254891/scratchpad/dct/bench_gen/ink/$1.png; do
  b=$(basename $f .png); [ -f ../bench_gen/out/$b.json ] && continue
  npx tsx run.mjs --ink $f --size 305 --out ../bench_gen/out --name $b >/dev/null 2>&1 || echo fail $b
done
