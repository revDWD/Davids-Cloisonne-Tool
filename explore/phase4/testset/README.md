# Phase 4 test set (71 pictures)

Each folder `<id>/` holds `source.png` and `maker.json` (box in source pixels or null, one-word label, up to 7 named clicks).
`manifest.json` lists all 71 entries (the required fields plus `width` and `height`). `contact.png` shows every picture with its id.
Everything here is a third-party or generated picture and stays in the scratchpad.

## How it was built
- Only huggingface.co was used. Candidates were pulled from datasets by range reads, shown on contact sheets and each one looked at; poor ones were rejected (dozens of rejects: wrong species, tiny subject, watermarks, invertebrates, motion blur, pure patterns).
- `source.png` is the picture rescaled so the long side is 1200-2000 px, never upscaled more than 2x. The Met cards are only about 600 px natively, so they sit at about 1150 px after 1.8x upscaling (measured: `width`/`height` in the manifest). Frame borders, mats and colour bars were cropped by hand for the Met woodcuts, ink scrolls and tobacco cards; printed captions that sit inside the picture were left in.
- Clicks were placed from 5 %-grid overlays (percent coordinates, converted to pixels), then drawn on every picture and checked by eye. Placement is judged accurate to a few percent of the subject size; the iNat/Animal-90 photos and tobacco cards were all checked, but the faint ink paintings (`ink_heron`, `ink_landscape`) and cluttered `squirrel_photo` clicks are the least certain.
- No per-image tuning was applied. The four phase 3 references were copied unchanged (their clicks here are my own, not phase 3's anchors).

## Counts (measured)
| group | n | notes |
|---|---|---|
| wildlife | 37 | 10 categories x 3, plus extras (see below), plus `leopard_painting`, `squirrel_photo` |
| nature | 10 | forest, river, mountain, waterfall, prairie: 1 photo + 1 painting each |
| botanical | 12 | flowers, leaves, trees, branches: photo, botanical illustration, flat illustration |
| artwork | 12 | 3 ink, 3 woodcut, 3 vintage, 3 illustration |

By medium: photo 24, vintage_print 14, painting 10, generated 17 (24 %), ink 3, woodcut 3.

Extras beyond the 64: `deer_photo_2`, `bear_photo_2`, `owl_photo_2`, `heron_photo_2` (pose and clutter cases), `deer_painting` (second deer painting, Landseer stag), `leopard_painting`, `squirrel_photo`.
The wildlife flat slot: `heron_flat`, `fox_flat` (phase 3) plus eight generated flats (deer, elk, moose, wolf, bear, owl, eagle, hawk). Wildlife painting-or-print slot is filled by Met tobacco cards (`*_vintage`), including Audubon's red-shouldered hawk.

## Sources and licences
- **Photos, iNaturalist**: HF `haideraltahan/wds_inaturalist`, test split. Observer photos; per-image CC licence not carried in the dataset; species not recorded (the dataset's class names do not match its indices, so classes were identified by CLIP zero-shot plus eyeballing). Treat as research use.
- **Photos, Animal-90**: HF `lucabaggi/animal-wildlife` (Kaggle Animal Image Dataset 90). Web-scraped, licence unknown: research use only.
- **Photos, Unsplash**: HF `Tzechung/landscapephotos`; Unsplash licence (nature photos, poppies).
- **Paintings, prints, ink, woodcuts**: Metropolitan Museum Open Access via HF `metmuseum/openaccess`, CC0. Object ID is in each manifest `source`.
- **Generated** (17): sd-turbo, 4 steps, guidance 0, 512x512 upscaled 2x to 1024, CPU. Prompt and seed are in each manifest `source`. Two (`heron_flat`, `fox_flat`) are phase 3 references. Generated pictures have no copyright claim made by us.
- `leopard_painting`, `squirrel_photo` come from phase 3 (provenance as recorded there).

## Deliberately hard (manifest `notes` start with HARD or say why)
- `deer_photo_2`: two bucks facing each other, scrub matching their coat.
- `moose_photo`: dark animal in a busy pine forest, legs hidden.
- `bear_photo_2`: frontal, foreshortened bear.
- `owl_photo_2`: frontal long-eared owl camouflaged against twigs.
- `heron_photo_2`: flying heron with a wing against a bare tree.
- Low-contrast tobacco cards: `wolf_vintage` (pale on pale), `bear_vintage` (dark on dark), `heron_vintage` (wide form in a diamond frame).
- `leopard_painting`, `squirrel_photo`: busy scenes with a small subject.
- No-subject, low-contrast scenes: `river_photo`, `mountain_photo`, `prairie_photo`, `*_painting` nature, `forest_painting` (almost all texture).
- Faint or sparse ink and extreme formats: `ink_heron`, `ink_plum`, `ink_landscape` (432x1196 scroll), `woodcut_heron`, `woodcut_wren` (very tall narrow).
- Dense patterned art: `illus_owl_nouveau`, `branches_flat`, `woodcut_wave`.
- `trees_photo`: grey conifer in fog.

## Weak spots (be honest about these)
- No real flat illustrations of wildlife were found; all except the two phase 3 flats are sd-turbo. They carry artefacts: speckled or tiled backgrounds on several, `wolf_flat` is head only, `hawk_flat` has a second plant motif, `branches_flat` fills the whole frame like wallpaper (subject box is the whole picture).
- `illustration` in artwork is entirely generated.
- Real-photo resolution is limited: iNat webp was at most 800 px, so those sit at 1200 px after upscaling; the Met cards about 1150 px. Only the Animal-90, Unsplash and phase 3 pictures are native-resolution.
- Vintage tobacco cards carry printed captions or brand text inside the frame (e.g. "WOLF", "ALLEN & GINTER"), which a pipeline may pick up as subject.
- Moose and wolf photos: no good iNat wolf was found, so the wolf photo is from Animal-90.
- Nature paintings are one Met work each, not a range of styles. No `back` pose anywhere. Several `habitat` values are judged from the picture, not recorded by the source.
- Photo and painting attributes (`pose`, `subject_frac`, `contrast`, ...) are judged by eye, not measured.
