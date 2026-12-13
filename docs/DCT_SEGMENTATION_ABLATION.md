# Segmentation ablation (Workstream 1): status and handoff

Owner: Workstream 1. Scope: test whether swapping the segmentation step (current
SlimSAM vs. SAM 2.1 Large vs. BiRefNet) recovers any of the 24/71 phase4 drawings marked
`subj_quality == failed`, using identical maker.json prompts and the shared downstream
engine, per `docs/DCT_DISCOVERY.md`'s suggested follow-up. **Time-boxed and stopped before
any segmentation arm, ink, or build-stat run executed.** This document reports exactly
what is measured, what is still assumed, and what blocks the rest, so the experiment can
be resumed without re-doing the completed parts.

## 1. What this gates

`docs/DCT_DISCOVERY.md` frames the question: do SAM 2.1 Large or BiRefNet recover failed
subject drawings cheaply, before any architecture change? Gate as specified: **>= 6 of 24
recoveries, and no new failures among currently-passing drawings**, judged by blind human
comparison (old vs. new, per arm), never self-scored by an agent.

**Gate status: not evaluable. No arm ran. Pending both (a) running the three arms and (b)
human blind review.** This is reported, not assumed passed or failed.

## 2. What is measured (done, verified this session)

### 2.1 The 24 failed ids (measured, from existing data)
Read directly from `explore/phase4/eval/analysis/merged.csv`, `subj_quality == 'failed'`:

```
bear_photo_2, branches_botanical, branches_flat, deer_painting, deer_photo_2, elk_flat,
elk_vintage, flowers_photo, fox_vintage, hawk_vintage, heron_vintage, illus_owl_nouveau,
illus_songbird_midcentury, ink_heron, ink_landscape, ink_plum, leaves_botanical,
moose_photo, trees_botanical, trees_flat, vintage_cardinal, vintage_goshawk, wolf_vintage,
woodcut_heron
```
24 ids, matching `docs/DCT_DISCOVERY.md`'s count exactly.

### 2.2 Environment (measured: built and smoke-tested this session, CPU-only)
- Python venv at `explore/bench_seg/venv/` (gitignored by the existing root `venv/`
  pattern — verified with `git status`, nothing from it is tracked). Installed: torch
  2.15.0+cpu, torchvision (cpu), transformers 5.27.1, opencv-python-headless, pillow,
  numpy, scipy, huggingface_hub, requests, datasets, einops, kornia, timm.
- Model cache at `scratch/session-external/hf_cache/` (now gitignored via a new `scratch/`
  rule added to the root `.gitignore` this session). Downloaded and **confirmed loadable**
  in this environment:
  - `nielsr/slimsam-77-uniform` (current/"arm A", `SamModel`/`SamProcessor`, ~38 MB)
  - `facebook/sam2.1-hiera-large` ("arm B", `Sam2Model`/`Sam2Processor`, ~857 MB; needs
    torchvision, which is otherwise undocumented as a hard dependency)
  - `ZhengPeng7/BiRefNet_lite` ("arm C", `AutoModelForImageSegmentation` with
    `trust_remote_code=True`, ~250 MB; needs `einops`, `kornia`, `timm`, none of which are
    declared dependencies of the base `transformers`/model install)
- Node harness at `explore/harness/` (pre-existing, untouched — no uncommitted changes;
  `git status`/`git diff` on it are empty). Verified working in a prior part of this
  session: it loads an ink PNG through the actual `web/src` engine
  (`outline.ts`/`graph.ts`) and reports cell/wire/wire-length stats, which is the intended
  "identical downstream pipeline" for all three arms. On Windows, `PC_REPO` must be a
  `file:///C:/...` URL, not a raw path, or Node's ESM loader throws
  `ERR_UNSUPPORTED_ESM_URL_SCHEME`.

### 2.3 Source images re-fetched (measured: real downloads, this session)
16 of 24 ids' source pictures were re-downloaded from the exact provenance recorded in
`explore/phase4/testset/manifest.json`'s `source` field, resized to that manifest's
recorded width/height so `maker.json` box/click prompts (recorded in source pixels) still
align. Saved to `scratch/session-external/images/<id>/source.png` (gitignored, never
committed — these are third-party CC0/public-collection pictures, kept out of the repo per
constraint).

- 15 from the Metropolitan Museum of Art Open Access collection (CC0), fetched via the Met
  Collection API by Object ID: `branches_botanical, deer_painting, elk_vintage,
  fox_vintage, hawk_vintage, heron_vintage, ink_heron, ink_landscape, ink_plum,
  leaves_botanical, trees_botanical, vintage_cardinal, vintage_goshawk, wolf_vintage,
  woodcut_heron`. Script: `explore/bench_seg/p4ablation/fetch_met.py`.
- 1 from HF datasets `lucabaggi/animal-wildlife` (streaming, by label): `bear_photo_2`.
  Script: `explore/bench_seg/p4ablation/fetch_hf.py`.

### 2.4 Not fetched (blocked or ran out of time; not fabricated)
8 of 24 ids have no local source image yet:

| id(s) | reason | reproducible? |
|---|---|---|
| `deer_photo_2`, `moose_photo` | HF datasets `haideraltahan/wds_inaturalist`, streamed by webdataset shard + sample key; streaming this dataset is slow (large shards) and the fetch was still running when the time-box was hit | yes — `fetch_hf.py <id>` reproduces it, just needs more wall-clock time than remained |
| `flowers_photo` | HF datasets `Tzechung/landscapephotos`, by filename; not attempted before time-box | yes — same script, `fetch_flowers` path, untested this session |
| `elk_flat`, `illus_owl_nouveau`, `illus_songbird_midcentury` | `medium: generated`, sd-turbo with **recorded prompt and seed** in `manifest.json` | yes, in principle — needs `diffusers` + an sd-turbo weight download (~1-2 GB), not attempted: would have exceeded the remaining time/disk budget |
| `branches_flat`, `trees_flat` | `medium: generated`, but `manifest.json`'s `source` field is **empty** — no prompt or seed recorded anywhere in the phase4 data | **no** — genuine blocker, not a time constraint; these two cannot be exactly reproduced from recorded provenance |

## 3. What is NOT done (the gap — time-box hit here)

None of the following ran this session:
1. Running the three segmentation arms against the identical `maker.json` box/click
   prompts for any id (fetched or not).
2. Generating ink masks from any arm's output mask (the edge-dilation + inner-threshold
   step from `docs/research/dct_bench_segmentation.md` section 6, adapted to the new
   masks).
3. Running `explore/harness/run.mjs` on any arm's ink to get before/after cell/wire/
   wire-length stats.
4. Building blind paired comparison sheets for human review.
5. Any control-sample run on currently-passing ids (needed for the "no new failures"
   half of the gate).

**No recovery claim of any kind is made.** The gate is reported as not evaluable, exactly
as instructed — this is not "pending human review of completed arms," it is "pending
running the arms at all."

## 4. Exact reproduction path for the next session

```powershell
# from repo root
$env:HF_HOME = "C:\Users\<you>\davids-cloisonne-tool\scratch\session-external\hf_cache"

# 1. finish fetching the remaining 6 reproducible ids
.\explore\bench_seg\venv\Scripts\python.exe explore\bench_seg\p4ablation\fetch_hf.py deer_photo_2 moose_photo flowers_photo

# 2. (separately) regenerate the 3 sd-turbo ids from their recorded seeds, once a
#    diffusers + sd-turbo weight budget is available; branches_flat/trees_flat cannot be
#    regenerated (no seed recorded) — use a different in-scope generated picture instead,
#    or exclude them from the denominator and say so explicitly.

# 3. write + run a segmentation-arm script per id using maker.json's box/click prompts,
#    one mask per arm (SamModel/SamProcessor for SlimSAM, Sam2Model/Sam2Processor for
#    SAM2.1-Large, AutoModelForImageSegmentation(trust_remote_code=True) for BiRefNet).

# 4. ink-ify each mask (port the formula in docs/research/dct_bench_segmentation.md #6).

# 5. for each (id, arm) ink:
#    $env:PC_REPO = "file:///C:/Users/<you>/davids-cloisonne-tool/web/src"
#    node explore/harness/run.mjs <ink.png> <out_dir>   # -> cells/wires/wire_mm stats

# 6. build blind, randomized, sealed-key comparison sheets (old vs. each arm) under
#    scratch/session-external/ (never commit); give reviewers only the sheets + a scoring
#    template; do not self-score "recovered".
```

## 5. Labels

- **Measured**: the 24-id list; environment build; all 3 models' load success; the 16
  re-fetched images' provenance and pixel dimensions; which 8 ids are unfetched and why;
  harness functionality (verified earlier in this session on a synthetic ink, not yet on
  any phase4 id).
- **Assumed**: none stated as fact beyond the above — no segmentation, ink, build-stat, or
  review result is claimed.
- **Blocked**: `branches_flat`/`trees_flat` source regeneration (no recorded seed);
  `elk_flat`/`illus_owl_nouveau`/`illus_songbird_midcentury` regeneration (needs an
  additional model download not attempted); `deer_photo_2`/`moose_photo`/`flowers_photo`
  fetch (time, not a hard blocker); the entire arm-execution-through-review pipeline
  (time-boxed before it started).

## 6. Scope note

Per `docs/DCT_PROPOSAL.md`/`DCT_DISCOVERY.md`, styles (Minimalist/Japanese/Nouveau) are
not yet implemented in `web/`; this ablation anchors "identical downstream pipeline" on
the shared product engine (outline -> cells -> wires), the same anchor the original
`docs/research/dct_bench_segmentation.md` used, not on the exploratory per-style Python
composers in `explore/phase4/plates/`. A full 71x3 run was out of scope for this
time-box; this document and its scripts are scoped to the 24 failed ids plus whatever
control sample the next session adds.

## 7. Files changed this session

- `.gitignore`: added `scratch/` (external images, HF model cache; never committed).
- `explore/bench_seg/p4ablation/fetch_met.py` (new): re-fetches Met Open Access CC0
  images by Object ID, resized to manifest dimensions.
- `explore/bench_seg/p4ablation/fetch_hf.py` (new): re-fetches HF-datasets-backed images
  (animal-wildlife, iNaturalist webdataset, landscapephotos) by the same provenance.
- `explore/bench_seg/venv/` (new, gitignored): Python environment for this workstream.
- `scratch/session-external/` (new, gitignored): model cache + 16 re-fetched images; not
  committed, per constraint.
- No files owned by other workstreams were touched (`web/src/core/review.ts`,
  `checks.test.ts`, `explore/ws2_subject/`, `web/diff_review.txt` all left untouched).
