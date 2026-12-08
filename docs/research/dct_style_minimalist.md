# DCT style investigation 1 of 3: Minimalist

Research and design only; no code changed, nothing run. Written 2026-12-05.

Label key (AGENTS.md rule 4): **[src URL]** read in a web search summary this session (not a
full-page read; treat as indicative); **[code]** read in this repository; **[recalled]** general
knowledge, not re-verified; **[calc]** arithmetic from stated numbers; **[opinion]** my judgement.

Baseline: `docs/research/studio_style.md` calls Minimalist "detail slider high + strong smoothing
+ arc snapping" [code: section 2.1]. The owner found that too narrow. This report agrees it is
too narrow and says why: those are *geometry-only* moves on a design that already contains every
subject. A minimalist artist mostly **decides what is not there**. That decision needs scene
understanding, and the current size-ordered merge tree cannot make it [code: `sizeTree` in
`web/src/engine/outline.ts` orders merges by cell size and shared border only].

## 1. What a minimalist interpretation is

### 1.1 The moves an artist makes (the vocabulary)

1. **Selective omission.** Decide which subjects survive. Everything else is deleted, not simplified.
   Charley Harper's "I count the wings, not the feathers" is the standard statement: he kept the
   recognisable core, skipped anatomical detail, and kept the species accurate [src
   https://www.audubon.org/magazine/counting-wings]. Omission is a choice of *which wings to count*.
2. **Reduction to elementary forms.** Circles, arcs, triangles, straight lines, teardrops. Harper
   "distilled and simplified complex elements" into graphic shapes and bold colour [src same search;
   https://en.wikipedia.org/wiki/Charley_Harper].
3. **Flat colour fields, limited palette.** Three to six colours, no gradients, colour assigned to
   shapes rather than to light [recalled: Harper, Matisse cut-outs, mid-century poster art].
4. **Negative space.** The empty area is part of the composition; the subject can be defined only by
   what surrounds it. Figure-ground play is the core of Noma Bar-type and negative-space animal work
   [src https://www.creativebloq.com/illustration/negative-space-animals-are-minimalist-delight-5132775;
   it also warns that minimalism must "do something clever", not merely be sparse].
5. **Few long confident lines.** One clean line hides no mess; restraint is unforgiving of a wobble
   [src https://www.atomm.com/blog/2564-minimalist-poster-art, via search summary].
6. **Emphasis by isolation.** One accent colour or one detail (an eye, a berry) in an otherwise
   quiet field [recalled: standard poster practice; opinion that it maps well to enamel].
7. **A single continuous line.** Picasso's one-line animal drawings, widely imitated in current
   one-line animal prints [src https://www.redbubble.com/shop/animal+line+art+posters (marketplace,
   shows demand only)]. In wire this has a hard geometric meaning, see section 4.

I found no cloisonné or enamel piece described as "minimalist" with a reliable source. Nearby,
traditional Japanese *shippo* is sparse and has large field cells [opinion; see the Japanese
sibling report]. So the style is a *translation* from poster and print art, not an existing
enamel tradition. That is a risk for credibility and an opening for the product [opinion].

### 1.2 Two artists, one scene: "fox in a forest"

Source: a fox standing in a clearing, a dozen birches behind, ferns, a low hill, leaf litter,
a mid-day sky. Same photo, two different minimalist briefs [opinion, modelled on the sources above]:

| | Artist A: "count the wings" (Harper-like) | Artist B: "the empty field" (silhouette and horizon) |
|---|---|---|
| Who survives | Fox, three birch trunks, one fern, one leaf cluster. Hill omitted | Fox only, plus one horizon line. Trees reduced to two thin verticals at the frame edge, or gone |
| Shape vocabulary | Fox = two triangle ears, teardrop body, circle eye, one big arc for the tail. Trunks = tapered rectangles. Leaves = repeated ellipses | Fox = its own contour, simplified to about 12 long arcs. No interior shapes except the eye |
| Palette | 5: rust, cream, two greens, charcoal | 2 or 3: one ground tone, one fox colour, one accent |
| Negative space | Filled with a few pattern shapes (rhythm) | Most of the piece is one flat field |
| Wire character | Many short closed shapes, each geometric (circles, straight segments) | Few long lines, large cells, one long horizon wire |
| What the maker feels | Playful, graphic, busy-but-simple | Quiet, still, expensive-looking |

The point for the engine: A and B differ in *what is kept* and *what the shape language is*, not in
smoothing strength. Run through the same slider they would collapse into one result. This is the
owner's "genuinely different interpretation" [owner's words, task brief].

## 2. Decomposition into operations

Pipeline entry points in our code [code]: (i) **ink producer**: anything that makes the ink mask
(`ingest.ts` today; D15 says the ink is the source of truth); (ii) **op batch**: a list of existing
ops (`set_wall`, `merge`, `set_color`, `add_stroke`, `set_level`), all naming places in mm;
(iii) **wall transform**: a view over walls like `set_style`, which leaves the ink untouched.

| # | Operation | Class | Inputs -> outputs | Enters at |
|---|---|---|---|---|
| 1 | Subject matte / salient object | Scene understanding | RGB -> soft matte or mask of the main subject. U2-Net family (`u2netp` is small) or MobileSAM point-prompt | Ink producer (silhouette) or importance map |
| 2 | Part and object segmentation | Scene understanding | RGB -> N masks (SAM-type automatic mask generator); optional class labels from a VLM or detector (Grounding-DINO-type, Florence-2-type) | Importance map; geometric fitting |
| 3 | Subject naming and ranking | Scene understanding (VLM) | RGB (or thumbnails of masks) -> "fox (subject), birches (support), fern, hill, sky (ground)" with a ranking | Importance map. A maker click on the subject can replace it entirely |
| 4 | Layer by depth | Scene understanding | RGB -> relative depth (Depth Anything V2-small type) -> foreground / mid / far bands | Importance map; "subject + horizon" |
| 5 | Importance score per region | Geometry + 1-4 | masks + saliency + centrality + log area + class weight + contrast to neighbours -> scalar per base cell | New field on cells (`importance`), schema bump |
| 6 | **Merge by importance** | Geometry on the graph | base cells + importance -> new merge tree in which low-importance cells dissolve into the neighbour that survives | Wall transform / level source. Replaces size as the ordering when a minimalist candidate is active |
| 7 | **Omit region** | Geometry (needs 5) | places in mm -> `merge`/`set_wall wire:false` ops; the omitted area takes the ground colour | Op batch (exists today) |
| 8 | Palette reduction | Geometry | RGB + masks -> k Lab colours (k = 2..6), each cell assigned one | Op batch of `set_color`; the colour plan, which outline art never had [code: outline cell colours are "arbitrary tints"] |
| 9 | Arc and line fitting | Geometry | each wall polyline -> circular arcs and straight lines within tol_mm (Taubin/RANSAC circle fits, Douglas-Peucker already in `arcs.ts`) | Wall transform (class M in the proposal). Needs `max_shift_mm` raised: it is 0.8 mm now and fixed [code] |
| 10 | Primitive snapping | Geometry | closed region -> circle, ellipse, triangle, rectangle or none, if the fit residual is small | **Ink producer**: redraw the shape into the ink, because a wall transform cannot change which cells exist |
| 11 | Straightening / alignment | Geometry | near-vertical, near-horizontal, near-parallel walls snapped; equal radii unified | Wall transform |
| 12 | Single-line routing | Geometry | subject contour + horizon -> one path, no self-crossing, ends at frame or closes | Ink producer (`add_stroke` batch on an empty ink) |
| 13 | Recomposition crop | Geometry + 5 | importance map -> thirds-aligned crop box | Crop step (exists, `crop.ts`) |
| 14 | Diffusion restyle | Generative imagery | RGB + prompt -> flat-poster image; then ingest reads it as artwork | Ink producer (via `ingest.ts` + quality gate). **Not recommended here** |

Why 14 is not needed for minimalism [opinion]: every minimalist move above is selection and
geometry applied to measured regions. A generative model reinterprets and invents, which breaks
"the artist decided which boundaries matter" (AGENTS.md section 1) and carries provenance
questions the proposal already parked (STUDIO_PROPOSAL section 6). Use ML to *understand* the
picture (1 to 4), not to *redraw* it.

Cost split [opinion]: 5, 6, 7, 9, 11 are cheap and run in the browser. 1 to 4 are models:
server-side is acceptable per the brief; small ONNX models could also run in-browser via
onnxruntime-web if wanted later (not investigated).

## 3. A candidate family for one source

One source, five candidates. Each is a *pipeline preset*, not an adjective. Knobs are phrased
for the maker (see the owner's feedback: name things by what they get, keep checks quiet) [memory:
owner's first-use feedback]. The maker still decides subject, omissions, colours and every final edit.

**A. Silhouette** ("just the animal")
- Pipeline: 1 (matte of the chosen subject) -> contour -> 9 (arcs) -> ink = subject outline + frame;
  8 gives two colours (subject, ground).
- Knobs: *Which subject* (chips named by the VLM: fox, tree...); *How simple the edge* (arc tolerance
  0.3 to 3 mm); *Keep the eye* (on/off, a single small closed loop); *Ground: plain or one horizon*.
- Maker decides: the subject, whether the matte is right (edit by `add_stroke`/`merge` as today).

**B. Three-tone fields** ("the scene as three colours")
- Pipeline: superpixels (SLIC) -> k-means in Lab, k = 3 -> merge regions below an area floor (large,
  tens of mm2 at 305 mm) -> 6 by importance, so a small bright subject is not eaten by a big dull
  background -> boundaries -> ink; 8 supplies the colour plan.
- Knobs: *Number of colours* (2 to 6); *Smallest patch* (mm); *Protect the subject* (importance on/off).
- Maker decides: palette colours (swap hues), which patch is promoted to accent.
- Note: this is the one candidate that works on photographs, since it needs no outline [opinion].

**C. One line** ("draw it without lifting the pen")
- Pipeline: 1 -> contour -> 9 + 11 -> route as one path with the horizon spliced in where they meet ->
  `add_stroke` on an empty ink. Output has two or three big cells.
- Knobs: *Line weight is fixed by the wire* (not offered); *How much of the animal* (outline only /
  plus back-leg and tail detail); *Include horizon*; *Open or closed* (see section 4).
- Maker decides: where the line starts and ends, which detail inside is worth a second line.

**D. Geometric shapes** ("count the wings", Artist A above)
- Pipeline: 2 (SAM masks) + 3 (names) -> keep top-N by 5 -> 10 (snap each to circle, ellipse,
  triangle, rectangle, else arcs) -> arrange by painting snapped shapes into the ink -> 8 limited palette.
- Knobs: *How many things* (top N by importance); *How geometric* (0 = traced, 1 = every shape forced
  to a primitive); *Allowed shapes* (circles, triangles, rectangles); *Repeat leaves* (same shape reused).
- Maker decides: N, which shapes to keep, shape-by-shape override (swap triangle for traced).
- Riskiest candidate: shape fits on real animal parts can look wrong or comical [opinion].

**E. Subject and horizon** ("the empty field", Artist B above)
- Pipeline: 1 + 4 (depth bands) -> subject silhouette (as A) + one or two far-band edge lines (ridge,
  horizon, as 9-fitted long arcs) -> 13 (recompose subject onto a third) -> everything else merged
  away by 6.
- Knobs: *Where the animal sits* (thirds, centre, drag); *How many lines behind it* (0 to 3);
  *Ground colour*; *Accent* (one chosen cell).
- Maker decides: the placement (crop), the accent. Most of the piece is one cell.

Diversity check [opinion]: the family should be spread on measurable axes (section 4 metrics: wire
count, cell count, corner density, longest wire, share of area in the largest cell, number of
subjects kept). If two candidates land within a few percent on all axes, drop one; show the
numbers in plain words ("1 animal, 14 wires, 3 colours"), never a style percentage [proposal
section 6: measured statistics, not "80 % minimalist"].

## 4. Manufacturability

Flat wire 0.28 x 1.0 mm on edge, hand-placed on a stamped line [code: LIMITS; AGENTS.md]. Sharp
folds are easy and never a warning [memory: stamp-and-place decision, D30]. So minimalism's
straight segments and corners are the cheap case; the pressure is **at the other end**: size.

Scale: at 305 x 305 mm the art window is about 6.5 times the 47 mm width of the card [calc], so
wires are 6 times longer for the same drawing and cells are about 42 times larger by area [calc].
The current limits are all *lower* bounds (3 mm2, 1.1 mm) [code]; none bounds cell size above.

Large cells by medium (all [opinion] unless sourced; evidence for large-piece fill is thin in
the repo, see `docs/research/studio_manufacturing.md`):
- **Coloured sand / cement:** large flat areas are easy to fill but show tool marks and uneven
  settling; edge wicking at the wire is the visible defect [opinion].
- **Resin:** self-levelling, but a large open cell has a meniscus and doming at the wire and
  needs overflow control; depth over a large area costs resin and risks a visible level difference
  between neighbouring cells [studio_manufacturing: "meniscus/doming"; vendor claims there are
  unverified].
- **Vitreous enamel:** large unbroken enamel areas are a firing risk (warping, cracking, need for
  counter-enamel on the back) [recalled; the repo cites a Ganoksin large-cloisonne article it did
  not read in full]. Historically wire in big fields is often added to break up large areas
  [recalled in studio_style.md section 2.1, unverified]. This is the one place where minimalism
  conflicts with the medium: **a minimalist enamel piece may need a deliberate "break-up" wire in
  the large field**, which is a design decision for the maker, not something to auto-insert.

Wire consequences:
- **Long wires** are good for a confident line but hard to keep fair by hand over 300 mm. A long
  straight is harder than a long gentle arc, because a 0.28 mm flat strip shows every wobble [opinion].
  Fitting (op 9) should *prefer arcs over straights* unless the straight is exactly aligned to the
  frame or a neighbour.
- **Few junctions** simplify placing (fewer T-joins) and make `chainWires` chains long [code].
- **Single continuous line:** crossings are forbidden [code: `findCrossings`; the review treats
  them as errors], so a "one-line drawing" that crosses itself cannot be built as one wire. The
  honest wire translation is a *non-self-crossing* path: closed loop, or an open path whose two
  ends land on the frame. An open end in the middle of a cell is a "free wire" that does not stand
  unaided [code: `free_wire`, `dangling` issues]. Route in step 12 accordingly.
- **Free strokes** (an eye, a whisker) are the minimalist accent, and also the most fragile.

Checks that matter for this style (existing in `review.ts` unless marked new; **default quiet**,
shown in review mode, per the owner's feedback):
1. Crossings (hard). 2. Free or dangling wire ends (the single-line failure). 3. Small loop, short
wire (the "keep the eye" accent). 4. **New: largest unbroken cell** (area and inscribed width),
reported with the medium, with *assumed* limits per medium and no number shown as fact. 5. **New:
longest wire** and longest straight run, as information for the build sheet, not a gate (D28: no
wire budget). 6. **New: omission summary**: "kept 1 of 6 subjects; removed fern, hill, sky details"
so the maker can restore a subject (it is an op, undoable) [opinion].

## 5. Prototype plan (not run)

Goal: show 4 candidates (A, B, D, E; C if time) side by side from one original image, each as an
ink mask PNG for the repo engine, plus the interpreted wire preview.

Test image (original only, rule 5): a hand-authored SVG scene (fox-like quadruped, birches, ferns,
hill) rasterised at 2000 px, authored for this purpose so there are no licence questions. Add one
photograph path for B only, if the owner supplies his own photo or a public-domain one.
Because it is a drawn scene with known layers, ground-truth masks exist and the models can be
scored against them (IoU) as a bonus.

Environment: this machine has `onnxruntime` but not OpenCV, scikit-image or torch [code: checked
this session]. Install `opencv-python-headless`, `numpy`, `scikit-image`, `scipy`, `Pillow`; optional
`rembg` (U2-Net/`u2netp` ONNX), a MobileSAM ONNX export (about 40 MB, encoder about 28 MB) [src
https://github.com/ultralytics/ultralytics/blob/main/docs/en/models/mobile-sam.md;
https://huggingface.co/moonbox-dev/MobileSAM-ONNX], Depth Anything V2 small ONNX (about 25 M
params, [recalled]), and for naming either a small VLM (Florence-2-base type, [recalled]) or a
simple "click the subject" stand-in, which is what the product should offer anyway.

Steps (each writes a PNG into scratch; scripts in `/tmp/claude-0/s/847422254891/scratchpad/dct/style_minimalist/`):

| Step | Method | Expected CPU time (all [recalled] unless marked) |
|---|---|---|
| 0 | Rasterise SVG, downscale to 1024 px working copy | under 1 s |
| 1 | Matte: `u2netp` via onnxruntime | 1 to 3 s |
| 2 | MobileSAM encoder once, automatic mask grid 16 x 16 | encoder about 3 s on a laptop-class CPU [src moonbox-dev/MobileSAM-ONNX summary]; decoder grid 10 to 30 s |
| 3 | Depth, small model, 518 px | 2 to 6 s |
| 4 | Importance map: saliency x centrality x log area x class weight (class weight hand-set in the prototype) | under 1 s |
| 5 | A: contour + `approxPolyDP` + circle/line fit (RANSAC) -> rasterise at 0.2 mm line width | under 2 s |
| 6 | B: SLIC (about 800 superpixels) -> Lab k-means k=3 -> merge-by-importance with area floor -> boundaries | 2 to 5 s |
| 7 | D: top-N SAM masks -> fit circle, ellipse (`fitEllipse`), triangle (`minEnclosingTriangle`), rectangle; keep if residual < tol else arcs | 2 to 5 s |
| 8 | E: matte contour + ridge line from depth band edge -> fit long arcs -> offset subject to third | 2 to 4 s |
| 9 | Write ink PNG per candidate + montage; feed ink to `interpretOutline` via a small node script to count wires, cells, longest wire | 1 to 3 s each |

Total about 1 to 2 minutes on a 4-core CPU, dominated by SAM [calc from the rows]. Output: a
montage, a table of the section 4 metrics per candidate, and a list of failures for the report
(where did the fit look wrong?). Success test: do two candidates look like different *artists*, and
does each ink mask survive `interpretOutline` without crossings?

Rule 8 (look at the picture) applies: the verdict is the montage, not the metrics.

## 6. Risks and open questions in the design

- **Importance is a guess.** Saliency models rank what draws the eye, not what the maker values. The
  fox may rank under a bright flower [opinion]. Mitigation: one-click "this is the subject", which
  overrides everything and costs no model.
- **Merge by importance needs a graph change** (a per-cell field and a second merge order). It is a
  `DESIGN_GRAPH` schema bump (AGENTS.md rule 1), so it must be decided before building anything.
- **Primitive snapping rewrites the ink.** The ink is the truth (rule 10), so snapped shapes become
  ink and later edits work on them normally; the op log must carry the candidate id and knobs so
  "regenerate" is possible, which the proposal handles as "store the result" [STUDIO_PROPOSAL section 6].
- **Minimalism at 305 mm is partly unproven in the medium** (large-cell fill). The prototype
  proves the pattern side only; the physical side needs the owner's bench.

## Top recommendations

1. **Treat Minimalist as "decide what survives, then simplify what is left"**, not as a smoothing
   preset. Build the importance map and merge-by-importance first (ops 1, 5, 6); it is the piece the
   baseline report lacks and the other two styles also need (omission of background).
2. **Use ML to understand, not to redraw.** Matte, SAM-type masks, depth, optional VLM naming; no
   diffusion. Always give the maker a one-click "this is the subject" that bypasses the models.
3. **Offer a family of five pipelines (A to E), not one slider**, spread on measured axes, shown with
   plain counts ("1 animal, 14 wires, 3 colours").
4. **Prototype A, B, D, E on an original scene on CPU** (about 2 minutes per image) before any
   design-graph change.
5. **Add three quiet checks**: largest unbroken cell per medium (assumed limits), self-crossing and
   open-end routing for one-line, omission summary. Keep them off the canvas by default.
6. **Do not auto-insert break-up wires in large fields.** Offer it as a maker's choice when the
   medium is vitreous enamel.

## Questions for the owner

1. For the flagship, is the medium decided (sand/resin versus enamel)? Large-cell rules and the
   "break-up wire" question depend on it.
2. Should a minimalist candidate be allowed to **change the composition** (crop, move the subject
   to a third), or only reduce what is in the frame?
3. Is a **single continuous wire** wanted as a literal build target, or only as a look? (Crossing
   rules make a literal self-crossing line impossible.)
4. Do you want the maker to **pick the subject by click** as the main path, with a VLM name only as
   a convenience? That lowers model cost and removes the biggest quality risk.
5. Is **colour** part of the candidate (a three-tone plan with `set_color` ops), or does DCT stay
   outline-first with colour chosen later?
6. Is a server-side model call acceptable for this style's candidate step, given that candidates
   are saved results and the editor stays in the browser?

## 7. Prototype results (run 2026-12-05, CPU, 2 threads, shared box)

Everything below was run for real [measured]. Scripts: `/tmp/claude-0/s/847422254891/scratchpad/dct/style_minimalist/gen.py`
and `sheet.py`; ink masks in `.../style_minimalist/ink/`, harness output in `.../out/`, contact sheets in
`.../sheets/{fox,heron,handfox,waves}.png` (source + four candidate patterns, each labelled with the
harness's cell, wire and wire-length counts at `--size 305`). Images: `ill_fox_forest`, `ill_heron_reeds`,
`hand_fox_ferns` (scan-style linocut drawing), `svg_waves_mountain`. Candidate C (one line) was not built.

Models: SAM ViT-base (`facebook/sam-vit-base`, not MobileSAM: the transformers path was the quickest to
run), Depth Anything V2 Small (`depth-anything/Depth-Anything-V2-Small-hf`), OpenCV k-means in Lab. No
VLM; the subject was chosen by 4 to 6 hand-placed click points (the "maker clicks the subject" path).
Ink was drawn at 2000 px, 0.9 mm line, then run through the repo engine unmodified.

**Timings [measured, 512 to 1024 px working size]**

| Step | Time |
|---|---|
| SAM image encode (once per image) | 11 to 22 s (varies with box load) |
| SAM subject from clicks | 0.3 to 0.7 s |
| SAM 7 x 7 point grid decode | 10 to 13 s |
| Depth Anything V2 Small | 3 to 4 s |
| A, B, D, E geometry (OpenCV) | 0.01 to 1.4 s each |
| Engine (`interpretOutline`) per candidate | 1.0 to 2.2 s |
| Whole image, all four candidates | about 35 to 45 s |

**What worked**
- **A, silhouette (needs SAM, or a matte):** the fox and mountain outlines are clean after a 5 px blur and
  a 3 px polygon simplification. Result: 2 cells, 1 wire (718 mm) on the fox. This is a real, buildable,
  unmistakably minimalist pattern, and the engine accepts it with no edits. The heron lost its crown and
  reads a little like a duck: the mask is good enough to be a candidate, not to be final.
- **B on a high-contrast drawing:** `hand_fox_ferns` with k = 2 gives the best single result of the whole run: the fox face
  as one field with eyes, nose and ear shadows as small islands, 20 cells, 19 wires. The fern background is
  gone. It needed no model at all. The "importance" idea worked in miniature: patches inside the subject
  kept a 0.15 % floor, background patches a 2 % floor [code in `gen.py`].
- **E, subject + far line (needs SAM and depth):** fox 6 cells and heron 5 cells: a quiet field with
  one subject and one or two long lines. The heron version is the nicest composition of the run.
- On the **flat SVG art** (waves/mountains) A and B are cheap and legible: B (k = 4) kept mountain, sun and
  both trees as five cells; A kept only the mountain range.

**What did not work**
- **B on the colourful illustration and the painted heron** (k = 3 or 4): blobby, noisy regions, 43 cells
  and 4.8 km of wire on the fox. Colour clusters follow texture, not objects. Lab k-means without a
  semantic prior is not minimalism; it needs the subject mask and a much larger area floor, or a smarter
  merge (op 6).
- **D, geometric shapes (my version):** poor on every image. A 7 x 7 SAM grid yields masks that are parts of
  textures (grass, bark), and snapping them to hull-polygons produced jagged, arbitrary shapes
  (74 cells, 83 wires on the fox; 4.5 km). Only the sun circle and the triangular trees on the SVG snapped
  as an artist would. The "kinds" list shows most shapes fell through to a generic polygon. This candidate
  needs semantic parts (a detector or VLM naming "ear, tail, trunk") and a shape library, not an unsorted
  grid. **Do not judge the concept by this result.**
- **A on the scanned drawing:** SAM merged the fox with the fern background (a huge blob). Dense line
  art defeats a click prompt; the colour-field route (B) worked there instead.
- Ink touching the picture border produced thin slivers in a few E and D cells.

**Which candidates are genuinely different interpretations**
- **A, B (on the drawing) and E are different artists:** A is the animal alone; B is the animal's *features* as
  coloured patches; E is the animal in an empty field with one long line (wire: 1 / 19 / 5 for the fox-face case).
  They differ in what is kept, in wire count (an order of magnitude), and in composition.
- **A and E share the same silhouette** (E is A plus a far-line and a different smoothing). Treat E as a
  *variation* of A unless the far line carries meaning; on the fox the depth-derived line was an arbitrary
  vertical edge, so E is weaker there than on the heron.
- B and D on the illustrations are not interpretations, they are noise. Do not offer them.

**What needs models and what does not**
- No model: B on high-contrast art, all fitting and smoothing, palette reduction, area floors, merge by
  importance once an importance map exists.
- Model required: A and E (subject mask; SAM with 4 to 6 clicks worked, an automatic matte such as U2-Net
  is untested here), E's far line (depth; 3 to 4 s), D (semantic parts, not built).
- Server or browser: all models here ran in under 25 s on 2 CPU threads, so a server is comfortable; a
  small matte model in the browser is plausible, SAM ViT-base (about 375 MB) is not [opinion].

**Manufacturing read of the results [measured via harness, assumed limits]**: A, E and B on the drawing have
no cell under 3 mm2 and wire runs of 0.7 to 3 m for a 305 mm piece. Cells are large (the fox silhouette's
background cell is 17,846 mm2 at the smallest): the new "largest unbroken cell" check (section 4) would
fire on A and E for every medium. That is the right outcome for a minimalist piece and means the check must
inform, not block.

**Updated recommendations**
1. Keep A (silhouette), a smarter B (subject-aware tone fields) and E (subject + one meaningful line) as the
   minimalist family. Re-run D only with semantic parts.
2. A click-the-subject UI is sufficient for A and E. Ship that before any automatic subject choice.
3. B must use the subject mask and a large floor outside it; plain k-means is a demonstration, not a product.
4. Next experiment: automatic matte (U2-Net or RMBG) versus 4-click SAM; a VLM or detector for D's parts;
   a meaning-based far line (the actual horizon or ground edge) for E; ink that never touches the border.
