#!/bin/bash
# Runs all four tools over the plates that exist. Idempotent (overwrites its outputs).
# Usage: run_measure.sh [--phase3] [--rerun]    (--phase3: validation on phase 3, outputs in eval/tools/validation/)
cd "$(dirname "$0")" || exit 1
export OMP_NUM_THREADS=2 HF_HUB_DISABLE_XET=1 HF_HOME=/tmp/claude-0/s/847422254891/scratchpad/dct/hf_cache
PY="/tmp/claude-0/s/847422254891/scratchpad/dct/venv/bin/python -I"
$PY build.py "$@" && $PY recog.py "$@" && $PY distinct.py "$@" && $PY sheets.py "$@"
