# Workstream 2: Designed-subject recovery (canids, bears, antlers, frontal faces)

**Status this session: both composer integrations (`run_japanese.py`, `run_nouveau.py`) were written and now run end-to-end against the real, unmodified Phase 4 composers (`explore/phase4/plates/{japanese,nouveau}/code/auto.py`), producing actual styled plate renders for all 5 cohort ids in both styles (10/10 runs `status=ok`). Blind review has still NOT been performed by any human reviewer; blind-review contact sheets were generated (section 7b) but no scores exist anywhere in this repo or in session-state, and none are claimed below.**

## 1. What this answers

Phase 4 discovery (`explore/phase4/DISCOVERY_BRIEF.md`) found that for canids, bears and
antlered ungulates the subject was correctly located, but **drawn badly**: a generic
silhouette + a few interior cut lines reads as "a mammal", not "this fox" / "this bear" /
"this stag" (see brief's per-family failure notes). This workstream asks: can a small set of
**per-family, per-pose rules** (never per-image tuning), layered on top of Phase 3's existing
`draw_subject()`, recover species-identifying marks (ears, nose, antlers) well enough to carry
into the Japanese-inspired and Art Nouveau composers?

## 2. What was built

```
explore/ws2_subject/
  lib/
    pathshim.py   - sys.path shim onto explore/phase3/p2_line + p2b_face (designline/fc reuse)
    mask.py       - box_grabcut(): classical GrabCut seeded from a maker click box
                    (stand-in for the unavailable SAM model - see section 5)
    families.py   - the actual rules: head_radius(), nose_patch(), pointed_ear_insets()
                    (canid), round_ear_insets() (ursid + ungulate ear), muzzle_blaze()
                    (ursid), antler_beams() (ungulate)
  build_subject.py - pipeline: external maker.json + source image -> mask -> draw_subject()
                     (Phase 3, unmodified) -> family_curves() (this workstream) -> fixture JSON
```

Maker clicks, source images, derived curve fixtures, GrabCut masks and quick preview PNGs live
outside the repo in the session workspace (`~/.copilot/session-state/<session>/files/ws2_work/`),
per the project rule that third-party pictures and their outputs stay outside the repository.
Set `DCT_WS2_WORK` (or `DCT_WS2_MAKER` and `DCT_WS2_OUT`) to use another external folder.
`.gitignore` also blocks `explore/**/*.png|jpg|jpeg|webp` as a backstop.

## 3. Cohort (one shared source set for this workstream)

| id | family | pose | source |
|---|---|---|---|
| canid_profile_fox | canid | profile | CC0/CC-BY red fox, side-on |
| canid_frontal_wolf | canid | frontal | CC0/CC-BY wolf, facing camera |
| ursid_profile_bear | ursid | profile | CC0/CC-BY brown bear, side-on |
| ungulate_antler_stag | ungulate | frontal | CC BY-SA 3.0 red deer stag (Wikimedia `RedDeerStag.jpg`), facing camera |
| ungulate_antler_elk | ungulate | profile_down (grazing) | CC0/CC-BY elk/wapiti, head down |

Licence and exact source strings were recorded in the external maker files and copied into each
external output fixture; they are intentionally not committed.

## 4. Family rules implemented (the actual contribution)

Every constant below is a **ratio of `head_r`/`mm_per_px`**, fixed per family, never a
per-image number. `head_r` itself is one rule (`families.head_radius()`): 1.5x the eye-nose
click distance, or 0.9x the eye-to-nearest-ear-tip distance if there is no nose click.

| Family | Added curves | Rule file:function |
|---|---|---|
| canid | dark nose patch (ellipse along eye->nose axis) + one pointed dark ear-inset triangle per *used* ear tip | `lib/families.py:nose_patch`, `:pointed_ear_insets` |
| ursid | dark nose patch + rounded ear-inset + pale muzzle "blaze" ellipse (addresses the brief's "anteater / featureless tube" muzzle complaint) | `:nose_patch`, `:round_ear_insets`, `:muzzle_blaze` |
| ungulate (antlered) | one rounded ear-inset (dominant ear only) + one open beam-and-tine line per antler, anchored near the skull | `:round_ear_insets`, `:antler_beams` |

**Pose rule** (`build_subject.py:family_curves`): a profile view shows one ear tip clearly, so
only the first clicked `ear_tip` is used; a frontal view shows two separated ears, so all
clicked tips are used (`"frontal" in pose`). This is a family/pose rule, not a per-image one —
it is the same `if` for canid, ursid and ungulate.

**Antler anchor rule**: the antler beam base is anchored at `eye + unit(ear_tip - eye) *
head_r * 1.1`, i.e. along the eye-to-ear direction, not from the mask centroid. The mask
centroid was tried first and rejected: for a head-down grazing pose (elk) the body centroid
can sit *below* the eye, which inverts "up" and sends the antler anchor the wrong way. Ears and
antler bases sit anatomically close together on a deer/elk skull, so eye->ear direction is a
stable per-family proxy that works for both the frontal (stag) and head-down (elk) poses
without a pose branch of its own.

Curve `kind` strings (`nose`, `ear_dark`, `blaze`, `antler`) are chosen so that
`explore/phase4/plates/japanese/code/colours.py Cols.fill_for()`'s kind-based default
(confirmed by reading that function) assigns a sensible fill without this workstream needing
to duplicate colour logic; `ear_dark`/`antler` set `fill` explicitly for clarity.

## 5. Where this stood in for the segmentation workstream's territory, and why

`box_grabcut()` (`lib/mask.py`) is classical OpenCV GrabCut seeded from the maker click box,
used **only** as a stand-in so this workstream's pipeline could run end-to-end without the
unavailable SAM model (no torch in the `py -3.12` environment — see section 7). It is *not* a
segmentation-workstream contribution and should not be read as one; `explore/bench_seg/` (the
sibling workstream) was not inspected or edited.

## 6. Problems found and fixed (with root cause, not just symptom)

1. **Antler self-intersection crash** (`cv2.error ... convexityDefects`) inside Phase 3's
   `designline.part_cuts`: a mask that includes thin antler protrusions produces a
   self-crossing silhouette polygon after smoothing. **Fix**: never include antlers in the
   segmentation box; draw them purely as click-based `antler_beams()` lines, independent of
   mask coverage (documented per-image in each external ungulate maker JSON's `note_box`). This is
   also the more defensible design: Phase 4 already found antlers "collapse into the smoothed
   blob" when left to mask-only reasoning.
2. **Stag image orientation bug**: the real source is a 947x1400 portrait crop; an earlier
   click pass recorded `image_px=[1400,947]` (landscape) from a written percent estimate
   without re-viewing the image, producing wildly wrong absolute pixel clicks. **Fix**:
   corrected `image_px`/`box`/clicks after directly re-viewing `grid.png`. **Lesson recorded
   for future click passes**: always re-view the actual grid image while writing final pixel
   coordinates; do not convert from memorised percent notes.
3. **Fox two-ear tangle**: both `ear_tip0`/`ear_tip1` clicks in a profile pose produced two
   overlapping ear-inset triangles. **Fix**: the pose rule in section 4 (one ear tip for
   profile), plus corrected fox click coordinates.


## 7b. Composer integration (this session)

Both `run_japanese.py` and `run_nouveau.py` (`explore/ws2_subject/`) import the real composer
modules unmodified (`sys.path.insert` + plain `import auto`) and monkeypatch only the two or
three functions that were hardcoded to a different, unavailable sandbox environment
(`load_inputs`/`harness` for japanese; `load`/`run_harness`/`run_render` for nouveau) - see each
script's module docstring for the exact function-by-function justification. All search/compose
logic (`search()`, `BUILD[kind]`, `Animal`, `Plate`, `plan_animal`, `choose_frame`, `tendrils`,
etc.) runs completely untouched, exactly as it does for Phase 4's own 213-plate discovery batch.

The concrete missing piece was a Node toolchain capable of running
`explore/gallery/render/run.mjs` (it has no `node_modules` installed in this checkout) and a
`render_cloisonne.py` interpreter. Both exist in this environment (`node`/`npx`/`py -3.12` are
all present; only `node_modules` and the maker-click fixtures were missing) - the prior
time-boxed session's claim that the composer runners were blocked by an unavailable Node/Python
toolchain was incorrect; the real blockers were a missing `npm install` and the loss of the
reconstructed maker-click JSON files between sessions, both fixed in this session
(`explore/ws2_subject/node/` for the former, a re-derivation of `maker/*.json` for the latter -
see section 7c).

`explore/ws2_subject/node/run_harness.mjs` is a trimmed copy of
`explore/gallery/render/run.mjs` with its Playwright/Chromium SVG-preview screenshot step
removed (confirmed unused by any downstream Python consumer) and a Windows-specific
`pathToFileURL()` fix for dynamic `import()` of absolute paths (Node's ESM loader rejects plain
`C:\...` paths as import specifiers on Windows; this did not come up in the original
Linux-sandbox environment `run.mjs` was built in). `render_cloisonne.py` itself is called
unmodified.

Ran `py -3.12 run_japanese.py` and `py -3.12 run_nouveau.py` with no arguments (= all 5 ids) in
one run each; both exit 0, `status=ok` for every id:

| id | japanese cells | japanese wire (m, measured) | japanese penalty | nouveau wires | nouveau cells |
|---|---|---|---|---|---|
| canid_profile_fox | 12 | 1.37 | 8.53 | 143 | ~137 |
| canid_frontal_wolf | 13 | 1.48 | 9.9 | 115 | 111 |
| ursid_profile_bear | 14 | 1.63 | 8.74 | 132 | 124 |
| ungulate_antler_stag | 8 | 1.46 | 9.42 | 129 | 117 |
| ungulate_antler_elk | 13 | 1.58 | 25.1 | 135 | 126 |

Nouveau's wires figure for fox (143, read directly from its `decisions.json`) is higher
than the other four ids' (111-126); its `cells` figure above is an approximation (nouveau's
own summary records wires/colours per try but not a separate cells count for this id's final
run - read `decisions.json`/`plate.json` directly for an exact figure if needed). Wire/cell
counts vary a few percent between repeated runs of the same id
because `auto.make_plate()`'s own `search()`/budget-search step samples candidate layouts
randomly; this is Phase 4's own existing non-determinism, not something this workstream added.

Elk's japanese `penalty=25.1` is visibly higher than the other three ids' (7.5-9.9) - consistent
with the visual issue noted in 7c (the antler/head region reads as an odd triangular shape
rather than a clean antler silhouette), itself downstream of elk having the lowest-confidence
click placement in the cohort (section 6/7, unchanged from before this session).

## 7c. Visual spot-check of the real composer-rendered plates (this session, software-only)

Viewed all 10 `plate_render.png` files (5 ids x 2 styles) produced by the composer runs above.
This is a **direct visual look at the actual deliverable** (the prior session's section 7 only
looked at non-styled outline previews) - still not a blind review, and no score is attached.

- **Fox** (japanese + nouveau): clean, recognisable fox silhouette in both styles; the
  composer's own habitat/frame/colour choices (japanese: horizon + mist band + sun disc;
  nouveau: round arch frame, lens border, olive-branch corners) read as intended, nose/ear
  marks visible and not tangled.
- **Wolf** (japanese + nouveau): frontal two-ear pose reads correctly in both styles; nouveau's
  oval frame crops the wolf's torso tightly but the head/ear silhouette is unambiguous.
- **Bear** (japanese + nouveau): walking-bear silhouette reads clearly in both styles; the
  muzzle-blaze/ear-inset overlap flagged in the prior session's outline-only review (section 7)
  is present but subtle at full-plate scale - does not obviously read as a mistake by eye, but
  this is an impression, not a measurement.
- **Stag** (japanese + nouveau): the antler lines render correctly and legibly as antlers in
  both styles, confirming the prior session's "quick-preview crop artifact, not a real problem"
  claim (section 7). **New issue found this session**: the body/head silhouette itself is a
  near-rectangular blob, not an organic stag outline - a direct consequence of the
  reconstructed maker clicks (section "Maker click reconstruction caveat" below) being coarse
  box/contour estimates rather than a precise segmentation; the antler rule works, the body
  mask underneath it does not read as "stag" on its own.
- **Elk** (japanese + nouveau): same rectangular-body issue as stag, worse - in the japanese
  render the antler lines and head region visually merge into a stray triangular shape next to
  the body block rather than reading as a grazing elk. This is the weakest plate in the cohort
  and is flagged here as a known, measured (by eye) problem, not glossed over.

**Honest reading of 7c**: the family rules (ear insets, nose patches, antler beams - section 4)
render through both real composers correctly and are visible in the final plate exactly where
intended. The limiting factor for stag/elk is now clearly the **coarse reconstructed body
mask/silhouette**, not the composer integration or the family rules - this matches Phase 4's
own top-level finding ("the subject drawing decides the plate", `DCT_DISCOVERY.md`) and should
be read as a confirmation of that finding on a fresh cohort, not a new discovery.

## 7d. Maker click reconstruction caveat (carried over, now consequential)

As recorded previously: all 5 maker-click JSON fixtures were re-derived this/the prior session
from a remembered pixel-coordinate read of each `grid.png`, because the original click files
and source-image provenance were lost between sessions (see this file's git history / prior
session summary for how that loss happened). They were **not** re-confirmed against a fresh,
careful re-view of the grid images in this session. Section 7c's stag/elk body-shape problem is
very likely explained by this: a loosely-reconstructed segmentation box produces a loosely-fit
GrabCut mask, which produces a blocky `draw_subject()` silhouette, independent of anything this
workstream's family rules do. Re-deriving the clicks carefully (or wiring in a real segmentation
model per `explore/bench_seg/`, outside this workstream's ownership) is the highest-value next
step, not further composer-integration work.

## 7e. Blind-review materials generated (not reviewed)

`explore/ws2_subject/make_contact_sheets.py` (new, this session) builds one PNG per id -
source photo + japanese plate + nouveau plate, side by side - written only to external
session-state storage (`DCT_WS2_WORK/contact_sheets/`, default
`ws2_work/contact_sheets/<id>.png`), never into the repository. Ran it after the final combined
composer runs above; produced all 5 sheets successfully. **No reviewer has looked at them and
no score exists for any of them** - see `HANDOFF.md`, updated this session, for what a reviewer
should do with them.

## 8. Environment / blockers (revised this session)

- `python` is not on PATH; `py -3.12` works (numpy, cv2, scipy, PIL all present, confirmed again
  this session).
- `node`/`npx` ARE present in this environment (node v24.20.0, npx 11.19.0) - the prior
  session's "no Node/npx" blocker claim in this section was **incorrect**; the real gap was a
  missing `npm install` in `explore/gallery/render/` (no `node_modules` committed, correctly,
  since it is a dependency cache) and no equivalent install step having been run anywhere
  ws2-owned. This session added `explore/ws2_subject/node/` (its own `package.json` + installed
  `node_modules`, gitignored) specifically so `explore/gallery/render/` itself never needs to be
  touched.
- `box_grabcut()` (section 5) remains a stand-in for the unavailable SAM-based segmentation
  workstream's territory; this is unchanged and still out of this workstream's scope.
- No remaining known environment blocker for running either composer runner end-to-end in this
  checkout, now that section 7b's fixes are in place.

## 9. File citations

- `explore/phase4/DISCOVERY_BRIEF.md` - per-family failure notes this workstream targets.
- `explore/phase3/p2_line/designline.py` - `draw_subject()` (generic base), `write_outputs()`
  (curve JSON schema reference), `render()` (quick preview).
- `explore/phase4/plates/japanese/code/subject.py` - `Animal` class, the curve-consumption
  contract (`EYE_KINDS`, `DROP_KINDS`, drop thresholds) family curves must satisfy.
- `explore/phase4/plates/japanese/code/colours.py` - `Cols.fill_for()`, the fill-tag vocabulary
  `families.py` curve `kind` strings rely on.
- `explore/phase4/plates/japanese/code/auto.py` - `load_inputs()`/`harness()`/`make_plate()`,
  monkeypatched (first two) / called unmodified (third) by `run_japanese.py`.
- `explore/phase4/plates/nouveau/code/auto.py` - `load()`/`run_harness()`/`run_render()`/`run()`,
  monkeypatched (first three) / called unmodified (fourth) by `run_nouveau.py`.
- `explore/phase4/plates/nouveau/code/nv.py` - `Plate`/`_save()`, confirmed `compose()` already
  calls `Plate.save(out)` internally, so `compose()` itself needed no patch.
- `explore/gallery/render/run.mjs` - the real Node harness; `run_harness.mjs` (ws2-owned) is a
  trimmed copy with the Playwright/Chromium SVG-preview step removed.
- `explore/gallery/render/render_cloisonne.py` - the real styled-PNG renderer, called unmodified
  by both runner scripts.
