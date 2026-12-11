#!/bin/bash
# Run the automatic Japanese-inspired composer for every manifest id that has a subject drawing.
# Skips finished plates (plate.json status ok) unless FORCE=1. JOBS=2 by default (4 CPUs are shared). Never aborts the batch.
export OMP_NUM_THREADS=2
S=/tmp/claude-0/s/847422254891/scratchpad/dct; HERE=$(cd "$(dirname "$0")" && pwd)
IDS=$($S/venv/bin/python -I - <<'PY'
import json, os
S = "/tmp/claude-0/s/847422254891/scratchpad/dct/phase4/"
mp = S + "testset/manifest.json"
ids = [e["id"] for e in json.load(open(mp))] if os.path.exists(mp) else []
alias = {"leopard_painting": "leopard", "squirrel_photo": "squirrel", "heron_flat": "heron", "fox_flat": "fox"}
P3 = "/tmp/claude-0/s/847422254891/scratchpad/dct/phase3/p2b_face/out/"
if not ids: ids = list(alias.values())           # until the test set exists: the four phase-3 pictures
print(" ".join(i for i in ids if os.path.exists(S + f"subjects/{i}/japanese.json") or os.path.exists(P3 + f"{alias.get(i, i)}_japanese.json")))
PY
)
ARGS=""; [ "$FORCE" = "1" ] && ARGS="--force"
echo "$IDS" | tr ' ' '\n' | grep -v '^$' | xargs -P ${JOBS:-2} -I{} sh -c "$S/venv/bin/python -I $HERE/auto.py {} $ARGS 2>&1 | cut -c1-220 || echo {} crashed"
