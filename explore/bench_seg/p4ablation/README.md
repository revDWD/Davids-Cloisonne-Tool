# DCT23 Workstream 1 — segmentation-ablation runner

Reusable code for the Workstream 1 diagnostic in `docs/DCT_SEGMENTATION_ABLATION.md` / DCT23
(`docs/DECISIONS.md`): does swapping the subject-segmentation step for the 24 ids phase4 marked
as failed recover any of them, judged only by blind human review (no self-scoring)?

This directory holds the runner. It does not hold images, model weights, or any derived raster
output — those live under `scratch/session-external/` (gitignored) per repo rule (AGENTS.md
section 3, "No generated or third-party images in this repository").

## What it does

For each phase4 testset id that has a locally-fetched source picture (`scratch/session-external/
images/<id>/source.png`) and its committed `explore/phase4/testset/<id>/maker.json` prompt, runs
one of three interchangeable segmentation arms on the *same* box/click prompt, converts the
resulting mask to "ink" with the dilate/erode + Otsu-threshold-interior formula from
`docs/research/dct_bench_segmentation.md` section 6, and feeds that ink PNG through the shared
product engine (`explore/harness/run.mjs`) to get real cell/wire statistics — the same code path
the product itself uses, not a bench-only approximation.

Arms (`common.ARMS`):
- `slimsam` — SlimSAM (`nielsr/slimsam-77-uniform`), the model phase4 already uses. This is the
  control arm and reproduces Phase 4's box, box+core and box+body candidate search.
- `sam2_large` — SAM 2.1 Large (`facebook/sam2.1-hiera-large`), a bigger box/click-prompted model.
- `birefnet` — BiRefNet (`ZhengPeng7/BiRefNet_lite`), a no-prompt salient-object model (box/clicks
  are recorded but not given to the model — this arm tests whether prompting itself is the
  limiting factor).

SlimSAM and SAM 2.1 Large receive the same three prompt variants (box, box+core and box+body) and
use the same candidate score and component tie-break ported from
`explore/phase4/stage_mammals/seg.py`. BiRefNet is a no-prompt arm by design; the same maker prompt
is still recorded for the paired review.

## Scope note: "71 images x 3 styles"

The downstream engine (`web/src/engine/`) is style-agnostic — Minimalist / Japanese-inspired / Art
Nouveau composition is not implemented there yet (see AGENTS.md "Not built"). So this runner
produces **one** engine run per (id, arm), not three per-style runs; `results.json`'s
`note_styles` field says this explicitly rather than fabricating a x3 multiplier. If/when style
composition lands in `web/`, the harness call in `harness_bridge.py` is the only place that would
need a per-style loop.

## Files

| File | Purpose |
|---|---|
| `common.py` | Paths, env setup (`HF_HOME`/offline flags — must be set before any `transformers` import), `ARMS` list, manifest/maker loading, `availability()` |
| `arms.py` | The three segmentation arms behind one `segment(arm_name, image_rgb, box, clicks) -> (mask, info)` API |
| `ink.py` | `ink_from_mask()` / `write_ink_png()` — mask to ink PNG, aspect-ratio-correct (see "Deviation" below) |
| `harness_bridge.py` | Subprocess bridge to `explore/harness/run.mjs`; builds the Windows-safe `file://` `PC_REPO` URL; never raises, returns `(stats_or_None, error_or_None)` |
| `run.py` | CLI orchestrator: `python run.py --ids {all,available,failed24,id1,id2,...} --arms slimsam,sam2_large,birefnet [--out DIR]`. Writes `results.json` + `results.csv` |
| `review_sheets.py` | Blind paired-comparison sheet generator from `results.json`: side-by-side A/B preview images (left/right randomized, seeded), blank `scoring_template.csv`, and a separate `KEY_SEALED.csv` reviewers should not see before scoring. Computes no verdict. |
| `smoke_test.py` | Runs every arm on a synthetic image (always available) and, if present, one real locally-fetched id; prints PASS/FAIL per arm/case and exits non-zero on any failure |
| `fetch_hf.py`, `fetch_met.py`, `fetch_hf2.py`, `fetch_generated.py` | Prior-session image-fetch helpers (committed earlier; non-image code) |
| `manifest_dump.txt` | Prior-session provenance notes for fetched images (text only, no images) |

## Deviation from the original bench_seg formula

`explore/bench_seg/scripts/pipeline.py`'s ink formula forced every image to a square 2000x2000
canvas. phase4 testset images are not square (e.g. 1600x900) and `maker.json` box/click
coordinates are recorded in native source-pixel space, so a forced square resize would misalign
prompts and distort geometry. `ink.py` keeps the native aspect ratio and scales stroke width
proportionally to the long side (`stroke = max(3, round(12 * long_side / 2000))`) instead.

## Usage

```powershell
$env:HF_HOME = "<repo>\scratch\session-external\hf_cache"
$env:HF_HUB_OFFLINE = "1"
.\explore\bench_seg\venv\Scripts\python.exe explore\bench_seg\p4ablation\smoke_test.py
.\explore\bench_seg\venv\Scripts\python.exe explore\bench_seg\p4ablation\run.py --ids available --arms slimsam,sam2_large,birefnet
.\explore\bench_seg\venv\Scripts\python.exe explore\bench_seg\p4ablation\review_sheets.py --out scratch\session-external\p4ablation\full_run
```

`--ids all` will attempt all 71 manifest ids and report `missing_source` for any id without a
locally-fetched picture, rather than skipping it silently or fabricating a result.

## Known blockers (inherited from the prior handoff, unchanged by this session)

Of all 71 ids, 60 currently have a local source picture. The 8 genuine provenance blockers are
`branches_flat`, `trees_flat`, `flowers_flat`, `leaves_flat`, `leopard_painting`,
`squirrel_photo`, `heron_flat` and `fox_flat`. Three late-shard iNaturalist ids are reproducible
but not yet fetched (`deer_photo_2`, `elk_photo`, `hawk_photo`). They report as `missing_source`
in `results.json`/`.csv`, never silently dropped.

## Timing (measured, CPU only, this session)

Per (id, arm), including model load on first use per process: timing remains provisional after
adding Phase 4's three-prompt candidate search. A full `--ids available` run currently means
60 ids x 3 arms = 180 engine calls; the precise wall time is written into each result. Budget
accordingly, or shard by `--ids id1,id2,...`.

