#!/bin/bash
# usage: run_gallery.sh <canon_id> <variants comma list>   (maker json at gallery/minimalist/<canon_id>_maker.json)
set -e; G=/tmp/claude-0/s/847422254891/scratchpad/dct/gallery; ID=$1; ONLY=${2:-M1,M2,M3,M4}; O=$G/minimalist/$ID; PY=$G/../venv/bin/python
export HF_HOME=$G/../hf_cache HF_HUB_DISABLE_XET=1
$PY -I $G/minimalist/minimalist2.py --canon $G/canon/$ID --maker $G/minimalist/${ID}_maker.json --out $O --only $ONLY | cut -c1-200
for k in ${ONLY//,/ }; do
 (cd $G/render && npx tsx run.mjs --ink $O/$k.png --size 300x300 --level 1.0 --name $k --out $O/h_$k >/dev/null)
 $PY -I $G/render/render_cloisonne.py --harness $O/h_$k/$k --source $G/canon/$ID/source.png --out $O/${k} --mode palette --palette minimal --overrides $O/${k}_plan.json >/dev/null
done
