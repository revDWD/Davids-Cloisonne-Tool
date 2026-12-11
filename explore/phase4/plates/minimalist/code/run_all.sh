#!/bin/bash
# usage: run_all.sh [--force] [id ...]   (WORKERS=2 by default; 4 CPUs are shared)
# Runs every manifest id that has a subject drawing; finished plates (plate.json status ok) are skipped unless --force.
# A failing id writes plate.json with status pipeline_failed and never stops the batch.
D=/tmp/claude-0/s/847422254891/scratchpad/dct; H=$D/phase4/plates/minimalist/code; PY=$D/venv/bin/python
export OMP_NUM_THREADS=2 HF_HOME=$D/hf_cache
FORCE=""; IDS=()
for a in "$@"; do if [ "$a" == "--force" ]; then FORCE="--force"; else IDS+=("$a"); fi; done
[ ${#IDS[@]} -eq 0 ] && mapfile -t IDS < <($PY -I $H/list_ids.py)
printf '%s\n' "${IDS[@]}" | xargs -P ${WORKERS:-2} -I{} sh -c "$PY -I $H/auto.py {} $FORCE || echo '{} crashed (see plate.json)'"
