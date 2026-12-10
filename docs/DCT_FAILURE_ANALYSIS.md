# Failure analysis: the leopard and the squirrel (2026-12-10)

The owner deployed DCT (phase 1) and tried two real pictures from the internet. Both results were
unusable. He asked for a failure analysis before any implementation change, thinking as an artist
first. This document is the synthesis. The detailed reports are in `docs/research/`:
`dct_fail_leopard_artist.md`, `dct_fail_squirrel_artist.md`, `dct_fail_reference_to_design.md`,
`dct_fail_assumptions_critique.md`. The pictures are third-party and are not in this repository;
they are described in words.

- **Leopard:** a realistic oil painting, 2000 x 1591 px. A leopard lies on a thick acacia branch
  at dusk, looking back over its shoulder, one foreleg hanging. Two bare acacias stand behind, a
  misty savanna horizon runs across, and five antelope silhouettes stand in the foreground.
- **Squirrel:** a photograph, 2000 x 1395 px. A red squirrel stands on a moss-covered cut log,
  with a blurred green forest behind, a curved branch at left and bilberry sprigs.

## 1. What happened (measured in software)

**The deployed app only traces line drawings.** Given a colour picture it shows a warning ("This
looks like colour or shaded artwork"), splits the picture into black and white by brightness, and
traces every boundary. Reproduced with the same code on a square crop:

| | Ink | Cells | Wires | Wire | Pieces under 10 mm | What survives |
|---|---|---|---|---|---|---|
| Leopard | 47 % | 676 | 575 | 10.8 m | 61 | Hundreds of spot cells; sky, haze and antelope lost |
| Squirrel | 36 % | 942 | 694 | 10.6 m | 123 | The squirrel merges with the dark log; most cells are bark and moss texture |

**Why the threshold fails:** it reads lighting, not objects. In greyscale the squirrel, the moss and
the bark are nearly the same mid-dark grey; the squirrel is separated from its surroundings by hue
(orange against green and brown), not by value. In the leopard, sky, haze, grass and the lit branch
share one grey level.

**Finding the subject is not the hard part (measured).** The segmentation model planned for phase
3 (SlimSAM), given one box and two clicks, separated the squirrel cleanly, tail and ear tufts
included. For the leopard it returned the leopard plus the part of the branch it lies on: whether
the branch belongs to the subject is a design decision, not a detection error.

**But an accurate outline is not a designed line (looked at).** Drawn alone as a single wire, the
squirrel's mask outline is recognisable but clumsy: a lumpy tail, straight jagged runs, stumpy
legs. The leopard's outline, merged with the branch, no longer reads as a cat. A designer would
redraw both: the tail as one confident S-curve, the ear tufts exaggerated, the head and the hanging
paw separated from the branch, the spots as a deliberate pattern.

## 2. Where the failure comes from

| Category | Deployed app (phase 1) | Planned phase 3 pipeline (reasoned, not run) |
|---|---|---|
| Subject selection | Cause: none exists | Minor: a box and a click find the animal; whether the branch belongs to it is a design question |
| Composition | Cause: none exists | **Main cause:** the gallery programmes were written for a standing bird on open ground. Nothing decides which of the leopard's trees, antelope, branch or sky survive, or how the squirrel's log and moss become shapes |
| Layer recognition | Cause: none exists | Contributing: horizon and water were "generated, not segmented" in the gallery; there is no sky band, branch, log or moss layer |
| Style logic | Not relevant | Contributing: the styles need motifs (branch band, moss patches, spot pattern) the programmes do not have |
| Candidate generation | Symptom | Contributing: candidates can only vary what the layers give them |
| Manufacturability | Symptom (575 and 694 wires) | Not a cause: the build package handles whatever design it is given |
| Input suitability | Cause: colour art given to an outline tracer | Contributing: the leopard's subject is defined by texture, and the squirrel by hue; both have many depth layers |
| **Product assumption** | **Cause** | **Cause** (section 3) |

## 3. The central finding

**The tool has never made a design decision.** Every success so far had its design decisions made
before the tool ran:

- **PokeCloisonne works** because its input is outline art: an artist has already decided which
  boundaries matter, and "the software does not try to out-guess them". DCT kept the workflow and
  dropped that precondition.
- **The style gallery worked** because its test art was generated flat and clean for the pipeline,
  and its compositions (subject, horizon, water, reeds, moon) were written by hand for a known
  heron. The measured finding, that style comes from composition and not from filters, is right.
  The inference, that a program can choose the composition for an unknown picture, was never
  tested.

**The owner's hypothesis is correct:** the challenge is deciding what matters, not generating a
pattern. Tracing at any level of cleverness records what is there; a designer chooses a different
number of things than exist. A designer merges 300 spots into 40, invents a sun, drops the
antelope, turns blur into one flat green.

## 4. What an artist would do with each picture

Summarised from the two artist reports. All wire counts and hours are estimates.

### Leopard

- **What carries the value:**
  - the backward gaze and the eye, where every line leads
  - the long diagonal of back and branch
  - the hanging leg, the one vertical, pointing down at the antelope
  - the clean rounded ears and back against the bright sky
  - the dusk glow
  - the predator-and-prey story
- **Remove or simplify:**
  - bark texture (keep at most one knot swirl)
  - individual leaves, the distant tree line, hills, grass and cloud streaks
  - the sky gradient, which becomes three or four sand bands
  - the branch, which becomes two or three cells
- **Spots:** design 35 to 60 on purpose instead of extracting 300.
  - Almost none on the head; 15 to 25 ring rosettes on the flank; 8 to 12 solid blotches on the
    haunch and leg.
  - One near-black brown.
  - Nothing smaller than a 5 mm loop or a 2 mm cell.
- **Minimalist:** the cat as one bold diagonal on a smooth branch, a pale sun disc behind the head,
  a dozen flank spots, and a thin dark band of three to five antelope. 12 to 25 wires, five or six
  colours.
- **Japanese-inspired:** cat and branch to the upper right, crossing a persimmon sun at upper left;
  lavender mist bands; a single leaf sprig; three tiny antelope in an empty lower left. 45 to 80
  wires.
- **Art Nouveau:**
  - An arch frame with a halo behind the head; the branch as a whiplash S ending in spirals.
  - Leaf garlands, a frieze of antelope along the bottom, 60 to 90 patterned rosettes.
  - 150 to 250 wires, or about 100 without the garlands and frieze.
  - The halo must contrast with the cat; the gallery's halo plate failed on this.
- **As a source:** partly good. The cat is excellent; the scene is not, because it has several
  subjects at different depths and depth carried by haze. The maker must say what the focus is and
  whether the antelope matter.

### Squirrel

- **What carries the value:**
  - the head turned to the viewer, the dark eye, the two ear tufts
  - the tail as one double-curved plume
  - the log's diagonal leading up to the tail
  - the yellow-green moss as a colour field
  - the curved branch at left pointing at the head
  - the pale glow behind the head
- **Remove or simplify:**
  - fur, whiskers and toes
  - bark texture, which becomes three to five broad brown cells
  - the log end, which becomes an ellipse with one or two ring wires
  - the second log, which becomes one dark anchor cell or is cropped out
  - the bilberries, which become two or three sprigs
  - the blur, which becomes a flat green or two or three bands and is not drawn
- **What replaces photography:** depth of field becomes hierarchy by cell size and colour contrast.
  The values are assigned by role: a light orange squirrel on deliberately darker green and brown.
- **Minimalist:** a dark green ground, a brown diagonal log with a moss strip, a bold orange
  squirrel with a cream chest, ear tufts and one black eye. 10 to 20 wires, 8 to 14 cells.
- **Japanese-inspired:** the squirrel small, low and to the left on a cropped dark log; a gold moon
  behind the tail tip; one bilberry twig from the upper left; low mist wires; the upper field
  mostly empty. 35 to 60 wires.
- **Art Nouveau:**
  - The curved branch becomes an arch, mirrored on the right.
  - The tail ends in a spiral, with a halo disc behind the squirrel.
  - A bilberry border; band cells for the thick-thin line.
  - 120 to 250 wires.
- **As a source:** a good reference, but impossible to trace. Value contrast is near zero and
  texture is everywhere. The squirrel is only about 380 x 280 px.

### Common to both

- The artist uses the picture for pose, proportion and colour, and redraws everything.
- Most of the picture is dropped. What survives is:
  - the subject's silhouette and two or three identifying features (eye, ear tufts, spots)
  - one strong diagonal
  - a few flat colour fields
- The style decides how much of the setting is kept and how it is drawn. Composition (crop, scale,
  placement, empty space) is decided per picture, not copied from it.

## 5. What practice says (research)

The evidence is from search summaries only: the research agent could not open full pages from this
environment. Labels are in the report.

1. **The drawing comes before the wire.** Japanese masters drew the design, then wired it; Namikawa
   Yasuyuki's pattern drawings survive (documented).
2. **Large single-colour grounds** carry traditional work; wires were hidden from the ground over
   time (documented).
3. **Stained glass**, the closest analogue, follows the same process. Trace the photo, then
   simplify by hand. Drop lines the design does not need; the lead lines are the drawing.
   Automatic photo-to-glass generators over-segment (common practice).
4. **Linocut artists reduce to two or three values first** and judge thumbnails (common practice).
5. **Texture is omitted, suggested with five or six shapes, or drawn as a motif** only when it
   identifies the species (practice plus inference).
6. **The client gives the brief; the artist owns the design.** The brief covers purpose,
   must-be-recognisable features, size, palette or mood, effort and things to avoid.

## 6. Assumptions that should stop being trusted

Each is argued in `docs/research/dct_fail_assumptions_critique.md`.

- **"Style comes from composition" therefore "the tool can compose".** Only the first half was
  measured.
- **"Knowing what the subject is" is the big gain.** Masks are easy; the right mask, and what to
  draw inside it, is not.
- **"AI proposes, the human decides" (DCT2) as the safeguard.** Choosing among candidates is the
  weakest form of authorship, and it fails when no good candidate exists.
- **Reliability.** The styles were tested on about one and a half subjects, all standing animals on
  open ground; the fox already failed.
- **DCT4's ranking, with photographs last.** Photographs and paintings are what people upload
  first.
- **"Image in, three styles out" as the front door.** It makes the maker a judge of outputs instead
  of a designer.
- **Manufacturing as the hard part.** The build package is good, but it sits behind a step that
  fails on real input.

**What still stands:**
- the three styles as visual languages
- composition, not filters, as the way to make a style
- the 300 mm engine
- the build package and the manufacturing review
- browser only (DCT9)

## 7. Product shapes

From the critique, with the silhouette finding in section 1 added.

| Shape | The maker | The tool | Weakness |
|---|---|---|---|
| 1. Mark intent, tool composes | Marks the subject, features to keep, horizon and what to drop | Builds the plate from the marks and the style | The subject's line still comes from a mask, which is undesigned (section 1) |
| 2. Design brief | Answers a short brief | Chooses a composition template | Produces nothing on its own; a header for another shape |
| 3. Motif library | Picks and places designed motifs (big cat, squirrel, branch, sun) | Composes them by style rules | Coverage: "I wanted my cat, not your cat" |
| 4. The maker's own drawing | Traces the subject over the picture in 10 to 20 strokes | Cleans, styles and makes it buildable (the current engine) | Needs a maker willing to trace |
| 5. Local generative model | Prompts and picks | Generates line art in the browser | Measured too heavy (out of memory); weak control |

**Recommendation (to be tested, not decided):** a hybrid of 4 and 1, introduced by 2.
- **The maker draws the subject:** a few deliberate strokes over the picture, with the picture as
  a faint underlay. That is where the design lives, and the card app proves the engine handles it.
- **The tool designs the setting from marks and the style:** sky bands, sun or moon, horizon,
  branch or log band, frame.
- **The tool keeps it buildable**, as now.
- **A short brief comes first:** focus, must-keep features, effort, mood.
- **Motifs (shape 3)** are a later option for common subjects.

## 8. The experiment before any implementation

It can be judged by eye in a day or two, and needs no product code.

1. For each picture, the owner traces the animal in at most 15 strokes, on paper or a tablet, and
   marks what to keep in the setting. Time it.
2. From those strokes, compose one plate per style by hand in the scratch tools, reusing the
   gallery's style programmes plus a branch or log band.
3. Control: the same plates with the subject taken from the segmentation mask instead of his
   strokes.
4. The owner judges the plates side by side:
   - Does each read as the leopard or the squirrel?
   - Would a designer have drawn it?
   - Were the strokes and marks enough?

**What the answers mean:**
- If his strokes win clearly, the product is shape 4 plus 1: the maker draws the subject.
- If the mask plates are as good, shape 1 suffices.
- If neither works, the subject needs designed motifs (shape 3), which is a content project, not
  an engineering one.

**Regardless of outcome:** the deployed app should refuse colour pictures, or gate them clearly,
and say which inputs work today. At present it produces a 10.8 m "pattern" with only a warning.
