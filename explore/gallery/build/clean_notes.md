# Heron clean (heron_s7_clean)
Scripts: build/clean_mask.py (tail + legs), build/clean_lines.py (J3a wing lines), build/measure.py.
- Tail: in the ROI x>=388,y>=415 (source px) the mask was replaced by its convex hull limited to 14 px of the original, edge smoothed. One clean pointed tip; beak gap, leg gap and leg/body notch untouched (ROI is right of the legs).
- Legs: dilated 1 px each side below row 468, x<380. Narrowest leg cell (wire edge to wire edge, horizontal runs 170-237 mm): M3 1.8 -> 2.55 mm; J3a 2.25 -> 2.55 mm (about 3.15 mm wire centre to centre). Legs stay closed cells.
- J3a wing lines: two hand-placed cubic splines (folded-wing edge and a long line along the wing), replacing subject_lines.png; eye ring kept (--eye 210,57). Both free wires, as before.
- Composition: bird bbox moved <= 0.4 mm.
Numbers (before -> after): M3 7 wires, 1502 -> 1499 mm, smallest cell 22.41 mm2 both, <3 mm2: 0, free 0.
J3a 35 wires, 3371 -> 3392 mm, smallest 17.89 mm2 both, <3 mm2: 0, free 2.
