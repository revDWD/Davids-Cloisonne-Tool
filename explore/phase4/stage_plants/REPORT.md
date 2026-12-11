# Plants subject stage (phase 4)

This report was saved by the lead session from the agent's hand-off, because the agent's Write call
was refused. Ratings are the agent's own judgement. Timings are measured.

## Summary

All 14 pictures ran. The agent rated 1 good, 6 weak and 7 failed.

## Code and outputs

- Code: `seg.py` (SlimSAM masks, cached), `pl.py`, `pl2.py`, `run.py` and `contact.py`.
- `contact.png`: each source beside its three drawings.
- `meta.json` (per picture): quality and reason, the segmentation rules, the clicks used, the
  repeats dropped, notes and seconds.
- `mm_per_px` scales the subject to 180 mm.

## Segmentation

SlimSAM is prompted with the box and every click to make one whole-plant mask. Each `flower_*`
click also prompts its own point mask.

| Background | Mask |
|---|---|
| Plain or simple | SAM, kept only where the colour differs from the background. The background is every ring colour covering at least 12% of the ring. |
| Busy | SAM alone |
| Ink | A darkness test against the local paper |

After that:
- Debris far from the clicks and thin frame lines are removed.
- For trees, a ground band that runs the full width is removed.

## Rules by family

### Flower

A radial template is placed on each kept head:
- Petal count comes from the lobes in the head mask, clamped by style: 5–7 (Minimalist), 5–10
  (Japanese), 5–12 (Nouveau).
- The centre is found by a 2-means colour split and filled dark.
- Elongated heads (axis ratio above 1.45) become a bell with tepal lines instead.

Stems are geodesic centre-lines to the stem base, merged into one cell so they never cross.

Leaves:
- The 2, 3 or 4 largest remaining blobs, by style.
- Each gets a midrib and 0, 3 or 4 pairs of veins, by style.
- If no leaves are found, two designed lens leaves are added.

Nouveau also adds a ring, alternating fills and a tendril.

**Repeats:** each style keeps 3, 3 or 5 heads: the largest, then the nearest to it.

### Leaf

| Case | Drawing |
|---|---|
| Single leaf | Smoothed outline, geodesic midrib and vein rays |
| Spray | The largest leaves plus a twig |

### Tree

| Shape | Drawing |
|---|---|
| Conifer (height more than 1.7 times width) | 4 to 6 stacked tiers and a trunk stub |
| Broadleaf | 3, 5 or 7 cloud masses placed by circle packing, and a ribbon trunk with 2 or 3 forks |

### Branch

- The main ribbon follows the non-green, non-bright pixels from the stem base to the tip.
- Shoots grow from the skeleton's ends.
- Blossoms use the flower template, with a minimum size of 3.5 mm.
- Fruit become discs.
- Leaf blobs become leaf units.

## Ratings

| id | Quality | Reason |
|---|---|---|
| leaves_flat | good | The maple keeps its lobe tips, midrib and veins. |
| flowers_botanical | weak | Stem and rosette read as a fritillary, but the bells merged into one blob. |
| flowers_flat | weak | Two poppies are in place, but the petals are too round and few, and the leaves and stems are one lump. |
| leaves_photo | weak | Midrib and veins are there, but the oak lobes are lost. |
| trees_photo | weak | A generic tiered fir that ignores the tree's real profile. |
| branches_photo | weak | The branch and 3 blossoms are there, but the leaf clusters are lumps. |
| vintage_sunflower | weak | Head and centre are right, but there are 5–6 petals instead of about 12, and leaves and stem are one blob. |
| flowers_photo | failed | The mask is the whole field, so the stems wander. |
| leaves_botanical | failed | The holly spray became one blob. |
| trees_botanical | failed | The plate with twigs and wood blocks became one blob. |
| trees_flat | failed | The mask took in the sky and lost the trunk. |
| branches_botanical | failed | The fruit are oversized discs. |
| branches_flat | failed | The wallpaper became one green slab. |
| ink_plum | failed | The trunk is found, but the twigs are missing and the blossoms are off the branch. |

## Patterns

- **Segmentation decides the result.** A single plant on a plain ground reads. These do not:
  - fields of flowers;
  - wallpaper patterns;
  - plates with several specimens;
  - ink on a grey wash;
  - crowns against the sky.
- **By medium:** flat illustrations and botanical plates beat photos and ink. Plates with several
  specimens are the exception.
- **By family**, from easiest to hardest:
  - leaves;
  - flowers (face-on only);
  - trees and branches, which need a skeleton and a crown.
- **Weaknesses in the rules:**
  - Petal counts are too low on composite flowers.
  - Overlapping leaves and stems merge into lumps.
  - Tree crowns read as bushes.
  - Fruit and blossom discs take their size from bad masks.
- **Not checked:** minimum cell width and cells under 6 mm². Both are likely problems in the
  Nouveau vein regions.
- **Style differences** are mostly in counts and detail. Line character differs only mildly.

## Timings

- Masks: about 6 minutes for all 14 pictures.
- Drawing: 1 to 7 s per picture. Branches are slower: 12 to 42 s, because of geodesic paths on the
  full image.

## Generic fixes made, and next steps

Made while looking at the results:
- a background estimate that allows several colours;
- removal of frame lines;
- a cap on head size;
- the ground-band rule limited to trees.

Next steps:
- a skeleton for stems and trunks;
- a separate SAM mask for each leaf;
- a petal-count prior for each label.
