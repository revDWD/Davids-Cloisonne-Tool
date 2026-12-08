# Japanese-inspired gallery notes (DCT)

Program: `japanese/japanese.py` (composition) + `japanese/build.py` (ink -> harness -> `render_cloisonne.py --palette japanese` with per-layer fills).
Canon layers used unchanged: `subject.png`, `subject_lines.png`, `meta.json faces`, `horizon.json`. Nothing re-segmented.
Maker-level inputs: faces (meta), horizon (read, not used for geometry yet), eye position (`--eye`, heron_s7 only), subject colour (ink; fox: persimmon). Everything else is the program with seed 7.
Numbers: harness at `--level 1.5`, 300 x 300 mm; wires/length include the border wire (render stats). All numbers are measured in software; no physical limit is validated.

What makes the style (all variants): the subject is small-to-medium and off-centre; the bird faces into open space (the program mirrors the subject when needed); the ground is empty (ma); supporting elements are closed shapes
(moon ring, mist lens bands, reed blades as closed lens cells); water is either 3 to 4 long flowing wave wires or a bounded seigaiha band; interior detail is at most two smoothed wing lines and an eye ring.
No rays, spokes, segments, vines or ornament. The subject silhouette keeps both legs (about 3 mm wide cells at this scale).

## heron_s7 (primary)
| Variant | What is distinct | Wires | Length | Smallest cell | < 3 mm2 | Free wires | Jars |
|---|---|---|---|---|---|---|---|
| J3a Off-centre, moon, reeds | Subject right (64 %), height 186 mm; moon + one mist lens in the open left; 5-blade reed fan at lower left; 4 flowing water wires | 36 | 4.57 m | 17.9 mm2 | 0 | 2 | 6 |
| J3b Small subject, mist, ma | Subject 150 mm at far right; two mist lenses; 3 low reeds; 3 water wires; no moon. Most empty | 23 | 3.80 m | 17.9 mm2 | 0 | 2 | 5 |
| J4a Crest ring | Full double ring (6 mm band), subject off-centre inside, moon, seigaiha chord band (R 10 mm, 1 ring, 180 scallops) | 103 | 5.61 m | 6.0 mm2 | 0 | 2 | 5 |
| J2w Contour + wave band | Subject large (216 mm), seigaiha band R 14 mm 1 ring across the bottom, reed tufts at both edges | 128 | 6.21 m | 9.6 mm2 | 0 | 3 | 5 |

Free wires are the wing lines (long, curved, standing by their curve; the maker can join them to the outline). The wave wires run edge to edge, reeds/moon/mist/ring are closed cells, so nothing else is a free wire.
Pick for primary: **J3a**. It reads as Japanese through asymmetry and ma alone, has the lowest wire count after J3b, and has the moon/water/reed triangle that J3b lacks.
Maker decisions it leaves: reed placement and count, moon position, how many water bands and their colours, whether the bird is ink or another colour, whether to join the wing lines.

## Reliability (J3a and J4a unchanged)
| Canon | J3a | J4a |
|---|---|---|
| heron_paint_s5 | 34 wires, 4.51 m, min 20.7 mm2, 0 < 3 mm2, 3 free | 100 wires, 5.56 m, min 7.7 mm2, 0 < 3 mm2, 3 free |
| fox_s6 | 35 wires, 4.34 m, min 20.7 mm2, 0 < 3 mm2, 3 free | 98 wires, 5.48 m, min 7.7 mm2, 0 < 3 mm2, 3 free |

- heron_paint_s5: works as well as the primary. The legs (one bent) survive as narrow cells; the second leg's foot rests on the first water wire. No eye was given for this image; its head would need `--eye`.
- fox_s6: the program runs and meets the numbers, but **the composition makes less sense**. It is a landscape animal, and the program puts water under it: the fox sits at the edge of a pond, its tail dips into the wave wires, and the reeds are not part of the source. The program mirrors the fox to face the open space (it faces right in the source). The head mask is rough (open nose). The `ground` horizon kind is read but not yet used to swap water for grass; that is the obvious fix, and it is a program change, so it was not made for this run.
- Reeds and waves are a marsh vocabulary; for woodland the same program should swap in grass tufts and ground lines (not built).

## Looking at the renders
- The black ink bird with gold wire and an eye ring reads strongly. The sand fills of the water bands alternate pale sea and indigo; this is deliberate per-layer colouring, not sampled.
- Tail-feather tips of heron_s7 are a jagged edge from the mask (small zigzag wires); a maker should smooth or drop them.
- The mask of the open beak keeps two long thin cells (mandibles): narrow but above the 1.1 mm assumed width.
