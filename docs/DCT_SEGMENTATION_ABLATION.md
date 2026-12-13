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

### 2.3 Source images re-fetched (measured, updated this resumed session; now spans all 71 ids, not just the 24 failures)
**60 of all 71** phase4 testset ids now have a locally re-fetched source picture, each
re-downloaded or regenerated from the exact provenance recorded in
`explore/phase4/testset/manifest.json`'s `source` field, resized to that manifest's
recorded width/height so `maker.json` box/click prompts (recorded in source pixels) still
align. Saved to `scratch/session-external/images/<id>/source.png` (gitignored, never
committed). A full machine-readable inventory (per-id status, provenance kind, fetched
dimensions, byte size, and exact blocker text where applicable) is written to
`scratch/session-external/inventory.json` by `explore/bench_seg/p4ablation/inventory.py`
(outside the repo, regenerate with the venv's python any time).

- **29** from the Metropolitan Museum of Art Open Access collection (CC0), fetched via the
  Met Collection API by Object ID (script: `explore/bench_seg/p4ablation/fetch_met.py`,
  run with no arguments to sweep the whole manifest and skip ids already fetched):
  `deer_vintage, elk_vintage, moose_vintage, fox_vintage, wolf_vintage, bear_vintage,
  owl_vintage, eagle_vintage, heron_vintage, hawk_vintage, deer_painting,
  forest_painting, river_painting, mountain_painting, waterfall_painting,
  prairie_painting, flowers_botanical, leaves_botanical, trees_botanical,
  branches_botanical, ink_heron, ink_plum, ink_landscape, woodcut_heron, woodcut_wave,
  woodcut_wren, vintage_goshawk, vintage_cardinal, vintage_sunflower`.
- **14** from HF datasets `lucabaggi/animal-wildlife` (streaming, by label + row index):
  `bear_photo_2, deer_photo, wolf_photo, bear_photo, owl_photo, eagle_photo` and 8 from HF
  datasets `haideraltahan/wds_inaturalist` (streaming webdataset, by shard + sample key):
  `deer_photo_2` (fetched in an earlier, interrupted run of the original `fetch_hf.py`),
  `fox_photo, heron_photo, heron_photo_2, leaves_photo, trees_photo, branches_photo,
  moose_photo`. Script: `explore/bench_seg/p4ablation/fetch_hf2.py` (generalises the
  original 4-id-hardcoded `fetch_hf.py` to any id of either kind, driven entirely by
  `manifest.json`'s recorded source text; batches all requested `wds_inaturalist` ids into
  one streaming pass, since the dataset has no random access and re-streaming per id from
  the start was measured too slow to finish more than one id).
- **6** from HF datasets `Tzechung/landscapephotos` (direct file download by filename, once
  streaming was found to drop path metadata on decode): `forest_photo, river_photo,
  mountain_photo, waterfall_photo, prairie_photo, flowers_photo`. Same script.
- **11** regenerated locally with `stabilityai/sd-turbo` (CPU, `diffusers`, 4 steps,
  guidance 0, 512x512 then resized to the manifest's 1024x1024) using each id's **exact
  recorded prompt and seed** from `manifest.json`: `deer_flat, elk_flat, moose_flat,
  wolf_flat, bear_flat, owl_flat, eagle_flat, hawk_flat, illus_bear_river,
  illus_owl_nouveau, illus_songbird_midcentury`. Script:
  `explore/bench_seg/p4ablation/fetch_generated.py` (parses `prompt "...", seed N` from
  the manifest source text; refuses to generate — prints BLOCKED — for any id whose
  source does not match that exact pattern, so it cannot silently fabricate a stand-in
  for an unrecorded prompt).

### 2.4 Not fetched: 11 of 71 ids, split into a genuine blocker (8) and a time-boxed stop (3)

**8 ids are a genuine provenance blocker, not fabricated:**

| id(s) | reason |
|---|---|
| `branches_flat`, `trees_flat`, `flowers_flat`, `leaves_flat` | `medium: generated`, but `manifest.json`'s `source` field is **empty** — no prompt or seed recorded anywhere in the phase4 data. Confirmed again this session with the same finding as the earlier `branches_flat`/`trees_flat` check, now including `flowers_flat`/`leaves_flat` too. |
| `leopard_painting`, `squirrel_photo` | `source` says only `"phase 3 reference picture (leopard/squirrel), copied unchanged"` — no original URL recorded anywhere in `manifest.json` or `docs/DCT_FAILURE_ANALYSIS.md` (checked; that document explicitly says these third-party pictures "are not in this repository; they are described in words"). |
| `heron_flat`, `fox_flat` | `source` says `"phase 3 reference picture (heron/fox), copied unchanged; flat illustration, generated (sd-turbo family)"` — generated, but **no prompt or seed recorded**, unlike the 11 generated ids in 2.3. |

None of these 8 were downloaded, reconstructed, or approximated with a substitute image;
`inventory.json` marks each `status: "blocked"` with the exact reason text above.

**3 ids are reproducible but were not completed before this session's time-box, not a hard
blocker:** `deer_photo_2` (re-attempted under the corrected `0.webp` image-column name
after the first attempt failed — see below — but the rerun was stopped before it reached
this id's shard again), `elk_photo`, `hawk_photo` — all three are `wds_inaturalist`
ids whose shard (6 and 23 respectively) is late in the stream; the batched fetch was
stopped on request mid-run after recovering 8 of the batch's 10 pending ids. Reproduce
with `fetch_hf2.py deer_photo_2 elk_photo hawk_photo` (needs roughly the time to stream
to shard 23 of the `haideraltahan/wds_inaturalist` `test` split, observed to be the
dominant cost in this session, on the order of 10+ minutes of network streaming).

One real bug found and fixed in `fetch_hf2.py` this session: the `wds_inaturalist`
dataset's image column is named `"0.webp"`, not `jpg`/`png`/`image` as the original
`fetch_hf.py` assumed; the first batched attempt raised `'NoneType' object has no
attribute 'convert'` for every match until this was corrected.

## 3. Runner status (resumed session)

The reusable runner now exists and all three arms pass a synthetic and real-image smoke
test. SlimSAM and SAM 2.1 Large use Phase 4's identical box, box+core and box+body prompt
variants, then the same candidate score and connected-component rule; BiRefNet remains a
no-prompt arm by design. Each successful call converts its mask to ink and runs the shared
`web/` outline engine through `explore/harness/run.mjs`.

An available-source sweep is now running on the 60 local ids (180 arm calls). Earlier
16-id partial output from the first runner version is not used as evidence because that
version did not reproduce the Phase 4 multi-prompt candidate selection. A per-call
checkpoint is written after every call so an interruption can be resumed without silently
discarding completed work.

Blind sheets are generated only after a completed aggregate result exists. **No human
blind review has been performed, no recovery or regression count exists, and the DCT23
gate remains not evaluable.**

## 4. Exact reproduction path for the next session

```powershell
# from repo root
$env:HF_HOME = "C:\Users\<you>\davids-cloisonne-tool\scratch\session-external\hf_cache"

# 1. finish fetching the three remaining reproducible ids
.\explore\bench_seg\venv\Scripts\python.exe explore\bench_seg\p4ablation\fetch_hf2.py `
  deer_photo_2 elk_photo hawk_photo

# 2. run all local inputs; successful per-call checkpoints are reused on resume
.\explore\bench_seg\venv\Scripts\python.exe explore\bench_seg\p4ablation\run.py `
  --ids available --arms slimsam,sam2_large,birefnet `
  --out scratch\session-external\p4ablation\available60_parity

# 3. build blind, randomized, sealed-key comparison sheets
.\explore\bench_seg\venv\Scripts\python.exe explore\bench_seg\p4ablation\review_sheets.py `
  --out scratch\session-external\p4ablation\available60_parity
```

## 5. Labels

- **Measured**: the 24-id list; environment build; all 3 models' load success; now **60 of
  all 71** manifest ids' re-fetched or regenerated source images, their provenance kind,
  and their pixel dimensions (recorded in `scratch/session-external/inventory.json`); the
  exact 8 ids whose provenance is genuinely unrecoverable and why; the 3 ids left
  incomplete by this session's stop and why; harness functionality (verified earlier in
  this session on a synthetic ink, not yet on any phase4 id).
- **Assumed**: none stated as fact beyond the above — no segmentation, ink, build-stat, or
  review result is claimed.
- **Blocked (genuine, not time)**: `branches_flat`, `trees_flat`, `flowers_flat`,
  `leaves_flat` (manifest `source` empty, no prompt/seed recorded); `leopard_painting`,
  `squirrel_photo` (no original URL recorded anywhere, including
  `docs/DCT_FAILURE_ANALYSIS.md`); `heron_flat`, `fox_flat` (generated, but no prompt/seed
  recorded). None of these 8 were fabricated or substituted.
- **Not yet fetched (reproducible, time-boxed)**: `deer_photo_2`, `elk_photo`,
  `hawk_photo` — all `wds_inaturalist` ids in late shards; reproduce with
  `fetch_hf2.py deer_photo_2 elk_photo hawk_photo`. The runner is in progress, but human
  blind review and the DCT23 gate remain not complete.

## 6. Scope note

Per `docs/DCT_PROPOSAL.md`/`DCT_DISCOVERY.md`, styles (Minimalist/Japanese/Nouveau) are
not yet implemented in `web/`; this ablation anchors "identical downstream pipeline" on
the shared product engine (outline -> cells -> wires), the same anchor the original
`docs/research/dct_bench_segmentation.md` used, not on the exploratory per-style Python
composers in `explore/phase4/plates/`. This first diagnostic therefore measures segmentation
and resulting outline-engine structure, not three composed style plates. Running the same masks
through the exploratory style composers is a separate follow-on step and must not be reported
as complete here.

## 7. Files changed (original session + this resumed session)

Original session:
- `.gitignore`: added `scratch/` (external images, HF model cache; never committed).
- `explore/bench_seg/p4ablation/fetch_met.py` (new): re-fetches Met Open Access CC0
  images by Object ID, resized to manifest dimensions.
- `explore/bench_seg/p4ablation/fetch_hf.py` (new): re-fetches HF-datasets-backed images
  (animal-wildlife, iNaturalist webdataset, landscapephotos) by the same provenance; kept
  as-is (superseded for new fetches by `fetch_hf2.py` below, not deleted).
- `explore/bench_seg/venv/` (new, gitignored): Python environment for this workstream.

This resumed session (scope: source-image recovery across all 71 ids, not just the 24
failures; no app/designed-subject files touched):
- `explore/bench_seg/p4ablation/fetch_hf2.py` (new): generalises `fetch_hf.py` to any
  manifest id backed by `animal-wildlife` (label + row), `wds_inaturalist` (shard +
  sample, batched single-pass), or `landscapephotos` (direct file download); fixes the
  `wds_inaturalist` image-column name bug (`0.webp`, not `jpg`/`png`/`image`).
- `explore/bench_seg/p4ablation/fetch_generated.py` (new): regenerates the 11
  `medium: generated` ids that have a recorded sd-turbo prompt+seed in `manifest.json`,
  with `diffusers`/CPU, matching the recorded steps/guidance/seed exactly; refuses (prints
  `BLOCKED`) for ids whose source has no matching prompt/seed instead of fabricating one.
- `explore/bench_seg/p4ablation/inventory.py` (new): rebuildable, read-only inventory of
  fetch status for all 71 ids; writes `scratch/session-external/inventory.json`.
- `explore/bench_seg/venv/`: `diffusers` and `accelerate` installed (for
  `fetch_generated.py`); `stabilityai/sd-turbo` weights added to
  `scratch/session-external/hf_cache/` (gitignored).
- `scratch/session-external/images/`: grew from 16 to **60** re-fetched/regenerated
  source pictures (not committed, per constraint).
- `scratch/session-external/inventory.json` (new, gitignored): machine-readable per-id
  fetch status, provenance kind, dimensions, and exact blocker text for all 71 ids.
- `docs/DCT_SEGMENTATION_ABLATION.md` (this file): sections 2.3, 2.4, and 5 updated with
  the new 60/71 count and the narrowed set of blockers/incomplete ids.
- Runner files present in `explore/bench_seg/p4ablation/`
  (`arms.py`, `common.py`, `harness_bridge.py`, `ink.py`, `README.md`,
  `review_sheets.py`, `run.py`, `smoke_test.py`): these appeared
  concurrently during this session from other in-progress work on the arm-execution
  pipeline, were subsequently smoke-tested and reviewed, and are part of the resumed
  segmentation diagnostic.

## 8. Style-plate adapter (`style_bridge.py`) — follow-on to section 6

Section 6's "separate follow-on step" (running ablation masks through the exploratory
per-style Python subject-design stages, not just the shared outline engine) has a working
first adapter:
`explore/bench_seg/p4ablation/style_bridge.py` (new file, this follow-on; no existing file
in this repo was edited to build it — confirmed with `git status`/`git diff`).

**What it does:** for a given phase4 id and segmentation arm, it (a) computes a mask by
calling `arms.segment()` unmodified (the same segmentation code `run.py` uses — `run.py`
itself does not persist a raw mask, only an ink raster for the harness engine, so the mask
is computed directly rather than reinterpreting that derived artifact), (b) stages that
mask plus the id's existing testset inputs into a scratch work directory laid out exactly
as the real phase4 stage scripts expect, then (c) runs the real, unmodified phase4
composer module for that id's family (`stage_mammals/design2.py` or `stage_birds/birds.py`)
in a fresh subprocess, producing the three real styles (minimalist/japanese/nouveau) per
id. No stage/composer file is edited, and no per-picture constant is introduced; every
design decision stays inside the phase4 modules. Full rationale (dead sandbox paths,
`ids`/`common_ids` module shadowing, the `common.py` name collision between this
workstream and phase4's shared toolkit) is in the module's own docstring.

### 8.1 Style-specific subject-drawing completion (executed and verified this session)

**Two (id, arm) combinations produced all three style-specific subject drawings:**
`deer_photo` x `slimsam` -> `scratch/session-external/p4ablation/style_plates/slimsam/
subjects/deer_photo/{minimalist,japanese,nouveau}.{svg,json,png}` (9 files; mammal family,
smoke-tested as instructed before generalizing). The Phase 4 **subject-design** code ran to
completion and reported curve counts
(minimalist 5, japanese 10, nouveau 13 curves) and one note ("antler tips derived from
segmentation residue (extent only), no maker clicks" — phase4's own wording, unedited).
`owl_photo` x `slimsam` ran through the bird route and produced
`minimalist/japanese/nouveau` with 7/9/13 curves plus the bird contact row. The
ablation-runner call directory is growing in a separate process;
its count is intentionally not frozen in this document. Completed successful calls can be
checked in `scratch/session-external/p4ablation/available60_parity/calls/`, and any completed
mammal/bird call can be plated with `style_bridge.py --ids <id> --arms <arm>`.

These outputs are style-specific subject drawings/previews, not final 300 mm composed
cloisonne plates. The final minimalist/Japanese/nouveau composition programmes have not yet
consumed these ablation fixtures in the current adapter; that is the next incomplete step.

### 8.2 Remaining broad run

The bird family (`stage_birds/birds.py`, 21 ids) is fully routed and has its own composer
bootstrap in `style_bridge.py` (mask written to `scenes/<id>/subject.png`, `birds.design()`
+ `birds.write_all()` invoked the same way as the mammal path). The `owl_photo` x SlimSAM
smoke test is verified above, but the bird family sweep and both non-control arms remain
unrun at plate level.

### 8.3 Exact blockers, non-animal categories (reasoned, not worked around)

- **Plants (14 ids, `stage_plants/`): not supported, structurally.** `pl.py`'s
  `plant_mask()` and per-part finders (`pick_point_mask`, used for flower heads/fruits)
  consume a *set* of masks cached in `scenes/<id>/raw_sam.npz` — one whole box+click mask
  **and** one mask per individual maker.json click — produced by a dedicated SAM-embedding
  step (`stage_plants/seg.py`). `arms.segment()` (the ablation's segmentation API) returns
  one whole-subject mask per call; it has no per-click output. Adding one would mean
  extending `arms.py` (ablation-runner core, out of this task's scope) or reimplementing
  plant masking from scratch (explicitly disallowed: "never a reimplementation"). No plant
  id was attempted; `style_bridge.py`'s `UNSUPPORTED_FAMILIES` table states this reason
  verbatim and routes every plant id to `blocked`/`unsupported_family` rather than
  skipping it silently or faking a single-mask substitute.
- **Landscapes (12 ids, `stage_landscapes/`): no segmentation arm applies.** `ls.py`
  composes from a cached monocular depth map (`scenes/<id>/depth.png`, a separate
  DepthAnything-V2-small model); its own `meta.json['route']` field says "no SAM" in the
  original phase4 run. There is no segmentation step to ablate for these ids. Per the
  task's own instruction ("where a segmentation arm is not relevant, state that and avoid
  fabricating a comparison"), `style_bridge.py` reports every landscape id as
  `blocked`/`unsupported_family` with that reason, rather than running one depth-based
  composition and presenting it as a 3-arm result it is not.

### 8.4 Remaining work (not started, honestly listed)

- Run `style_bridge.py --ids available --arms slimsam,sam2_large,birefnet` (or shard by
  `--ids`) as more (id, arm) ablation-runner calls complete, to cover the rest of the 24
  mammal ids and all 21 bird ids with a local source picture. No scores or quality
  judgements are produced by this adapter — only plates and per-id composer notes/curve
  counts, matching this task's "no scores" constraint.
- First bird-id execution and visual check (section 8.2 is unexecuted code, not a verified
  result).
- Plants and landscapes remain out of scope for this adapter for the structural reasons in
  8.3; a landscape style re-run without an arm axis (depth-only, no comparison claimed)
  would be a distinct, separately-scoped task, not an extension of this one.
