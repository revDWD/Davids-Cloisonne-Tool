cd /tmp/claude-0/s/847422254891/scratchpad/dct/bench_seg
for n in c_fox_forest_ill c_owl_forest_ill c_squirrel_forest_photo c_kingfisher_reeds_ill; do
../venv/bin/python -I scripts/pipeline.py $n grabcut:masks/nomodel/grabcut_box__$n.png slimsam:masks/slimsam/box__$n.png birefnet:masks/birefnet/auto_salient__$n.png samh:masks/samh/box__$n.png gsam:masks/samh/text_dinotiny__$n.png
done
echo finished
