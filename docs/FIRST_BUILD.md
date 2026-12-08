# First build: two heron plates (2026-12-08)

The owner chose two plates from the style gallery to build first (DCT15): **Minimalist M3**
(silhouette on a low horizon with a water band) and **Japanese-inspired J3a** (off-centre heron,
red sun, reeds, flowing water). This file records what was prepared for that build.

The PDFs, SVGs and renders are not in this repository (AGENTS.md rule 3). The owner received them
directly. The code that makes them is in `explore/gallery/build/` (outline cleanup) and
`explore/gallery/kit/` (build package).

Evidence level: nothing is bench-tested. Lengths, areas and bend radii are measured in software.
Cut allowance, sand depth and density, and every build step are assumed or suggestions, and the
sheets say so.

## Outline cleanup (software-checked; before and after compared by eye)

- **Tail.** The tail ended in a torn-looking edge; it is now one smooth point. The beak gap, the
  gap between the legs and the leg joint are untouched. The bird moved at most 0.4 mm.
- **J3a wing wires.** The two wandering interior wires became two deliberate curves along the
  folded wing.
- **Legs.** Thickened 1 px a side below the thigh. Both legs stay closed cells. The narrowest leg
  cell is about 2.5 mm between wire edges, typically 3.6 mm. These are the tightest cells on both
  plates, and the sheet suggests a fine-tip applicator.

## Build packages

Per plate, the package holds:

| File | Contents |
|---|---|
| Full-size pattern | 300 x 300 mm at 100% on one 13 x 19 in sheet. Only pattern lines inside the frame; registration crosses and 100 mm / 4 in scale bars outside it |
| Letter tiles | The same pattern on 2 x 2 US Letter tiles with 15 mm overlaps, plus an assembly page. Every alignment mark is outside the frame; inside it, tiles are aligned on the pattern lines |
| SVG | The pattern in mm |
| Build sheet | Cover and materials; colour plan with jar letters per cell and sand per jar; wire map and table in placement order; build steps |
| JSON | All the numbers |

| | M3 | J3a |
|---|---:|---:|
| Cells | 7 | 32 |
| Jars | 4 | 6 |
| Wires, including the 300 mm frame | 8 | 32 |
| Wire measured | 2.69 m | 4.57 m |
| Wire cut (+10% +10 mm each, assumed) | 3.04 m | 5.35 m |
| Wire to buy (+15%) | 3.50 m | 6.15 m |
| Sand at 1.5 mm depth, 1.4 g/cm³ (both assumed) | 189 g | 189 g |
| Smallest cell | 22.4 mm² | 17.9 mm² |
| Short wires under 10 mm (flagged) | 1 | 7 |

- **Scale.** Checked in software at 300 dpi: the frame measures 299.97 mm on the full-size sheet
  and on the assembled tiles.
- **Independent review.** A reviewer that had not seen the work checked both packages twice. The
  first pass found one must-fix and several should-fixes; all are fixed:
  - alignment crosses inside the frame on the tiles
  - wires not numbered in placement order
  - fill depth stated without the wire height
  - no frame join described
  - areas described as excluding wire
  - a 1.4 mm stub listed as a wire
  - small-ring bends shown as "sharp"
- **Text size.** The reviewer's estimate that text was under 8 pt was wrong. Measured from the
  PDFs, all text is 8 to 15 pt.

## Found on the way

- **Harness bug.** The exploration harness assembled each wire's polyline by concatenating its
  walls in list order, which retraced some walls. This made some printed wires up to 30% too
  long. The kit now rebuilds wires from walls, each wall used once.
- **Card app not affected.** The card app's `chainWires` sums each wall once, so its wire
  lengths are correct; only the harness's polylines were wrong.
- **Overlapping reeds.** In J3a the reed blades overlap each other and the water lines. Where they
  cross, wires meet at junctions, leaving seven short pieces (3 to 8 mm) to cut from offcuts and
  place with tweezers.

## Second generation: packages made by the app (2026-12-08)

The same two plates were run through the browser app's build package (phase 1, `web/src/core/`),
at the app's 10 px/mm. These supersede the prototype packages above. Measured in software:

| Plate | Wires (frame included) | Under 10 mm | Total wire | Notes |
|---|---|---|---|---|
| M3 | 7 | 0 | 2.70 m (cut 3.04 m, buy 3.49 m) | the 7 mm water piece between the legs is folded onto the heron outline |
| J3a | 37 | 3 | 4.62 m (cut 5.45 m, buy 6.26 m) | the 3 under 10 mm are reed-tip loops about 1.4 mm across, flagged too small to bend (leave out) |

What changed from the prototype rules (all thresholds ASSUMED): a piece under 10 mm that touches
another wire is joined onto it through a fold (the card app's bench finding that sharp folds are
easy; not tested at this scale); closed loops under 8 mm round are flagged too small to bend;
numbering follows the build steps (frame, scenery and water, subject, detail); the wire map marks
free ends and suggested butt-joint places. Two independent print reviews: no must-fix items left.
J3a remains a hard first build (33 cells, bends down to r 1.0 mm, a narrowest cell of about
1.3 mm between pattern lines).

## Open for the owner

- **Wire height.** The gold wire's height is not known. Sand quantities scale with fill depth; the
  sheet gives grams per 1 mm.
- **Timing.** Timing the build and noting what was hard would turn the estimated hours in
  `DCT_GALLERY.md` into measurements.
