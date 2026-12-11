# Subject stage brief (phase 4, wave 2)

Read `DISCOVERY_BRIEF.md` first; this adds what the subject agents need. Four agents work at
once, each on a disjoint list of ids: mammals, birds, plants and landscapes.

## Your job

For each of your ids, produce:
- `phase4/scenes/<id>/`: `scene.json` (contract: `../phase3/SCENE_CONTRACT.md`) and its masks;
- `phase4/subjects/<id>/`: `minimalist.json`, `japanese.json`, `nouveau.json`, each with an
  `.svg` and `.png` preview, plus `meta.json`.

Do this with **one generic programme for your kind**: rules per family, never per id (brief rule
1). Put your code in `phase4/stage_<your name>/` and write nowhere else, except your own ids'
folders under `scenes/` and `subjects/`.

## Inputs

- `testset/manifest.json` (kind, family, label, attributes) and `testset/<id>/source.png`.
- `testset/<id>/maker.json`: the maker's box, label and named clicks. The maker's label replaces
  the detector's guess. Use the box and clicks to prompt segmentation (SlimSAM or SAM, box plus
  positive points). These are the only human inputs.

## Reuse phase 3

The phase 3 code is in `/tmp/claude-0/s/847422254891/scratchpad/dct/phase3/`:

| Folder | What it holds |
|---|---|
| `p1_scene/` | Scene building: `scene.py`, `stage2.py`, `models.py`, `REPORT.md` |
| `p2_line/` | The designed line: `designline.py`, `REPORT.md` |
| `p2b_face/` | Face templates per family and output writing: `fc.py`, `common.py`, `run.py`, `REPORT.md` |

Read those reports first: they say what worked and what did not.

The per-animal scripts (`sq.py`, `leo.py`, `fox.py`, `heron.py`) are hand-tuned examples. Lift
their ideas into family rules (cat, rodent, canid, wading bird) and add families where your
picture list needs them.

## Style versions of the subject

The three style versions may differ in:
- line character: Minimalist bold and few curves, Japanese calligraphic, Nouveau contoured and
  ornamental;
- how much interior detail they keep: identifiers, the eye, separations between parts.

Read the style sections of `../phase3/research/style_grammars.md`. The style composers do the rest
(placement, setting, colour), so do not compose the plate.

## Quality and honesty

- Look at every result beside its source; contact sheets help.
- Rate each one in `meta.json` as `quality: good|weak|failed`, with the reason.
- If a picture defeats the generic rules, say so and move on. **A failure is data.**
- Record per id:
  - the segmentation route used;
  - which clicks were used;
  - any family rule that did not fit;
  - how long it took.
- Cache models: a load per picture is slow on shared CPUs. Batch your ids in one process if you
  can.

## Finish

- `stage_<name>/contact.png`: source beside the three subject drawings, for every id.
- `stage_<name>/REPORT.md`, under 1200 words:
  - the family rules;
  - what kinds of picture gave good, weak or failed subjects, and why. Look for patterns: medium,
    pose, background, contrast, family;
  - timings.
- Return a short summary to the lead.
