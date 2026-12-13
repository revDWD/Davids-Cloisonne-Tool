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
