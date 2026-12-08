# Art Nouveau gallery notes (DCT)

Program: `gallery/nouveau/nouveau.py --canon gallery/canon/<id> --out gallery/nouveau/<id>` (helpers in `nouveau_v1.py`, `nvlib.py`; `prep_canon.py` and `canon_check.png` are from the earlier round and are not used now).
Same program, unchanged, on all three canon dirs. Piece 300 x 300 mm. Harness level 1.5 mm (cells under 2.25 mm2 merged), gold wire 0.8 mm on sand, palette `nouveau`.
Labels: all numbers are **measured in software** (shared harness and renderer); nothing is bench-tested. Wire width, minimum cell width for sand and the "free wire" rule at this scale are **assumed**.

## Maker inputs used (nothing else is set per image)
- Canon layers only: `subject.png` (the maker's box and points are already inside it), `subject_lines.png` (skeleton). No scene layers are used: the background is designed, so the source's water, sky and reeds are replaced by generated geometry.
- Placement boxes per variant (fractions of the 300 mm square): halo 0.2-0.8 x 0.09-0.94, poster 0.27-0.73 x 0.23-0.86, organic frame 0.27-0.73 x 0.16-0.88, vein leaf 0.27-0.73 x 0.20-0.84. The subject is scaled by its bounding box, so a wide subject (fox) is smaller in height than a tall one (heron).
- Automatic, from the mask: "body" = morphological opening of the subject (radius about 1.2 % of image height), so legs, beak and plumes are the thin parts. The band contour goes round the body only; thin parts get a single outline (narrow cells) and the band opens where they leave the body. Interior lines shorter than 14 mm are dropped; ends within 9 mm of the outline are joined to it.
- Fills are chosen per variant (layer masks written to `<variant>/overrides.json`): ground, disc, ring segments, rays, leaves, water, panels, subject body, wing cells, thin parts, band.

## Results (software-measured)

| canon | variant | wires | length m | smallest cell mm2 | cells < 3 mm2 | free walls | jars | seconds (generate + engine + render) |
|---|---|---|---|---|---|---|---|---|
| heron_s7 | halo | 110 | 7.5 | 6.547 | 0 | 7 | 7 | 0.8+3.1+3.8 |
| heron_s7 | poster | 143 | 9.1 | 4.5 | 0 | 5 | 5 | 1.1+3.3+4.0 |
| heron_s7 | organic_frame | 286 | 10.1 | 3.825 | 0 | 26 | 6 | 1.3+3.7+3.6 |
| heron_s7 | vein_leaf | 99 | 8.6 | 6.66 | 0 | 2 | 8 | 0.7+3.5+3.7 |
| heron_paint_s5 | halo | 104 | 6.8 | 6.547 | 0 | 15 | 7 | 0.8+2.9+3.6 |
| heron_paint_s5 | poster | 121 | 8.5 | 4.5 | 0 | 10 | 5 | 1.2+3.3+3.9 |
| heron_paint_s5 | organic_frame | 267 | 9.4 | 3.825 | 0 | 31 | 6 | 1.3+3.3+3.7 |
| heron_paint_s5 | vein_leaf | 82 | 7.9 | 4.86 | 0 | 7 | 7 | 0.7+3.0+3.6 |
| fox_s6 | halo | 76 | 6.0 | 6.547 | 0 | 4 | 6 | 0.7+2.9+3.6 |
| fox_s6 | poster | 100 | 7.7 | 4.5 | 0 | 3 | 5 | 1.1+3.1+3.8 |
| fox_s6 | organic_frame | 251 | 8.8 | 3.825 | 0 | 22 | 5 | 1.2+3.1+3.4 |
| fox_s6 | vein_leaf | 58 | 7.3 | 9.045 | 0 | 0 | 7 | 0.8+2.9+3.3 |

Free walls = wire segments that the engine marks as not enclosing a cell. In `halo` and `vein_leaf` these are interior subject lines that end in the middle of the body; in `organic_frame` they are the 11 tendril curls hung from the vine and connectors. Every tendril and bloom stem is attached to a vine at one end, so none floats, but each has a loose end. Whether a loose tendril end is acceptable is for the owner to decide (bench question).

## Variants

**halo** (sunburst). A disc behind the subject, a segmented ring (24 segments in alternate plum and terracotta), and 24 rays that run to the window border in alternate teal and deep green. Every ray ends on the double border, so no loose wires from the structure. Distinct because the whole background is one radial structure with the subject in front of it; wire count is lowest of the four with a rich look (76 to 110). Plain emblem rings (Japanese) have no rays or segments, so this should not be confused with them. Cell widths: the narrowest ray wedge near the ring is about 28 mm.

**poster** (arch + halo + water + vines). Banded arch frame, halo behind the head with a segmented ring, ripples and a base band at the feet, vines on stems flanking the subject, a vine in each top corner. Distinct by composition: frame, halo and ground make a picture. Weakest part: leaves on the flanking vines are still small and sparse; the corner vines are fussy.

**organic_frame** (one frame vine). A single banded vine runs up the left side, across the top and down the right side, resting on the border at both ends. Leaves (alternating olive and sage), five six-petal blooms on S-curved stems and tendrils all hang from it; three connectors reach the subject's band. Most wire (251 to 286 wires, 8.8 to 10.1 m) and the most hand time; it is the richest. Blooms are placed before leaves so they get room; the placement tests forbid crossings.

**vein_leaf** (leaf-shaped window). The window is a pointed oval with a gold-edged amber band; a midrib runs behind the subject and veins leave it symmetrically on both sides and end on the neighbouring vein or the edge (no crossings); panels alternate teal and olive; corner quarter-circle fans hang on the border. Fewest free walls (0 to 7). The veins read as chevrons, not curves; the lower-right panel is an odd pale sage because the alternation rule counts cells, not rows.

## Reliability (unchanged program on heron_paint_s5 and fox_s6)
All four variants ran without error on both. No cell under 3 mm2 in any of the 12 results; smallest cell 3.8 mm2 (organic frame). The fox has almost no interior lines, so its body is a large plain shape with a thin plum band; the fox's colour identity (orange) is replaced by the palette, which is a design decision, not a fault. On paint_s5 the second leg is bridged at the knee by `legs.png`, which shows as a fine narrow cell; both legs survive.

## What does not work yet
- Free-standing parts: the interior subject lines and tendril curls count as free walls (see above).
- Flowers are generic six-petal rosettes (not drawn from the scene).
- Subject colours are chosen by variant, not sampled; the sampled source colours (dark grey heron, orange fox) are not used.
- The renderer is cosmetic: sand grain, highlights and jar mixing are not physical.
- Vein panel alternation and poster leaves need another pass.
