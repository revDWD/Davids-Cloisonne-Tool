# DCT gallery infrastructure

Everything here lives under `dct/gallery/` (scratchpad). The repo is not modified. Nominal piece: 300 x 300 mm.

## Layout
- `candidates/` canonical-image candidates (SD 1.5 + LCM-LoRA, OpenRAIL-M), `contact_sheet.png`, `candidates.json`; script `gen_candidates.py`.
- `render/run.mjs` harness extension (copy of `dct/harness/run.mjs`; original untouched). Extra flags/outputs vs the original:
  `--level <mm>` (detail; cells < level^2 mm2 merged) and `--size WxH` (mm) already existed; new outputs per image:
  - `<name>_labels.png` label map at working resolution, 24-bit: `id = R + 256*G + 65536*B`, 0 = wire/unassigned pixel; ids are merged-cell ids (1..N) after the `--level` merge.
  - `<name>_wires.json` `{window_mm, label_px, mm_per_px, cells:[{id, area_mm2, centroid_mm, base_ids}], wires:[{id, length_mm, points_mm}] (chained polylines),
    walls:[{id, closed, free, points_mm}] (every wire segment, what the renderer draws)}`.
  - plus the usual `<name>.json` stats, `_preview.png`, `_ink.png`. (`node_modules` is a symlink to `dct/harness/node_modules`.)
- `render/render_cloisonne.py` the realistic renderer (numpy/opencv/PIL/scipy, run with the venv).

## Usage
```
cd /tmp/claude-0/s/847422254891/scratchpad/dct/gallery
(cd render && npx tsx run.mjs --ink INK.png --size 300x300 --level 1.5 --name NAME --out OUTDIR)
../venv/bin/python -I render/render_cloisonne.py --harness OUTDIR/NAME --source SOURCE.png --out PREFIX \
    [--mode sample|palette] [--jars 10] [--palette minimal|japanese|nouveau] [--overrides plan.json] \
    [--wire-mm 0.8] [--no-border] [--px 1600] [--seed 1] [--crop-source x0,y0,x1,y1]
```
Outputs: `PREFIX_preview.png` (render + stats card with jar swatches and area share), `PREFIX_render.png` (no card), `PREFIX_wire.png` (gold on cream line drawing),
`PREFIX_plan.json` (stats, jar palette, per-cell colours).
- `sample`: per-cell median source colour -> area-weighted k-means (Lab) to N jars; each jar is the weighted mean of its member colours.
- `palette`: each cell takes the nearest (Lab) colour of the named palette to its sampled source colour. Palettes are in `PALETTES` at the top of the script; add your own there.
- `--overrides` (combinable with either mode): `{"cells": {"12": "#aabbcc"}, "layers": [{"mask": "m.png", "color": "#223355", "min_cover": 0.5, "invert": false}]}`.
  A layer mask is any grayscale PNG (>127 = in layer) stretched to the window; a cell joins the layer if at least `min_cover` of its pixels are inside. Later layers win. Use this for "all background cells one colour".
- Sand grain, per-cell batch variation, wire highlight/shadow and a border wire are cosmetic; the stats (wire length includes the border) are information only.
  `--crop-source` is for when the harness window covers only part of the source picture (source is otherwise stretched to the window).

## End-to-end example (heron_reeds, plain-threshold ink from `dct/baseline/`)
```
(cd render && npx tsx run.mjs --ink ../../baseline/ill_heron_reeds_ink.png --size 300x300 --level 1.5 --name heron --out example)
../venv/bin/python -I render/render_cloisonne.py --harness render/example/heron --source ../testset/ill_heron_reeds.png --out render/example/heron_nouveau --mode palette --palette nouveau
```
Result: `render/example/heron_nouveau_preview.png` (also `heron_japanese_*`; `*_wire.png` is the line drawing). The plain-threshold ink gives a cluttered pattern (324 cells, ~17 m wire); that is the baseline the gallery pipeline replaces.

## Canon layer contract
Built by `canon_subject.py` (SlimSAM masks) then `canon_layers.py` (cleanup, lines, scene layers). One directory per chosen image; **all style programs must use these masks unchanged** so differences come from composition.
`canon/heron_s7/` (from `heron_flat_s7`, primary), `canon/heron_paint_s5/`, `canon/fox_s6/` (from `fox_flat_s6`).

Every layer is a binary PNG (255 = in layer, 0 = out) at **source resolution** (512x640 herons, 512x512 fox), same pixel grid as `source.png`. Piece = 300 x 300 mm; `meta.json: mm_per_px_long_side_300mm` gives mm per px when the long side is fitted to 300 mm (0.469). The harness stretches an ink to the `--size` window, so keep the aspect when choosing a window (e.g. 240x300).
Files per directory:
- `source.png` full image, no crop. `meta.json` {id, source_candidate, faces "left|right", piece_mm, image_px, mm_per_px_long_side_300mm, maker_inputs {model, subject_box_px, positive_points_px, negative_points_px, multimask_index_chosen, iou_scores, cleanup, scene_layers}, lines, layers}. `_prompts.json` raw SlimSAM prompts.
- `layers/subject.png` SlimSAM box + 3 points, then close r1, fill holes, drop specks < 40 px. Includes beak (both mandibles), both legs (herons) / tail, ears, legs (fox).
- `layers/subject_lines.png` strong interior lines (1-px skeleton, PiDiNet + TEED max-fused, hysteresis 0.5/0.85, components >= 8 mm long, mean response >= 0.6); `subject_lines_all.png` unfiltered (response > 0.30, specks < 6 px dropped). Both exclude a 3 px band along the silhouette. Dilate before use.
- `layers/legs.png` (herons only) leg pixels: subject parts narrower than 11 px (~5 mm; the legs are 8-10 px ~ 4 mm, finer than the 3 mm asked is not resolvable at 512 px), in the lower 45% of the subject, dilated 10 px within the subject to bridge knees. `thin_parts.png` all sub-11 px parts of the subject (any image), unrestricted.
- Scene layers, **mutually disjoint and covering the non-subject area**: `sky.png`, plus per image: heron_s7 `water.png`, `reeds.png`; heron_paint_s5 `vegetation.png` (dark grass blades), `ground.png` (the grass bed gaps); fox_s6 `hills.png`, `ground.png` (meadow), `vegetation.png` (the two tree trunks). Made by HSV/row rules and nearest-label fill (cleaner than SAM on flat art).
- `layers/horizon.json` {y_norm (0 top .. 1 bottom), kind}: s7 water line 0.886 (kind water); paint_s5 grass top 0.75 (ground); fox meadow top 0.785 (ground).
- `layers/supporting.json` list of {name, layer, box_px [x0,y0,x1,y1]}.
- `layers_overlay.png` all layers coloured over the source (subject red, legs yellow, lines white/orange).
Known weaknesses: s7 `legs.png` also grabs the tail-feather tips; paint_s5 `legs.png` has gaps at the knees, its legs vanish into the grass at the bottom, and `ground.png` is small and meaningless (the grass is one dense band, use `vegetation`); fox has no `legs.png` (use `thin_parts.png`), its far (grey) ear tip is only partly in the mask and it has few interior lines; s7 `sky.png` includes the textured paper-like noise, so treat it as one flat region.
