# Mammals subject stage (phase 4), 24 pictures

Code: `phase4/stage_mammals/` (`seg.py` segmentation, `design.py` and `design2.py` the designer, `finalize.py` writes everything, `contact.py`). Outputs: `scenes/<id>/` (scene.json, subject.png) and `subjects/<id>/` (three styles as json, svg, png, plus meta.json). `contact.png` shows source beside the three drawings for every id. Nothing is keyed to an id; the quality ratings in `finalize.py` are after-the-fact judgements, not inputs.

## Pipeline (one programme)
1. **Segmentation**: SlimSAM, box from the maker, three prompt variants (box only; box plus eye and nose clicks; box plus eye, nose, ear, paw, hoof, tail clicks), three masks each. A generic score picks one: coverage of the maker clicks, SAM score, minus a penalty for pixels that look like the ring just outside the box, for masks that fill the box, and for masks that fill more than 55 % of the box. Antler-tip clicks are never prompts (thin parts pull SAM onto the background).
2. **Silhouette**: phase 3 `design_silhouette` (width-aware smoothing, protected ears, Bezier fit) in three characters.
3. **Face template per family**, built on a frame from the eye and nose clicks (profile) or eye-midpoint, nose and eye spacing (frontal; chosen when both `eye_l` and `eye_r` exist): eye (circle in Minimalist, almond with iris in the others, brow in Japanese and Nouveau, liner in Nouveau), nose cell, mouth line, inner-ear cell from the ear-tip click (phase 3 `inner_ear`, rejected unless compact), muzzle cell and philtrum for frontal heads. Sizes scale with eye-nose distance, never under 2.8 mm (eye) or about 1.8 mm (nose), assumed 180 mm span.
4. **Tone cells**: only the lightest tone class (belly, rump, chest), smoothed into compact designed cells. Dark cells were removed after the first look: they became "cow patches".
5. **Structural lines**: phase 3 part cuts, echo line (Japanese), offset double contour (Nouveau, broken wherever it would come near another line). A crossing filter drops any cut or cell that crosses a facial feature or another cell.

## Family rules (what was added beyond phase 3)
- **Ungulates**: antlers are designed and merged into the one outline. One antler per side (frontal) or one per head (profile); each `antler_tip` click is a beam tip; extra tips on the same side become tines. Beam is an S-curve from the crown; tines rise from the concave side, 2-3 (deer), 4-5 (elk), fan of 5-7 fat tines (moose, palm). Widths are floored at 2.4 mm. The segmenter's own antlers are removed first: everything above the poll (1.25 eye-nose lengths above the eye) goes, thin parts near the head are removed by opening, ears are protected. If no antler clicks exist, the removed residue decides whether and where antlers are drawn (extent only).
- **Ursids**: round ear with an inner cell at the ear click; a designed shoulder arc behind the front-paw click (profile only); small eye; large nose cell. This is what separates a bear from a blob. Claws were not drawn (below the size limit).
- **Canids / felid / rodent**: phase 3 rules; the felid spot pattern (14 / 34 / 54 designed marks) fires when 15 or more dark spots are detected.

## Results (judged by eye, all 24 looked at beside the source)
good 4, weak 12, failed 8.
- Good: `deer_flat`, `bear_flat`, `fox_flat`, `squirrel_photo`. All have a clean mask.
- Failed (8): `deer_photo_2`, `moose_photo`, `bear_photo_2`, `elk_vintage`, `fox_vintage`, `wolf_vintage`, `deer_painting`, `elk_flat`. Reasons per id are in each `meta.json`.

## Patterns
- **Medium and contrast decide the mask, and the mask decides everything.** Flat art with plain ground (deer, bear, fox) was clean. Photos with a simple background (deer, wolf, bear) were good enough. Every failure except one (`bear_photo_2`, `moose_photo` partly) is a mask failure: pale animal on a pale card (`wolf_vintage`), busy painted scenes where SAM took roots, snow or sky (`fox_vintage`, `elk_flat`, `deer_painting`), animal-coloured scrub (`deer_photo_2`), or a segmenter that took only the antlers (`elk_vintage`).
- **Pose**: profile and three-quarter profile are easiest; the face template needs two clicks and works. Frontal heads (wolf, bear, elk, moose) get symmetric faces that read, but frontal bodies are oval blobs. A foreshortened frontal bear (`bear_photo_2`) failed: nothing in the outline says bear.
- **Family**: canid and ursid templates are the most transferable (fox_flat, bear_flat, illus_bear_river read at a glance). Ungulates are the hardest because the identifier (antlers) is the thing most often broken by the mask, and because designed antlers still look like twigs next to a printed rack.
- **Style**: the three characters stay distinguishable on every subject that has a usable mask (contour count, double contour, eye shape). Nouveau double contour triggers the most trimming around face features.
- **Antlers**: designed antlers do not match the source rack (deer_vintage straight sticks, moose palms lost when the two clicks are treated as one profile antler). They carry "deer" but not "this deer".
- **Hard on purpose**: two deer (merged, failed), busy forest moose (failed), frontal bear (failed), head-only wolf (weak; the face is designed, the lower face is cut), vintage low contrast (all failed or weak).

## Rules that did not fit
- Antler grouping by side assumes a frontal head; profile moose with two palm clicks lose one palm.
- Opening cannot separate printed palms from the neck when they have the same thickness (`moose_vintage`).
- The residue test for antlers has false positives in busy backgrounds (`moose_photo`, a cow, gets a bogus residue).
- Tone cells follow colour class, so a pale chest and a pale highlight are both cells; no check that a cell means an anatomical region.

## Not fixed on purpose (no per-image tuning)
Shadow leaking into `fox_photo`; chin hole in `bear_photo_2`; mask scribbles on vintage cards.

## Timings (measured, 4 shared CPUs, 2 threads)
Segmentation 3-8 s per picture once the model is loaded (about 15 s for the first); about 3 min for the 24 with three prompt variants. Design 0.6-2 s per picture, except `leopard_painting` 17 s (spot placement). Whole programme about 4 min for 24 pictures.

## Maker inputs used
Box and label for all; eye, nose, ear-tip, antler-tip and front-paw clicks by rule. Hoof, tail-tip and hind-paw clicks only as SAM prompts (candidate 'box+body') and for the mask score; no rule draws from them.
