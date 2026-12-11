# RUN_NOTES (minimalist, phase 4). Judged by looking at plate_render.png; wires and cells are harness measurements.
All 71 ids composed (status ok); the composer never crashed. `eagle_vintage` and `heron_photo` fail the L* contrast check (contrast_ok false).

## Landscapes
- forest_photo: 3 broad bands, small cyan sun in corner; clean but plain (4 wires). Works as poster.
- river_photo: pale sky, three green bands, dark near; works, calm.
- mountain_photo: yellow field, blue far band, green, dark; works but far band is blue by rule, not by scene (see patterns).
- waterfall_photo: mauve sky, red slab, cyan ribbon at edge; bold, works, colours odd.
- prairie_photo: grey sky, blue far, green, dark; reads as landscape, bland.
- forest_painting: olive field and cyan vertical stripe at the left edge (sits on the frame); weak composition.
- river_painting: cream, beige hills, green lagoon; works, low contrast but pleasant.
- mountain_painting: tan, blue, green, dark; works, plain.
- waterfall_painting: pale sky, blue crag, cyan ribbon; best landscape, bold.
- prairie_painting: grey mass top, blue, mint; reads as abstract, not prairie.
- ink_landscape: blue and green slab only; subject drawing failed (ramp depth), plate is two flat regions, no moon or pine. empty_unresolved.
- woodcut_wave: busy cyan crests over olive and dark; the most graphic plate, 14 wires, cells tiny (11 mm2 smallest).

## Plants
- flowers_photo: poppy field drawing failed; plate is a stem with leaves and two cyan-ish blobs; messy, 3 mm2 cells.
- flowers_botanical: one bloom plus tufted leaves on a stem; reads as a plant, poster-like; accent now sampled from source.
- flowers_flat: cluster of ovals plus leaves; reads as berries or flowers, fine.
- leaves_photo: one green blob, 1 wire; leaf unreadable.
- leaves_botanical: ragged oak-like spray cut by the frame; works partly, 2 wires only.
- leaves_flat: maple silhouette, strong, but only 2 wires; simple and readable.
- trees_photo: stacked triangles pine plus trunk stub on a band; reads as a tree, works.
- trees_botanical: green blob on a band; reads as a tree crown only.
- trees_flat: crown blobs on trunk stub; recognisable tree, clumsy.
- branches_photo: ragged twig with foliage lump and small blossoms; 3.4 mm2 cells; partly works.
- branches_botanical: oversized discs beside a twig; broken subject, motif_pasted_on look.
- branches_flat: green slab with three blossom rings; wallpaper source, 49 wires, 3.9 mm2 cells.
- ink_plum: trunk ribbon plus a blossom cluster floating away from it; anatomy broken.
- vintage_sunflower: disc of ovals on a stem with ragged leaves; reads as sunflower, best botanical.

## Animals
- deer_photo, elk_photo, deer_flat, moose_flat, fox_flat, owl_flat, owl_photo, bear_flat, hawk_flat: clean silhouette, eye, ground or bar; work (flat and clear photos).
- deer_photo_2, deer_vintage, deer_painting, elk_vintage: antlers or heads without bodies; elk_vintage is an antler on a lake band; readable only as cropped parts.
- moose_photo, moose_vintage, moose_flat: moose_vintage reads as deer/moose; moose_photo has a hole and weak legs.
- fox_photo: bean body with a white hole (a rule-made gap); fox_vintage, wolf_vintage: broken shapes.
- wolf_photo, wolf_flat: lumpy blobs; wolf_flat reads as a bat or hill.
- bear_photo, bear_vintage, illus_bear_river: bear shapes read well; bear_photo_2 is an egg.
- owl_photo_2, owl_vintage, illus_owl_nouveau: blocks; owl_photo_2 reads as cat or owl.
- eagle_photo, eagle_flat, heron_photo_2: flyers with a cloud bar and disc; read as birds; eagle_flat clumsy.
- hawk_photo, hawk_vintage, eagle_vintage, vintage_goshawk, vintage_cardinal: eagle_vintage works; the others have fused or doubled shapes.
- heron_photo, heron_vintage, woodcut_heron, ink_heron, heron_flat: water stripe plus sand; heron_flat is the only convincing wader; heron_vintage a blob.
- woodcut_wren: sleek wedge on a bar; readable but anatomy odd.
- illus_songbird_midcentury: whale-like body, not a bird.
- squirrel_photo, leopard_painting: the phase 3 references; squirrel clean, leopard weak (head and spots).

## Patterns (observations)
- Quality follows subject drawing quality almost exactly: every `good` subject made a clean plate; the composer adds nothing to a bad silhouette.
- Landscapes are the most robust kind: 12 of 12 produce a readable poster; photos and paintings alike. Failure only when depth is meaningless (ink_landscape).
- Plants: flat and botanical drawings with a clear single form work (maple, sunflower, pine); multi-element sprays and wallpaper fail.
- Animals: front-facing or side-on silhouettes of large mammals read; flat and photo mediums beat vintage prints and illustrations (vintage drawings come out fused).
- Birds: perched birds on a diagonal bar always look intended; waders mostly fail on shape not composition.
- The accent colour is the weak rule: with no scene accent it uses the complement of the subject, so many plates carry a cyan; landscapes colour the far band blue regardless of the scene (assumed style choice, not changed).
- Eyes on subjects with misplaced eye clicks (wolf_flat, bear_photo_2) become a dot on a blob.
