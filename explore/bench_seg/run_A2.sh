cd /tmp/claude-0/s/847422254891/scratchpad/dct/bench_seg
for k in nomodel depth birefnet; do ../venv/bin/python -I scripts/run_other.py $k > logs_$k.txt 2>&1; done
for k in dinotiny dinobase; do ../venv/bin/python -I scripts/detect.py $k > logs_$k.txt 2>&1; done
