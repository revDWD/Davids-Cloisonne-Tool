# Phase 3: can we generate a beautiful design?

2026-12-11. This answers the owner's phase 3 brief (`DECISIONS.md` DCT16 to DCT19): from one
picture, generate three recognisably different cloisonné interpretations by making composition and
design decisions, not by tracing.

Evidence labels:
- **Measured**: software numbers from the outline engine harness.
- **Judged**: an independent reviewer looked at the renders.
- **Assumed**: neither of the above.

Nothing here is bench-tested. The images are kept outside the repository; two of the four sources
are third-party pictures. Results are described in words.

## 1. The answer: partly

From four pictures we generated twelve plates: leopard, squirrel, heron and fox, each in
Minimalist, Japanese-inspired and Art Nouveau.

**Judged:** an independent reviewer, who did not see how they were made, gave these scores.

| | Minimalist | Japanese-inspired | Art Nouveau |
|---|---|---|---|
| Leopard (oil painting) | 2 | 2.5 | 3.5 |
| Squirrel (photograph) | 3.5 | 3.5 | 3.5 |
| Heron (flat test art) | 3.5 | 3.5 | 4 |
| Fox (flat test art) | 3 | 2 | 3 |

The scale is 1 to 5, where 3 means competent but forgettable. The average is about 3.2.

The same leopard and squirrel produced 676 and 942 traced cells in phase 1. They are now designed
plates, and three of the four animals read at a glance in every style. In the reviewer's words,
the three styles are "recognisably different for every animal; a non-expert would tell them apart
immediately".

**What works:** the software makes good layout and style decisions. It chooses what to keep and
what to drop, uses asymmetry, diagonals, empty space and disciplined palettes, and supplies the
ornament.

**What does not:** it does not yet draw a beautiful animal.

The answer is "partly", and the reviewer and all three composers reached it independently.

## 2. What was built

There are four stages. Each one is a prototype in `explore/phase3/`.

1. **Scene.** Finds the subject, the support (branch, log, ground), secondary animals and the
   setting, and ranks them by importance.
   - Writes `scene.json`, a contract that keeps detection separate from design.
   - Uses Grounding DINO tiny for boxes, SlimSAM for masks and Depth Anything for depth.
   - Subject and support were found well. The species labels were wrong: three animals came out
     as "wolf". A one-word confirmation by the maker fixes this, which DCT17 allows.
2. **Designed line.** Turns the subject mask into a designed silhouette:
   - fits curves section by section, with a tolerance set by local width;
   - exaggerates identifiers;
   - draws separation arcs between parts.
   - **Judged:** much better than the mask. The squirrel's tail becomes one curve.
3. **Face and identifiers.** Fits family templates for the face: cat, rodent, canid and wading
   bird. The leopard's rosettes are designed as broken rings of three to five crescents.
   - This was the biggest gain on the leopard: it now reads as a leopard.
   - It needed four to seven feature points per animal, placed by hand, because the pose model
     (ViTPose++) was too inaccurate. That is more than DCT17's "a click to confirm".
4. **Composition and style.** One programme per style. Each decides what to keep, drop and invent,
   then sets crop, placement, setting shapes, colours and wires. The rules come from the research
   (section 3).
   - Measured sizes:
     - Minimalist: 6 to 31 wires.
     - Japanese-inspired: 25 to 94 cells.
     - Art Nouveau: 153 to 227 cells, 11 to 13.5 m of wire.
   - No plate has a cell under 3 mm².

## 3. What survives abstraction

Research by three agents is in `research/dct_p3_wildlife_art.md`, `dct_p3_glass_cloisonne.md` and
`dct_p3_style_grammars.md`. It drew on illustrators such as Charley Harper, on stained-glass
pattern practice, on Japanese prints, on Art Nouveau glass and on enamellers' accounts. The
reports say which sources were read only as search summaries.

What survives, in order:
1. The silhouette, protected above everything else.
2. The eye, always.
3. A few identifiers per species: rosettes, a tail plume, a dagger beak, dark ears and a white
   ruff.
4. One support.
5. At most one or two setting devices.

What does not survive:
- Fur texture is dropped, unless it is an identifier. Then it becomes a designed motif of 20 to 60
  marks.
- The background is dropped, or turned into bands or a disc.
- Light becomes two to four values.

Budget:
- The cell budget is about 40 to 120, with 55 to 75% of the area on the subject.
- Every wire ends on a wire.

Style grammars, in brief:

| | Minimalist | Japanese-inspired | Art Nouveau |
|---|---|---|---|
| Subject | Large, calm, frontal, 45 to 75% of the panel | Small, off-centre, low, looking into empty space | Centred, framed, haloed |
| Setting | One support plus one band or disc | Disc, mist or water bands, one cropped sprig, an empty quadrant | Arch or oval frame, whiplash support, foliage border, frieze |
| Line | Few long confident curves | Calligraphic, tapering | Variable-width contour, spirals |
| Colours | 3 to 6, one accent | 5 to 8, one saturated accent | 6 to 10 jewel tones; the halo contrasts strongly with the subject |
| Wires | 8 to 30 | Moderate | 90 to 250 |

The grammars produced the difference between the styles on their own. The documented drift (a
small Minimalist subject starting to look Japanese) was prevented by the subject-size rule.

## 4. What limits the result

Ranked by the reviewer; the composers agreed:

1. **The subject drawing.**
   - The animals are smoothed traces, not designs. The reviewer found ragged tail tips, bites out
     of necks, mushy heads and stub legs.
   - The Minimalist leopard reads as a bear or an anteater, and the Japanese fox as a badger.
   - All three styles start from the same silhouette, so the animal is drawn alike in every style.
     A designer would draw it differently for each.
   - Composition cannot repair this. Every composer named it as their ceiling.
2. **Stock motifs.**
   - The sun disc appears in nine or ten of the twelve plates.
   - The rows of identical antelope read as clip art, and the Nouveau frame is the same for every
     animal.
   - The motifs are generic rather than chosen for the subject.
3. **Wandering interior line.** The hairline rosette loops, nested contour bands and the Nouveau
   fox's offset lines look traced and would be hard to build.

What the reviewer did not see:
- **Every plate was tuned by hand.** The rules chose which elements to use and the budget. The
  composers set by eye:
  - positions, sizes, branch control points and disc placement;
  - every palette;
  - hand-drawn antelope and log motifs.
- The 25 L* contrast rule was checked by eye, not computed.
- Generality is therefore **unproven**: no plate was made from an unseen picture without tuning.
- The composers say the hand work was mostly spatial relations: a paw meeting a branch, a tail
  overlapping a moon, mist clearing a muzzle. Each fix took a look and a correction, about 8 s
  per render.

## 5. Proposal: a candidate generator

The prototypes suggest this shape of system.

```
picture -> scene (automatic; maker confirms species with one word)
        -> subject designs, one per style          <- the open problem
        -> composition search per style: grammar as constraints, many layouts,
           render, score, keep the best 2 or 3
        -> 6 to 9 candidates shown side by side; the maker chooses
```

### 5a. Composition search (ready to build as a prototype)

Replace the hand-set coordinates with a search:
- The grammar gives ranges: subject size and anchor, disc position and overlap, band heights,
  support angle and where it is cropped.
- The search samples layouts and renders each one. The cost is cheap: **measured** at about 8 s
  per plate offline. **Assumed:** much less for a low-resolution preview.
- Each layout is scored by automatic checks:
  - contact: feet on the support, nothing floating;
  - overlap: the disc does not cover the face, and mist clears the muzzle;
  - the empty quadrant (Japanese);
  - L* contrast between neighbours;
  - the budgets;
  - a "does the animal read" test (a zero-shot image classifier on the flat render, as a
    stand-in for the reviewer's first question).

This also answers the repetition problem:
- Motifs come from a small library per habitat (savanna, woodland, wetland), not per style.
- The library has rules against reuse, such as at most one disc among the three candidates.

**Assumed:** most of the hand tuning in section 4 can be written as these checks. That is what
the next experiment would test.

### 5b. Designing the subject (needs the owner's direction)

There are three routes:

| Route | What it is | For | Against |
|---|---|---|---|
| A. Designed templates | A designed drawing per animal family and pose, in each style, made once by a person. It is fitted to the detected subject and recoloured to its markings. | Most likely to be beautiful. Light in the browser. Each style draws the animal differently, which the reviewer asked for. | Needs a library: one drawing per family and pose per style. Covers only the families in it. Needs pose; the pose model failed, so for now that means 4 to 7 clicks. |
| B. Generative redraw | An image model draws a flat, stylised animal from the picture's silhouette and species, per style. The result is then simplified into wire. | General: any animal, any pose. | DCT9 says no server inference: about 1 to 2 GB of models in the browser through WebGPU (**assumed**), or reopen DCT9 for this step. Anatomy is unreliable. The earlier rounds generated their test art with this kind of model (`explore/gen_testset.py`, sd-turbo on CPU), so it works offline. |
| C. Better line from the mask | Continue the current route: anatomical shape priors per family, limb simplification, cleaner tips. | Small steps on what exists. | The reviewer and all three composers judge this to be the ceiling. It stays a smoothed trace. |

**Recommendation:** a head-to-head test of A and B, without per-image hand tuning.
- Run it on the same four animals plus two pictures no one has seen.
- Use the 5a composition search, and score with the same independent reviewer brief.
- For A, start with one family (big cats or wading birds) so the library stays small.
- Drop C as the main route.

## 6. Open questions for the owner

1. Which subject route (5b) should the next round test: A, B or both?
2. If B wins, may the subject-redraw step reopen DCT9 (no server inference) for a server step? Or
   must it stay in the browser, with a download of 1 GB or more?
3. Are four to seven feature clicks per animal acceptable until a better pose model is found? It
   is more than DCT17's "a click to confirm".
