# Workstream 2: Designed-subject recovery (canids, bears, antlers, frontal faces)

**Status at time-box: prototype built and runs end-to-end; composer integration and blind
review are NOT done (blocked by time-box, not by a hard technical blocker). No artist/blind
review has been performed. Any scores below would be fabricated, so none are given.**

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
  maker/*.json    - 5 hand-placed click files (eye/nose/ear_tip*/antler_tip*), one per
                    cohort image; licence + source recorded in each
  build_subject.py - pipeline: maker.json + source image -> mask -> draw_subject() (Phase 3,
                     unmodified) -> family_curves() (this workstream) -> fixture JSON
  out/<id>/{minimalist,japanese,nouveau}.json, scene.json, manifest_entry.json, meta.json
                  - committed deliverable: curve data only, no pixels
```

Source images, GrabCut masks and quick preview PNGs live outside the repo in the session
workspace (`~/.copilot/session-state/<session>/files/ws2_work/`), per the no-images-in-repo
rule; `.gitignore` additionally blocks `explore/**/*.png|jpg|jpeg|webp` repo-wide as a backstop.

## 3. Cohort (one shared source set for this workstream)

| id | family | pose | source |
|---|---|---|---|
| canid_profile_fox | canid | profile | CC0/CC-BY red fox, side-on |
| canid_frontal_wolf | canid | frontal | CC0/CC-BY wolf, facing camera |
| ursid_profile_bear | ursid | profile | CC0/CC-BY brown bear, side-on |
| ungulate_antler_stag | ungulate | frontal | CC BY-SA 3.0 red deer stag (Wikimedia `RedDeerStag.jpg`), facing camera |
| ungulate_antler_elk | ungulate | profile_down (grazing) | CC0/CC-BY elk/wapiti, head down |

Licence and exact source string are recorded per image in `maker/<id>.json["licence"/"source"]`
and copied into each `out/<id>/meta.json`.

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
   mask coverage (documented per-image in each ungulate `maker/*.json["note_box"]`). This is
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

## 7. Verified state at time-box

Ran `py -3.12 build_subject.py` (no arguments = all 5 maker files) after every fix above;
exit code 0, no exceptions, for all 5 images in one run:

```
building canid_frontal_wolf (canid, frontal) ...      S=729.6px head_r=273.9px family_curves=3
building canid_profile_fox (canid, profile) ...       S=701.5px head_r=147.1px family_curves=2
building ungulate_antler_elk (ungulate, profile_down) S=618.6px head_r=164.1px family_curves=5
building ungulate_antler_stag (ungulate, frontal) ...  S=845.1px head_r=307.3px family_curves=4
building ursid_profile_bear (ursid, profile) ...       S=586.1px head_r=105.0px family_curves=3
```

Viewed the phase3 quick-preview PNG (`dl.render()`, orange-outline sanity check only, **not**
a styled composer render) for all 5 images, all 3 styles each:

- **Fox**: ear/nose tangle from the earlier run is gone; eye/nose/ear read as a plausible fox
  head.
- **Wolf**: both ears present and separated (frontal pose rule working as intended), eye and
  nose patch placed inside the silhouette.
- **Bear**: silhouette/legs read clearly as a bear; **known issue**: the ear-inset and the
  muzzle-blaze ellipse overlap near the head (ear tip is close to the eye/nose axis for this
  particular crop) - not re-tuned, left for a future per-family constant review, since the
  rule is family-level and the fix would be a `muzzle_blaze`/`round_ear_insets` constant
  change, not a per-image one.
- **Stag**: ear inset and antler beams read correctly; antler lines correctly extend above the
  (antler-excluding) mask crop, which the quick-preview tool crops tightly around the mask
  bounding box - a **quick-preview display artifact**, not a fixture-data problem (the real
  composer renders on the full canvas, not this crop).
- **Elk**: same quick-preview crop artifact as stag (antler lines exceed the tight mask-bbox
  crop); eye/nose/ear markers are placed inside the silhouette. Elk's grazing pose (head down,
  antlers crossing near the skull) was the least certain click placement in the cohort - ear
  tip is partially obscured by foliage in the source photo, so this image's click precision is
  rated lowest confidence of the five.

**Not done, and why this is the honest state, not a hidden gap:**

- `run_japanese.py` / `run_nouveau.py` (the scripts that would load `out/<id>/*.json` through
  the *real* Phase 4 composers and produce an actual styled plate) were designed (contract
  read from `explore/phase4/plates/japanese/code/auto.py` and `subject.py`, see prior session
  history) but **not written or run**. The fixture JSON's shape matches that contract by
  inspection of the composer source, not by having been executed through it.
- Because no composer-rendered plate exists, **no blind review was performed** and none is
  claimed. See `HANDOFF.md` for what a reviewer would need once the runner scripts exist.
- `ursid`'s muzzle/ear overlap (above) and the ungulate family's lack of a `nose_patch` call
  (ungulates get an ear inset and antlers, but no nose feature, unlike canid/ursid) are left as
  open family-rule gaps, not patched, per the time-box.
- Wolf and bear maker clicks were re-inspected visually this session but not re-derived from a
  fresh independent grid-pixel read the way fox/stag/elk were; their numeric precision is
  therefore slightly less verified, though both built and preview correctly.

## 8. Environment / blockers

- `python` is not on PATH; `py -3.12` works (numpy 2.5.5, cv2 5.1.0, scipy 1.18.1, PIL 13.0.0).
- No torch/SAM in this environment, no Node/npx - `box_grabcut()` (section 5) substitutes for
  segmentation; Phase 4's own Node-based `harness()` render path (for the final styled PNG) is
  unavailable here too, which is the concrete blocker behind "composer runners not written":
  they would need either `harness_on=False` + a pure-Python ink renderer, or a working Node
  toolchain, neither confirmed in this session.

## 9. File citations

- `explore/phase4/DISCOVERY_BRIEF.md` - per-family failure notes this workstream targets.
- `explore/phase3/p2_line/designline.py` - `draw_subject()` (generic base), `write_outputs()`
  (curve JSON schema reference), `render()` (quick preview).
- `explore/phase4/plates/japanese/code/subject.py` - `Animal` class, the curve-consumption
  contract (`EYE_KINDS`, `DROP_KINDS`, drop thresholds) family curves must satisfy.
- `explore/phase4/plates/japanese/code/colours.py` - `Cols.fill_for()`, the fill-tag vocabulary
  `families.py` curve `kind` strings rely on.
- `explore/phase4/plates/japanese/code/auto.py` - `load_inputs()`/`make_plate()`, the target
  contract for the not-yet-written `run_japanese.py`.
