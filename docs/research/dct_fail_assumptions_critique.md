# DCT: why the leopard and squirrel failed, and which assumptions to stop trusting

Independent critique. I read AGENTS.md, DECISIONS.md, DCT_PROPOSAL.md, DCT_GALLERY.md, FIRST_BUILD.md and looked at both failure sheets. I did not run anything. Everything below is reasoning from documents and pictures, and is labelled as such.

## Short version

The owner's instinct is right, and the documents already contain the evidence, buried. The proposal's own summary says: "the measured gain is in knowing what the subject is, not in better pixels", and "what changes the pattern is **what counts as the subject**". Then the roadmap budgets that problem as a segmentation task (SlimSAM plus a box). It is not a segmentation task. Segmentation answers "which pixels are the leopard". Design asks "what would a designer keep, drop, invent and exaggerate if the leopard had to be 300 wires of gold on copper". The gallery proved the second question was never asked of real input: it was answered by the person who built the test art, in advance.

## 1. Failure attribution

Key: C = cause, F = contributing factor, N = not relevant.

### What the deployed app did (phase 1)

Phase 1 is a line-art tracer. It was given two colour images it explicitly does not support (it warned). Failure is certain by construction, so this part tells the owner little about the product idea. It tells him the phase 1 gate is weak: it warned instead of refusing, and then happily produced a 10.8 m pattern.

| Category | Leopard (deployed) | Squirrel (deployed) |
|---|---|---|
| Subject selection | C. No subject was selected; the whole frame was thresholded. | C. Same; the squirrel (orange, mid-tone) fell on the white side of the threshold with the moss, so it has no boundary at all. |
| Composition | C. Nothing was composed. Source aspect is landscape, art sits in the top half of a square frame, the lower half is empty. | C. Same. |
| Layer recognition | C. Sky, branch, trees, horizon and antelope are not separated. | C. Log, moss, background blur not separated. |
| Style logic | N. No style was applied (phase 3). | N. |
| Candidate generation | F. One candidate, by brightness threshold. Brightness is the wrong feature for both pictures. | F. Same. |
| Manufacturability | F. 676 cells and 61 pieces under 10 mm is the symptom, not the disease. The tool reported manufacturability honestly and nobody can act on it. | F. 942 cells, same. |
| Input suitability | C. A painting with leopard rosettes (hundreds of intended dark marks), atmospheric gradient sky, silhouettes. Not outline art. | C. A shallow-depth-of-field photo: the "outline" the squirrel needs does not exist in the pixels; it exists in the viewer's head. |
| Product assumption | F. See section 2: the app shipped as a tracer, and the owner reasonably tried the product's headline promise. | F. Same. |

### What the planned phase 3 pipeline would have done (reasoned, not run)

Phase 3: box the subject (SlimSAM in the browser), then a style programme places the subject over generated background (horizon, water, sun, frames) and the engine traces. The gallery's own words: backgrounds "are generated, not segmented".

| Category | Leopard (phase 3) | Squirrel (phase 3) |
|---|---|---|
| Subject selection | F. Box plus SlimSAM would probably return a clean leopard-plus-branch mask (IoU around 0.9 on isolated subjects). But is the subject the leopard, or the leopard on its branch? The proposal notes the text route "dropped the owl's branch". The branch is half the picture's composition and the leopard's pose is defined by lying along it. A human must decide, and the pipeline has no place for that decision. | F. Squirrel is easy to box; the tail overlaps moss and bark of similar hue and the mask edge will be the weakest part. SlimSAM on fur is where "boundary F-score at 2 px" matters. |
| Composition | C. The documented programmes (silhouette on horizon, off-centre with sun, halo) were written for a vertical standing bird with empty surroundings. A horizontal reclining cat on a diagonal branch does not fit "bird off centre, moon, reeds". Someone has to write new composition rules, i.e. design each piece by hand. | C. A squirrel is small and sits on a diagonal log; the programmes have no log or moss idiom. |
| Layer recognition | C. Gallery layers were "subject mask, interior lines, legs, water, vegetation, horizon", made once, offline, for known art. Here the layers that make the picture (sky band, acacia trees, branch, far plain, antelope) are exactly what no model in the plan produces. "Parts understanding" is phase 5 and server-leaning. | C. Moss, bark, leaves, bokeh: no segmenter returns "moss" as a design element. |
| Style logic | F. Minimalist (silhouette plus a horizon) would probably work on the leopard as a pure silhouette on a horizon. Art Nouveau and Japanese need subject-specific motifs (acacia as whiplash, sun, mist) that are not generic. | F. Silhouette would work; the other two need a motif vocabulary for forest. |
| Candidate generation | F. Subject interior is where it fails: rosettes. The "interior lines that do not follow a real feature" problem is documented as the weak link on a heron; a leopard is a thousand of them. A designer would draw 5 to 10 stripes or patches, or none. | F. Fur and face: the squirrel's face, eye, tail curl and white chest are what matter, and none is an edge in the data. |
| Manufacturability | N as cause once a style programme is chosen; Minimalist by construction yields a few cells. It becomes F for the Nouveau and Japanese variants (the heron already needed 143 to 286 wires at 7.5 to 10 m). | N / F as left. |
| Input suitability | F. DCT4 ranks "illustrations, hand drawings, SVG" above photographs, and the owner has now handed over a painting and a photo, probably the most natural first inputs from anyone who is not the author of the pipeline. | C. A photograph is explicitly "a long-term objective". Phase 3 does not target it. |
| Product assumption | C. "Image in, styles out" assumes the machine's reading of the image is the thing the maker wants preserved. | C. Same. |

Bottom line on attribution: for both images the dominant causes are the same three: input suitability, layer recognition, and composition. Subject selection is a contributor and is the only one the plan addresses. Manufacturability is a symptom. Style logic is not the problem; the gallery showed styles differ. The problem is that the styles are programmes over layers somebody else must supply.

## 2. Assumptions I think are wrong or unproven

**A. "Style comes from composition, not filters" (AGENTS.md rule, proposal section 4), concluded to mean the tool can do composition.**
The finding is correct. The inference is not. What was measured was that a *person* writing a composition programme for a *known* heron beats a filter. Nobody measured that a program can choose a composition for an unknown picture. The gallery's actions were: subject mask, horizon, water, reeds, moon, all made "once" per image. That is a designer's brief embedded in the test fixture.

**B. "The measured gain is in knowing what the subject is" and "Subject extraction ... Enormous" (section 3.3).**
Measured against ground-truth masks on generated composites of a single clean subject. "Subject" there means salient foreground object. For the leopard, the salient object is leopard plus branch (or the whole picture, a landscape), and a designer might choose to drop the leopard's body entirely and use the eye and rosettes as an emblem. IoU 0.93 on a mask says nothing about whether it is the right mask. Quote: "Ground truth for the composites is approximate and favours GrabCut". The test set measured what is easy to measure.

**C. "AI proposes, the human decides" (DCT2) as a mitigation.**
Deciding among machine candidates is the weakest form of authorship. The human only chooses among options they did not conceive, and if all candidates share a bad premise (wrong subject, wrong layer) there is nothing to choose. The leopard failure is not "I'd have picked candidate 3": it is that none of the candidates exists. The proposal's own list of good candidates (section 4) came from a human examining outputs, not from the machine.

**D. "Three styles only ... A style is a composition programme over scene layers" (DCT11, section 4).**
Three programmes tested on one heron plus a variant and a fox, which "did not read as a fox". The reliability claim ("ran unchanged ... worked in all three styles") rests on one painterly heron. That is n of about 1.5 subjects, all vertical single animals on open ground. Both new test pictures are outside that distribution.

**E. "Waiting on the owner's build" as the validation of artistic success (DCT10, DCT14).**
The owner judged twelve plates by eye and approved a direction. That approved the *output look*, not the *input pipeline*. The artistic milestone was declared met on inputs designed for the pipeline. His reaction to real inputs is the first real evidence.

**F. "Photographs stay in scope as a long-term objective" (DCT4), with the ranking illustrations > drawings > SVG > logos > photographs.**
Wrong in practice: the first things any user (including the owner) uploads are internet images, which are paintings and photos. If those are out of scope, the tool must say so on upload and refuse, and the marketing sentence "turn artwork into cloisonné" is false. If they are in scope, the plan does not contain how.

**G. "Backgrounds are generated, not segmented" (gallery method).**
This is where the real design lives and is quietly the biggest cheat. A real artist's cloisonné of the leopard would keep the branch and one acacia, drop 80 percent of the scene, and simplify the rest into three tonal bands. The gallery side-stepped that decision. It is also why the proposal's phase 3 can look finished while not engaging with real artwork at all.

**H. "Success means: a person with no CAD experience uploads an outline..."** (card app) carried into DCT as "image in". For the card, the artist had already made the decisions ("the software does not try to out-guess them"). DCT silently removed that sentence's precondition and kept the workflow. This is the incorrect product assumption: the card app worked because a human had already done the hard part; DCT's promise is that the tool will do the hard part.

**I. Manufacturability as the tool's moat.** The review, build sheets and PDFs are strong and finished. But they sit behind a step that fails on real input, and they cost most of the engineering so far. The risk is sunk cost: the first two build packages are for a heron nobody else will ever feed in.

**J. "Tracing, at any level of cleverness, can produce designed art."** No. Tracing records what is there. A designer chooses a different number of things than exist (merge five rosettes into one patch; invent a horizon; omit the antelope). The merge-tree-with-importance idea (section 4, point 2) is the right instinct, but importance is the whole problem, and it is assigned from nothing. Detail-slider cleverness converges on "a simplified photo outline", which is exactly the artifact the owner rejects ("not merely an automated tracing of visual information").

**K. "Image in, three styles out" as a shape.** Probably wrong as the primary shape. It presumes (1) the image has one subject, (2) the maker wants a stylised version of that image, and (3) the machine's interpretation is a good enough starting point. It makes the user a judge of outputs rather than a designer, and it wastes the person who actually has the taste. It could survive as a late convenience for a narrow class of inputs (single subject, clean background, a known animal), not as the front door.

## 3. Alternative product shapes

### Shape 1: Mark the intent, the tool composes

- **Human does:** looks at the picture (or none) and in two minutes marks: the subject (box or rough scribble), 3 to 7 "must keep" features (eye, ear, tail curl, branch line), a horizon or ground line, and what to drop (paint over). Picks a style.
- **Tool does:** treats the picture only as a reference underlay. Builds the composition from marks: subject silhouette from the scribble refined by SlimSAM, marked features become wires or islands, horizon becomes a band, the rest is simplified to the style's tone fields; guarantees manufacturability and shows live wire counts.
- **Leopard:** the maker marks the cat plus branch as subject, eye and two rosette clusters as features, drops antelope and trees (or keeps one tree). Output: silhouette on a branch with a few spots, a horizon band, sun disc. 20 to 60 wires.
- **Squirrel:** subject plus tail plus face; log as a diagonal band; moss as two or three organic patches. About 30 to 50 wires.
- **Feasibility:** high. SlimSAM at 38 MB, canvas, and the existing engine and editor. Most of the code exists; it is mostly UI and a "marks to ink" compiler.
- **Biggest risk:** the maker does not know what to mark, and the result can look like a rough poster with no style. The composition programmes need to accept sparse marks without collapsing.

### Shape 2: Design-brief dialogue before any pattern

- **Human does:** answers a short brief in-browser: what is the story (one subject or a scene?), what must be recognisable, how many hours or wires, what mood, how much empty space. May upload a reference image to point at things.
- **Tool does:** a rule-based questionnaire (no LLM needed; an in-browser small LLM is optional and risky) that chooses a composition template: emblem, silhouette on horizon, frame, scene in bands. Then asks for the sub-elements and gives each a drawing step (see Shape 4 or 3).
- **Leopard:** "scene in bands: sky band, far plain, branch diagonal, cat as emblem." **Squirrel:** "single subject on diagonal ground, one accent colour."
- **Feasibility:** high for the questionnaire, low for the part where it needs to *act* on the answers without Shape 1, 3 or 4 underneath it. On its own it produces a brief and nothing to build.
- **Biggest risk:** it is a wizard that moves the work without doing it. Makers abandon a form that does not yet show anything. Best used as the header of another shape, not as one.

### Shape 3: Motif library composed by rules

- **Human does:** picks a subject class from a library (big cat, small mammal, heron, branch, sun, hills, acacia, waves, reeds, moss), places and scales items on the 300 mm panel, picks a style which swaps each motif's drawing (minimalist, Japanese, Nouveau variants).
- **Tool does:** holds hand-designed (by the owner or a designer, once) vector motifs that are pre-checked for manufacturing (closed cells, min radius, wire count). Composes with rules (horizon at a third, overlap order, sun behind the subject, margin). Colour plan per style.
- **Leopard:** "lying big cat" motif on "branch" motif with "acacia" and "sunset band." **Squirrel:** "squirrel, sitting" on "log" with "moss patches" and "leaf" accents.
- **Feasibility:** high for the browser (it is SVG composition, no models). Cost is in content: each motif has to be designed per style, so 10 motifs x 3 styles is 30 drawings. It is also the only shape where the output is guaranteed to resemble what a designer intentionally made, because a designer did make it.
- **Biggest risk:** coverage. "I wanted my cat, not your cat" ends the product for anyone whose subject is not in the library; the tool becomes a clip-art builder. Pose variants multiply the content.

### Shape 4: Cleanup and manufacturability assistant for the human's own line drawing

- **Human does:** draws, traces on a tablet over the reference, or sketches on paper and photographs it. The line drawing is the design.
- **Tool does:** exactly what the card app and the phase 1 build already do well: ingest line art, close gaps, smooth, check, fix minimum radii, suggest merges, produce full-size patterns and build sheets. Adds an underlay mode (reference at 30 percent opacity) and snap-to-edge assist.
- **Leopard:** the maker draws ten strokes: body, head, eye, branch, a few rosettes, one tree, horizon. **Squirrel:** the same, twelve strokes.
- **Feasibility:** very high; it is the current product. This is the only shape where "a real artist designed it" is true by definition.
- **Biggest risk:** the audience shrinks to people who can draw; there is no magic and no "wow" in a demo. It also means DCT is a better PokeCloisonne, and the owner has said DCT is meant to be broader.

### Shape 5 (optional): local generative candidates

- **Human does:** types a prompt or picks a reference and style, scrolls candidates.
- **Tool does:** runs a small diffusion or edge model in WebGPU to produce a line-art image, then the existing engine traces it.
- **Leopard / squirrel:** whatever the model draws, with a "cloisonné poster" look; wiring is then simple.
- **Feasibility:** low today. The proposal's own measurement: SD 1.5 plus ControlNet is a 2.9 GB, 6.5 GB RAM stack that was OOM-killed, and ControlNet "pins the geometry" so styles gave near-identical patterns. Looser generation remains untested. DCT9 rules out the server.
- **Biggest risk:** unacceptable hardware needs and weak controllability; the result is a different picture, not the maker's.

## 4. Recommendation and smallest experiment

**Recommendation:** make Shape 1 the front door, built on Shape 4's engine, with a small amount of Shape 3 inside it: an owner-designed set of **style treatments for non-subject layers** (horizon, sun, water, branch band, frame), not for subjects. Subjects come from the maker's marks over the picture. Drop "image in, three styles out" as the first screen. The three styles remain; the user supplies the decisions the machine cannot make: what is the subject, what is the ground, what must stay.

Why: it is the only shape where the hard step (deciding what matters) is done by a human at their natural speed (two minutes of marking, not 40 minutes of drawing), where the machine does what it is demonstrably good at (clean masks, smooth wires, composition rules, manufacturing checks), and where the existing 300 mm engine, editor and build package all remain useful. It also gives a path to photographs and paintings without pretending the machine understands them. It aligns with DCT2 and DCT9. Shape 3 is the right long-term investment if the owner wants a gallery to sell; Shape 5 should wait.

**Smallest experiment (one to two days, judged by eye, no implementation of the product):**

1. Take exactly these two images. For each, the *owner* (or a helper) prints the picture and marks it up by hand with a marker: circle the subject, draw an X on 5 features to keep, a line at the horizon, scribble out what to drop. Photograph the marked sheets. Time it: the claim is "two minutes".
2. For each marked sheet, a person (the lead agent plus a scratch script, not product code) produces three plates, one per style, by hand-composing in the existing scratch harness: subject mask from SlimSAM or manual outline according to the marks; feature marks as wires; horizon from the line; everything else from the style's generated supporting geometry (the same ones as the heron gallery). No new generator is written; reuse the heron programmes with a branch band added.
3. Run them through the real engine and renderer. Show six plates (two images x three styles) next to the owner's marked sheets.
4. The owner answers three questions: (a) does each plate read as the leopard and the squirrel; (b) would a designer have drawn this; (c) were my marks sufficient, or did you want to mark more? Also count wires and bench-hours estimate as in the gallery.

Success: at least one plate per image the owner would build, produced from under ten marks. Failure signals: the owner wants to mark 30 things (go to Shape 4) or the plates look like "heron programmes with a leopard pasted in" (Shape 3 motifs are needed, which is a content project, not an engineering one).

A control that costs an extra hour and sharpens the answer: have the owner sketch the leopard himself in ten strokes and feed it to the existing app (Shape 4). Comparing that plate with the marks-based one tells him whether the tool adds anything beyond cleanup.

Also do, regardless of outcome: make the deployed app refuse or strongly gate colour pictures (it currently produces a 10.8 m pattern and a "ready" look), and say on the front page which inputs work today. That is a one-hour fix for a trust problem.
