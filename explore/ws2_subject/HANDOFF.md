# Blind-review handoff (Workstream 2) - NOT YET REVIEWED

**This review has not happened.** No composer-rendered plate exists for this workstream (see
`REPORT.md` section 7): `run_japanese.py`/`run_nouveau.py` were not written in the time-boxed
session, so there is nothing styled to blind-review yet, only external curve-fixture JSON under
`out/<id>/` and a non-styled quick-preview PNG (outline sanity check, session-state only, not
the deliverable). This file records what the review should be once the composer runners exist,
using Phase 4's own scales, so the next session can run it without re-deriving the method.

## What to generate first (not yet built)

1. `run_japanese.py` / `run_nouveau.py`: load each `out/<id>/{japanese,nouveau}.json` +
   `scene.json`/`manifest_entry.json` through the real Phase 4 composer code
   (`explore/phase4/plates/japanese/code/auto.py` / the nouveau equivalent) and render an
   actual styled plate PNG per id, per style, to session-state (never into the repo).
2. A contact sheet per id: source photo beside the composed plate(s), session-state only.
   Keep every source, maker fixture, derived curve and rendered plate outside the repository.

## Scale to use once plates exist

Per `explore/phase4/DISCOVERY_BRIEF.md`'s blind-review method: **4 independent reviewers**,
each plate scored **1-5** on subject recognisability ("could you name the species/pose from
the plate alone, without the source"), plus the brief's **failure-mode tags** (the same
per-family complaints this workstream targets, e.g. "generic mammal blob", "muzzle reads as
featureless tube", "antlers collapse into silhouette", "two ears overlap/tangle"). Record:

| id | style | reviewer scores (1-5) x4 | mean | failure tags present? |
|---|---|---|---|---|
| canid_profile_fox | japanese / nouveau | - | - | - |
| canid_frontal_wolf | japanese / nouveau | - | - | - |
| ursid_profile_bear | japanese / nouveau | - | - | - |
| ungulate_antler_stag | japanese / nouveau | - | - | - |
| ungulate_antler_elk | japanese / nouveau | - | - | - |

(Minimalist fixture JSON also exists per id but Phase 4 found Minimalist weakest overall and
it was not this workstream's focus; include it only if time allows.)

## Known risks to look for specifically (flagged by this workstream, not yet confirmed by a
reviewer)

- Bear: ear-inset and muzzle-blaze may visually overlap near the head (see REPORT.md section
  7) - check whether this reads as a mistake or is absorbed by the composer's own line
  thinning/collision handling.
- Ungulates (stag/elk): no nose/muzzle mark is drawn (only ear + antlers) - check whether this
  is a visible gap against canid/ursid plates in the same cohort.
- Elk: lowest-confidence click placement in the cohort (grazing pose, ear partly obscured) -
  check whether the composed plate still reads as "elk, grazing" or has drifted.

## Explicit non-claim

No scores, reviewer names, or pass/fail verdicts are recorded here. Any such claim would be
fabricated without the runner scripts and an actual review having taken place.
