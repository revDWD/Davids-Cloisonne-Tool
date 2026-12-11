# Measured evaluation tools (phase 4)

Run everything: `./run_measure.sh` (plates under `phase4/plates/<style>/<id>/`, manifest at `testset/manifest.json`).
Validation on phase 3: `./run_measure.sh --phase3` (outputs in `tools/validation/`, ids mapped
leopard->leopard_painting, squirrel->squirrel_photo, heron->heron_flat, fox->fox_flat). Idempotent; ~20 s for 12 plates
on 2 threads. Python: the shared venv with `-I` (scripts add their own folder to the path). Env: OMP_NUM_THREADS=2,
HF_HUB_DISABLE_XET=1, HF_HOME as in the brief.

Outputs: `eval/measured/{recog,build,distinct,distinct_summary}.csv`, `eval/sheets/<id>.jpg`, `eval/sheets/group_<group>.jpg`.

## recog.py: zero-shot recognisability (MEASURED, with a closed vocabulary)
Model: `openai/clip-vit-base-patch16` (pytorch_model.bin, 575 MB in the HF cache). Four templates are ensembled by
averaging normalised text embeddings: "a cloisonné enamel picture of a {x}", "a photo of a {x}",
"an illustration of a {x}", "a flat colour design of a {x}". Softmax at CLIP's logit scale over all labels
(distinct manifest `label` values, plus `category` for landscapes). Columns: rank and prob of the true label,
top-3 labels, plus a group check (probability summed per group animal/bird/plant/landscape; `group_ok`).
Compare each plate with the `source` row of the same id.
Limits: the label set is closed, so a reading as "badger" or "anteater" is invisible unless that label is in
the set (`--phase3 --confusers` shows how adding such labels changes things). Landscape and scene labels
(prairie) soak up probability from plates with background scenery. Plurals ("flowers") read oddly in the
templates. Probability is not calibrated; use rank and the source-versus-plate difference. Sources with
white padding are read as-is. Group labels come from manifest `family`.

## build.py: manufacturability (MEASURED in software; bands ASSUMED)
Reads `plate.json` (all known key spellings: `stats.*`, `harness.*`, flat keys) and, when present,
`h/plate_wires.json` (harness output: cell areas, wire lengths, free walls), which overrides plate.json.
`--rerun` regenerates `h/` from `plate_ink.png` with the gallery harness (300x300 mm, level 1.5) if missing.
Columns: cells, wires, wire_m, smallest_cell_mm2, cells_under_6mm2, pieces_under_10mm (wires shorter than 10 mm),
free_ends (free walls), colours (palette/jar count), band, band_reason, `missing` (fields not found).
Bands, ASSUMED, not bench-tested (also in the file header): fail if any cell < 3 mm2, wires > 300, wire > 16 m,
pieces < 10 mm > 40, or free ends > 12; warn if wires > 120, wire > 8 m, any cell < 6 mm2, pieces < 10 mm > 8, or free ends > 3.
Limits: "pieces under 10 mm" counts harness wires, which may differ from what a builder cuts; free ends are
harness free walls; colours is whatever the style agent wrote.
Phase 3 result: Minimalist pass x3 and warn x1 (squirrel, one cell 5.8 mm2); Japanese warn x4; Nouveau warn x2, fail x2
(leopard 41 short pieces, fox 15 free walls). The bands are crude: the owner's J3a heron (37 wires) would pass here.

## distinct.py: style distinctiveness proxy (MEASURED proxy)
Per picture: mean pairwise cosine of the CLIP image embeddings of its three plates (lower = more different).
Per plate: zero-shot choice among the three styles; `ok_A`/`ok_B` = got its own style. Chance is 0.33.
Set A: short names ("a minimalist flat design", "a Japanese woodblock print", "an Art Nouveau stained glass design",
plus "... picture of {label}"). Set B: descriptive prompts. B was written after seeing phase 3 plates, so it is optimistic
there; report both. Phase 3: A 0.75 overall (minimalist 0.50), B 0.92; mean pairwise cosine 0.85 (all pictures 0.83 to 0.88).
Limits: CLIP sees palette and density more than drawing; high cosine is normal because the subject is shared; the
human judgement is the real test. Needs all three plates for the cosine.

## sheets.py
Per picture 2400 px wide: source, then Minimalist, Japanese, Nouveau at 1180 px each; thin grey footer with id, label,
group, band and key numbers per style. Group sheets: thumbnails, one row per picture (source + three styles).

## Validation against the phase 3 review (REVIEW.md)
Sanity check on the 12 plates (21 labels = brief list plus leopard, squirrel, minus medium words):
- Sources: all four rank 1 (prob 0.95 to 1.0).
- Plates: 10 of 12 rank 1. Agrees with the reviewer on the weakest: Minimalist leopard rank 5 (prob 0.08; top
  prairie, elk, deer; with confusers rank 6, cat above it); the reviewer read bear or anteater. Nouveau heron rank 2
  (0.27, read as eagle), consistent with her "stubby torso, weak head" but she still read heron.
  Nouveau leopard 0.45 (rank 2 once "cat" is added), matching "odd, almost human face".
- Disagrees: Japanese fox rank 1 (0.98); the reviewer read a badger or rodent. "badger" only reaches the top 3
  for the Nouveau fox. So CLIP is lenient on colour and texture cues (orange, white) and misses the reviewer's
  anatomy complaints; use it as a floor (what is not recognised even by CLIP) and do not read high scores as proof.
- Group check: 15 of 16 rows correct (misses are the Minimalist leopard, read as a landscape).
- Style test agrees with the reviewer that the styles are easy to tell apart (Nouveau 12/12 on both sets);
  Minimalist is the one confused, with Japanese.
