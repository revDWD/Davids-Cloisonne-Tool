# p2b_face: designed faces and identifying features (prototype report)

Code: `fc.py` (Hermite/Bezier toolkit, frames, rendering), `common.py` (silhouette via p2_line's `designline.py`, structural lines, outputs), `sq.py`, `leo.py`, `fox.py`, `heron.py` (one template per animal family), `run.py` (`venv/bin/python -I run.py squirrel leopard heron fox`), `kp_vitpose.py` (keypoint test). Outputs in `out/`: per subject `<s>_contact.png` (row 1 = previous p2_line, row 2 = new, three characters), `<s>_head.png` (picture | three new heads, enlarged), and SVG/JSON/PNG per character. Fills in the PNGs (dark, amber, white) are cell colour hints for judging, not final colour. Nothing here is bench-tested; mm assume a 180 mm subject on a 300 mm panel. Third-party pictures stay in the scratchpad.

## 1. Keypoint model
ViTPose++ base (`usyd-community/vitpose-plus-base`, AP-10K head via `dataset_index=3`, subject bbox from the mask) runs on CPU in a few seconds. Download needed `HF_HUB_DISABLE_XET=1` (the xet route stalled at 0 bytes). AP-10K has 17 points: eyes, nose, neck, tail root, shoulders/elbows/paws, hips/knees/paws. **No ears, no tail tip, no mouth/jaw.**
- Squirrel: right eye about 12 px off (head radius about 85), nose about 29 px off, left eye landed on the muzzle, tail_root landed on the face. Body points plausible.
- Leopard: right eye about 16 px off, left eye wrong, nose about 75 px off (on the forehead), tail_root on the face, hip points far off.
- Heron (stylised cartoon, bird): useless, every point wrong. Fox (flat vector art): eyes/nose within about 40 px, rest scattered.
Verdict: it finds roughly where the head is on photographs and animals, but not to the accuracy a 5 to 8 mm eye or nose needs, gives nothing for ears or tail, and fails on birds and flat art. Not usable as the only source. Browser: the safetensors file is 502 MB (fp32), about 250 MB at fp16; onnxruntime-web could run it but the download and the accuracy do not justify it. A pure "maker clicks" step is cheaper and more reliable.

## 2. What was actually used: maker clicks
Per subject, clicked by me by eye on enlarged crops (as a maker would, no tracing), stored in each module's `ANCH`:
- squirrel: eye, nose, two ear tips, chest start, chest end = 6 clicks
- leopard: both ear tips, nose, both eyes, tail base, tail tip = 7 clicks
- fox: eye, nose, two ear tips, far-ear tip = 5 clicks (plus a hand-drawn 5-point patch for the far ear missing from the mask)
- heron: eye, beak tip, beak top, throat = 4 clicks (the dagger polygon and crest were then placed from those plus fixed offsets, which is more than 4 clicks' worth of hand placement; see failures).
Nothing was traced. Eye and nose clicks are where the model was weakest, so those are the ones a UI should ask for.

## 3. Templates
All are curves in a frame built from the clicks, drawn in three characters (Minimalist = fewest, simple shapes; Japanese = adds eye ring/brow/liner strokes, muzzle pads; Nouveau = adds doubled jaw/cheek lines, curls, double contour).
- **Cat (leopard):** affine frame from ear tips and nose (the clicked eyes then land at canonical (+-0.45, 1.35), so one symmetric template fits). Almond eyes with amber cell and dark iris, tear line from inner corner, rounded nose, philtrum and W mouth, muzzle pads, jaw ruff line, round ears (added to the mask as domes so the silhouette keeps them) with inner-ear cells; far side squeezed for the three-quarter view.
- **Rodent (squirrel):** profile frame eye-to-nose. Round eye with highlight cell and eye ring, brow stroke, nose cell, mouth line, cheek lines, ear tufts added to the mask as flames, chest cell as an arc from throat to leg closed by the silhouette (scalloped in Nouveau).
- **Canid (fox):** almond eye, nose, mouth line, eye-liner flicks, plus cells taken from the picture's colours: white ruff and dark-backed ear cells (smoothed, so they are designed outlines, not traced edges), and the far ear repaired.
- **Wading bird (heron):** the open mouth is closed into one dagger beak (mask edit), gape line, nostril slit, lore line, crest line, one to three tapering crest plumes added to the silhouette, eye with iris/pupil (plus ring in Nouveau).
- **Leopard coat:** rosette = 3 to 5 blunt crescent cells (arc lengths random, gaps at least 36 degrees, ring width 0.5 R) around a slightly different centre cell; placed by priority along rows hugging the outline, then interior, with R scaled down near the head and by local thickness; solid spots 2 to 3.5 mm radius on head, legs, and as fillers; ring cells at the tail tip (2/3/4 bands). Measured rosette outer radius 4.8 to 7.6 mm (diameter 10 to 15 mm), 8 to 9 rosettes per drawing; crescent ends about 1.9 to 2.1 mm wide (at the limit of 2 mm), crescent mid-width 3 to 3.5 mm.

## 4. Before / after
- **Leopard: large gain.** Reads as a leopard at a glance in all three: round ears, cat eyes with tear lines, nose and muzzle, rosettes in loose rows, solid spots on legs and head, ringed tail. Previous version: wedge head, polka dots. Minimalist is cleanest. Flaws: the far eye and ear sit on the silhouette edge, the face is a little long and the jaw line is crude, rosettes are too few (8 to 9) for a real pelt, no rosette rows follow the spine exactly (rows hug the outline instead).
- **Fox: good gain.** Dark ears, white ruff, eye, nose and muzzle make it a fox; before it was a tall blob with a fringe. Flaws: the mask's ragged muzzle fringe and the mauve far ear (an artefact of the generated image) remain; the ruff is a blunt shape rather than pointed tufts.
- **Heron: good gain.** Closed dagger beak, eye, crest: reads as a heron immediately; before, the void beak did not. Flaws: a small notch at the beak/throat join, plumes look like horns in Minimalist/Japanese, ragged wing tip untouched.
- **Squirrel: modest gain.** Minimalist head now reads as an animal (eye with highlight, nose, mouth, tufted ears). Japanese/Nouveau are cluttered: eye ring plus brow plus cheek lines fight each other, and the head is a wide block because the mask head is wide and the chin is fused to the leg; the chest cell line is weak. Still not a designer's squirrel face.

## 5. Failures and open points
- Mask quality limits everything: squirrel head block and slit leg, fox fringe, leopard's far eye cut by the outline. The closed far eye is pulled inside the mask, which distorts it.
- Templates were tuned to one picture each; generality is plausible for the leopard (cat frame) and heron, untested for other individuals.
- Open interior lines are not forced to meet other lines or the outline (T junctions); not checked for cloisonne continuity. No crossing check between face lines, rosettes and the Nouveau double contour; fills and thin tail rings and plume tips are below 2 mm in places.
- Colour-derived cells (fox) depend on clear colour separation; failed on the squirrel's cream chest (shadowed), so it uses a click arc.
- Wire/cell hierarchy, minimum widths and the three characters' rules are judged by eye only.

## 6. Recommendations
Use maker clicks (4 to 7) for eye, nose and ears rather than a pose model; keep the pose model out of the browser. Next steps: make a bird, a cat, a canid and a rodent template selectable in the editor with draggable anchors; add junction snapping and a crossing check; add spine-following rosette rows.
