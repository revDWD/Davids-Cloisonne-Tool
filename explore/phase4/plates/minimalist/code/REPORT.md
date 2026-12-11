# Automatic Minimalist composer (phase 4)

`auto.py <id> [--force]` makes one plate; `run_all.sh [--force] [ids]` runs every manifest id with `subjects/<id>/minimalist.json` (two workers; skips plates whose `plate.json` is `ok`). Modules: `core`, `colour`, `kits`, `motifs`, `search`. Per id: the four brief files plus `_work/`. Numbers are software measurements; nothing is bench-tested.

No id, label or file-name constants. The only lookup is a path fallback: until phase 4 files exist, `leopard_painting` etc. read the phase 3 scene and drawing, with a stand-in manifest entry (`fixtures/phase3_manifest_stand_in.json`; habitat and family judged by me). The seed is a hash of the id.

## Rules
- **Scale and cleaning.** Long side is one of five fractions of the panel (0.50 to 0.82). Close radius 2 % of the long side (2 to 6 mm), open 1 mm. A gap that closing would fill is filled only if its extent is under 9 % of the long side: ragged notches fill, the gap between two legs stays open.
- **Eye** at the scene's eye point, radius 2.2 % of the long side (3 to 5.8 mm): accent iris plus dark pupil if the drawing has a coloured iris, else a dark disc.
- **Marks:** at most two kinds, dark or pale, ranked by area, clipped to the silhouette. Nose, mouth, inner and far ear are dropped. Parts mostly outside the silhouette (antler, horn, tail, wing, crest) are drawn behind it (fixture only).
- **Species pattern:** a drawing with 6 or more pattern curves gets 6 to 12 identical rings at its own positions.
- **Support** from `support.label` and family: branch, log, rock give one straight bar (thickness 10 % of the long side); ground gives a band behind the subject; water, or a wader with no support, gives a two-wire water stripe in front of the legs over sand; flying or habitat sky gives none. The ground line is set by the highest foot so lower feet and tails sink into it. Rock is treated as a bar.
- **Disc** is a candidate only if the scene has a light (sun, glow, moon) or the habitat is savanna, prairie, mountain, sky or snow. It carries a prior against it (0.15 with a scene light, 0.35 habitat only), may not overlap the head, and is penalised when barely nicked or mostly hidden.
- **Motif by habitat:** forest conifer, wetland reeds, river pebbles, mountain ridge, prairie tuft, savanna acacia, garden leaf pair, sky cloud bar, snow drift. Ground-based motifs sit on a band (never on a bar plate), repeat as a family of 2 or 3 heights, and must stay 80 % visible. The search decides; only the heron got one.
- **Colour:** slots (field, subject, dark, accent, band, water, light, white) come from the scene palette: subject from the main colour, field from the sky setting, dark from the support colour, band from ground, accent from the eye or accent colour boosted (or subject hue plus 150 degrees). **L\* contrast is computed** on touching cells with a boundary of 5 mm or more: 25 for subject or dark against anything, 18 for the accent, 12 ambient (8 disc on field, 6 for white marks). The lowest-priority slot of a failing pair moves to the nearest legal L\*. All pairs are in `plate.json`.

## The search
110 random layouts, then the best 6 jittered 8 times each (1.4 to 2 s). Each is painted at 2.5 px/mm and scored: contrast (weight 3), subject share 10 to 40 %, largest cell 30 to 82 %, cells 8 to 30 (stand-in for wires), 3 to 6 colours, lead room at least 1.5 times behind, disc and motif priors, palette drift. The top three go to the real harness in turn; the first with 8 to 30 real wires and 3 to 6 colours is rendered. Hard flags: a foot more than 2.5 mm above its support, a subject resting on one point, head or eye cut, more than 1.5 % of the silhouette outside the panel, disc over the head. Scores and the best five are logged in `plate.json`.

## Plants and landscapes (to the contract; fixtures only)
- **Plant:** curves keep their order; role by kind (petal, leaf, stem, accent for centre, berry, fruit); open curves become tapered ribbons; shapes under 12 mm² dropped; at most 26 shapes. Search: scale 0.60 to 0.90, mirror, rotation for branches, centre or thirds, stem base may bleed 8 % off the bottom, ground band for trees, disc under the same rule. No motif.
- **Landscape:** a square window over the layer stack is searched (zoom, offset, mirror). Layers under 6 % visible area are dropped, at most four bands, slots by depth order, ambient contrast 18, one accent (sun or moon only if the disc rule allows). Wire floor relaxed to 3 (assumed).
- `fixtures/` and `fixtures_out/`: a 5-petal flower, a three-layer landscape with sun, a deer with antlers. Hand-written test inputs, not results; all run end to end.

## Phase 3 versus automatic (`compare.png`)
Measured: leopard 27 wires, 2.3 m, smallest cell 14.7 mm²; squirrel 8 wires, smallest 8.2 (eye highlight); heron 15 wires, 18; fox 10 wires, 5.7 (ear cap). 5 to 6 colours, no short wires, no hard flags, contrast ratio 0.99 to 1.02. Runtime per plate: search 1.4 to 2 s, whole plate 7.5 to 10 s alone, 9 to 14 s with two workers; four plates in 25 s.

**Gained.** Squirrel and heron match phase 3 with no constants, the squirrel arguably calmer (whole tail in frame, no stray moss strip). The fox is acceptable. Contact, frame, disc-on-head and contrast are now computed, and caught real faults during development (a floating paw, a disc touching the head, a tail cut by the frame).

**Lost.**
- **Leopard** is weaker. The field takes the scene's muddy sky (grey-mauve). The pattern is a plain ring row; the antelope band is gone (secondary animals are not in the vocabulary). The branch touches only the hanging leg and the tail tip while the body arches above it. The disc is half behind the forearm. The drawing's bear-like head is unchanged, so it still reads as a bear.
- **Colour liveliness.** Phase 3 picked cream and purple by eye; the rule takes what the scene says, so dull photographs give dull plates. The 25 L\* rule forces the fox's ground dark where phase 3 used hue contrast.
- **Scenery.** One motif per habitat, usually absent. The fox has only a band.

## Known weaknesses
- Whatever the drawing gets wrong is kept: leopard head, fox ear-cap slivers, squirrel hind foot.
- Cells stand in for wires in the search; real wires are checked for the top three only.
- "Feet" are the lowest 6 % of the silhouette. A lying animal on a bar can pass on a tail-tip contact (the leopard does).
- The disc prior, the disc habitat list and the L\* thresholds are judgement or assumed.
- Plant and landscape paths are unproven on real drawings.
- No handling for groups, rock supports or viewer-facing subjects (no lead-room rule).
- Failures: a missing manifest entry, scene or drawing, an unreadable drawing, or `quality: failed` in `meta.json` writes `plate.json` with `status: pipeline_failed` and the reason. Other exceptions are caught the same way. Tested with an unknown id.
