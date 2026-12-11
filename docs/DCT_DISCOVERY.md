# Phase 4: what does the system naturally do well?

2026-12-11. This is the owner's discovery question (`DECISIONS.md` DCT20): before choosing between
designed templates and AI redraw, find out which pictures, subjects and styles the current approach
handles well, using a broad test set.

The full analysis, with every table and its sample size, is `research/dct_p4_analysis.md`. The
code, test-set metadata, reviews and tables are in `explore/phase4/`. No images are in the
repository; many sources are third-party.

Labels used here:
- **measured**: a classifier or the outline-engine harness;
- **judged**: independent reviewers;
- **assumed**: build thresholds.

## 1. What was run

- **71 pictures** (`explore/phase4/testset/`):
  - 37 wildlife: deer, elk, moose, fox, wolf, bear, owl, eagle, heron and hawk, plus the phase 3
    leopard and squirrel;
  - 10 nature scenes;
  - 12 botanical;
  - 12 artworks: woodcuts, ink, vintage prints and illustrations.
- **Sources:**
  - real photographs from iNaturalist and an Unsplash landscape set, through Hugging Face;
  - paintings, prints, woodcuts and ink from the Met's CC0 collection;
  - 17 generated pictures (24%), used where no real one was available.
- **Picture attributes:** each is tagged with medium, pose, background, contrast, subject size and
  number of subjects.
- **Maker input:** per picture, a box, a one-word label and up to 7 clicks, as DCT22 allows.
- **One automatic pass, no per-picture tuning:** 71 x 3 = **213 plates**.
  - The three style programmes from phase 3 were made automatic: rules plus a scored layout search.
  - Subject drawings were made by family:
    - mammals and birds, with templates for ungulate, canid, ursid, owl, raptor, wader and songbird;
    - plants and landscapes, which are new kinds.
- **Evaluation:**
  - **Measured:** CLIP zero-shot recognisability of each source and each plate, harness build
    numbers and style separability.
  - **Judged:** four independent reviewers. Each first named the subject and style from unlabelled
    plates, then scored every plate with the source in view:
    - recognisability, appeal, style fit and "designed vs traced", each on a 1 to 5 scale;
    - failure tags from a fixed list.
  - **Calibration:** three anchor pictures were scored by all four reviewers. Their appeal scores
    differed by 0.44 points on average and never by more than 1.

Overall: 28 pictures work (39%), 22 partly work and 21 fail. Mean appeal is 2.94 out of 5. A
quarter of the plates score 4 or more. The best automatic plates match the hand-tuned phase 3
ones; the median plate is "competent, forgettable".

## 2. The patterns

The strongest evidence comes first. "Works" means at least one of the picture's three plates is a
design worth making.

1. **"The plate is only as good as the subject drawing. Style does not rescue a failed one."**
   Strong evidence.
   - For animals and plants:
     - good drawings: 8 of 8 work;
     - weak drawings: 11 of 28 work;
     - failed drawings: 0 of 23 work.
   - Subject quality explains 26% of appeal variance; style explains 14%.
   - Most failed drawings are **segmentation** failures. The subject cut-out leaked into foliage or
     sky, merged two animals, kept only the antlers, or picked up blotches on the paper.
2. **"Landscapes are the system's natural home."** Strong evidence.
   - 9 of 12 work and none fail. Mean appeal is 3.34, the highest of any kind.
   - This holds although 9 of 12 landscape drawings were only "weak": layered flat bands do not need
     correct anatomy.
   - The best single plate is the woodblock wave in Art Nouveau (appeal 5).
3. **"Botanical subjects do *not* outperform wildlife; they are the weakest kind."** Strong
   evidence; it contradicts the hopeful hypothesis.
   - 2 of 14 plants work and 6 fail.
   - Yet plants are the most reliably named: 86% exact in the blind test, 0% wrong.
   - So they read correctly but are not beautiful: slabs, discs and clutter.
   - Trees and branches fail 5 of 7.
   - The two successes are single bold shapes: a maple leaf and a conifer.
4. **"Flat colour with one clear silhouette is the best input; vintage prints, ink and groups are
   the worst."** Strong evidence.
   - Medium matters **only through the subject drawing**: at the same drawing quality, real and
     generated pictures score alike.
   - 9 of 14 flat illustrations work, against 12 of 24 photos and 2 of 14 vintage cards.
   - Pictures with two or more subjects: **0 of 10 work**.
5. **"Minimalist is the weakest style. Japanese-inspired and Art Nouveau tie."** Strong evidence.
   - Mean appeal: Nouveau 3.19, Japanese 3.11, Minimalist 2.51.
   - Paired on the same pictures, Nouveau and Japanese do not differ (+0.09, standard error 0.08).
   - Minimalist is lowest or tied lowest on 63 of 71 pictures. It drops the identifying feature
     (owl face, antlers, heron neck), so a weak drawing becomes a generic blob. Its most frequent
     tag is `identity_lost`, on 37 plates.
   - **This reverses the phase 3 finding** that Nouveau was strongest and Japanese weakest. That
     came from four hand-tuned pictures.
6. **"Each style is robust in a different way."** Strong evidence for build, moderate for look.
   - **Japanese** is most often the reviewers' best plate: 27 of 71 pictures, against Nouveau 18 and
     Minimalist 7.
   - **Minimalist** is the easy build: 90% pass on the assumed thresholds.
   - **Nouveau** is the costly build: 0% pass and 23% fail on assumed thresholds, mean 144 wires.
   - All three are clearly different styles: reviewers named the style correctly 99% of the time
     (forced choice).
7. **"Predators are not the problem; carnivorous mammals are."** Moderate evidence; the groups have
   12 pictures each.
   - Foxes, wolves and bears work 2 of 12.
   - Deer-family animals and the squirrel: 6 of 12.
   - Owls and raptors: 6 of 12.
   - Canids are the worst family: 0 of 18 plates recognised by the classifier, and the most wrong
     reads in the blind test. The features that tell fox from wolf from dog (face, ears, tail) are
     exactly what a smoothed silhouette loses. Bears read as anteaters or eggs.
8. **"Birds and mammals do equally well overall; owls and herons are the best animals."** Moderate
   evidence.
   - Appeal: birds 2.97, mammals 2.85.
   - What works by subject:
     - owls: 3 of 4 pictures;
     - herons: 3 of 4;
     - eagles: 2 of 3;
     - moose: 2 of 3;
     - wolves: 0 of 3;
     - songbirds: 0 of 3.
   - Japanese-inspired favours birds: appeal 3.30 on birds against 2.98 on mammals.
9. **"Composition rarely decides the outcome, except in landscapes."** Moderate evidence.
   - What reviewers said decided each picture:
     - subject shape: 38;
     - source quality: 23;
     - style fit: 7;
     - composition: 3.
   - Where composition and style mattered, the same subject swung by 2 appeal points between styles
     on 10 pictures. In 8 of those, the cause was Minimalist losing a feature, not another style
     adding something.
   - Pose, background and contrast each explain only 1 to 4% of appeal. A busy background matters
     because it breaks the cut-out.
   - Among animals, profile and three-quarter views beat frontal and perched views. This is only
     suggestive.
10. **"The stock sun disc is not the problem it looked like."** Moderate evidence.
    - A Japanese sun appears on 46 of 71 plates, and those plates score higher (3.24 against 2.86).
    - Motifs were tagged "pasted on" on 15 plates, almost all with a failing subject.

## 3. The owner's questions, answered

| Question | Answer |
|---|---|
| Which images naturally work? | Layered landscapes. Single animals with a bold silhouette in profile on a plain or simple ground: owls, herons, raptors, deer, moose and elk. Single-shape plants: a leaf, a conifer. Flat illustrations most of all. |
| Which naturally fail? | Pictures the system cannot cut out: vintage cards with busy grounds, ink wash, faint or pale subjects on pale grounds, groups of animals, repeating patterns, sprays, trees and branches. |
| What survives stylisation? | A silhouette that is itself the identifier: an owl, a heron, an elk's rack, a maple leaf, a conifer, a ridge line, a wave. |
| What needs redesign? | Subjects whose identity lives in features a silhouette loses: canids, bears, frontal animals, antlers when the cut-out breaks them, flowers with many petals, tree crowns. |
| Which styles are most robust? | Japanese-inspired and Art Nouveau look best and tie. Japanese is most often the best single plate. Minimalist is the cheapest to build but the weakest, because it drops identifiers. Nouveau is the costliest build. |
| Where does composition matter most? | Landscapes, where style fit and composition decided 9 of the 12 pictures. For animals, composition lifts a good subject (Japanese birds) but never rescues a bad one. |
| Where does subject shape matter most? | Animals and plants: it decided 38 of 71 pictures and explains more variance than style. |

## 4. What this means for the open choice (templates or AI redraw)

The owner has not chosen, and this data does not test either route. It does show where the room for
improvement is:

- **The largest loss is upstream of both routes:** finding the subject. 24 of 71 drawings failed,
  mostly because the cut-out failed. A template and a redraw both need to know where the animal is.
  - **Suggestion:** a cheap test before A or B is to re-run the 24 failed pictures with better
    segmentation. SAM 2.1 large and BiRefNet are already cached. That would show how many become
    usable, which separates "cannot find it" from "cannot draw it".
- **Designed templates (A) fit the identity failures.** Canids, bears, antlers and the Minimalist
  owl's face are failures of drawing a known family, not of finding it.
- **AI redraw (B) would be tested hardest on the input failures:** groups, vintage cards and ink.
  This is **assumed**; nothing here measures it.
- **A product could already lead with its strengths:**
  - landscapes;
  - single bold animals in profile;
  - single-shape plants;
  - a short "what pictures work" guide for the user, in the spirit of PokeCloisonne's minimum source
    quality.

  This is a suggestion, not a decision.
- **Cheap style fixes, independent of A or B:**
  - Minimalist should keep the identifier (the face, the antlers).
  - Nouveau's wire budget needs bringing down.

## 5. Caveats

- **Sample sizes.** Most categories have 1 to 5 pictures. Family-level claims are moderate at
  best, and cells with fewer than 4 pictures make no claim.
- **Generated pictures** are 24% of the set and skew toward clean silhouettes; real-only means are
  about 0.2 lower.
- **Vintage cards** are small (about 600 px) and were scaled up.
- **Maker clicks** were off by about a third of a head on two bird photos.
- **Reviewers.** Each picture had one reviewer, except the anchors. Reviewers saw the build numbers
  in the sheet footers.
- **Measures.**
  - CLIP is only a floor: it misses anatomy errors.
  - Build thresholds are **assumed**. The Nouveau fail rate reflects them, not bench evidence.
- **Hand tuning.** The plates were made without per-picture tuning, but the style and subject
  programmes were developed while looking at some of these pictures. The rules are generic by
  construction; the development set and the test set were not separated.
