# Phase 4: discovery. What does this system naturally excel at?

Shared brief for every agent in this phase. Read it all before you start.

## Why

The owner's question (2026-12-11) is no longer "can we build it?" but "what kinds of cloisonné
designs does this system naturally excel at creating?". Phase 3 made twelve plates from four
pictures (leopard, squirrel, heron, fox) in three styles. The result was partly good: the
composition and style decisions work, but the subject drawing is a smoothed trace. Every plate was
also hand-tuned. Four pictures are too few, and we may be learning about those pictures rather
than about the approach.

This phase runs the **same approach, automated, on about 65 pictures** across many categories,
then evaluates every plate. The point is **patterns**, for example:
- "Birds work exceptionally well in Japanese style."
- "Predators need redesign because the silhouette alone is not enough."
- "Botanical subjects unexpectedly beat wildlife."

The owner wants to know:
- which images naturally work and which naturally fail;
- which subjects survive stylisation and which need redesign;
- which styles are most robust;
- where composition matters most, and where subject shape matters most.

**Do not improve the approach to make a hard picture pass.** A failure is data. We are not
choosing an architecture yet. Two routes are open and undecided: designed templates and AI redraw.

## Rules for everyone

1. **No per-image tuning.** Every decision must come from a rule that applies to a kind or family
   (animal family, plant type, landscape) or to the style. It must never be keyed to an id. If
   something only works with a per-image constant, leave it failing and record it.
2. **Maker inputs are limited and recorded.** Per picture, a maker may give:
   - one subject box;
   - a one-word label;
   - up to 7 named clicks (eye, nose or beak tip, ear tips, tail tip, feet; for plants, flower
     centre and stem base).

   The owner accepts this for research. Nothing else, and no tracing.
3. **Images stay in the scratchpad.** Never write an image, or a path to one, into
   `/home/user/...`. Many sources are third-party. Do not modify anything under `/home/user/`.
4. **Measured, judged, assumed.** Label numbers that way in reports.
5. **Network.** Only huggingface.co (models and datasets, with `HF_HUB_DISABLE_XET=1`) is
   reachable. Do not probe other hosts.
6. **Machine.** 4 CPUs are shared by several agents. Set `OMP_NUM_THREADS=2`.
   - Python: `/tmp/claude-0/s/847422254891/scratchpad/dct/venv/bin/python -I`.
   - Hugging Face cache: `HF_HOME=/tmp/claude-0/s/847422254891/scratchpad/dct/hf_cache`.
   - Cached models:
     - grounding-dino tiny and base
     - Florence-2-large
     - SlimSAM, sam-vit-base, sam2.1-hiera tiny and large
     - Depth-Anything-V2-Small
     - BiRefNet_lite (ONNX)
     - TEED, PiDiNet and HED (`lllyasviel/Annotators`)
     - sd-turbo, SD 1.5 with lineart ControlNet and LCM-LoRA
     - vitpose-plus-base
   - Disk is limited: keep your own new files under 3 GB, and delete downloads you have finished
     with.
7. **Write only in your own folder.** Read anything.

## Layout (root: /tmp/claude-0/s/847422254891/scratchpad/dct/phase4/)

| Path | Owner | What |
|---|---|---|
| `testset/manifest.json` and `testset/<id>/source.png`, `maker.json` | test-set agent | The pictures and their attributes (below) |
| `scenes/<id>/` | subject agents | `scene.json` (contract: `../phase3/SCENE_CONTRACT.md`), masks and depth |
| `subjects/<id>/<style>.{json,svg,png}` and `subjects/<id>/meta.json` | subject agents | Designed subject drawings, one per style (below) |
| `plates/<style>/<id>/` | style agents | `plate_ink.png` (3000 px), `plate_render.png` (1600 px), `plate_wire.png`, `plate.json` |
| `eval/` | evaluation agents | Scores, tags, analysis |

### Manifest entry (testset/manifest.json, a list)

```jsonc
{ "id": "moose_photo",            // <subject>_<medium>[_n]
  "group": "wildlife|nature|botanical|artwork",
  "category": "moose",            // owner's category: deer, elk, moose, fox, wolf, bear, owl, eagle,
                                  // heron, hawk, forest, river, mountain, waterfall, prairie, flowers,
                                  // leaves, trees, branches, illustration, woodcut, ink, vintage
  "kind": "animal|plant|landscape",   // what the subject stage must make
  "family": "ungulate|canid|ursid|felid|rodent|owl|raptor|wader|songbird|flower|leaf|tree|branch|landscape",
  "label": "moose",               // the maker's one-word confirmation
  "medium": "photo|painting|vintage_print|woodcut|ink|flat_illustration|generated",
  "habitat": "forest|wetland|river|mountain|prairie|savanna|garden|sky|snow|none",
  "attributes": {                 // judged by the test-set agent; used to find patterns
    "pose": "profile|three_quarter|frontal|back|flying|perched|lying|n/a",
    "subject_frac": 0.0,          // rough share of the picture the subject covers
    "background": "plain|simple|busy",
    "contrast": "high|medium|low",  // subject against background
    "count": 1,                   // number of main subjects
    "occlusion": "none|some|heavy",
    "notes": "anything distinctive, for example backlit, cropped by the edge, in snow"
  },
  "source": "dataset name and row, or 'generated: sd-turbo, prompt ..., seed ...'",
  "licence": "..." }
```

### maker.json (per picture)

```jsonc
{ "box": [x0, y0, x1, y1] | null, "label": "moose",
  "clicks": [ { "name": "eye", "xy": [x, y] }, ... ] }   // at most 7; source pixels
```

### Subject drawing (subjects/<id>/<style>.json)

This is the same format as `../phase3/p2b_face/out/<id>_<style>.json`, plus `kind` and `family`:

```jsonc
{ "subject": "moose", "style": "minimalist|japanese|nouveau", "kind": "animal|plant|landscape",
  "family": "ungulate", "units": "source pixels", "mm_per_px": 0.3,
  "curves": [ { "kind": "silhouette|eye|iris|ear|antler|beak|petal|leaf|stem|trunk|crown|layer|...",
                "closed": true, "fill": null | "dark|mid|light|eye|accent|sky|far|middle|near|water",
                "beziers": [ [[x,y],[x,y],[x,y],[x,y]], ... ] } ] }
```

- `fill: null` on the silhouette means the subject's main colour. A style may restyle, scale, place,
  mirror or simplify, but must not re-trace the picture.
- For **landscapes** the "subject" is a stack of designed layers (`kind: "layer"`, fill sky, far,
  middle, near or water), ordered back to front, plus optional accents (a sun, a single tree, a
  waterfall ribbon).
- `meta.json` records:
  - kind, family and maker inputs used;
  - the part of the picture covered;
  - a `quality` self-rating (good, weak or failed) with the reason;
  - any family rule that did not fit.

## Evaluation (done later, by agents who did not make the plates)

For every plate:
- **Recognisability.**
  - *Measured:* a zero-shot image classifier on the flat render. It ranks the true label among
    all the labels in the test set, and the result is compared with the same test on the source.
  - *Judged:* a reviewer sees only the plate and names the subject.
- **Artistic appeal**, judged on a 1 to 5 scale. 3 means competent but forgettable. Phase 3's
  average was 3.2.
- **Manufacturability**, measured with the harness:
  - cells and wires;
  - wire metres;
  - smallest cell;
  - cells under 6 mm²;
  - pieces under 10 mm;
  - free ends.

  These give a pass, warn or fail band (thresholds assumed).
- **Style distinctiveness**, judged: a reviewer sees the three plates of one picture without labels
  and names each style.
- **Failure modes**: tags from a fixed list, so they can be counted:
  - `subject_unreadable`, `wrong_species_read`, `anatomy_broken`, `silhouette_ambiguous`;
  - `traced_line`, `clutter`, `empty_unresolved`, `motif_pasted_on`, `motif_repeated`;
  - `colour_muddy`, `low_contrast`, `scene_misread`, `subject_too_small`;
  - `crop_bad`, `unbuildable_detail`, `pipeline_failed`.

Then the analysis cross-tabulates scores against group, family, medium, pose, background,
contrast and style.

Phase 3's composers designed for the reviewer's questions; you are being judged the same way.
