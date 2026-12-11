# Composition grammars for Minimalist, Japanese-inspired and Art Nouveau (300 x 300 mm panel)

Purpose: define each style as a rule set a program applies to a parsed scene, not as a filter. Coordinates are percent of the panel side (P = 300 mm), origin top-left, x right, y down.

Evidence labels used on rules:
- **[DCT]** the existing DCT research or gallery in `docs/` (file named where useful).
- **[artist]** the leopard or squirrel artist reports (`dct_fail_*_artist.md`, `DCT_FAILURE_ANALYSIS.md`); these are estimates by a reasoning author, nothing built.
- **[web: URL]** documented in a source I found this session. The searches returned summaries only; I could not fetch full pages, so web citations support the general claim and no more.
- **[inf]** my inference from the above or from general design knowledge. Every numeric threshold below that has no other label is [inf] and is a starting value to tune on the bench, not a measured limit.

Nothing here is bench-tested. Wire counts and hours are estimates carried from the DCT reports.

---

## 0. Shared input and shared rules

### 0.1 Scene model the grammar consumes [inf]

The program needs these fields, produced by a maker click, a segmenter or a VLM. The owner's finding is that the tool must make design decisions (`DCT_FAILURE_ANALYSIS.md` section 3), so these fields are the decisions' input.

| Field | Meaning |
|---|---|
| `subject` | Hero mask, bbox, centroid, silhouette, `gaze` (L, R, up, down, front) |
| `identity_marks` | Up to 4 features that make the species legible (eye, ear tufts, beak, spots, tail) with positions |
| `support` | Branch, log, rock or ground the subject rests on, as a centreline curve plus thickness |
| `secondary[]` | Other animals, ranked by importance |
| `setting[]` | Trees, reeds, foliage, water, hills, ranked |
| `light` | Sun, moon or glow position and whether it is behind the subject |
| `horizon` | y position or none |
| `rank` | Importance 1..N over all elements. Subject is always 1. Maker may promote one other element ("the antelope matter"). |
| `palette_src` | 3 to 6 dominant source hues by role (subject, support, sky, ground, accent) |

### 0.2 Shared constraints (apply to all three) [DCT unless noted]

- Style comes from composition, not filters (gallery finding 1, round-2 finding). Differences must be in what is kept, where it sits and what is invented.
- Subject outline quality limits everything (gallery finding 3). Every style takes the same cleaned subject outline: tips smoothed, interior lines only where they follow a real feature, missing parts (ear, muzzle) repaired or flagged.
- Subject versus field contrast: lightness difference between the subject's main colour and the adjacent field must be at least 25 L* points (CIELAB), or the pair is rejected and re-assigned. Rule exists because the Nouveau halo plate failed (gallery finding 5). The 25 figure is [inf].
- Smallest cell: 20 mm² for Minimalist, 6 mm² for Japanese, 4 mm² for Nouveau (gallery measured minima 22.4, 6.0 to 17.9, 3.8 to 6.7). Eye cells are the exception and may be 3 mm across [artist, squirrel].
- Texture is designed, not extracted: a generator places a rule-bounded pattern layer; it never traces the photo's texture [artist, leopard section 5].
- Depth and blur become hierarchy by cell size and value, not rendered [artist, squirrel section 5].

### 0.3 Differentiation test between the three on one source [inf, from gallery]

Compute from each output: `subject_scale` (subject bbox long side / P), `subject_cx` (distance of centroid from centre, % of P), `empty_frac` (area of cells whose wire neighbours are all far-away, or largest cell area / P²), `wire_count`, `symmetry` (mirror overlap score about the best vertical axis, 0 to 1), `added_area_frac` (area occupied by invented elements). The three outputs must satisfy, pairwise:

| Metric | Minimalist | Japanese | Nouveau |
|---|---|---|---|
| wire_count | 8 to 30 | 30 to 90 | 90 to 250 |
| largest cell / P² | 0.35 to 0.80 | 0.30 to 0.55 | 0.05 to 0.25 |
| subject centroid offset from centre | 0 to 12 % (either low-centre or one-third) | 20 to 38 % | 0 to 8 % |
| symmetry score | 0.0 to 0.5 | 0.0 to 0.35 | 0.55 to 1.0 (frame + halo) |
| invented area | 0 to 25 % | 8 to 30 % | 30 to 60 % |

If two outputs violate separation on three or more rows, regenerate the weaker one with its signature move forced (section 8). Gallery data support these ranges: wires 2 to 7 (M), 23 to 128 (J), 99 to 286 (N) [DCT_GALLERY].

---

## 1. MINIMALIST

Governing idea: count the wings, not the feathers. Keep the recognisable core, delete rather than simplify the rest, and let flat field and negative space do the work [web: https://www.audubon.org/magazine/counting-wings; https://en.wikipedia.org/wiki/Charley_Harper]. Harper kept the picture plane flat and used it as a design element [web: nps.gov/people/charley-harper.htm, search summary]. Two sub-modes exist in the research: Harper-like geometric shapes (many short closed shapes) and silhouette-and-field (few long lines) [DCT, dct_style_minimalist 1.2]. **This grammar implements the second as the default** because the geometric-shapes candidate failed in the prototype for lack of semantic parts and the silhouette plates were the gallery's clearest [DCT: M1 first choice of both judges].

### 1.1 Element budget

| Role | Rule |
|---|---|
| Subject | Always kept. Silhouette plus at most 2 interior features: the eye (always) and one identity mark (ear tuft, beak line, tail split) |
| Support | Kept if it touches the subject. Reduced to 1 cell (2 if it carries a moss or lit strip). Never textured |
| Secondary subjects | Keep only if rank <= 2 and the maker promoted them. Then reduce to a group of at most 5 identical-treatment silhouettes in one dark band (leopard antelope) or one mark. Otherwise delete |
| Setting | Max 1 element. Priority: horizon line > one trunk > one sprig. Foliage, trees, hills, grass: delete |
| Light | Optional: one disc (see 1.4) |
| Horizon | Max 1 wire. Placed at 62 to 78 % y (low) or 22 to 32 % y (high) [DCT: M3 low horizon, M4 high horizon] |
| Hard cap | Subject + support + at most 2 other elements. Total distinct "things" <= 4, plus ground. Cells total 8 to 25 |

If scene has no horizon and no meaningful support, output subject on one field (the gallery's M1: 2 wires) [DCT].

### 1.2 Placement and cropping

- Subject long side: 45 to 75 % of P if it is the only element (M1 mode); 30 to 50 % if a horizon band is present (M3, M4 mode) [inf, from gallery plates].
- Placement presets, chosen by gaze and shape:
  - **Low-centre**: centroid x 40 to 60 %, y 55 to 70 %, for stable, grounded poses.
  - **Third**: centroid on a third line (x 33 or 67 %, y 33 or 67 %) for diagonal subjects. The subject's gaze points toward the larger remaining space.
  - **Diagonal bar**: for subject + support on a diagonal, axis angle 20 to 35 degrees from horizontal, spanning corner to edge [artist: squirrel and leopard Minimalist both use one diagonal].
- Cropping: the frame may clip the support (log, branch runs off the edge) but **not the subject's head or identity marks**. Tail or limb may be clipped by at most 10 % of its length [inf].
- Empty space: largest single field cell 35 to 80 % of the panel. Gallery Minimalist plates had cells of 500 to 800 cm² on a 900 cm² panel (55 to 89 %) [DCT]; target 55 to 85 % when only subject plus one band is used.
- Gaze: leave at least 1.5 times as much empty width in front of the gaze as behind [inf; standard lead-room practice].

### 1.3 Line character

- Vocabulary: geometric arcs, near-straight runs and the subject's own contour reduced to 8 to 14 long arcs [DCT: artist B, 12 arcs]. Few corners; where a corner exists keep it crisp (sharp folds are easy per D30 / AGENTS).
- Subject outline: 8 to 16 curve segments total. Tolerance 1.5 to 3 mm simplification at 300 mm [inf from DCT 0.3 to 3 mm knob].
- Interior line budget: at most 3 interior wires on the subject (eye ring, one belly or wing split, one identity line). Rosettes/spots: none, or one flat patch of 5 to 12 large identical shapes only if the species is unreadable without them (leopard; see 1.5).
- Continuity: every wire is long (median length >= 60 mm); no wire shorter than 15 mm except the eye [inf]. Prefer the horizon spliced into the subject outline as one path where they meet (one-line variant) [DCT candidate C, not built].
- Support: one smooth swell or straight bar, two parallel long edges, no knots or grain. Optional single concentric ring pair for a cut log end [artist, squirrel].

### 1.4 Additions

| Addition | When | Parameters |
|---|---|---|
| Sun/moon disc | Only if `light` exists in source or the subject is dark on a pale field and needs a value anchor | Diameter 18 to 30 % of P, centre offset from subject head by 0 to 0.5 head widths, drawn as one closed wire, no rays or rings |
| Horizon band | If the source has a horizon or ground | One wire, 1 cell below it. Gallery M3 |
| Ground band | If subject is standing on ground and no support exists | 8 to 20 % of panel height, one colour, flat top edge |
| Mist, waves, halo, borders, frames | Never | Ornament is the failure mode (a minimalist piece must "do something clever", not merely be sparse [web: creativebloq.com negative-space animals, search summary]) |

### 1.5 Texture

Delete. Spots, fur, feathers, bark, moss, grass produce no wire. Exceptions with a hard cap:
- Species-defining pattern (leopard, zebra, giraffe): one flat tone change on the body, or at most 12 large identical shapes of 10 to 14 mm in two rows following the body [artist: leopard Minimalist "12 to 15 large flat rosettes or none"].
- Moss or lit strip along a support: one strip cell, one colour [artist, squirrel].

### 1.6 Colour

- 3 to 6 colours total [inf; Harper-style limited palette is a design-blog rule of thumb: web madegooddesigns.com/?p=110415 summary]. Pure silhouette mode: 2 to 3.
- Value structure: three tiers. Field (largest area) mid or dark, subject clearly lighter or clearly darker by >= 25 L*, one small accent.
- Accent rule: exactly one saturated accent (the eye, a berry, a sun disc), under 3 % of area [DCT: "emphasis by isolation", dct_style_minimalist 1.1 item 6].
- Ground: one flat colour, no gradient bands, no graded sand. Source sky and ground colours merge into the single field colour; the field takes the source's dominant hue, darkened or lightened to meet the contrast rule.
- Role map: subject = source subject hue (saturated); support = darker, desaturated version of its hue; field = source's dominant background hue; accent = source's rarest saturated hue.

### 1.7 Background and depth

Depth is omitted. At most one horizon and two tones. No bands for atmosphere. The one allowed depth cue is overlap (subject over disc or band).

### 1.8 Recognisability test

"That is the Minimalist one" if: (a) at arm's length you can name at most 4 things; (b) the largest cell is more than 55 % of the panel; (c) no pattern or ornament; (d) wires are few and long. Differs from Japanese by: nothing is cropped off-centre for tension, no seasonal or decorative extras, no mist or secondary sprig. Differs from Nouveau by: no frame, no symmetry, no curl.

### 1.9 Failure modes

- Pale wedge between legs reads as error (M2) [DCT]: close or fill enclosed gaps narrower than 12 mm, or draw legs as part of the silhouette.
- Small subject plus horizontal band looks like Japanese J3b (M4/J3b were the closest pair) [DCT]: enforce subject >= 30 % of P and centroid within the Minimalist offsets; no empty top corner with an off-centre subject.
- Over-omission: the subject loses its identifying marks (heron lost crown, read as duck) [DCT]. Rule: keep all `identity_marks` before keeping any setting.
- Sparse but unclever: if the result has only one cell besides the subject and no strong placement, add the disc or horizon [inf].
- Cell below 20 mm² except eye: merge into neighbour.

---

## 2. JAPANESE-INSPIRED

Governing idea: composition by tension and omission. Asymmetry is deliberate because symmetry was considered less exciting [web: madegooddesigns.com/?p=106749, search summary]. Empty space (ma) is an interval with presence, not a leftover [web: https://en.wikipedia.org/wiki/Ma_(negative_space); mutualart.com Negative Space in Ukiyo-e, summaries]. Close cropping plus open fields supports mood [web: same MutualArt piece]. Kamon are compact, circle-bound, symmetric emblems; use them as inspiration for a generator, never copy real crests [DCT, dct_style_japanese 1.1]. I could not retrieve a documented kachō-ga composition source; kachō-ga rules below are [inf] plus [DCT]. Avoid stock devices (red sun, torii, wave-over-Fuji) unless the maker supplies them [DCT respect note].

The gallery's J3a (subject off centre, moon, reeds, water lines; 36 wires, 4.57 m) is the owner-selected plate (DCT15) and the template for this grammar.

### 2.1 Element budget

| Role | Rule |
|---|---|
| Subject | Kept whole, simplified to a single bold contour plus 2 to 6 interior key lines (eye, wing or flank sweep, one fur or feather curve) |
| Support | Kept, drawn as one calligraphic stroke (two long parallel contours) or cropped by the frame; bark as 2 to 4 brush-like accent wires at most |
| Secondary subjects | Kept as 1 to 3 tiny figures, far from the subject (the gap carries tension) [artist: three antelope low-left]. If rank > 3 delete |
| Setting | Up to 3 kinds. One **sprig** (5 to 8 leaves, enters from an edge, cropped), one **band family** (mist or water), one **light disc**. Everything else deleted |
| Light | Always rendered as a disc (sun or moon) if the scene has any sky and the sky area is > 20 % of panel; else omit |
| Horizon | Dissolved: replaced by 2 to 4 mist or water bands, never a hard single horizon line |
| Caps | Wires 30 to 90, "things" (distinct figurative items) <= 6, cells 25 to 60 |

Seasonal rule [inf]: pick the sprig species from the setting (bilberry, plum, pine, reed, grass); add 1 or 2 falling leaves or petals only when the sprig is deciduous. Never add a season the scene contradicts.

### 2.2 Placement and cropping

- Subject long side: 25 to 45 % of P (small and specific) [inf; gallery J3a, J3b; artist squirrel "small, vivid"].
- Centroid: one of four off-centre anchors: (30, 62), (70, 62), (30, 70), (68, 38) in % of P, ±4 %. Rule: place so the centroid is 20 to 38 % of P from the centre and the subject sits in the lower half unless it is flying or climbing downward [inf].
- Empty space: 35 to 55 % of the panel is plain field. At least one quadrant (25 % of panel) must contain no wire except at most 2 mist wires [artist leopard: lower left empty; squirrel: upper right empty].
- Cropping: the frame crops the **support and the sprig** (bleed off the edge by 5 to 25 % of their length). The subject itself is not cropped, except a tail tip or wing tip by <= 8 % [inf].
- Gaze: the subject faces into the larger empty region, or toward the light disc, never out of the panel. Gap between subject and the nearest secondary figure >= 25 % of P [inf].
- Flip rule: if the source gaze conflicts with the anchor, mirror the whole composition (not the subject alone) to satisfy it. Mirroring is allowed for animals except when marks are asymmetric and identifying (flag to maker).

### 2.3 Line character

- Vocabulary: long tapered calligraphic curves with gentle, single-direction curvature; few inflections; scalloped edges only in mist and cloud bands. Corners: few, crisp when present.
- Subject outline: 10 to 24 curve segments, chains of 80 mm or more where possible [inf].
- Interior line budget: 2 to 6 wires, each a long sweep following form (flank, tail flow), not a texture.
- Line continuity: wires tangent-continuous through junctions; each ends on another wire or the frame edge, with no free ends in generated elements (gallery J3a left 2 loose ends and J2w 3: target 0 by closing ends) [DCT].
- Support: single stroke, calligraphic; top and underside contour as two parallel curves converging at the cropped end; thickness may taper toward the free end.
- Reeds/stems: use a clustered, base-anchored generator, not edge picking: groups of 3 to 5 stems, growing from a common base, taper and lean in one direction, heights varied by 30 %, spaced with rhythm 1 : 2 : 1 [DCT: edge-picked reeds failed as random slashes, section 9.5].

### 2.4 Additions

| Addition | When | Parameters |
|---|---|---|
| Sun or moon disc | If sky area > 20 % or if the subject looks toward upper space | Diameter 18 to 28 % of P (54 to 84 mm); the artist reports used 60 to 80 mm [artist]. Centre at least 0.6 of its radius away from the subject centroid; may be partly overlapped by the subject's head, ear or tail tip (overlap 0 to 35 % of disc area). Plain ring or disc, no rays, no segments [DCT: charter] |
| Mist bands | If the scene has haze, water, ground horizon or sky | 2 to 4 horizontal bands, each 3 to 8 % of P high, ends tapering or scalloped, broken by trunks or stems. Placed in the lower 40 % or across the middle gap |
| Water lines | If the ground under the subject is water | 3 to 6 long horizontal wires with a gentle wave, spacing increasing downward 1 : 1.3 : 1.6 |
| Grass lines | If the ground under the subject is land (fox on grass) | Replace water lines with 5 to 9 short lean-over curves. Fixes the gallery miss (water under a fox) [DCT finding 4] |
| Wave band (seigaiha) | Only on "dense" variant, subject standing at water edge | Radius R >= 14 mm, 1 ring, band height <= 20 % of P: about 400 wires full field vs 3,600 at R = 7 [DCT 9.7 calc]. Default off |
| Crest ring (mon) | Only for the emblem variant | Single plain ring, diameter 55 to 75 % of P, subject inside; symmetry allowed here |
| Sprig | If setting has any foliage | 5 to 8 leaves, 1 stem, 2 or 3 berries or blossoms optional; length 25 to 40 % of P; enters at a top corner |
| Frame, border | Never | |

### 2.5 Texture

Pattern is stylised, regular, calm, never extracted. Spots: rendered as repeated circle-in-circle or ring motifs in a calm, regular rhythm, 40 to 50 total for a leopard-class animal [artist leopard section 7]; for fur, one inner curve per major mass; for feathers, 3 to 5 grouped sweep lines; bark: 2 to 4 wavering parallel wires; moss: dense dark cell with at most 3 pale dots; grass: lines as above. Pattern is concentrated in one zone (haunch, wing), the rest of the subject stays plain (Rimpa-like decoration, recalled [DCT]).

### 2.6 Colour

- 5 to 8 colours [inf; J3a-class plates].
- Value: pale or mid-pale ground (cream, warm grey, pale gold) with a dark support and a mid-dark subject, OR a dark ground (black, deep indigo) for the yusen variant [DCT: black grounds recalled].
- Accent: exactly one saturated note, the subject or the disc (persimmon, vermilion, gold), and one tiny second accent (eye or berries).
- Ground: mostly flat; the sky may use up to 3 stepped bands in adjacent shades separated by a low-key wire (graded sand is not tested; band stepping is the safe form [DCT 5]).
- Mapping: sky -> pale ground hue; light disc -> pale gold or white or persimmon; support -> near-black brown or charcoal; subject -> source hue, pushed toward the most saturated; mist -> faint tint of sky (lavender at dusk, grey-green by day).

### 2.7 Background and depth

Depth by layered horizontal bands and overlap: mist band over the lower trunk, disc behind subject, secondary figures small and far. No hard horizon. Upper 40 to 55 % of panel is a single plain field.

### 2.8 Recognisability test

"That is the Japanese one" if: (a) the subject is small-to-medium and not centred; (b) a large deliberately empty region exists and the gaze points into it; (c) a disc and mist bands are present; (d) a cropped sprig or support enters from an edge; (e) lines are long and calm. Versus Minimalist: it has invented atmosphere (disc plus mist plus sprig) and tension from off-centre placement, not just reduction; wire count at least 2 to 3 times. Versus Nouveau: no frame, no symmetry, no ornament border, no whiplash S.

### 2.9 Failure modes

- Centred subject: Japanese reads as Minimalist. Hard reject if centroid within 15 % of centre [DCT: gallery finding 1; inf].
- Sparse and unresolved (J3b, 23 wires, small subject and mist) [DCT]: enforce the minimum 30 wires and at least the disc plus one band.
- Over-omission to a single tree (svg J3 had 2 cells) [DCT 9.5]: keep a hero plus one supporting element (disc or secondary).
- Cramped bird in crest ring (J4a) [DCT]: ring diameter at least 1.6 times subject long side.
- Reed slashes, stamped wave blob [DCT]: use the generator above; clip bands to a maker-confirmed or rule-based region with a tapered end, never a jagged mask.
- Stock devices (red sun with rays, torii) [DCT]: disc has no rays; no landmark icons.
- Subject-on-disc low contrast: same 25 L* rule.

---

## 3. ART NOUVEAU

Governing idea: the panel is a designed object: the subject is framed, haloed and bound into ornament. Evidence: Mucha's lettering and images sit in bands, tablets and arches that belong to the frame [web: https://madegooddesigns.com/alphonse-mucha/, search summary]; his *Documents décoratifs* (1902, 72 plates) is a design handbook of borders, panels and repeating plant forms [web: V&A and Cleveland Museum records via search summary; clevelandart.org/print/art/1969.239]; Grasset taught turning plant forms into ornament [DCT, dct_style_nouveau 1, citing publicdomainreview.org summary]; whiplash line, thick-thin contour, halo and arch frame are canonical [DCT, recalled]. The halo/nimbus detail per plate could not be confirmed from the search; those rules are [inf] on the DCT Mucha description.

### 3.1 Element budget

| Role | Rule |
|---|---|
| Subject | Kept whole as one bold shape; contour drawn as a swelling band (thick-thin) on at least 60 % of its length; interior: 6 to 20 flowing lines (fur, feather, mane following form) |
| Support | Promoted to a structural element: it becomes the frame's lower or side arm, or a whiplash S that ends in spirals [artist: leopard and squirrel Nouveau] |
| Secondary subjects | Rank <= 6 survive as a **frieze**: up to 5, evenly spaced, identical size and facing, in a border strip 8 to 12 % of P high; rank > 6 deleted |
| Setting | Foliage kept as **ornament**: 12 to 20 leaves with vein wire, in garlands at the upper corners or along the arch; trees become flattened umbrella ornaments or are deleted. Max 3 motif species (leaf, berry or flower, insect) |
| Light | A halo disc behind the head or the whole subject (always, when subject is a single animal) |
| Horizon | Dissolved into frame; optionally one ground band at the bottom |
| Caps | Wires 90 to 250 (simple variant 90 to 120, full 150 to 250) [artist]; cells 100 to 220; at most 8 distinct motif types |

### 3.2 Placement and cropping

- Frame: choose by subject aspect ratio. Arch (round-top) if subject is vertical or compact; rounded rectangle if horizontal; oval for small, rounded subjects [inf]. Frame inner opening spans x 12 to 88 %, y 6 to 94 % for the arch (gallery poster arch was best-composed [DCT]). Border zone 8 to 12 % of P on each side.
- Subject long side: 45 to 65 % of P. Centroid within 8 % of the axis x = 50 %, y 42 to 58 %. Symmetry axis vertical at x = 50 %; frame, halo and garlands are symmetric by construction; the subject is not mirrored unless it is symmetric (front view) [DCT: "never silently mirror the artist's drawing"].
- Cropping: the subject is never cropped by the panel edge. The frame overlaps the subject by at most the support or one tail curl (an element breaking the frame is an Art Nouveau move: allowed for at most 1 element, overlap up to 8 % of P) [inf].
- Empty space: largest cell 5 to 20 % of P²; the field behind the subject is patterned or filled with ornament, not empty.
- Gaze: toward the viewer or along the frame's curve, toward the opening of the S; the halo is centred on the head (offset <= 0.3 head widths).

### 3.3 Line character

- Vocabulary: whiplash (curvature changing smoothly, S-curves with one inflection), spirals at free ends, tapered leaf outlines; few straight runs; few corners [DCT section 2 ops 5 and 6].
- Subject outline: 20 to 40 segments joined into chains; tangent continuity at every through-junction (flow fit) [DCT op 5].
- Interior line budget: 6 to 20 flowing lines per subject, each long (>= 30 mm) and following form; spots/rosettes are patterned (3.5).
- Continuity rules: every wire ends on another wire (Tiffany "lines end on lines" [DCT]) except deliberate spiral ends, which curl at a radius >= 4 mm; free tendrils must connect two motifs (tangentially), not curl into empty space [DCT 7.6 item 5].
- Support: the branch as a whiplash S, 2 or 3 parallel flowing wires following the swell, ending in a 1.25 to 2 turn spiral; total sweep spans 60 to 90 % of P.
- Weight: thick-thin contour via band cells (two wires with a dark strip between) on the subject outline and frame; width profile 1.6 mm to 4 mm [DCT 2.1: band cells survived the engine at 1.6 mm, not bench-tested]. Offer on selected edges only: wire doubles where used.

### 3.4 Additions

| Addition | When | Parameters |
|---|---|---|
| Halo (nimbus) | Always for single-animal subjects | Disc, diameter 1.3 to 1.8 times subject head width for head-halo, or 60 to 80 % of P for a whole-body sun; centre on head; outer double wire; optional second concentric ring or a ring of 8 to 16 petals/arcs. Colour at least 25 L* from the subject's adjacent colour and at least 15 from the field [gallery finding 5 plus inf] |
| Arch/rounded frame | Always | Outer and inner wire, gap 8 to 12 mm, optional fill band; keystone or corner motif at top |
| Border motif | Always, if setting has a plant | Repeat unit of leaf and berry, 12 to 20 units around, unit length 25 to 40 mm; corners get a cluster; follows [artist squirrel border 15 to 20 mm band] |
| Background pattern | If any cell would exceed 25 % of P² | Radial lines, scale arcs, or sparse leaf repeat in the largest cell; stored seed [DCT op 11] |
| Frieze | If secondary subjects rank <= 6 | Bottom strip, see budget |
| Tendrils | Always, 4 to 10 | Connect corners to frame arms and the support spiral to nearest chain |
| Mist/waves/sun with rays | Never | Belongs to other styles |

### 3.5 Texture

Flat decorative pattern, regular and ordered. Spots: oval rosettes in rows following the body, 60 to 90 for a leopard-class animal, each >= 5 mm [artist leopard section 8]. Fur: flowing parallel lines following form, never ticks. Feathers: scale or leaf-vein repeat in the wing, 2 to 3 rows. Bark: omitted, replaced by 2 or 3 long parallel swell lines. Moss: scalloped band along the support. Grass: omitted, or stylised as a tall repeated blade border.

### 3.6 Colour

- 6 to 10 colours, jewel tones, slightly muted [artist squirrel/leopard].
- Value: dark frame and ground edges (deep teal, bottle green, aubergine) with a light halo in the centre; subject mid-to-dark with a light accent or cream; contour dark.
- Accent: gold or cream on the contour, halo ring and berries; max 3 accent hues.
- Ground: flat in the field, a lighter tint inside the halo; no gradient; may use 2 bands for sky behind the arch.
- Mapping: source sky -> halo and upper field (amber or pale ochre); source foliage -> teal/olive pair for frame and leaves; subject hue kept; contour -> darkest colour of the palette.
- Required checks: halo vs subject >= 25 L*; purple contour must not read as drop shadow: keep contour centred on the edge (offset 0) [gallery finding 5].

### 3.7 Background and depth

Flat, patterned, layered by frame: outermost border, frame arch, halo, subject. Depth by overlap only. No atmospheric bands.

### 3.8 Recognisability test

"That is the Art Nouveau one" if: (a) a frame is present (arch or oval); (b) the subject has a halo; (c) the support or stems end in spirals and there is a leaf border or garland; (d) the composition is near-symmetric about the vertical axis; (e) contours swell and thin. Versus Minimalist: dense, framed, patterned, no big empty cell. Versus Japanese: centred, symmetric, ornamental, no off-centre tension; halo is a disc with a double wire but is surrounded by pattern, where the Japanese disc stands in empty space.

### 3.9 Failure modes

- Pale halo behind pale subject (cream bird on yellow sun, ranked last) [DCT gallery]: contrast rule in 3.6.
- Stripes competing with the subject (vein leaf plate) [DCT]: ornament total area behind the subject limited, ornament lightness range within 10 L* of its field, subject has the maximum local contrast.
- Frame overwhelms the subject (organic frame: 286 wires, 26 loose ends) [DCT]: cap wires at 250; loose ends must be 0; subject occupies at least 45 % of P.
- Tendrils that curl into empty space (variation of source, not a new interpretation) [DCT 7.3]: tendrils must connect.
- Veins on branches (not leaves) [DCT 7.4]: only on cells labelled leaf.
- Tiny cells: berries and leaf tips below 4 mm: merge or enlarge.
- Mirrored garlands that mirror wrong marks on the subject: mirror only frame and garlands.

---

## 4. If-then selection rules shared by the three [inf]

1. If subject is the only rank-1 element and `secondary` is empty: Minimalist uses subject-on-field (M1); Japanese adds disc plus sprig; Nouveau adds halo plus frame plus border.
2. If the maker promotes a secondary group: Minimalist keeps it as one band of silhouettes; Japanese keeps up to 3 small figures far from the subject; Nouveau puts up to 5 in a frieze.
3. If subject has a support: Minimalist = bar or swell; Japanese = calligraphic stroke cropped by the edge; Nouveau = whiplash S that becomes a frame arm.
4. If sky is present: Minimalist = flat or disc; Japanese = pale field with disc and mist; Nouveau = halo plus patterned upper field.
5. If the subject is dark: put the disc/halo behind the head and make it the lightest area. If the subject is pale: darken the ground behind it, not lighten the halo.
6. If the source has a strong diagonal (leopard branch, squirrel log): Minimalist keeps it as the composition; Japanese keeps it but cropped; Nouveau bends it into an S or arch.
7. If subject long side in the source crop is under 25 % of the frame: recompose (enlarge); the tool must never place a 10 % subject in any style [inf; artist: squirrel is 380 x 280 px].

---

## 5. Worked application: (a) the leopard

Scene model (from the artist report): leopard lying on an acacia branch, head turned back toward the viewer's left, hanging hind leg; dusk sky yellow behind it, violet at top and left; paired bare acacias at left, one at right; horizon at about y 70 % of the original; five antelope in a row below; foliage sprays at right. Subject rank 1, branch rank 2, antelope rank 3 (promoted by the maker: predator and prey), sun glow 4, trees 5, leaves 6. Source palette: cream-yellow sky, orange body, near-black brown spots and branch, violet haze, ochre ground.

### (a1) Minimalist leopard

| Element | Placement (% of P) | Size | Colour |
|---|---|---|---|
| Sky field | whole panel above 78 % | 78 % of panel | warm cream-gold |
| Sun disc | centre (36, 36), one closed wire | diameter 26 % | pale gold, lighter than the field by 10 L* |
| Leopard silhouette, head to hanging paw | head at about (36, 38), back runs down-right to haunch at (72, 52), leg hangs to (78, 70) | long side 62 % | burnt orange |
| Branch | one swell from (0, 62) rising to (100, 52), thickness 10 to 14 % | spans 100 % | chocolate brown, underside near-black |
| Ground band with antelope | y 80 to 100 % | 20 % tall; 3 to 5 silhouettes 6 to 8 % tall, grouped under the hanging leg at x 55 to 85 | dark plum-black |
| Eye | (34, 37) | 3 mm cell | pale green accent |
| Spots | optional 8 to 12 flat shapes on flank, 10 to 12 mm | | near-black brown |

Deleted: leaves, all trees, hills, grass, bark, haze. Wires about 12 to 25 [artist]. Subject gaze points left into the larger part of the field, so the lead room on the left is 36 % against 28 % behind.

### (a2) Japanese leopard

| Element | Placement | Size | Colour |
|---|---|---|---|
| Ground field | whole panel | | pale grey-gold |
| Sun disc | centre (28, 30) | diameter 24 % (72 mm) | deep persimmon |
| Leopard + branch | enters from the right edge: head at (42, 34) crossing the disc (overlap about 25 % of disc), body running off to x = 100 at y 40 to 50 | long side about 55 % of P visible | tawny body, charcoal-brown branch, ink-black ring motifs (40 to 50) on haunch only |
| Leaf sprig | from the top-right corner, hanging from (88, 0) to (80, 20) | 22 % tall, 5 to 7 leaves | olive |
| Mist bands | 3 long bands at y 58, 66, 74, 4 to 6 % high each, broken by tree trunks | | faint lavender |
| Trunks | optional: two thin trunks at x 12 and 18, y 40 to 70 | | charcoal, mostly hidden by mist |
| Antelope | 3 silhouettes at (14 to 30, 90) | each 6 % tall | charcoal |

Empty region: the lower left quadrant holds only the mist ends and three antelope. Centroid of the leopard about (62, 40): offset from centre 22 %. Eye accent pale green. Wires about 45 to 80 [artist].

### (a3) Art Nouveau leopard

| Element | Placement | Size | Colour |
|---|---|---|---|
| Arch frame | outer x 6 to 94, y 4 to 96, round top radius 44 % | border 8 % | deep teal, gold inner wire |
| Halo | centred on the head at (46, 36) | diameter 36 % P, double wire, ring of 12 petal arcs | pale cream; leopard must be at least 25 L* darker |
| Leopard | centred in the arch, head at (46, 36), body sweeping to hanging paw at (62, 62) | long side 55 % | burnt sienna with black rosettes (60 to 90, in body-following rows) |
| Branch | whiplash S from left edge (6, 66) under the cat to the right, ending in a double spiral at (86, 58) | spans 80 % | ochre and brown, 3 parallel wires |
| Garlands | from the upper corners down both arches | 16 leaves total, vein wire each | two greens |
| Frieze | bottom strip y 84 to 94, five antelope at equal spacing x 18 to 82, all facing left | 7 % tall | dark plum |
| Tendrils | 6 | | gold-brown |

Wires about 150 to 250 (full) or about 100 (garlands and frieze dropped) [artist]. Symmetry score about 0.6, from frame, halo, garlands.

---

## 6. Worked application: (b) the squirrel

Scene model: red squirrel at the left end of a mossy log, head turned to viewer, ear tufts, tail rising in an S plume to upper right; log diagonal about 30 degrees, moss strip on its top; blurred forest, bokeh glow behind head; curved branch top-left; second log lower right; bilberries. Rank: squirrel 1, log 2, moss 3, tail (part of subject), branch 4, bilberries 5, second log 6. No secondary animals. Source palette: orange squirrel, brown log, yellow-green moss, dark and mid greens, blue-green berries, cream belly. Orange is the only warm colour [artist].

### (b1) Minimalist squirrel

| Element | Placement | Size | Colour |
|---|---|---|---|
| Ground | whole panel | | deep forest green |
| Log | diagonal bar from (0, 82) to (100, 58), thickness 14 % | spans 100 % | warm mid-brown, darker than squirrel |
| Moss strip | along the top edge of the log, thickness 4 % | | yellow-green |
| Squirrel body | centroid (40, 52), head at (30, 50) | long side 42 % of P (about 125 mm); with tail 55 % tall | orange-rust |
| Tail | single plume from (45, 50) rising to tip at (60, 18) | 30 % tall | same orange, optional second tone |
| Belly | one cell, below chest | | cream |
| Ear tufts | two small cells | 3 % each | orange |
| Eye | (29, 49) | 3 mm | near-black |
| Log end | ellipse at left with two ring wires | optional | brown |

Deleted: curved branch, bilberries, second log, bark, blur. Wires 10 to 20, cells 8 to 14 [artist]. Gaze toward the viewer/left: the squirrel sits left of centre with the tail leaning toward the larger right space.

### (b2) Japanese squirrel

| Element | Placement | Size | Colour |
|---|---|---|---|
| Ground | whole panel | | cream or very pale green |
| Moon | centre (72, 22) | diameter 22 % (66 mm), tail tip overlaps its lower left edge by about 15 % | pale gold or white |
| Squirrel + cropped log | log enters from the left edge, runs (0, 76) to (60, 66); squirrel head at (26, 60), body (34, 62) | squirrel long side 30 % of P; tail tip at (50, 38) leaning to moon | vermilion-orange; log near-black brown with olive moss line |
| Bilberry twig | from the upper-left corner (0, 4) down to (20, 24) | 5 to 8 leaves, 3 blue-black berries | muted blue-green |
| Mist | 2 or 3 wires at y 82 to 90 | | pale grey-green |
| Falling leaf | 1 or 2 small cells at (45, 45) and (55, 55) | optional | olive |

Empty space: upper right two thirds of the panel except the moon; centroid offset about 20 to 25 %. Wires 35 to 60 [artist]. Note the squirrel faces the viewer and the moon sits upper right, so the tail does the "looking".

### (b3) Art Nouveau squirrel

| Element | Placement | Size | Colour |
|---|---|---|---|
| Arch of branch | rises at left (6, 90) to the apex (50, 6) and mirrors down the right as a stylised branch, 8 to 10 % wide | spans 85 % of height | ochre-brown, band cells |
| Field | inside the arch | | bottle green with olive upper tint |
| Halo | disc behind head and tail, centred (50, 40) | diameter 50 % P, pale sage, thin ring wire | sage |
| Log | shallow S bar across the lower third (12, 76) to (88, 70) | | brown with a moss scallop band |
| Squirrel | head at (40, 56), tail rising as a spiral to (58, 26) with the final curl at radius 6 mm | long side 40 % | copper-orange, cream belly |
| Border | 15 to 20 mm band: repeating leaf-berry units, 14 to 18 units | | dusky blue-violet berries, two greens |
| Corner clusters | 4 | | |

Wires 120 to 250 [artist]. Halo is sage and the squirrel copper orange, so L* gap is checked (>= 25) and berries sit at least 4 mm. Branch on the right is an invention and is labelled as such.

---

## 7. Parameter summary table

| Parameter | Minimalist | Japanese | Nouveau |
|---|---|---|---|
| Wires | 8 to 30 | 30 to 90 | 90 to 250 |
| Cells | 8 to 25 | 25 to 60 | 100 to 220 |
| Subject scale (long side / P) | 45 to 75 % alone; 30 to 50 % with band | 25 to 45 % | 45 to 65 % |
| Centroid offset from centre | 0 to 12 % | 20 to 38 % | 0 to 8 % |
| Largest cell / P² | 35 to 80 % | 30 to 55 % | 5 to 25 % |
| Subject cropped by frame | no (support only) | no (support, sprig yes) | no |
| Colours | 3 to 6 | 5 to 8 | 6 to 10 |
| Invented elements | disc or horizon (max 2) | disc, mist, sprig (3 kinds) | halo, frame, border, tendrils, frieze |
| Symmetry | none | none | frame, halo, garlands |
| Interior lines on subject | 0 to 3 | 2 to 6 | 6 to 20 |
| Min cell area | 20 mm² | 6 mm² | 4 mm² |
| Texture | deleted (cap 12 shapes) | patterned zone, calm | patterned all over, ordered |
| Background | one flat field | pale field + bands | patterned field + frame |
| Hours (estimates, DCT) | 2 to 4 | 8 to 14 | 15 to 25 (30+ organic) |

## 8. Signature move per style (used by the differentiation fallback) [inf]

- Minimalist: delete everything not in the top 4; one large field.
- Japanese: off-centre anchor, a disc, an empty quadrant, a cropped sprig.
- Art Nouveau: arch frame plus halo plus spiral-ended support, mirrored garland.

## 9. Open questions and risks

- All numeric thresholds marked [inf] need bench and viewer trials; first target is the owner's chosen M3 and J3a plates (DCT15), whose parameters this grammar was fitted to.
- Subject-outline quality (ragged tips, wandering interior lines) is the dominant risk for all three and is outside this spec (gallery finding 3).
- Whether sand can grade, whether band cells fill physically, and DCT wire dimensions are unresolved; the grammar avoids gradients and offers band cells only on selected edges.
- Sources: documented web evidence is general (Harper, ma, Mucha frame/panel). Mucha halo geometry, kachō-ga cropping conventions and Swiss-poster grid rules were not retrieved in detail; rules touching them are inference.
- Recomposition changes the source (mirroring, inventing a right-hand branch, moving antelope). The maker must be told, and these changes must be labelled as inventions.
