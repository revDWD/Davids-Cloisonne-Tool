# How artists simplify wildlife, and what survives (research for DCT phase 3)

Written 2026-12-10. Research only. Builds on `DCT_FAILURE_ANALYSIS.md` and `dct_fail_reference_to_design.md`; what those already say (trace-then-simplify, squint test, silhouette first, texture policy omit/motif/imply, brief) is not repeated except where it gains a number.

## 0. Evidence limits

- WebSearch returned summaries only; no full page was opened. Labels: **[doc]** stated in a search summary with URL; **[practice]** recurring craft knowledge, low authority; **[recalled]** my background knowledge, not verified this session; **[inference]** my reasoning. Every numeric threshold below is **[inference]** unless stated: no source gives numbers for flat-colour wildlife design. Treat numbers as starting values to test against the owner's judgement, not as findings.
- Not found: any source with counts of marks, elements or colours. Practitioners work by eye. The numbers below are my synthesis from the artist reports in `DCT_FAILURE_ANALYSIS.md` section 4 plus recalled works.

## 1. The practitioners

**Charley Harper (minimal realism).** [doc] "I just count the wings" (he did not count feathers) and "Instead of trying to put everything in when I paint, I try to leave everything out. I distill reality, thereby enhancing identity." He built wings, beaks and eyes from flat shapes made with T-square, French curves and compass, then rearranged the pieces until the bird took shape. The Park Service defines the style as the essence of a subject with the fewest visual elements. The exact wording of the famous quote varies by source; "count the wings, not the feathers" is a paraphrase. Sources: https://www.audubon.org/articles/birds/counting-wings ; https://www.fromtheroad.ford.com/us/en/articles/2026/charley-harper-ford-bird-artist ; https://designobserver.com/flat-simple-and-funny-the-world-of-charley-harper/ ; https://en.wikipedia.org/wiki/Charley_Harper.
Recalled from his work (e.g. the Ohio and National Park Service posters, *The Birder's Life List*, *The Animal Kingdom* plates): geometric bodies (ovals, triangles, circles), the eye as a bold circle, birds on or against a rhythm of repeated leaf or branch shapes, many small subjects in a grid, and strongly cropped negative space. [recalled] Identification is carried by silhouette, beak shape, wing count and colour blocks (a cardinal's crest and red, a woodpecker's cap), never by feather rendering. [inference]

**Ohara Koson (kachō-ga).** [doc] A single bird or flower against a plain, uncluttered ground; a limited palette; the bird's dark silhouette drives the layout; sparse calligraphic branch lines; soft bokashi gradation as the ground. https://www.fabriziomusacchio.com/weekend_stories/told/2024/2024-09-01-ohara_koson/ ; https://uniquemaps.co.uk/fr/products/tits-on-cherry-branch-by-ohara-koson-1900. Recalled: one or two birds, one support (branch), at most a few leaves or blossoms, a seasonal cue (snow, moon). Birds are rendered with a few tonal passages (dark cap and wings, pale breast) and a fine outline. [recalled] Gradation is lost in wire; it must become two or three stepped cells. [inference]

**Hiroshige and Hokusai animal work.** [recalled] Hiroshige's bird-and-flower prints use a tight crop, a bird at an angle with one strong diagonal (branch or flight line), and a coloured or gradated ground; Hokusai's animal studies (cranes, carp, tigers, the manga sheets) reduce to a bold outline of gesture with flat pigment. The Smithsonian notes ukiyo-e tigers favour spirit over zoology and carry stripes as bold dark marks. [doc] https://www.smithsonianmag.com/arts-culture/tigers-in-japanese-art-180941036/

**Eyvind Earle.** [doc, limited] Colour stylist on *Sleeping Beauty*; drew on Gothic, Persian miniature and Asian art. https://d23.com/disney-legend/eyvind-earle/ . The search could not confirm his formal traits. Recalled: strong horizontal bands for ground and distance, trees as tall verticals with rhythmically repeated branch curves, and a single colour key per scene. [recalled, unverified]

**WPA and national park posters.** [recalled] Few shapes, two to five flat colours plus paper, a subject large in the frame, a landscape band or sky band, bold type area. Wildlife (bison, elk, bear) appear as near-silhouettes with only eye and a few contour breaks.

**Wildlife logos and pictograms.** [doc, general] Otl Aicher's Olympic pictograms are built on a grid with elements at 45 and 90 degrees; his later landscape and animal drawings (fox, cow, cat) use sequences of lines, textures and patterns. https://www.german-design-council.de/en/design-perspectives/article-detail/things-should-stand-for-themselves ; https://socks-studio.com/2015/09/20/landscape-pictograms-by-otl-aicher/ . Recalled: WWF's panda uses black patches on white where the patches are the identifier; the panda has no outline on much of its body, the eye patches, ears, limbs and nose carry it. A logo animal typically has 1 silhouette plus 1 to 3 internal marks. [recalled/inference]

**Modern linocut and woodcut.** [practice] Two or three values chosen before carving; artists reduce all line to positive and negative shapes; reduction printing builds colours by successive carving of one block. https://www.kitchentableclassroom.com/two-value-portraits-linocut-printmaking/ . I found no source on spot counts. Recalled practice: spots and stripes are cut as bold, simplified shapes, larger and fewer than life.

## 2. What survives abstraction, ranked

Ranking is my synthesis; the recognition research supports the top items.

1. **Silhouette and canonical posture.** [doc] Silhouettes carry most of the information needed for recognition; recognition of silhouettes is largely as good as of shaded images, though internal features matter more for non-living things. https://link.springer.com/content/pdf/10.3758%2FBF03196379.pdf ; the animal go/no-go study found a canonical animal posture and the animal-to-background size ratio mattered globally. https://www.frontiersin.org/articles/10.3389/fpsyg.2010.00021/pdf . Inference: a viewpoint in which the silhouette separates legs, tail, ears and head is worth more than any interior line; if the source pose is foreshortened, the tool should say so.
2. **Eye and face.** [doc] Rapid animal detection degraded (3 to 8 percent accuracy, small speed cost) when eyes, mouth and limbs were missing. Same Frontiers URL. [practice] The eye is the viewer's first fixation in every artist's work above; it is the point of maximum contrast.
3. **Species identifiers** (section 2.1).
4. **Gesture / line of action** (section 5).
5. **The support** (branch, rock, log): kept as one or two shapes because it supplies the diagonal or horizontal that organises the composition and grounds the animal.
6. **Setting and light**: reduced to bands, a sun or moon disc, one colour key. Dropped first.

### 2.1 Identifier features that must not be dropped

[inference from the research-based tests above and recalled field-guide knowledge; no source lists these as rules]. A program needs a per-species table; a generic fallback is "preserve the silhouette's protrusions".

| Subject | Identifier | If dropped |
|---|---|---|
| Leopard, cheetah | rosette or spot pattern; cheetah tear lines | generic cat (heraldry shows pattern is optional only when the name is carried otherwise: https://en.wikipedia.org/wiki/Leopard_(heraldry)) |
| Tiger, zebra | stripes (bold, fewer, following the body form) | striped cat or horse becomes plain |
| Giraffe | patch network, ossicones, neck length | still reads from silhouette; patches optional |
| Red squirrel, lynx | ear tufts, bushy tail | rodent or generic cat |
| Fox | white tail tip, pale muzzle, large pointed ears (the gallery fox failed when muzzle and ear were lost) | dog |
| Owl | flat facial disc, forward large eyes, ear tufts if any | generic bird |
| Raptors, herons, waders | beak shape, leg or neck proportion | generic bird |
| Fish | tail and fin shape, eye, a few scale-row hints | blob |
| Deer, elk | antlers, tail patch | goat |

Rule of thumb: an identifier feature should be kept at a size at least as large as the manufacturing minimum even if it is small in the source; when it cannot be, exaggerate rather than delete (section 5).

## 3. Texture-defined animals

[practice/inference] Three treatments recur, matching `dct_fail_reference_to_design.md` 5.4: omit (heraldic leopard), imply with a few marks, or design a motif. Use motif when the pattern is the species cue.

**Number of marks.** No source gives counts. The owner-side artist reports in `DCT_FAILURE_ANALYSIS.md` (leopard: 35 to 60 spots designed, 15 to 25 rosettes on flank, 8 to 12 solid on haunch and leg, almost none on head) are the only figures available; I treat them as the working numbers. For a 300 mm panel with a 5 mm minimum loop, a body spanning ~150 mm cannot carry more than about 60 marks anyway. [inference]
**Distribution** [recalled, from real coats and from stylised work]: marks are largest and most regular on the flanks and back, smaller toward legs and tail, and fewer or absent on the face and belly; on tails they turn into rings (leopard, cheetah) or bands. Tigers: stripes thinnest at the legs and thickest across the torso, tapering at ends, and they follow the body's curvature, which also conveys volume without shading. Zebra: bands follow body form and run across the neck, curve around the haunch; designers reduce to roughly a dozen torso bands plus short leg bands. [inference]
**Regularisation.** Replace the real scatter with a roughly even spacing (Poisson-disc or relaxed placement), size varying smoothly with position, and orientation following the body's flow field; reject spots touching the outline (they would create thin slivers). [inference] Spot shapes become one or two prototypes (ring, filled blob), each a rounded closed curve (a cell the wire can enclose). [practice for glass/enamel: five or six shapes suggest feathers; too many lines read as a messy grid. https://library.peoplespharmacy.com/bird-patterns-stained-glass]
**Owls and feathered birds**: bands of overlapping scale shapes in rows (3 to 6 rows) following the contour, never individual feathers; the facial disc drawn as two concentric rings. [practice/inference]
**Fish scales**: hint with a patch of 2 to 4 rows of arcs near the mid-body or gill, not all over; the rest is flat. [inference]

## 4. Multi-element scenes

- **How many elements survive.** Across Koson, Harper posters, WPA posters, and the owner's plate sketches: one hero, at most one companion or story element, one support, one sky or ground device. [inference]. About 3 to 5 distinct elements total in a minimalist reading; 5 to 8 in a Japanese or Nouveau one that includes a frame or ornamental repeats. The leopard sketches kept the cat, branch, sun and 3 to 5 small antelope as one band. [DCT_FAILURE_ANALYSIS]
- **Story elements.** Predator and prey are kept when the story is the point, but the prey becomes small, flat, dark and repeated (a frieze or silhouette band), never rendered. [inference/recalled]
- **Support as compositional line.** The branch or log is kept as the main diagonal or horizontal; shaped smooth, with one knot or one cut end at most; reduced to 2 to 3 cells. Koson's "spare calligraphy of the branch" is the documented example. [doc]
- **Backgrounds.** Omitted (Koson ground, Harper negative space), reduced to 2 to 4 bands (Earle-style horizontals [recalled], WPA sky and ridge), or a single disc (sun or moon). Blur becomes a flat field and is not drawn. [inference]
- **Depth without perspective.** Overlap (the near element crosses the far one), scale (distant things are small), value banding (further bands lighter or closer to the ground colour), vertical position (further is higher). Do not use haze gradients; use two or three stepped bands. [practice/inference]
- **Cropping.** Harper and Japanese prints crop hard; the subject may leave the frame. Keep the identifier features inside it.

## 5. Gesture and exaggeration

[practice, widely taught; recalled]
- **Line of action.** One flowing curve (head through spine to tail) organises the pose; designers redraw the outline so the main contour runs as one or two long curves, with secondary limbs echoing or opposing it.
- **Fewer, longer curves.** Replace jagged runs by arcs with tangent continuity at joins; straight segments only as deliberate geometry (Harper, Aicher).
- **Exaggerate identifiers.** Tails (longer, S-curved), ears and tufts (larger), eyes (larger, circular), beaks, antlers, necks; reduce paws to rounded blocks with at most 2 to 3 toe cuts, or none; make legs slightly heavier than life so cells are manufacturable. [inference, backed by artist reports on the squirrel and leopard]
- **Symmetry/geometry choice by style**: Minimalist: circles and arcs; Japanese: asymmetry and tapering strokes; Nouveau: whiplash curves and spiral terminals. Already in the style reports.
- The owner's findings confirm the problem: an accurate mask outline is lumpy and needs this redrawing. [DCT_FAILURE_ANALYSIS section 1]

## 6. Value and colour reduction

[practice/inference; no counts in sources]
- **Values.** Plan 2 to 4 values before hue (squint test; linocut two-value method). https://www.kitchentableclassroom.com/two-value-portraits-linocut-printmaking/ . Subject must differ in value from its ground by a clear step; the gallery's cream bird on yellow sun failed on exactly this. Value contrast beats hue contrast, since hue is lost in a thumbnail.
- **Hues.** About 3 to 6 colours for Minimalist, 5 to 8 for Japanese, 6 to 10 for Nouveau (consistent with the leopard and squirrel sketches: 5 to 6 and 8 to 14 cells). Palette is a deliberate harmony, not sampled from the source (analogous plus one complement, or monochromatic plus accent). [inference]
- **Subject against ground.** The subject is either the lightest or the darkest large shape, whichever the ground is not; a dark ground with a lit subject (Koson crow reversed, Yasuyuki black grounds [doc via Sotheby's, in earlier report]) is robust.
- **One accent.** One small high-chroma area (eye, beak, sun, flower) placed at or near the focal point; Harper and Japanese prints both do this. [inference/recalled]
- **Gradation.** Stepped into 2 to 3 cells or dropped. [inference]

## 7. Operational rules

Format: rule, basis, confidence (H/M/L). Numbers are starting values to tune.

1. **Protect the silhouette before the interior.** Simplify the outline with curvature-aware smoothing but never remove a protrusion (ear, tail, beak, antler, leg) whose length exceeds about 8 percent of the subject's longest axis, and keep head, tail and legs visually separable from the support. Basis: silhouette recognition studies [doc]; fox failure. H.
2. **Identifier table.** Per species group, mark identifier features (section 2.1) as protected: kept even when below size thresholds, enlarged to the manufacturing minimum plus an exaggeration factor (about 1.2 to 1.5) when needed. Unknown species: protect convex protrusions and the eye. Basis: inference + diagnostic-parts study [doc]. M.
3. **The eye is always drawn** as one circle or a small closed cell with the highest local contrast, placed accurately; size at least 5 mm diameter on a 300 mm panel (or the manufacturing minimum), larger for stylised styles. Basis: Harper, Frontiers study [doc], practice. H.
4. **Element budget.** Keep one hero, at most one companion element, one support, and one or two background devices; total 3 to 5 for Minimalist, up to 8 otherwise; drop elements in the order: light and haze, distant objects, extra supports, secondary prey, setting. Basis: Koson, Harper, owner sketches. M.
5. **Texture becomes a designed motif only when it is an identifier;** otherwise omit or use at most 3 to 6 marks near the focal area. Motif size: 20 to 60 marks for a body covering about half the panel, with a hard cap derived from the manufacturing minimum loop. Basis: heraldry [doc], glass practice, owner sketches. M.
6. **Mark distribution.** Weight toward the body's widest part (flank, torso); fewer on the face and belly; smaller toward extremities; relaxed even spacing (Poisson-disc), orientation following the body's flow field; reject marks within one wire width plus margin of the outline; one or two prototype shapes. Basis: recalled coat patterns and stylisation practice. M/L.
7. **Stripes** become 8 to 14 bold, form-following bands tapering at ends, fewer than real; never parallel straight stripes. Basis: ukiyo-e tigers [doc: bold marks], inference. M/L.
8. **Feathers, fur and scales** become 3 to 6 contour-following groups per body region; never individual strands or barbs. Basis: glass bird guide [doc/practice]. M.
9. **Support is a single smooth diagonal or horizontal,** 2 to 3 cells, with at most one knot or cut end; branches get tangent-continuous curves. Basis: Koson [doc], artist reports. M.
10. **Background is a choice from: omit; 2 to 4 flat bands; one disc.** Blur and haze become flat fields; no gradients, no texture; wire in the ground is removed so the ground reads as one field. Basis: Koson, Yasuyuki [doc], WPA [recalled]. H for omit/flat, M for the rest.
11. **Depth by overlap, scale, vertical position and value step** only; hierarchy by cell size: smaller cells and more wire at the focal point, larger cells elsewhere. Basis: practice, owner squirrel report. M.
12. **Values then hues.** Fix 2 to 4 values first; require the hero to differ from its immediate ground by at least a clear value step (reject or flip palette if not); use 3 to 6 / 5 to 8 / 6 to 10 colours by style; add exactly one accent near the eye or focal point. Basis: linocut practice [doc], gallery failure, Harper/Koson. M.
13. **Exaggerate then smooth.** Fit the main contour with a small number of long curves (target: roughly one control point per 10 to 15 mm of contour); allow tail and ear exaggeration up to about 1.3 times, paws as rounded blocks with at most 2 to 3 toe cuts. Basis: artist practice [recalled], owner finding that masks are lumpy. M/L.
14. **Ask for what the program cannot know:** which element is the hero, whether prey or setting matter, and whether the pattern is an identifier; default to hero-only plus support. Basis: design-brief practice (earlier report), failure analysis. H.

## 8. Gaps worth closing

- No source gives numbers (marks, elements, colours); a short owner-judged calibration run on the leopard and squirrel is the only way to set them.
- Primary Harper text (his own interviews or *Charley Harper: An Illustrated Life*) was not reached; Eyvind Earle's formal rules were not confirmed.
- No source on how few lines identify a species beyond recognition studies; the identifier table in 2.1 is my construction and should be reviewed by someone who knows the species.
- Sources used (search summaries only): Audubon, Ford, Design Observer, Wikipedia (Harper, leopard heraldry), Musacchio, Smithsonian, D23, Springer and Frontiers recognition studies, Kitchen Table Classroom, Socks Studio, German Design Council, People's Pharmacy bird glass guide.
