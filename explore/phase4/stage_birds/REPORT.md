# Birds subject stage (phase 4): report

Code: `seg.py` (stage 1), `birds.py` (stage 2, one programme for all 21 pictures), `finish.py` (scene.json, meta.json, contact sheet). Earlier segmentation variant kept as `seg_v1.py`. Outputs: `scenes/<id>/` (subject.png, scene.json, seg_overlay.jpg) and `subjects/<id>/` (three styles as json/svg/png, meta.json, contact_row.png). `contact.png` here: source beside the three styles, every id, with the quality tag.

## Pipeline
1. **Segmentation** (SlimSAM). Positive points: the maker's box and every bird click (flowers and reeds excluded). Candidate chosen by SAM score; if it fills over 75% of the box (leak) the best candidate under 75% that still covers half the clicks is used. Second pass: up to 6 negative points on pixels that match the background colour (Lab, from a ring outside the box); accepted only if all clicks stay covered, at least 80% of them, and the mask gets smaller. Then open, keep pieces over 10% of the largest, fill holes. Measured: 1.3 to 9 s per picture, 2 threads.
2. **Silhouette**: phase 3 `design_silhouette` per connected piece (three characters).
3. **Family rules** (below), then a crossing filter: an interior line that properly crosses an earlier one is dropped; in Nouveau, lines are trimmed to the inner side of the double contour.
4. Eye clicks lying on or outside the mask edge are pulled inside (measured: happened for heron_photo, eagle_photo and others; maker clicks were up to about 40 px off a 100 px head, judged).

## Family rules
- **Owl** (frontal template, eyes pair e = half the eye distance): two ringed eyes (ring 0.84e, iris; Nouveau adds an accent ring), kite beak cell, heart-shaped facial disc (Japanese, Nouveau), chest scallop rows running edge to edge (1 / 2 / 4 rows), no part cuts. Ear-tuft clicks add a flame to the mask when the mask lacks the tuft. Rings shrink when an eye sits near the outline (three-quarter views).
- **Raptor** (profile, perched): iris and pupil, gape line from beak tip to under the eye, cere chord across the beak ending on the gape (T joint), brow stroke ending on the cere, wing cell as a leaf shape touching the back contour at both ends (Japanese adds a nested covert cell, Nouveau two). Back side is the side away from where the beak points. **Flying**: chord bands across each wing at set fractions of the body-centre-to-wing-tip axis, 1 / 2 / 3 per wing.
- **Wader**: as raptor minus cere and brow; open-beak gap closed with a convex hull in a 28 degree cone around the beak axis; lore line; 1 / 2 / 3 crest plumes added to the mask behind the head (the phase 3 lesson: they are drawn into the mask so smoothing cannot eat them).
- **Songbird**: eye, gape, beak-base line, wing cell. Cardinal crest is whatever the mask holds.
- Part cuts, echo line and Nouveau band come from phase 3 `structural`, budgets per family.

## Results (judged; quality self-rating)
good 3, weak 10, failed 8 of 21.
- **Good**: owl_flat, hawk_flat, owl_photo. All have a clean mask and a family template that fits.
- **Weak** (reads as the right bird, with visible flaws): heron_flat, hawk_photo, eagle_vintage, owl_vintage, owl_photo_2, eagle_photo, heron_photo, heron_photo_2, eagle_flat, woodcut_wren.
- **Failed** (mask unusable): heron_vintage, hawk_vintage, ink_heron, woodcut_heron, vintage_goshawk, vintage_cardinal, illus_owl_nouveau, illus_songbird_midcentury.

## Patterns
- **The mask decides the quality, not the family rules.** Every failure is a segmentation failure: busy ornament or foliage touching the bird (nouveau owl, cardinal, songbird, hawk plates), several birds (goshawk, hawk_vintage), very faint ink, white bird on pale ground (woodcut heron), bent pose (heron_vintage). Once the mask is clean the template produced a readable bird in all three styles.
- **By medium**: flat generated art with plain ground is best (owl_flat, hawk_flat); photos on a plain or simple ground work (owl_photo, hawk_photo); vintage prints with a decorative or busy ground, ink and woodcut mostly fail. Eight of the nine pictures with count 2 or more, busy background or low contrast failed or were weak.
- **By pose**: perched profile and frontal owl templates work; flying is weak (wing bands are not feather structure, thin head and neck are lost in smoothing); bent or head-down poses fail.
- **By family**: owls best (the frontal face is the identifier and the template supplies it; 3 of 5 owl pictures good or near), raptors middling, waders weak (beak closing and plumes repeat phase 3's horn look, thin legs survive but are fragile), songbirds failed (small and cluttered).
- **Style**: Minimalist is cleanest and most robust; Nouveau's double contour and rows add clutter on weak masks and make ragged silhouettes worse. Style does not change which pictures fail.
- Interior lines are geometric templates (not traced), so a bird with a good mask but unusual anatomy still gets the generic wing cell.

## Failures and misfits (family_rule_misfit also in each meta.json)
- Owl disc assumes a frontal face; three-quarter owls (owl_photo, owl_vintage) misalign it.
- Wader: open-mouth beaks leave a wedge; plumes are a fixed horn shape; no wing cell when the bird is bent or flying.
- Raptor wing cell needs a body axis (tail click or farthest point); the flying rule only draws chords.
- Free wire ends measured with a 3.5 px tolerance (assumed): 0 to 5 per Minimalist drawing, up to 11 in busy Nouveau drawings; brow and gape ends are the usual ones.
- Clicks: eyes off by up to 40 px on two photos; beak clicks missing for two goshawks (assumed outward from the body, recorded in notes).
- Not done: feet and talons are whatever the mask holds; no texture or feather motif except owl scallops.

## Timings (measured, 2 threads, shared CPU)
Segmentation 1.3 to 9 s per picture (first load about 8 s, about 3 min for all 21 with two passes). Design of three styles 0.4 to 1.8 s per picture. Whole 21 ids end to end under 5 minutes.
