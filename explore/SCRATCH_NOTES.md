# DCT shared research infrastructure

Root: `/tmp/claude-0/s/847422254891/scratchpad/dct` (scratchpad: may be cleared on reboot/cleanup).

## Environment
```
cd /tmp/claude-0/s/847422254891/scratchpad/dct
export HF_HOME=$PWD/hf_cache HF_HUB_DISABLE_XET=1      # BOTH are needed (see below)
./venv/bin/python -I yourscript.py
```
Versions (python 3.13.18, CPU box 4 cores): torch 2.15.0 (**PyPI build `+cu132`, runs on CPU**), torchvision 0.29.2,
transformers 5.26.0, diffusers 0.43.0, accelerate 1.16.0, opencv-python-headless 5.1.0.95, scikit-image 0.26.0,
scipy 1.18.1, pillow 13.0.0, numpy 2.5.5, huggingface_hub 2.6.0, onnxruntime 1.32.0, timm 1.0.31, einops 0.8.2
(also safetensors 0.8.0, tokenizers 0.23.3). Full list: `versions.txt`.

Network gotchas:
- `download.pytorch.org/whl/cpu` index is reachable but its wheel host `download-r2.pytorch.org` is blocked (403), so the CPU wheel
  could not be used; torch came from PyPI (CUDA build, 5.8 GB venv, unused GPU libs). It works on CPU.
- `huggingface_hub` downloads **hang at 0 bytes with hf-xet**; set `HF_HUB_DISABLE_XET=1`. Use `variant="fp16"` to halve downloads
  (load with `torch_dtype=torch.float32`).
- Cached models: `stabilityai/sd-turbo` (fp16 files) in `hf_cache`.

## Test set (`testset/`)
15 original images; `manifest.json` (id, class, file, how made, prompt, seed, model, steps, seconds, generator licence), `contact_sheet.png`.
Classes: 5 illustration, 3 photograph, 3 hand_drawing (T2I line art + OpenCV phone-scan simulation), 2 svg_art, 2 logo (SVG in `testset/svg/` + PNG).
T2I: `stabilityai/sd-turbo`, 2 steps, guidance 0, 512x512, fp32 CPU: ~10-13 s/img once warm (up to ~30 s when the CPU was busy); model load ~16 s.
Licence: Stability AI research artifact (model card has no SPDX tag; commercial use needs stability.ai/license) - internal research only, never ship outputs/model.
Scripts: `gen_testset.py` (T2I into `testset/raw/`), `finalize.py` (scan effects, manifest, sheet), `harness/render_svg.mjs`.

## Harness (`harness/run.mjs`)
Imports the repo engine by path (`/home/user/pokecloisonne_v2/web/src`, override with `PC_REPO`; repo is not modified). Mirrors the app default path:
`inkFromRGBA` (gray -> blur -> Otsu; baseline only) -> `interpretOutline(ink, {})` (default detail level `design.default_level`, bend-aware smoothing,
styled pass off) -> `replay` with no ops -> `cellGroups`/`chainWires`. Ink is resampled (area average) to a long side of `--max-px` (default 2000)
with `mm_per_px = long_side_mm / px`; the app's own scale is 20 px/mm on a 47x36 mm window, so at 305 mm 2000 px = 6.6 px/mm (coarser; use `--max-px 3000` for finer).
Caveat: engine mm constants (min cell 3 mm2 etc.) are absolute in mm, designed for the small card; at 305 mm they are still meaningful in mm.

Example (ink mask: black ink on white, any size):
```
cd harness
npx tsx run.mjs --ink my_ink.png --size 305x305 --out ../out/mine          # or --size 305 (height from aspect)
npx tsx run.mjs --image ../testset/ill_owl_branch.png --size 305 --out ../baseline   # no-model baseline (app threshold ingest)
npx tsx run.mjs --manifest ../testset/manifest.json --size 305 --out ../baseline     # baseline for the whole test set (~75 s)
```
Optional `--level <mm>` sets the detail slider (cells < level^2 mm2 merged; default = app default 0.632).
Outputs per image in `--out`: `<name>.json` stats (ink_px, mm_per_px, stroke_px, base_cells, cells, wires, wire_walls, total_wire_length_mm,
smallest_cell_mm2, median_cell_mm2, cells_under_3mm2, level, run_ms, ingest_warnings), `<name>_preview.png` (1600 px; filled cells + wires),
`<name>.svg`, `<name>_ink.png`. Errors (e.g. no enclosed areas) are written as JSON `{error}`.

## Baselines (`baseline/`, 305 mm wide, 2000 px) - plain threshold, expect garbage on colour art
cells/wire mm: fox 571/15231, heron 366/16486, iris 318/16406, lake 110/9766, owl 721/16529, deer 600/11560, waterfall 664/14259,
meadow 487/12687, hand_heron 183/12077, hand_oak 219/6772, hand_fox 99/8409, leaf_branch 12/1264, waves 8/945, tree_logo 5/2071, leaf_logo 2/807.
Runtime 0.6-8 s each.
