# DCT style gallery, round 3 (2026-12-07)

The owner asked (DCT8 to DCT13) for one more exploration round: a small gallery from **one source
image** showing the original, Minimalist variations, Japanese-inspired variations and Art Nouveau
variations, judged on composition and manufacturability. This is the record of that gallery in
words and numbers. The images stay outside the repository (rule 5); the owner has a private gallery
page.

Evidence level: every wire count, length and cell size is **measured in software** at 300 x 300 mm
through the PokeCloisonne outline engine (`interpretOutline` at 1.5 mm detail). Bench hours are an
**estimate** by a reviewer. Nothing was built.

## Method

- Source images: original generated test art (a heron with clear legs, a painterly heron, a fox),
  kept in scratch. The heron is the primary image.
- One set of **shared subject layers** per image (subject mask, interior lines, legs, water,
  vegetation, horizon), made once. All three styles use the same layers, so differences come from
  the style programme alone.
- Each style is a **composition programme** that places the subject and generates its own
  supporting geometry (horizon, moon, reeds, waves, frames, halos, veins). Backgrounds are generated,
  not segmented.
- One shared renderer simulates gold wire on coloured sand with a per-style palette.
- Differentiation charter given to all three programmes:
  - **Minimalist:** 1 to 3 subject cells, at most one horizon or water band, no ornament.
  - **Japanese-inspired:** asymmetry and empty space, a subject off centre, a plain crest ring
    with no rays or segments.
  - **Art Nouveau:** a large central subject inside a designed, often symmetric frame.
- An independent reviewer that had not seen the work judged the sheets.

## Results on the primary heron

| Plate | Wires | Wire length | Smallest cell | Loose ends | Notes |
|---|---:|---:|---:|---:|---|
| Minimalist M1, silhouette and eye | 2 | 1.14 m | 22.4 mm² | 0 | Clearest; both judges' first choice |
| Minimalist M3, low horizon and water band | 7 | 1.50 m | 22.4 mm² | 0 | Calm, few wires |
| Minimalist M4, small subject and high horizon | 5 | 0.99 m | 22.4 mm² | 0 | Bird floats on a flat field |
| Minimalist M2, legs as wires on a horizon | 5 | 1.34 m | 22.4 mm² | 0 | Pale wedge between the legs reads as an error |
| Japanese J3a, off centre, moon, reeds, water lines | 36 | 4.57 m | 17.9 mm² | 2 | Style maker's pick |
| Japanese J2w, contour and seigaiha band | 128 | 6.21 m | 9.6 mm² | 3 | Reviewer's strongest plate in the gallery |
| Japanese J4a, crest ring and wave band | 103 | 5.61 m | 6.0 mm² | 2 | Pretty; the bird is cramped |
| Japanese J3b, small subject and mist | 23 | 3.80 m | 17.9 mm² | 2 | Sparsest; least resolved |
| Art Nouveau poster arch | 143 | 9.13 m | 4.5 mm² | 5 | Best-composed frame |
| Art Nouveau organic frame | 286 | 10.1 m | 3.8 mm² | 26 | Most charming; most work |
| Art Nouveau vein leaf | 99 | 8.6 m | 6.7 mm² | 2 | Bold; the stripes compete with the bird |
| Art Nouveau halo | 110 | 7.53 m | 6.5 mm² | 7 | Style maker's pick. Reviewer ranks it last: cream bird on yellow sun has too little contrast |

No plate has a cell under 3 mm². Every Minimalist plate has cells of 500 to 800 cm², so the quiet
large-cell check fires on all of them; for this style that is intended.

## Findings

1. **The three styles are clearly different.** With the labels hidden, the reviewer sorted the plates
   into three styles. The closest pair is Japanese J3b and Minimalist M4 (a small dark bird above a
   horizontal band). The Japanese crest ring and the Nouveau halo share "bird in a circle with a
   sun"; colour keeps them apart. This confirms the round-2 finding: **style comes from composition,
   not from filters.**
2. **Complexity separates the styles as much as the look does.**
   - Bench time (reviewer's estimate): Minimalist 2 to 4 hours, Japanese J3a 8 to 14 hours, Art
     Nouveau 15 to 25 hours, organic frame 30 hours or more.
   - Wire length: about 1 m, 4 to 6 m and 7.5 to 10 m.
   - A customer will need a simple version of each style and an effort estimate.
3. **The weakest link is the subject outline, not the style.**
   - **Ragged tail and wing tips** appear in nearly every heron plate. They come from the shared
     subject mask.
   - **Interior wing lines wander.** They read as cracks in the Japanese plates and as random
     patches in the Nouveau plates.
   - **The fox fails in every style for the same reason.** Its outline lost the muzzle and one ear,
     and the tail and legs merge into the body.
4. **Reliability.** The programmes ran unchanged on the painterly heron and worked in all three
   styles. On the fox they ran and stayed buildable, but did not read as a fox. The Japanese
   programme also put water under a fox standing on grass: it reads the horizon kind but does not
   yet use it.
5. **Palette rules are needed.**
   - The subject can vanish into its field (Nouveau halo).
   - The Nouveau purple contour can read as a drop shadow.

## Owner's verdict (2026-12-08)

The styles are the right direction (DCT14). The owner will build Minimalist M3 and Japanese-inspired
J3a first (DCT15). Further DCT work happens in the `Davids-Cloisonne-Tool` repository.

## What to do next (proposed before the verdict)

1. **Subject outline quality.**
   - Smooth tips without losing them.
   - Drop interior lines that do not follow a real feature.
   - Repair missing parts such as ears and muzzles, or ask the maker to.
   - This helps all three styles at once, so it is the highest-value work.
2. **Contrast and palette rules.** Keep the subject apart from the field behind it.
3. **A simple version of each style.**
   - Cap wires and loose ends.
   - Show an effort estimate, labelled as an estimate until bench-timed.
4. **Ground-aware supporting elements.** Use grass instead of water when the horizon is ground.
5. **A bench test of one plate per style** to replace the estimated hours with measured ones.

The style programmes, the shared layers and the renderer are scratch code from this exploration.
They are not in this repository, and the DCT repository has not been started.
