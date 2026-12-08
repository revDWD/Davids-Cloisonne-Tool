cd /tmp/claude-0/s/847422254891/scratchpad/dct/bench_seg
for k in slimsam sam2tiny sam2large samh; do rm -f out/res_$k.jsonl; ../venv/bin/python -I scripts/run_sam.py $k > logs_$k.txt 2>&1; done
