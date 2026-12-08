# Minimalist gallery notes

Programs: `minimalist2.py` (composition, ink, fill plan), `run_gallery.sh` (harness `render/run.mjs --size 300x300 --level 1.0`, then `render_cloisonne.py --mode palette --palette minimal` with layer overrides), `make_sheet.py`. All measurements are software (harness engine), not bench. Piece 300 x 300 mm, wire 0.8 mm gold, coloured sand. Large-cell limits for sand are not established; the quiet large-cell check would fire on every variant here (largest cell 500 to 800 cm2 of 900).

Charter kept: 1 to 3 subject cells, at most one horizon line or one water band, no ornament, no frames, no sun/moon, no reeds, jars 2 to 4.

Shared inputs: canon `layers/subject.png` (and `legs.png` for M2 only), canon `meta.json` faces. Maker inputs: eye tap in source px (`<canon>_maker.json`), nothing else. Subject is placed on the side opposite its gaze, so it looks into the empty field. Fixed per variant (not per image): size, position, horizon y, fills.

## heron_s7 (PRIMARY)

Sheet: `heron_s7_sheet.png`; per variant `heron_s7/<v>_preview.png`, `_wire.png`, `_render.png`, `stats.json`.

| Variant | Wires | Length m | Cells | Jars | Smallest cell mm2 | Cells < 3 mm2 | Free walls | Largest cell cm2 |
|---|---|---|---|---|---|---|---|---|
| M1 A silhouette | 2 | 1.14 | 3 | 2 | 22.41 | 0 | 0 | 801 |
| M2 A silhouette, legs as wires | 5 | 1.34 | 5 | 3 | 22.41 | 0 | 0 | 702 |
| M3 E subject + horizon | 7 | 1.5 | 7 | 4 | 22.41 | 0 | 0 | 578 |
| M4 E subject + horizon | 5 | 0.99 | 5 | 3 | 22.41 | 0 | 0 | 502 |

## heron_paint_s5 (reliability (painted heron, no per-image tuning))

Sheet: `heron_paint_s5_sheet.png`; per variant `heron_paint_s5/<v>_preview.png`, `_wire.png`, `_render.png`, `stats.json`.

| Variant | Wires | Length m | Cells | Jars | Smallest cell mm2 | Cells < 3 mm2 | Free walls | Largest cell cm2 |
|---|---|---|---|---|---|---|---|---|
| M1 A silhouette | 1 | 1.05 | 3 | 2 | 22.073 | 0 | 0 | 809 |
| M3 E subject + horizon | 6 | 1.45 | 7 | 4 | 21.24 | 0 | 0 | 565 |
| M4 E subject + horizon | 5 | 0.97 | 5 | 3 | 21.127 | 0 | 1 | 505 |

## fox_s6 (reliability (fox, faces right))

Sheet: `fox_s6_sheet.png`; per variant `fox_s6/<v>_preview.png`, `_wire.png`, `_render.png`, `stats.json`.

| Variant | Wires | Length m | Cells | Jars | Smallest cell mm2 | Cells < 3 mm2 | Free walls | Largest cell cm2 |
|---|---|---|---|---|---|---|---|---|
| M1 A silhouette | 2 | 0.86 | 3 | 2 | 22.41 | 0 | 0 | 700 |
| M3 E subject + horizon | 5 | 1.28 | 6 | 4 | 22.41 | 0 | 0 | 496 |
| M4 E subject + horizon | 4 | 0.86 | 4 | 3 | 22.41 | 0 | 0 | 434 |

## Variants: what makes each a distinct interpretation

- **M1 (A silhouette).** The whole animal as one flat dark shape on a plain field; the only decision is scale and position. 2 wires. Maker inputs: eye tap.
- **M2 (A silhouette, legs as wires).** Body is a closed shape; the two legs are single straight wires that run from the belly outline onto one horizon line (water edge below). Open beak is kept as a deliberate negative shape. Heron-only (needs `legs.png`). Maker inputs: eye tap; legs from canon legs.png.
- **M3 (E subject + horizon).** Low horizon with one water band; the bird wades with its legs cut by the band. Three tones plus subject (4 jars). Maker inputs: eye tap.
- **M4 (E subject + horizon).** Small subject on the right third, high horizon crossing behind the head; the lower field is one flat sage colour. 3 jars. Composition carries it. Maker inputs: eye tap.

## Manufacturability (measured in software; limits assumed)

- Wires 2 to 7, length 1.0 to 1.5 m for a 300 mm piece; no cell under 3 mm2; free walls 0. Smallest cell is the eye ring (22 mm2).
- Very large cells: 500 to 800 cm2 (more than half the piece). Fine for sand; a vitreous-enamel version would need a deliberate break-up wire (maker choice).
- Legs as cells (M1, M3, M4) are about 3 to 4 mm wide at this scale (estimate, not measured), above the assumed 1.1 mm minimum cell width but narrow to fill with sand. M2 turns them into two straight wires anchored at both ends (belly outline and horizon) so they stand without a free end; the thin cell between them is fillable (several cm2).
- Leg wires and horizon lines: no crossings by construction (the subject is drawn on top of lines and lines end on its outline).

## Reliability (same programs, unchanged; maker only supplies faces from meta and an eye tap)

- **heron_paint_s5:** M1, M3, M4 work. Composition and wire counts are as for heron_s7. Silhouette reads as a heron with crest. The eye tap sits on the head/neck seam, so the ring merges with the outline: eye placement needs a careful tap. M2 not run (its legs.png has gaps at the knees, and legs vanish into the grass).
- **fox_s6:** M1, M3, M4 run and are buildable, but the result is weak: the mask is small and the far ear plus muzzle come out as spiky fragments (a canon-mask weakness, not a program fault), and without legs the program has nothing to make of M2. A maker would fix the mask (extra clicks) before using it.
- All 3 programs are maker-driven inputs only: faces, eye, horizon (fixed per variant). Failures seen: eye ring on the outline seam (paint heron), mask artefacts (fox), `legs.png` coupling (M2).

## Known weaknesses
- Tail-feather ends of the s7 heron remain jagged after smoothing (legs.png grabs the tips, so M2 does not fix them).
- M2 leg wires are fitted straight lines; they end 3 px past the horizon line (anchored).
- Palette overrides are per-layer masks from the composition, not sampled from the source; jars are chosen from the `minimal` palette.