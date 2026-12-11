#!/bin/bash
# usage: run_all.sh [--force]   runs every manifest id that has a subject drawing; skips finished plates unless --force.
# Plates go to ../<id>/ (plates/nouveau/<id>/). One failure never stops the batch (auto.py writes status pipeline_failed).
HERE=$(cd "$(dirname "$0")" && pwd)
D=/tmp/claude-0/s/847422254891/scratchpad/dct
export OMP_NUM_THREADS=2
FORCE=""; [ "$1" == "--force" ] && FORCE="--force"
IDS=$($D/venv/bin/python -I - <<'PY'
import json, os
D = '/tmp/claude-0/s/847422254891/scratchpad/dct/phase4'
mf = D + '/testset/manifest.json'
ids = [e['id'] for e in json.load(open(mf))] if os.path.exists(mf) else []
for i in ids:
    if os.path.exists(f'{D}/subjects/{i}/nouveau.json'):
        print(i)
PY
)
N=0
for id in $IDS; do
  N=$((N+1))
  timeout 600 $D/venv/bin/python -I $HERE/auto.py $id $FORCE 2>&1 | tail -1 || echo "$id: crashed (timeout or kill)"
  # a crash outside auto.py's own handling still must not leave a plate without plate.json
  if [ ! -f $HERE/../$id/plate.json ]; then
    mkdir -p $HERE/../$id; echo "{\"id\":\"$id\",\"style\":\"nouveau\",\"status\":\"pipeline_failed\",\"reason\":\"process crashed or timed out\"}" > $HERE/../$id/plate.json
  fi
done
echo "run_all: $N ids with a subject drawing processed"
