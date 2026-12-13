# Blind-review handoff (Workstream 2) - plates exist, NOT YET REVIEWED

**Composer-rendered plates now exist for all 5 cohort ids in both Japanese-inspired and Art
Nouveau styles (10/10 `status=ok`, built by `run_japanese.py`/`run_nouveau.py` against the
real, unmodified Phase 4 composers - see `REPORT.md` section 7b). Blind-review contact sheets
have been generated. No human has reviewed them. No score, verdict, or reviewer name appears
anywhere in this file or in the repository, and none should be added without an actual review
having happened.**

## What exists now (this session's output)

- `explore/ws2_subject/run_japanese.py`, `explore/ws2_subject/run_nouveau.py`: load each
  `out/<id>/*.json` fixture through the real Phase 4 composer code and write an actual styled
  plate PNG per id, per style, to external session-state storage only (`DCT_WS2_RENDER`,
  default `ws2_work/render/{japanese,nouveau}/<id>/plate_render.png`) - never into the repo.
- `explore/ws2_subject/make_contact_sheets.py`: builds one contact-sheet PNG per id - source
  photo + japanese plate + nouveau plate, side by side - to `DCT_WS2_SHEETS`, default
  `ws2_work/contact_sheets/<id>.png`. Ran successfully for all 5 ids.

## How to run it again

```
cd explore/ws2_subject
py -3.12 build_subject.py                 # (re)builds out/<id>/*.json fixtures from maker/*.json
py -3.12 run_japanese.py                  # renders all 5 ids, japanese style
py -3.12 run_nouveau.py                   # renders all 5 ids, nouveau style
py -3.12 make_contact_sheets.py           # builds the 5 review contact sheets
```
All output goes to `~/.copilot/session-state/<this-session>/files/ws2_work/` by default; set
`DCT_WS2_WORK` to redirect everywhere at once, or the individual `DCT_WS2_MAKER`/`DCT_WS2_OUT`/
`DCT_WS2_RENDER`/`DCT_WS2_SHEETS` vars to redirect one stage at a time.

## Scale to use for the review (still not run)

Per `explore/phase4/DISCOVERY_BRIEF.md`'s blind-review method: **4 independent reviewers**,
each plate scored **1-5** on subject recognisability ("could you name the species/pose from
the plate alone, without the source"), plus the brief's **failure-mode tags** (the same
per-family complaints this workstream targets, e.g. "generic mammal blob", "muzzle reads as
featureless tube", "antlers collapse into silhouette", "two ears overlap/tangle", "body reads
as a geometric block rather than an animal" - this last tag added this session, see below).
Record:

| id | style | reviewer scores (1-5) x4 | mean | failure tags present? |
|---|---|---|---|---|
| canid_profile_fox | japanese / nouveau | - | - | - |
| canid_frontal_wolf | japanese / nouveau | - | - | - |
| ursid_profile_bear | japanese / nouveau | - | - | - |
| ungulate_antler_stag | japanese / nouveau | - | - | - |
| ungulate_antler_elk | japanese / nouveau | - | - | - |

(Minimalist fixture JSON also exists per id but Phase 4 found Minimalist weakest overall and
it was not this workstream's focus; include it only if time allows.)

## Known risks to look for specifically (flagged this session by direct visual spot-check of
the actual rendered plates - REPORT.md section 7c - not yet confirmed by an independent
reviewer)

- **Stag and elk: body silhouette reads as a rectangular/geometric block, not an organic animal
  outline**, in both styles. This is the most important open issue in the whole workstream and
  is very likely caused by coarse reconstructed maker-click fixtures (REPORT.md section 7d), not
  by the family rules or either composer - check whether a reviewer independently names this as
  the dominant problem before anything else.
- Elk (japanese style specifically): antler lines and head region visually merge into a stray
  triangular shape next to the body block - check whether this reads as "broken" rather than
  merely "blocky".
- Bear: ear-inset and muzzle-blaze may visually overlap near the head - check whether this reads
  as a mistake or is absorbed by the composer's own line thinning/collision handling.
- Ungulates (stag/elk): no nose/muzzle mark is drawn (only ear + antlers) - check whether this
  is a visible gap against canid/ursid plates in the same cohort.
- Wolf (nouveau specifically): the oval frame crops the torso tightly - check whether this reads
  as a deliberate composer choice or an awkward crop.

## Explicit non-claim

No scores, reviewer names, or pass/fail verdicts are recorded here or anywhere else in this
repository or in session-state. The plates described above as "recognisable" or "blocky" in
this file and in `REPORT.md` are this session's own single-pass visual spot-check (one agent,
looking once, not blind, knowing which id/family each plate was built for) - explicitly not a
substitute for the 4-reviewer blind process described above, and should not be quoted as if it
were one.
