# DCT scale: can the TypeScript engine carry a 305 x 305 mm piece?

Investigator report 2026-12-05. Measurement only; no repository code changed. Labels: **[measured]**
(ran it, numbers below), **[code f:l]** read in the repository, **[calc]** arithmetic on measured or
read numbers, **[opinion]**. Scripts and raw output: `/tmp/claude-0/s/847422254891/scratchpad/dct/scale/`
(`gen.ts` drawing generator, `run.ts` harness, `kitrun.ts`, `svgtest.cjs`, `results.jsonl`).

## 0. Answer in five lines

1. The engine **runs** at 6100 x 6100 px (305 mm at 20 px/mm) and even 8000 x 8000, in node and in Chromium. It is
   slow, not broken: 7.6 s (nominal art) to 23 s (dense art) per interpretation at 6100^2, 1.5 to 2.0 GB peak RSS. [measured]
2. **10 px/mm is enough.** The same drawing at 10 and 20 px/mm gives the same cells (99.6 % matched) and walls within
   0.06 mm on average, p99 0.12 to 0.18 mm. It is 2.5 to 3x faster and 3x lighter. [measured]
3. The engine core scales roughly linearly in pixels. The things that break first are **not the engine**: `buildSheet`
   (92 s at 716 wires, quadratic), the 4e6-pixel project cap, `kitWires`/`scadWires` throwing on one odd chain,
   per-edit `review()` (0.4 s at 10 px/mm), and card-coupled kit code. [measured, code]
4. Every topology edit (add_stroke) re-interprets everything: 3 s (nominal) to 8 s (dense) at 10 px/mm. A local
   re-derivation of a 40 mm window took 0.13 to 0.44 s and matched the global cells exactly. [measured]
5. Cheapest sequence [opinion]: run at 10 px/mm, move derive/review into a Worker, fix three O(n^2) loops, then add
   regional re-derivation. Do not tile the engine.

## 1. Method and caveats

- **Synthetic art, not a real drawing.** `gen.ts` draws, in mm, branches with alternating leaves (closed outline plus
  a midrib on 85 % of leaves), and 5-petal flowers; line width 0.3 mm; seeded; rasterised with the repo's `paintLine`
  at any px/mm so the same drawing can be compared across resolutions. Two densities:
  **nominal** (density 0.25: 202 leaves, ~710 chained wires at 305 mm, ~0.0076 wires/mm2) and **dense/stress**
  (density 1.0: 775 leaves, ~3600 wires, ~0.039 wires/mm2). The 47 x 36 mm card art at density 1 has 27 wires
  (0.016/mm2). "Hundreds of wires" is the nominal row; dense is a worst case. Real vignettes will differ.
- node v22.23.5, 4 cores, 16 GB, one process per run, one run per cell (expect +-20 % noise). Peak = `maxRSS`.
  Default heap limit was enough even at 8000^2 (JS heap 140 MB; the memory is typed arrays). `--cpu-prof`
  runs are ~1.7x slower than unprofiled; percentages only.
- Chromium: Playwright headless, software rasteriser (no GPU), so frame times are pessimistic. [measured]
- Time = wall time of `interpretOutline(ink)` unless stated. Interpretation includes `findCrossings` (outline.ts:98)
  and the smoothing, so "smoothing and checks" are inside the number; `findCrossings` alone is 20 to 110 ms. [measured]

## 2. Results

Dense rows (density 1) unless marked **n**. "Edit" = `derive()` after one `add_stroke` (full re-interpretation + paint).
`review` = `review()` as `render()` calls it on every change (main.ts:254). Replay = `replay()` on 10 / 100
mixed set_wall, merge, set_color ops (no re-interpretation).

| Piece, px/mm, raster | Mpx | interpret | peak RSS | cells | walls | wires | review | replay 10 / 100 | edit (add_stroke) | project JSON |
|---|---|---|---|---|---|---|---|---|---|---|
| 47x36 @20, 940x720 | 0.7 | 0.20 s (Chromium 0.17) | 96 MB | 26 | 59 | 27 | 37 ms | 1 / 6 ms | 0.19 s | 21 KB |
| 100x100 @20, 2000^2 | 4.0 | 1.3 s | 345 MB | 324 | 934 | 328 | 170 ms | 10 / 22 ms | 1.1 s | 185 KB |
| 200x200 @10, 2000^2 | 4.0 | 2.1 s | 376 MB | 1621 | 4716 | 1507 | 351 ms | 21 / 110 ms | 2.3 s | 364 KB |
| 200x200 @20, 4000^2 | 16 | 5.9 s | 908 MB | 1609 | 4834 | 1526 | 717 ms | 23 / 96 ms | 7.0 s | 802 KB |
| 305x305 @10, 3050^2 | 9.3 | 8.2 s | 729 MB | 3805 | 11170 | 3564 | 777 ms | 52 / 249 ms | 8.2 s | 855 KB |
| 305x305 @20, 6100^2 | 37.2 | 22.9 s | 1976 MB | 3774 | 11407 | 3611 | 1.7 s | 54 / 306 ms | 24.1 s | 1.9 MB |
| 400x400 @20, 8000^2 | 64 | 56.8 s | 3307 MB | 6735 | 20485 | 6460 | 2.7 s | 90 / 604 ms | 65.3 s | 3.3 MB |
| **n** 305x305 @10, 3050^2 | 9.3 | **3.0 s** | **517 MB** | 632 | 1689 | 717 | 386 ms | 13 / 44 ms | 2.9 s | 275 KB |
| **n** 305x305 @20, 6100^2 | 37.2 | **7.6 s** | **1535 MB** | 630 | 1726 | 711 | 1.1 s | 15 / 43 ms | 9.0 s | 601 KB |

Chromium, same code, interpret / review / `inkFromRGBA`: card 171 / 30 / 29 ms; n 305 @10 2.9 s / 374 ms / 636 ms;
n 305 @20 9.3 s / 1.1 s / 2.6 s; dense 305 @10 5.5 s / 678 ms / 287 ms. Chromium is within +-25 % of node. The
6100^2 case ran to completion in the page (JS heap reading 805 MB). [measured] Node ingest (`inkFromRGBA`) at 305 mm:
0.33 s @10, 1.29 s @20, plus an RGBA buffer of 35 / 142 MB. [measured]

Notes on the table:
- Interpretation time depends on pixels **and** on line length: 305 @20 is 7.6 s nominal vs 22.9 s dense, same pixels. [measured]
- Pixel-bound cost is about 0.2 to 0.3 microseconds per pixel nominal at 10 px/mm and about 0.2 at 20; i.e. roughly
  linear in pixels. [calc from table]
- Peak RSS ~ 53 bytes per pixel [calc]: `traceArcs` allocates `nbr`, `pa`, `pb` (3 x Int32 x 4 per lattice vertex) plus
  `deg` and `used` (arcs.ts:14-15, 53 B per vertex). 37.2 Mpx x 53 B = 1.97 GB, matching the 1976 MB measured.
  At 10 px/mm the same piece needs about a quarter.
- Merge levels (distinct wall levels = detail-slider stops): 224 to 501 at 305 mm. [measured]
- Edit with cached derive (`set_wall` etc.) costs only replay: 1 to 10 ms. [measured]

### Where the time goes (`--cpu-prof`, interpret only, self time)

| Case | chamfer | thin (Zhang-Suen) | interpretOutline own | label4 | GC | traceArcs+link | nearestFill |
|---|---|---|---|---|---|---|---|
| n 305 @20 | 23 % | 18 % | 17 % | 10 % | 7 % | 7 % | 4 % |
| n 305 @10 | 16 % | 15 % | 21 % | 7 % | 13 % | 7 % | 3 % |
| dense 305 @20 | 11 % | 13 % | **34 %** | 2 % | **16 %** | 4 % | 1 % |

- `chamfer` runs 3 to 4 times per interpretation over the full image: `strokeWidth` (outline.ts:28-35),
  `depth` (outline.ts:50), `dist` (outline.ts:105), and `toCore` if a solid shape exists. `strokeWidth` and `depth` compute the
  same distance transform of the same inverted mask, so one is redundant. [code, measured by profile]
- The 34 % "own time" in the dense case is one loop: snapping the ends of free strokes to the nearest wall scans
  **every wall segment for every free-stroke end** (outline.ts:124-133). Line ticks: 4.5 s of 8.2 s at dense 305 @10. It is
  O(free ends x total wall points). [measured, code]
- `assignLevels` (outline.ts:198-208) filters the remaining walls once per merge: O(merges x walls); `sizeTree` rescans all
  cells per merge (outline.ts:176): O(n^2). Together ~0.9 s at 3800 cells, so not yet the problem; they would be at ~20k cells.
  [measured by profile; scaling is calc]
- `strokes()` keeps every skeleton pixel in a `Set` and rescans it (outline.ts:214-229): memory and GC heavy on dense art. [code]

## 3. Resolution

**What the thresholds are, in px or mm** [code]
- mm: min cell 3 mm2, width 1.1 mm, specks 0.2 mm2 (outline.ts:63), simplify tolerance 0.12 mm (outline.ts:44), smoothing
  sigma 0.35 mm, max shift 0.3 mm (smooth.ts:198-200), review limits (review.ts:10-18), gate land 0.30 / 0.45 mm.
- px: stroke width = 2 x median distance, **floor 2 px** (outline.ts:35); solid-shape test 2 x sw deep (outline.ts:54) and
  hollow to 1.5 sw (outline.ts:59); free-stroke exclusion radius round(1.5 sw)+1 px (outline.ts:116); drawn-stroke width
  clamp 3 to 40 px (session.ts:25). So the line width in px matters, not the wire width in mm. A 0.28 mm wire is
  not an input to the engine at all: the **ink** is, and its width is whatever the artist drew.

**Stability test: same drawing, 100 x 100 mm, dense, line 0.3 mm, 20 px/mm as reference** [measured]

| px/mm | raster | cells >= 3 mm2 matched to a reference cell (centroid < 1 mm, area within 15 %) | mean area error | wall to wall distance mean / p95 / p99 | wall points > 0.25 mm off | interpret | free walls (ref 31) |
|---|---|---|---|---|---|---|---|
| 14 | 1400^2 | 99.6 % | 0.4 % | 0.052 / 0.104 / 0.124 mm | 0.3 % | 0.74 s | 29 |
| 10 | 1000^2 | 99.6 % | 1.1 % | 0.063 / 0.110 / 0.177 mm | 0.7 % | 0.43 s | 15 |
| 7 | 700^2 | 99.6 % | 1.2 % | 0.066 / 0.116 / 0.292 mm | 1.1 % | 0.30 s | 11 |
| 5 | 500^2 | 99.6 % | 1.8 % | 0.077 / 0.142 / 0.343 mm | 1.5 % | 0.25 s | 9 |

Thin lines (0.15 and 0.2 mm), 10 vs 20 px/mm: 99.1 % cells matched, wall mean 0.054 mm, p99 0.12 mm. At 7 px/mm and
0.15 mm lines: 97.0 % matched. [measured] Cell counts at the whole 305 mm piece, 10 vs 20: 632 vs 630 (nominal), 3805 vs 3774
(dense). [measured]

Findings:
- Walls move by about half a pixel (0.05 mm at 10 px/mm), which is well under the 0.28 mm wire and under the
  0.30 mm hard land in gate.ts:17. Whether 0.1 to 0.18 mm worst case matters is a bench question, not a software one.
- The one thing that does change with resolution is **free strokes** (loose ink thinned to a line): length 81 mm at 20,
  60 mm at 10, 48 mm at 5 on 100 x 100 mm, about 3 % of wire length. They are thin lines relative to the pixel grid. If
  free wires matter in the flagship (stems, tendrils), keep 20 px/mm for them or trace them separately. [measured, opinion]
- Source resolution dominates: `QUALITY good_px 600` is for a 47 mm window (about 13 source px/mm) (ingest.ts:6). The same
  rule for 305 mm means about 3900 source px across; most web images are smaller. For this product a vector input
  (SVG path, "not built") is the realistic source. [calc, code]
- **Verdict:** 10 px/mm is a safe working size for a 305 mm piece with 0.15 to 0.3 mm lines; 7 px/mm is the floor for cells but
  not for lines under 0.2 mm; 20 px/mm only buys free strokes and 0.05 mm of wall position at 3x cost. [measured + opinion]

## 4. Scaling strategies

Contract constraints: the design graph (docs/DESIGN_GRAPH.md) is a whole-image object with `label_map`; ops are
mm places, never ids (graph.ts:25-28); ink is the source of truth (AGENTS.md rule 10). Anything that keeps "derive
everything from ink + ops" is safe.

| Strategy | Gain | Effort [opinion] | Contract |
|---|---|---|---|
| A. Work at 10 px/mm (WORK becomes a per-piece setting; fix the 4e6 cap) | 2.5 to 3x time, 3x memory [measured] | S (1 day; cap at session.ts:45; `WORK` main.ts:22) | Kept. `mm_per_px` is already in the file |
| B. Algorithm fixes: spatial grid for free-stroke snapping; share one chamfer; `Set` to flags in `strokes`; `thin` on bounding boxes; `sizeTree` heap | 20 to 45 % on dense art, less GC | S-M (2 to 4 days) | Kept |
| C. Worker for derive/review/kit (UI never blocks) | none in time, removes 3 to 25 s freezes | M (3 to 5 days: design is plain data + typed arrays, transferable; main.ts calls derive in ~10 places) | Kept; only the calling pattern changes (async) |
| D. Regional re-derivation after an edit | edit 3 to 8 s becomes ~0.1 to 0.5 s | M-L (1 to 2 weeks) | Kept if cells/walls are spliced by mm place; ids already change on re-derive |
| E. Cache `review()` per region, or run it in idle time | slider/edit latency 0.4 s becomes ~50 ms | M (3 to 5 days) | Kept |
| F. Multi-resolution (coarse hierarchy, fine local) | little extra beyond A+D | L [opinion] | Risky: two graphs; walls must come from the fine one |
| G. Tiling with seams | memory only; time unchanged without workers | L (2 to 4 weeks), high bug risk | Breaks "one label map"; arcs must be stitched at seams |
| H. WASM hot loops (chamfer, thin, label4, trace) | 1.5 to 3x on pixel passes [opinion, not measured] | M-L | Kept; do after B and C |

**D is feasible, measured:** I interpreted 40 x 40 mm windows of the 305 mm ink with 2, 5 and 10 mm margins
(`local.ts`). Local cells >= 3 mm2 fully inside the window and not touching its border matched the global cells
**exactly** (same cell area within 2 %: 12/12, 10/10, 9/9, and 30/30 in a second window), in 0.13 s (2 mm margin),
0.25 s (5 mm) and 0.38 s (10 mm) against 3.0 to 4.4 s global. Cells and walls come from per-pixel operations
(label, nearest fill, boundary trace), so they are local. Not local: the merge hierarchy (`sizeTree`, `assignLevels`),
which is global and greedy. Splice cells and walls, and re-run only `sizeTree` + `assignLevels` on the cached
cell/border tables (about 0.4 s at 3800 cells [measured by profile], or incremental). Margin must exceed the longest
wall that crosses the window boundary; walls that cross it need re-tracing as a whole. [calc, opinion]

**Not recommended:** G. Tiling buys little because memory is fixed by A (0.5 to 0.7 GB at 3050^2) and D already gives
locality for edits. F duplicates what D plus a lower resolution provide.

## 5. Editor and outputs at scale

**Editor (main.ts).** Zoom, pan, loupe are not built; `toggleWall` says so (main.ts:~197). At 305 mm in a 1000 px stage
the scale is 3.3 px/mm, so a 0.28 mm wire is ~1 px and a pickable wall (2.2 mm hit stroke, style.css:33) is ~7 px; zoom is required, not optional. [calc]

SVG in Chromium (headless, software rendering, hit + line polyline per wall exactly as `buildWalls`, main.ts:200-215) [measured]:

| Case | elements | points | build DOM | restyle all classes | `noghosts` toggle | frame, 1x / 4x / 16x zoom via viewBox | transform pan |
|---|---|---|---|---|---|---|---|
| n 305 @10 | 3378 | 23k | 114 ms | 46 ms | 34 ms | 23 / 20 / 17 ms | 17 ms |
| dense 305 @10 | 22340 | 96k | 204 ms | 154 ms | 72 ms | **63** / 23 / 18 ms | 20 ms |

A 3050^2 canvas fill (`putImageData`, as `render()` does each time) costs 92 to 175 ms; the per-pixel recolour loop alone is
41 to 186 ms in node (3050^2 / 6100^2, nominal). Frames are bounded by the ~17 ms rAF tick except dense at 1x (16 fps).
[measured] So SVG with a few thousand polylines is fine; ~20k is the limit for whole-piece view, where a level-of-detail
(hide ghosts, `shape-rendering`, or draw to canvas below a zoom) is needed. [opinion]

What `main.ts` needs [opinion, from code]: (1) a viewport transform shared by the fill canvas, the SVG, `mmOf` (main.ts:189-192) and the
gap overlay; (2) fill canvas drawn only for the visible window (render from `labels` with a clip rect; the full
`paintCells` loop is O(W x H) per change); (3) `render()` split so a `set_wall` does not rebuild all cell colours
or re-run `review()` (review 0.4 to 1.7 s per render is the real interactivity cost); (4) `wallAt` is a linear scan over all walls
(graph.ts, ~1700 walls = fine; 11k walls = a grid); (5) autosave writes the whole project JSON to `localStorage` every 600 ms
(main.ts:179-185): 275 KB to 1.9 MB measured, plus 0.1 to 0.4 s of serialise on the main thread; 5 MB quota is reached near 8000^2 dense,
so use IndexedDB or save only the ops since the last snapshot; (6) `deserialize` rejects `width x height > 4e6`
(session.ts:45), i.e. anything above 2000^2: a 3050^2 project cannot be reopened. Raise the cap and make it a function of memory.

**Kit and build sheet** [measured, node, nominal 305 mm at 10 px/mm unless stated]

| Item | Result |
|---|---|
| `kitWires` | 1.6 s for 716 wires; **throws** "wire walls do not form one continuous chain" in `stitch` for one chain (of 717) in both nominal and dense 305 mm art; it is only caught by the whole-handler try/catch in main.ts:479-541, so the whole kit fails ("Could not build the kit"). 0 of 27 / 328 / 1507 chains failed at the smaller sizes. Cause not investigated (a chain of 18 and one of 7 walls through junctions) |
| `buildSheet` | **92 s** at 716 wires (1.4 MB), 15 s at 328, 390 s at 1507 (2.7 MB): quadratic. Cause: `placeLabels` tests up to 448 candidates x 6 passes, each against **every** wire segment (sheet.ts:128-143). Profile: 66 % in that closure, 21 % GC. Needs a spatial grid |
| Sheet layout | `MAP_SCALE = 3` (sheet.ts:11): the map would be 933 x 933 mm, on a 188 mm page body. Needs zones (for example 3 x 3 sheets of ~100 mm at 1:1 or 1:1.5, with overlap strip and zone letter in the wire number). One row per wire, about 7 to 10 per page [calc]: 70 to 100 pages for 716 wires |
| Cut list / report / `pattern_data.scad` text | 39 / 31 / 52 KB (squashed, see below) |
| Kit zip without STL | 0.4 MB nominal, 0.7 MB for 1507 wires; zip 0.1 s [measured]. Tiny next to STL |
| Preview PNG | `svgToPng(cardSvg(...), ..., 20)` is card-coupled; at 305 mm x 20 px/mm it is a 6100^2 canvas (149 MB). Use 3 to 5 px/mm [calc] |

**Fixtures: `scad.ts`, gate, openscad-wasm.**
- `patternData` maps the design window onto the card window: `sx = win.w / design.window_mm[0]` (scad.ts:~259). A 305 x 305 design
  would be **squashed to 47 x 36 mm**. All `scad.ts`, `card.ts` and `kit.ts` frame code is card-coupled (see
  `studio_architecture.md` section 2). So the `points` in the table output understate the real count.
- Point count at 1:1, using the 0.3 mm spacing rule (scad.ts D.min_spacing): 539 for the card art, 5394 for 100 x 100 mm dense,
  **14 039 for nominal 305 mm**, 52 598 for dense 305 mm (after dropping the one chain that fails to stitch). [measured]
- Gate: `warn_points = 2000` (gate.ts:20, warning only; fixtures_v2.md:50 notes V2 has no max_points control). V1 numbers: CGAL jig 94 s and ~380 MB
  at 2490 points, Manifold 2.6 s (fixtures_v2.md:50). 14k points in one stamp is ~6x beyond anything measured; wasm32 memory
  (4 GB ceiling) and the Manifold watertight failures on stamp parts (fixtures_v2.md:39, :58) make a single 305 mm stamp [opinion] not viable.
  Also an FDM stamp 305 mm wide exceeds common beds (dct_manufacturing.md:168). Tiled stamps give about 3.5k points each at 160 mm [calc], still large.
  The owner decision is already leaning to a printed full-size pattern (dct_manufacturing.md:180), which avoids openscad entirely for the stamp.
- `toolingGate` itself ran in 0.5 s for 328 wires (100 x 100 mm). [measured] The jig/groove checks are not used by the UI (main.ts:5).

## Top recommendations

1. **Set the flagship working size to 10 px/mm and make the 4e6 cap a computed limit** (session.ts:45). Measured equivalence is strong; time drops 2.5 to 3x, memory 3x.
2. **Fix the three O(n^2) loops first**: label placement (`placeLabels`, 92 s at 716 wires), free-stroke snapping (outline.ts:124), and one shared chamfer. Each is small and keeps behaviour. Add a regression test that runs `buildSheet` on 700 synthetic wires under a time budget.
3. **Run derive/review/kit in a Worker** with cancel, then split `render()` so a non-topological edit does not run `review()` and the whole-canvas recolour (0.4 to 1.7 s today at 305 mm).
4. **Prototype regional re-derivation** (strategy D): the 40 mm window test matched exactly in 0.1 to 0.4 s; cache the cell/border tables for the hierarchy.
5. **Make `kitWires` and `scadWires` fail soft**: report the wire that cannot be stitched and carry on, and find why 1 chain in 717 does not stitch (reproducible with `gen.ts` seed 1, 305 x 305 @10).
6. **Do not build zoom as a canvas-only feature.** Keep SVG polylines for wires (3.4k elements render in ~17 to 23 ms/frame; 22k in 63 ms at 1x) and drive a viewBox; add a level-of-detail switch for the dense case.
7. **Paginate the build sheet by zones and decouple kit code from `CARD`** before the first real 305 mm kit; this is the same refactor `studio_architecture.md` proposes.

## Open questions

- How many wires and what line width does the flagship have really? The result swings 3x between my nominal and dense art; one real outline would settle it.
- Will the owner provide the source as SVG (vector) or raster? A vector source makes 10 px/mm rasterisation exact and removes the source-resolution problem.
- Are free wires (stems, tendrils) essential in the flagship? They are the one feature that is resolution sensitive (about 3 % of wire length here).
- Is a single printed 305 mm pattern (not a stamp) the transfer method? If yes, the openscad point budget is moot and the `scad.ts` path can be skipped for DCT.
- What browsers and devices must it run on? 0.5 to 0.7 GB at 3050^2 is fine on desktop Chrome; on tablets and Safari it needs checking [opinion, not tested].
- Acceptable edit latency: is 0.3 to 0.5 s (regional) good enough, or must it be below 100 ms?
- What produces the single un-stitchable chain: the generator, or a genuine junction case in `chainWires`/`stitch`? Needs a failing-case dump to be sure.
