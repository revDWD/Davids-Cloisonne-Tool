# Landscapes subject stage (phase 4): 12 ids

Code: `ls.py` (rules), `run.py` (outputs), `s1_depth.py` (Depth Anything V2 Small, cached). Contact sheet: `contact.png` (source, Minimalist, Japanese, Nouveau). Outputs per id in `subjects/<id>/` and `scenes/<id>/`.

## Approach (one programme, no per-id constants)
A landscape subject is a **painter's stack**: the sky is the whole frame; each following layer is a closed shape whose designed top edge is a smooth Bezier and which runs down to the frame bottom (kind `layer`, fill sky, far, middle, near, water). Accents are separate closed curves.

Rules:
1. **Score** per pixel = smoothed depth (far low, near high) + 0.12 x vertical position + 0.25 x darkness (the darkness term is off for forests).
2. **Band count**: 1-D k-means on the score; natural K is the smallest K (2..6) explaining at least 97 % of variance (measured per picture, stored as `natural_bands`). Style caps total layers: Minimalist 4, Japanese 5, Nouveau 6 (never below 3).
3. **Edges**: for each threshold, the first row per column where the score exceeds it (after a morphological opening so thin spikes vanish), median plus Gaussian smoothed (sigma 3.0 / 1.6 / 1.0 % of width), then Bezier fitted (tolerance 1.6 / 0.9 / 0.6 % of width). Layers thinner than 2.5 % of height, present in under 15 % of columns, or under 3 % of area are merged. If the first edge hugs the top there is no sky, and the top frame is a "backdrop".
4. **Roles**: first non-sky layer far, last near, rest middle.
5. **Accents**, from maker clicks or by rule:
   - sun or moon click: disc, radius from the steepest drop in ring luminance;
   - fall_top and fall_base clicks: bright corridor reduced to a centre line and nine width stations, drawn as a tapered ribbon (fill light);
   - label forest: trunks = long vertical high-depth components (height at least 38 % of frame), each reduced to a quadratic centre line and linear taper. Trunks are removed from the score before banding;
   - label river with a horizon click: water = Lab-close flood from a seed 15 % of the height below the click, drawn between middle and near;
   - label wave with a crest click: bright near-field component by the click, smoothed hard;
   - tree_top or pine_top click: dark mass below the click, smoothed hard (crown).
6. **Focal rule** (recorded in meta): waterfall > wave crest > sun or moon > nearest trunk > water band > peak click > "horizon band, no accent".
7. **Style budgets**: Minimalist keeps only the focal accent (1 trunk at most); Japanese up to 3 accents and 4 trunks; Nouveau all accents and 6 trunks. Colours in the JSON (`mean_colour`) are the mean source colour of each layer's visible region, which is only a hint: the composers recolour (lighter and cooler with distance is theirs to apply).

The line character differs by style mainly through band count and edge detail. It is a smoothed trace of the depth/colour skyline, not a hand-designed ridge, so it is weaker than "a few confident curves".

## Results (judged by me, from the contact sheet)
| quality | ids |
|---|---|
| good (2) | mountain_photo, waterfall_photo |
| weak (9) | forest_photo, river_photo, prairie_photo, forest_painting, river_painting, mountain_painting, waterfall_painting, prairie_painting, woodcut_wave |
| failed (1) | ink_landscape |

Patterns:
- **Good: clean receding ridges and a clicked ribbon.** A photo with clear tonal steps (hazy sunset ridges) or one strong focal ribbon with maker clicks gives a readable stack. Depth separates distance well on photos.
- **Weak: paintings.** Low contrast and textured paint make depth a smooth ramp, so the bands are generic (mountain_painting, waterfall_painting). Clouds or dark masses are read as land because of the darkness term (prairie_painting, prairie_photo): sky and land are confused. Prairie and mountain paintings and photos have no focal point at all (no accent found).
- **Weak: forests.** Trunks are found and drawn, but only the 2 to 3 largest, and nothing models occlusion or light, so a forest becomes bands plus poles. The pointillist painting gives thin trunk lines.
- **Failed: faint ink on silk.** Depth is a vertical ramp, bands are meaningless, the moon radius is too small, and the pine crown is a smudge. The only usable input is the moon click.
- **Woodcut wave**: recognisable, but the crest accent follows the foam closely, which is close to tracing (flag for review) and Fuji disappears. High-contrast colour blocks work for the stack, not for design.
- **Water**: the flood worked on river_painting (20 % of frame, a pale lake shape that crosses a band edge in Minimalist) and found only 5 % on river_photo (tol 18, picks up a sliver).
- **Medium effect (assumed from 12 pictures)**: photo > painting > ink for this method. Maker clicks mattered more than the box (always null): waterfall clicks and the sun click were the best inputs.

## Family rules that did not fit
- The stack assumes bands run top to bottom by distance. It fails for vertical structure (forest, waterfall cliff), and for scenes where the sky is as dark as the land (storm, ink).
- The darkness term is a recorded fudge added to separate low-contrast sky from land; it helped mountain/prairie paintings' ground edge but caused the cloud misread.

## Timings (measured)
Depth: 4.7 to 11.6 s per picture (mean about 8 s), 12 pictures about 95 s in one process. Subject stage: 0.1 to 0.7 s per picture (all styles). Whole stage with looking about 30 min of work.

## What I did not do
Per-style colour or ridge exaggeration, atmospheric perspective (left to composers), tree detection beyond the tree_top click, SAM (no segmentation prompts were useful with box null), reliable water detection.
