# Phase 4 discovery: what does the system naturally do well?

71 pictures, 3 styles, 213 plates, one automatic pass. Everything below is plate-level or picture-level as stated; "n pics" is the honest sample size, because the three plates of a picture share one subject drawing and are not independent. Labels: **measured** (CLIP, harness), **judged** (reviewers, my blind-guess scoring), **assumed** (build bands).

Files: `merged.csv` (213 rows, 66 columns), `crosstabs.csv` (every cross-tab, n in every row, `small = n<4` pictures), `style_by_attribute_appeal.csv`, `pictures.csv` (one row per picture), `hypothesis_predator_bird.csv`, `gallery_picks.json`, `reviewer_offsets.json`, `blind_scored.csv` (every blind guess with my score; scripts `judge.py`, `merge.py`, `xtab.py`).

## 0. How far to trust the numbers

- **Reviewer spread (3 anchors, 9 plates, 4 reviewers).** Appeal: mean range across reviewers 0.44 points, never more than 1; all four agreed exactly on 5 of 9 plates. Recognisability: mean range 0.67. Picture verdicts: hawk_flat works x4, flowers_flat partly x4, moose_vintage works x3 and partly x1. Per-reviewer offsets (reviewer anchor mean minus grand mean) are small: appeal R1 -0.03, R2 -0.14, R3 +0.08, R4 +0.08. **I subtracted these offsets from appeal and recog** (`appeal_adj`, `recog_adj`) and averaged the four scores on the anchors; the correction moves no table by more than 0.1. Differences under about 0.3 appeal points are inside the noise and are not claimed.
- **Blind scoring (mine).** Subject guesses scored 2 exact species/scene word, 1 right broad kind, 0 wrong (keyword rules plus 15 manual overrides). Landscapes are scored harshly (a guess of "layered hills" for a prairie is only 1). Blind style identification was about 99%, but it was a forced choice using each style once per picture, which flatters it.
- **Subject quality is the subject agents' own rating** (good 10, weak 37, failed 24 pictures), made before the plates existed, so it is independent of the reviewers' verdicts. It is a human-readable proxy, not a measurement.

## 1. Headline numbers

| | n pics | works | partly | fails | appeal (adj) | judged recog | blind exact | CLIP top-1 |
|---|---|---|---|---|---|---|---|---|
| all | 71 | 28 (39%) | 22 | 21 | 2.94 | 2.69 | 77% | 35% |
| landscape | 12 | 9 | 3 | 0 | 3.34 | 2.86 | 61% | 22% |
| animal | 45 | 17 | 13 | 15 | 2.91 | 2.76 | 79% | 39% |
| plant | 14 | 2 | 6 | 6 | 2.68 | 2.34 | 86% | 33% |

Phase 3 averaged 3.2 on four hand-tuned pictures; the automated pass averages 2.94 and 25% of plates score 4 or more (3.75 or more after offset correction). The system's best plates equal phase 3; its median plate is "competent, forgettable".

## 2. Findings, strongest evidence first

**F1. When the subject drawing is good the plate works; when it fails, no plate works.** Strong. Verdict by subject quality, animals and plants only (n 52): good 8 of 8 work; weak 11 of 28 work, 5 fail; failed 0 of 23 work, 16 fail. Appeal: good 3.63, weak 3.09, failed 2.40. Subject quality alone explains 26% of plate appeal variance and 42% of recognisability variance; style explains 14% and 5%. Mechanism: the subject drawing and, upstream of it, segmentation (the subject agents' reasons for "failed": mask leaks into foliage or sky, merges two animals, takes antlers only, returns paper blotches). Of the 21 failed pictures, reviewers blamed source quality for 17 and subject shape for 4.

**F2. Landscapes are the system's natural home.** Strong. 9 of 12 work, none fail, appeal 3.34 (47% of plates 4+), build band pass 67%, and they work despite 9 of 12 being rated "weak" by the subject stage. Layers of flat bands do not need an anatomically right silhouette. Japanese and Nouveau are both at 3.65-3.73 against Minimalist 2.65. Reviewers said style fit decided 6 of 12. The exceptions are specific: ink_landscape (subject failed, moon and pines lost), the waterfall photo and waterfall painting (partly: the fall reads as an odd ribbon), and woodcut_wave in Japanese and Minimalist (the wave is lost; Nouveau scored 5).

**F3. Botanical subjects do not outperform wildlife; they are the weakest kind.** Strong (contradicts the hypothesis in the brief). Plants: 2 of 14 work, 6 fail, appeal 2.68, only 10% of plates reach 4. Yet they are the most correctly named (blind exact 86%, wrong 0%). So plants are readable but not beautiful: cluttered, small, or a green slab. Tree and branch families fail 5 of 7 (trees: 1 works; branches 0 of 4). Leaves (1 of 3) and flowers (0 of 4 work, 3 partly) sit between. The two plant successes are leaves_flat (a single bold maple) and trees_photo (a stacked conifer), both with one dominant shape. Mechanism: the plant rule produces slabs and discs when the source is a spray, a pattern or a field (branches_flat is a wallpaper). That is subject drawing, not style.

**F4. Medium matters only through the subject drawing.** Strong. Vintage prints: 2 of 14 work, 6 fail. Photos 12 of 24, generated flat/illustrated pictures 9 of 17, paintings 4 of 10, ink 0 of 3. But within a subject-quality level real and generated plates score alike: failed 2.42 vs 2.34, weak 3.08 vs 3.17, good 3.69 vs 3.58, and medium adds 0.00 adjusted R2 once quality and style are in. Generated pictures simply get a good drawing more often (6 of 17 good against 4 of 54 real). Vintage prints are small upscaled cards with hatching, crops and often two or three animals (7 of 14 failed at the subject stage). Flat colour with a clear silhouette is the system's best input: 9 of 14 `_flat` pictures work.

**F5. Several subjects, or a pattern, never work.** Strong on direction, small n. Pictures with count of 2 or more: 0 of 10 work, 5 fail (n 10). Single-subject pictures: 28 of 61 work. Mechanism: the mask merges the animals (hawk_vintage, vintage_goshawk, deer_photo_2), or a repeating pattern is treated as one subject.

**F6. Minimalist is the weakest style; Japanese and Nouveau tie.** Strong. Mean appeal Nouveau 3.19, Japanese 3.11, Minimalist 2.51; plates at 4 or above 34%, 35%, 6%. Paired on the same 71 pictures: Nouveau minus Minimalist +0.69 (se 0.08; 47 up, 4 down, 20 ties); Japanese minus Minimalist +0.60 (se 0.09; 40 up, 5 down, 26 ties); Nouveau minus Japanese +0.09 (se 0.08; 19 up, 14 down, 38 ties), i.e. no difference. Minimalist is the lowest or joint-lowest style on 63 of 71 pictures. Its tags: identity_lost 37, silhouette_ambiguous 20 (Japanese 20 and 6), subject_unreadable 16. Minimalist drops the small identifying features (owl face, antlers, heron neck) so weak drawings become generic blobs. The one place Minimalist ties or wins is plants (J 2.56, M 2.56, N 2.91; reviewers named Minimalist best on 4 of 14 plant pictures but only 3 of 45 animal pictures).

**F7. Style robustness differs along different axes.** Strong for build, moderate for look.
- Build bands (assumed): Minimalist 90% pass, 0 fail (mean 7 wires); Japanese 49% pass, 1 fail (mean 21 wires); Nouveau 0% pass, 23% fail (16 of 71; mean 144 wires; causes: free ends over 12, short pieces over 40). The harsh Nouveau result comes from assumed thresholds, but it does mean Nouveau plates are the costly builds. Appeal rises with wires from Minimalist to Japanese, then plateaus.
- Best-style votes by reviewers (per picture, 71): Japanese 27, Nouveau 18, Minimalist 7, none 19. Japanese is the most frequent best plate on animals (18 of 45) and landscapes (8 of 12); on plants Nouveau is named best 3 times, Japanese once and Minimalist 4, with 6 "none".
- Distinctness: reviewers named style correctly 99%; CLIP zero-shot gets Nouveau 100%, Minimalist 79%, Japanese 30% (prompt set A; 66% on set B), so Japanese is the least machine-separable and the styles are not one picture drawn three times. The styles are real; the subject drawing is shared.

**F8. Owls, herons and flat raptors are the best animals; canids and bears the worst.** Moderate (n 4 to 7 pictures per family). Works: owl 3 of 5, wader 3 of 6, raptor 3 of 7, ungulate 5 of 11, ursid 1 of 5, canid 1 of 6, songbird 0 of 3. Appeal: owl 3.16, wader 2.99, ungulate 3.01, raptor 2.95, ursid 2.83, canid 2.51 (only fox_flat works). Categories: owl 3 of 4, heron 3 of 4, eagle 2 of 3, moose 2 of 3, wolf 0 of 3. Canids have the lowest blind exact (44%) and the highest wrong (17%), and CLIP top-1 is 0 of 18: a canid silhouette is generic, and what separates fox from wolf from dog (face, ears, tail) is exactly what the smoothed drawing loses.

**F9. Composition decides little; subject shape decides most, except for landscapes.** Moderate. Reviewers' `decided_by` on 71 pictures (majority): subject_shape 38, source_quality 23, style_fit 7, composition 3 (landscapes: style_fit 6, composition 3, source 2, subject 1). Of 28 pictures that work, 20 were credited to subject shape, 6 to style fit, 2 to composition. No failed picture was credited to composition. The input attributes barely predict outcome: pose, background and contrast each explain 1 to 4% of appeal variance. Simple backgrounds do best (works 52% against busy 26%, plain 35%); a busy background is a segmentation problem. Low contrast is not worse overall (works 50%) because the landscapes sit there; for animals, low contrast does worse (works 14% of 7 pictures, blind wrong 29%).

**F10. Pose and framing: profile and three-quarter beat frontal and perched, for animals.** Suggestive (n 2 to 17 pictures). Works: profile 8 of 17, three-quarter 4 of 9, frontal 3 of 9, perched 1 of 6, lying 0 of 2, flying 1 of 2. A subject that fills more than half the frame is not better than one of 0.3 to 0.5 (appeal 2.95 vs 2.79); the 0.3 to 0.5 band is the worst (works 29%), likely just where the hard vintage and busy pictures sit.

## 3. Approach versus pictures

- **How much is the pictures?** The picture identity (71 fixed effects) explains 60% of plate appeal variance (adjusted 41%); picture plus style 74% (adjusted 61%). Between-picture spread of mean appeal is sd 0.64; within-picture across styles sd 0.52. So roughly speaking half the variance is "which picture", and a third of what remains is "which style".
- **What explains the picture effect?** Subject quality plus style gives adjusted R2 0.39 (about two thirds of the 0.61 achievable from picture and style); adding family adds 0.05; adding medium adds 0.00; group, pose, background and contrast add roughly nothing once subject quality is known. Reviewer verdict plus style reaches 0.59, as expected, since the verdict is a summary of appeal.
- **Does a good drawing reliably give a good plate?** Yes: 9 of 10 good pictures work, the exception being a landscape. A weak drawing is the toss-up (19 of 37 work), and the "weak" ones that work are mostly landscapes (9 of 12) or bold silhouettes. A failed drawing never works.
- **Where style changed the outcome for the same subject.** The plates of a picture differ by 2 appeal points on 10 pictures (14%), by 1 or more on 60 (85%), never by more than 2. The largest swings: woodcut_wave (Nouveau 5 against 3 and 3), owl_photo_2, wolf_flat, illus_bear_river and forest_photo (Japanese 3 to 4 against Minimalist 1 to 2), forest_painting (J and N 4 against M 2), eagle_vintage (J 5, N 4, M 3), trees_photo (M 4 against J and N 3). Of the ten 2-point swings, eight have Minimalist as the low plate, mostly by losing a feature, not Japanese or Nouveau winning something new.

## 4. Phase 3 hypotheses

- **(a) Subject drawing is the main limit.** Supported (F1, section 3). On top of it, the subject stage's own failure reasons are mostly segmentation, so "the subject drawing" is partly "the mask".
- **(b) Nouveau strongest, Japanese weakest.** Not supported. Nouveau 3.19 and Japanese 3.11 are tied (+0.09, se 0.08); Minimalist is weakest at 2.51. Nouveau is the strongest only on plants (+0.36) and on animals it ties Japanese (3.14 vs 3.13). The four-picture result was a small-sample artefact of hand tuning.
- **(c) Sun disc and stock motif repetition.** Partly supported. A Japanese sun disc appears on 46 of 71 plates (every landscape; 27 of 45 animals, 7 of 14 plants); with it appeal is higher (3.24 against 2.86 without; within kind +0.15 animals, +0.34 plants), so it is no liability on average. But `motif_pasted_on` was tagged on 15 plates (9 Japanese: a sun or cloud on a failed subject or cutting through the animal) and `motif_repeated` on 7 (4 Nouveau), and reviewers' notes mention the Nouveau frame on 37 of 71 plates and call a frame or scene generic on 6. The Minimalist moon, used on 9 animal plates, goes with lower appeal (2.14 against 2.53; suggestive). Decoration is a mild style cost and a real problem only where the subject is already failing.
- **(d) Predators versus prey.** Not as framed. Mammal predators (canid, felid, ursid; n 12 pics) work 2 of 12 (appeal 2.62); mammal prey (ungulates, squirrel; 12 pics) work 6 of 12 (3.08); bird predators (raptor, owl; 12 pics) work 6 of 12 (3.04). So the weakness is carnivorous mammals (canid and bear), not predators in general. Their silhouettes are generic and the reviewers report wrong-species reads for these ("anteater" for a bear, "bat" for a wolf, "dog" for a deer). Moderate on direction, since the 12-picture groups are small and wolf and bear photos are also hard sources (frontal, low contrast, vintage).
- **(e) Birds versus mammals.** No difference overall: appeal 2.97 against 2.85; works 9 of 21 against 8 of 24; blind exact 81% against 78%. Japanese does favour birds (3.30 against 2.98) and Nouveau fails the build band far more on birds (38% against 4%). Within birds, owls and herons work; songbirds (0 of 3) and flying or multiple birds do not.

## 5. What cannot be answered here

- **Which route (templates or AI redraw) to take.** The data says what the current automatic drawing does, not what a template or a redraw would do on the failing pictures. It does say where the headroom is: 24 failed and 37 weak drawings, mostly mask problems.
- **Category-level claims.** Most categories have 1 to 5 pictures; categories under 4 pictures are flagged `n<4` in `crosstabs.csv` and carry no claim (leopard, squirrel, fox, wolf, hawk, ink, woodcut as groups).
- **Real versus generated cleanly.** Generated pictures are an unusual sample (flat illustrations with clean outlines, not natural images); "generated works more" is mostly "clean silhouette".
- **Colour.** Almost no reviewer called colour decisive, and no colour measurement was made.

## 6. Caveats

1. 17 of 71 pictures are generated (24%) and skew good-drawing (6 of 10 good). Real-only means are lower by 0.2 appeal.
2. 14 vintage cards are small and upscaled; their failures are part source resolution, part multi-animal composition (F4, F5).
3. Two bird photos have eye clicks off by about a third of a head; this affects the heron/hawk results and slightly the bird rows (not corrected).
4. One reviewer per picture (four on the anchors): picture effects and reviewer taste are not separable except through the 9 anchor plates. Reviewers saw sheets with the source and build numbers, so appeal could be nudged by them.
5. CLIP is a floor: it matches the source label at top-1 on 82% of sources but 27 to 46% of plates (Nouveau highest, Minimalist lowest), cannot see anatomy errors (a heron drawn as a penguin still scores as bird), and mishandles landscape labels (22% top-1). Spearman against judged recognisability is 0.54, against appeal 0.45. I used it only as a cross-check.
6. Build bands are assumed. The Nouveau fail rate (23%) is a statement about those thresholds; the owner's bench decisions (stamp-and-place, sharp folds never a warning) may make the free-end and short-piece limits looser.
7. Small cells: pose (flying, lying), count 3 or more, habitat snow and savanna, media ink, woodcut, felid, rodent, leaf and tree families are all n<4 pictures.

## 7. Gallery picks

`gallery_picks.json` holds the 12 best plates (six Japanese, four Nouveau, two Minimalist; four from photographs, two from vintage or woodcut, three flat illustrations, one landscape painting), 8 instructive failures, and 4 pictures where style choice mattered most (woodcut_wave, owl_photo_2, forest_painting, trees_photo). Best plates were chosen from reviewer appeal with recognisability 4 or more, and none is a build-band fail (4 pass, 8 warn, bands assumed).

## 8. What I would tell the owner

1. The approach is a landscape and bold-silhouette machine: layered scenes, flat-coloured single animals (owls, herons, raptors, moose, deer) and one-shape plants like a maple leaf or conifer.
2. It fails on pictures it cannot cut out: vintage prints, ink wash, groups, patterns, frontal bears, wolves and foxes, sprays and trees.
3. Style is a multiplier, not a rescue: Japanese and Nouveau lift a usable drawing by about 0.6 over Minimalist and cover for nothing; a failed drawing stays failed in all three.
4. Cheapest next gain is a better mask (and a rule for canids and for multiple subjects) because "weak" and "failed" drawings cost 44 of 71 pictures.
