# David's Cloisonne Tool: findings and proposed architecture (round 2)

2026-12-05. Follows the owner's decisions DCT1 to DCT7 (`DECISIONS.md`). **Proposal only: no code
written, nothing deployed, PokeCloisonne unchanged.** Ten investigations by separate agents fed it.
Five of them **measured** on CPU against 15 original test images: four investigations prototyped
or measured, and one built the images and the tooling.

| Report | Kind |
|---|---|
| [research/dct_repo_strategy.md](research/dct_repo_strategy.md) | Separate repo, monorepo, or fork |
| [research/dct_inference.md](research/dct_inference.md) | Desk research: in-browser vs server, costs, published benchmarks |
| [research/dct_bench_segmentation.md](research/dct_bench_segmentation.md) | **Measured:** subject extraction and segmentation, 10 composites with ground truth plus SVG/logo regions |
| [research/dct_bench_generation.md](research/dct_bench_generation.md) | **Measured:** 16 candidate generators x 6 images, including diffusion restyle, through the real engine |
| [research/dct_style_minimalist.md](research/dct_style_minimalist.md), [dct_style_japanese.md](research/dct_style_japanese.md), [dct_style_nouveau.md](research/dct_style_nouveau.md) | Style research plus **prototypes**: 4 or 5 candidates per image on 4 images each, through the real engine |
| [research/dct_manufacturing.md](research/dct_manufacturing.md) | 12 in copper, fill media as data, transfer at 305 mm |
| [research/dct_scale.md](research/dct_scale.md) | **Measured:** the TypeScript engine and editor at 305 mm |

Evidence labels as in AGENTS.md rule 4. Limits that apply to every measurement:

- The test images were generated (sd-turbo, internal research use only) and are not committed.
- The CPU was shared, so all timings are upper bounds.
- The samples are small: n = 10 composites, 6 images and 4 images.
- Ground truth for the composites is approximate and favours GrabCut.

Read the numbers as directions, not calibrations.

---

## 1. Summary

1. **Repository: a separate repo, started as a copy of PokeCloisonne (not a GitHub fork).**
   Stable modules are copied one way, from tagged card releases. A shared core is extracted only
   once both products have proved what is actually shared.
2. **Models: the measured gain is in knowing what the subject is, not in better pixels.**
   - Finding the subject without a click goes from IoU 0.15–0.34 with no model to **0.93**
     with a 115 MB browser-class model. That is **enormous** (measured).
   - With a box drawn by the maker, a **38 MB** in-browser model (SlimSAM, IoU 0.925) is
     within 0.03 of a 0.86–2.4 GB server model (0.95–0.96). The resulting patterns are
     **visually indistinguishable** (measured, sheet `03`).
   - Learned line extraction gives a moderate gain. Line fitting gets almost nothing from
     models: the engine's own smoothing does the work (measured).
3. **Server-side inference is allowed in principle but not justified by anything measured so
   far.** Diffusion restyling, the main server-only capability, **did not produce different
   interpretations** in the configuration tested (SD 1.5 + ControlNet). It changed texture, not
   composition (measured). Two server-class ideas remain untested and are worth one bounded
   experiment each before deciding (section 3.4).
4. **Style: genuinely different interpretations come from composition, not from pixel
   transforms.** Every prototype that read as a new interpretation did it by **choosing the
   subject, then applying a composition programme**: silhouette, horizon line, off-centre
   placement, emblem ring, poster arch and halo, band contours, wave or vein motifs. Every
   whole-image method produced the source again plus background noise: colour clustering,
   edge models and diffusion with ControlNet (measured, seen).
5. **12 in copper is feasible on the existing engine at 10 px/mm, with targeted fixes.**
   Comparing 10 and 20 px/mm, 99.6 % of cells match and walls move by 0.06 mm (measured).
   Before a 305 mm kit works, three slow loops and one crash in kit export must be fixed,
   and a 4 Mpx project cap and a 47 x 36 mm squash must be lifted (measured).
6. **Manufacturing: build the first 12 in piece with a modern fill.** Enamel needs fine silver
   or copper wire (aluminium cannot be fired), a kiln of about 21 in or a sectioned design,
   and its own bench round (sourced and calculated). Fill becomes a property of each cell,
   from day one, so enamel is never designed out.

---

## 2. Product structure (DCT1)

Recommendation from `dct_repo_strategy.md`, which I agree with:

| Option | Verdict | Reason |
|---|---|---|
| Shared-core monorepo or shared package now | No | The stable, shareable code is only about a third of `web/src`: `raster`, `arcs`, `gaps`, `checks`, `crop` and the CAD runner. DCT must change exactly the contract files: `graph.ts` (`window_mm` becomes a region), `session.ts`, `review.ts`, `gate.ts`, `smooth.ts` and the kit and guide text. Every DCT change would force a release of the shared core and put the card app at risk |
| GitHub fork | No | Ties the two products together on GitHub and invites accidental pull requests and merges between them |
| **Separate repo, created as a copy** | **Yes** | The card repo is untouched. DCT moves fast. A one-way vendor script and an `UPSTREAM.md` ledger record what came from which card release |
| Extract a shared core later | When triggered | After the card's physical build (A7), after a real second piece built through DCT's region and profile contract, and only when the same fix keeps being made in both repos |

Before copying, protect the card product. These three steps are in the card repo, are small,
and change no behaviour:

1. Add a **golden whole-kit snapshot test**. None exists. `main.ts:484` uses `new Date()`, so the
   date must be injected (code).
2. **Tag** the deployed version.
3. Turn on **branch protection**.

The one dangerous step is the copied `web/wrangler.jsonc`: it names the `pokecloisonne` Worker
and the card route. Running `wrangler deploy` from an unrenamed copy would overwrite the card
site (code). Rename it before anything else.

Housekeeping found on the way: `DEPLOYMENT.md` still says "nothing deployed", while `AGENTS.md`
says the site is live.

---

## 3. Decision 2: models, downloads and servers, the practical comparison

### 3.1 The owner's questions, answered

| Question | Answer |
|---|---|
| Why must models be downloaded? | They need not be. A download is the price of keeping the picture on the device (D13). If images may go to a server, nothing needs downloading |
| Is server-side inference impossible? | No. Only D13 excludes it. A Cloudflare Worker can proxy to a GPU API, holding the key as a secret, with rate and spend caps (sourced). Estimated $0.20–0.40 per artwork for a VLM call plus a GPU call (calculated from search-summary prices; re-check before budgeting) |
| How long do downloads take? | See 3.2. The models that matter are 38–224 MB: 6 to 36 s at 50 Mbps, and cached after the first use |
| What improvement does each model bring? | Measured, in 3.3 |

### 3.2 Download sizes and times

Sizes are measured from the weights fetched; times are calculated as size x 8 / bandwidth.

| Model | Size | 10 Mbps | 50 Mbps | 200 Mbps | Browser-viable? |
|---|---|---|---|---|---|
| TEED edge model | 0.25 MB | instant | instant | instant | yes |
| PiDiNet edge model | 2.9 MB | 2 s | 0.5 s | instant | yes |
| SlimSAM-77 (box or click to mask) | 38 MB | 30 s | 6 s | 1.5 s | yes; already demonstrated in transformers.js (sourced) |
| BiRefNet-lite (finds the subject with no click; MIT) | 115–224 MB | 1.5–3 min | 18–36 s | 5–9 s | Doubtful: the fp32 run needed about 5 GB RAM and the fp16 run was killed at 12.7 GB (measured). A browser tab will not survive that without a smaller export |
| SAM 2.1 tiny | 149 MB | 2 min | 24 s | 6 s | Probably, with WebGPU |
| SAM 2.1 large, SAM ViT-H | 0.86–2.4 GB | 11–32 min | 2–6 min | 0.6–1.6 min | No: server |
| Grounding DINO + SAM (text prompt) | 0.7–3 GB | | | | No: server |
| SD 1.5 + ControlNet + LCM stack | 2.9 GB, 6.5 GB RAM | 39 min | 8 min | 2 min | No: server (it was out-of-memory killed twice on this 15 GB box) |

### 3.3 Measured improvement, in the owner's four areas

| Area | No model | Small, browser-class model | Large, server-class model | Verdict |
|---|---|---|---|---|
| **Subject extraction, no click** | IoU 0.15 (Otsu), 0.34 (k-means), 0.50 (Depth Anything V2 Small) | **0.934** (BiRefNet-lite; worst case 0.84) | Text prompt then box then SAM: 0.84–0.90 | **Enormous** over no model. Server adds convenience (name the subject in words), not accuracy |
| **Subject extraction, box drawn by the maker** | 0.81 (GrabCut; boundary F-score at 2 px only 0.53) | **0.925** (SlimSAM 38 MB), 0.949 (SAM 2.1 tiny) | 0.957 (SAM 2.1 large), 0.948 (SAM-H) | **Moderate** over no model, mostly in edge quality and worst cases. **Small** from server over browser: +0.03, invisible in the pattern |
| **Subject extraction, single click** | n/a | Unreliable: mean 0.56–0.92 (whole vs part ambiguity) | The same problem | Use a box, or several clicks |
| **Segmentation of flat-colour art** (SVG, logos) | **0.97** (k-means on colour) | SAM grid 0.39–0.53 | The same | **None.** Models are worse than colour clustering on flat art |
| **Candidate generation** (whole image) | 200–1,000 cells, mostly background texture | HED or PiDiNet: cleanest, 39–82 cells, but they drop detail and fail on clean SVG | Diffusion + ControlNet: 225–260 cells, few slivers. The three style prompts gave near-identical patterns (cells 224–262, wire 9.5–10.1 m) | **Moderate** for small edge models. **Not enormous** for diffusion as tested: ControlNet pins the geometry, so "Art Nouveau" changes texture, not design |
| **Line fitting** | The engine's smoothing cuts tight-curve length from 4.3 to 0.4 mm/m and corners by about a third, whatever the source | Sources differ by tenths of a mm/m after the engine | The same | **Small.** The engine does the work, and curve fitting stays in our code |

Seen on the sheets, not just counted: once any subject mask exists, the patterns from GrabCut,
SlimSAM, BiRefNet, SAM-H and Grounding DINO with SAM-H are hard to tell apart. What changes the
pattern is **what counts as the subject**. For example, the text route dropped the owl's branch.

### 3.4 Recommendation on D13 for David's Cloisonne Tool

The evidence answers the owner's test. **Where the gain is enormous** (subject extraction), a
browser-class model already gets it. **Where server-only capability was expected to be
enormous** (diffusion restyle), it was not, in this configuration. So:

- **Prototype in the browser.** SlimSAM with a box drawn by the maker (38 MB, opt-in, cached),
  colour clustering for flat art, and TEED or PiDiNet as a line-extraction candidate. Try
  BiRefNet-lite only if a smaller export fits in browser memory.
- **Keep a server seam, not a server.** A candidate generator is an async function returning
  ink, so it can later run remotely without changing anything downstream.
- **Two bounded experiments before ruling out a server.** Each targets the bottleneck the
  style prototypes exposed, which is understanding the parts of a scene:
  1. **A vision LLM as art director.** It names the parts (leaf, branch, sky, water) and
     proposes what a minimalist or Japanese-inspired treatment keeps, omits or emphasises. Every
     part is then located by Florence-2 or Grounding DINO and cut out with SAM. This needs an
     API key and sends the **test images only** to a provider.
  2. **Diffusion without the geometry pinned.** SDXL or FLUX-schnell image-to-image at moderate
     strength, or a style LoRA, run on a rented GPU or an API for about an hour. This tests
     whether a looser model produces new compositions rather than texture.

  If either gives an enormous gain on the same test set, revisit D13 with the evidence. If not,
  DCT stays static.

---

## 4. The style engine (DCT7): what the prototypes showed

| Style | Candidates that read as **different interpretations** (seen) | Variations or noise (seen) | Needs a model? |
|---|---|---|---|
| Minimalist | **Silhouette** (fox: 2 cells, 1 wire, accepted unedited); **subject + horizon line**; **tone fields** on high-contrast line art (fox face as one field, eyes and nose as islands, 20 cells) | Tone fields on colour illustrations (43 cells of blobs, 4.8 m of wire); geometric primitives (grid masks find texture, not parts) | Subject mask only. Primitives need named parts |
| Japanese-inspired | **Bold contour + wave field**; **sparse, off-centre** (heron: 13 cells, 1.4 m against 16.7 m for the full version); **emblem ring** | "Fine and full" (the source simplified); reeds as straight loose strokes (look like random slashes, and a straight free wire will not stand) | Subject mask, plus a click on line art |
| Art Nouveau | **Poster: arch frame, halo, banded contour** (owl: 46 cells); **Jewel: open ground, vein cells** (excellent on clean SVG) | Leaded window (narrower difference); whiplash (a smoothing variation: fold it into a "Flow" strength) | Subject and leaf masks; line extraction on tonal art |

What that means for the architecture (opinion, drawn from all three prototypes and the
generation benchmark):

1. **A style is a composition programme over scene layers, not a filter.** Its input is
   layers: subject(s), parts, ground or horizon, background. Its output is candidate ink plus
   a layer label per cell. Each layer gets a treatment: keep, omit, simplify to a detail level,
   bold contour (band cell), or motif fill (waves, veins). Then come global moves: frame, ring,
   halo, crop and off-centre placement.
2. **The merge tree needs importance, not only size.** Today `sizeTree` merges the smallest
   cell first (code), so the slider cannot keep an eye while dropping a big background field.
   Each cell needs a layer and an importance weight, and the merge must order by importance
   times size. This is a **design graph schema bump** in DCT. It is the one change every style
   report asked for independently.
3. **Motif generators must show their wire cost.** A seigaiha wave field at 7 mm radius, two
   rings, over 305 mm is about **3,600 wires**; at 14 mm radius, one ring, about 400 (measured on a
   100 x 60 mm block, then calculated). Show counts as facts; no budget (D28 spirit).
4. **Free strokes must be curved or closed.** Straight loose wires do not stand (an existing
   review rule, `STAND_SAGITTA_MM`).
5. **Colour clustering is for flat art only.** On painted or textured art it is the source of
   the background noise in every whole-image candidate.

The style candidates worth offering first are the ones that worked:

- Minimalist: silhouette, subject + horizon.
- Japanese-inspired: sparse off-centre, bold contour with water motif, emblem.
- Art Nouveau: poster frame and halo, jewel veins.
- Plus "as drawn" for line art.

---

## 5. The 12 in copper piece (DCT5, DCT6)

| Topic | Finding | Basis |
|---|---|---|
| Substrate | Copper 18–20 gauge for cold fills; 16–18 gauge with counter-enamel for enamel | sourced |
| Enamel at 305 mm | Does not fit a 12 in kiln. Large enamel panels are made in sections. Needs a kiln of about 21 in, or a design split into about 150 mm tiles | sourced, calculated |
| Wire | Aluminium cannot be fired: fine silver, copper or brass for enamel. "Sharp folds are easy" (D30) is bench evidence for 0.28 x 1.0 aluminium only, so it must be scoped to the wire in the process profile | sourced, bench |
| Modern fill | The Chinese "掐丝珐琅画" sand-painting kits use the card's workflow almost exactly: pattern on the board, glue a section, place wire, fill with coloured sand | sourced |
| Fill as data | Fill is a **per-cell attribute** (medium, colour), with per-fill rules in the process profile: cell size limits, width, wire height against fill depth, closed cells, large-field break-up wire for enamel | proposal |
| Transfer at 305 mm | Beyond FDM beds. Recommended: a **full-size paper pattern** with graphite or carbon transfer against a corner fence. The line on the piece stays the construction reference, which keeps the stamp-and-place principle, and graphite burns off in firing. Alternative: a 2 x 2 tiled stamp | sourced, opinion |
| Scale of the build | About **250–350 wires** for a coarse first piece (cells around 400 mm²); 1,300–2,700 at card density. Time per wire is unknown, as no timed build exists | calculated, assumed |
| Build sheet | Section pages, a zone map, joins for long wires | proposal |

**First build:** copper sheet, modern fill (sand or resin), a full-size paper-pattern transfer,
and a coarse pattern of a few hundred wires. Run enamel test tiles alongside it before
committing to an enamel piece.

## 6. The engine at 305 mm (measured)

| Item | Result |
|---|---|
| 305 mm at 20 px/mm (6100²) | 7.6 s (nominal art, about 710 wires) to 22.9 s (dense, about 3,600 wires); 1.5–2 GB peak memory, mostly in `traceArcs` |
| 10 px/mm instead | **Enough.** 99.6 % of cells over 3 mm² match; walls differ by 0.06 mm on average (99th percentile 0.12–0.18). 2.5–3x faster, 3x less memory. Only free strokes are sensitive (about 3 % of wire length) |
| Editing | Each drawn stroke re-derives everything (3–8 s). **Re-deriving a 40 mm window took 0.13–0.44 s and matched exactly.** Regional re-derivation is the way |
| Must fix | `buildSheet` label placement takes 92 s at 716 wires; free-stroke end snapping is quadratic; `kitWires`/`scadWires` throw on one unstitchable chain and fail the whole kit; `session.ts` rejects projects over 4 Mpx; `patternData` squashes the design onto the 47 x 36 window |
| Rendering | 3.4k SVG elements: 17–23 ms per frame; 22k elements: 63 ms. Workable, but needs zoom and level of detail for dense art |

The `kitWires` crash was seen only on 305 mm art. It lives in code shared with the card app, so
the card team should check whether a card pattern can hit it.

---

## 7. Proposed architecture

```
DCT (new repo, copied from PokeCloisonne at a tagged release; UPSTREAM.md records provenance)

profiles/   piece (305 mm square first; region; borders), process (wire, fills[], printer,
            transfer method), style (composition programmes): versioned, evidence per number
sources/    file -> triage (flat art / line art / tonal art / photo)
layers/     scene layers: subject(s) by box + SlimSAM (browser), flat regions by colour,
            line art by threshold or TEED/PiDiNet; later: parts by detector/VLM (server seam)
styles/     composition programmes -> candidate ink + per-cell layer and importance
engine/     the card engine at 10 px/mm, in a Worker, with regional re-derivation;
            merge ordered by importance x size (design graph 0.5)
core/       ops, replay, checks; per-fill review rules; per-cell fill attribute
manufacture/ full-size paper pattern (tiled print pages), zoned build sheet, sectioned
            enamel option later; STL only where a bed fits
ui/         piece -> art -> triage -> box the subject -> candidate strip -> editor (+ zoom,
            protect, layers) -> review -> build package
```

Kept from PokeCloisonne without change: the ink as source of truth, ops naming places in mm,
the detail slider, tap-to-toggle, quiet checks, maker language, evidence labelling and
stamp-and-place as the workflow principle. The AI rules from `STUDIO_PROPOSAL.md` section 7
still hold: AI proposes, the maker decides, one undo per AI action, nothing applied unasked.

## 8. Roadmap

| Phase | Delivers | Depends on |
|---|---|---|
| **0. Protect the card** (card repo, small) | Golden whole-kit test with the date injected; tag; branch protection | Owner's OK |
| **1. DCT skeleton** | New repo and Cloudflare project; renamed Worker; piece profile 305 x 305; 10 px/mm; engine in a Worker; the three slow loops and the kit crash fixed; project cap lifted; **full-size paper pattern** and zoned build sheet. Works today on clean line art and hand drawings | Phase 0; owner creates the repo and subdomain |
| **2. First physical piece** | The owner builds the 12 in copper piece with a modern fill from a DCT pattern | Phase 1 |
| **3. Subject layer and first interpretations** | Box the subject (SlimSAM in the browser); candidate strip with silhouette, subject + horizon, sparse off-centre, emblem ring, poster frame + halo; per-cell fill attribute | Phase 1 |
| **4. Style engine proper** | Importance-weighted merge (schema bump); band contours; motif generators (waves, veins, tendrils) with wire counts; "Flow" strength; protect-a-cell | Phase 3; the owner's eye on phase 3 sheets |
| **5. Parts understanding** | The two bounded experiments in 3.4; adopt a server path only on an enormous measured gain | Owner's OK and an API key or GPU for the experiment |
| **6. Enamel** | Fine-silver/copper wire profile, enamel fill rules, sectioned design, test tiles | Kiln decision |
| Long term | Photographs (DCT4); regional regeneration ("redo this area") | |

## 9. Decisions needed from the owner

1. **Repository:** approve "separate repo, created as a copy, shared core extracted later".
   Choose the repo name and subdomain. I can create a private repo in your account if you ask;
   the Cloudflare project and DNS are yours to set up.
2. **Phase 0 in the card repo** (golden kit test, tag, branch protection): go ahead?
3. **D13 for DCT:** accept "browser first, server seam kept", with the two bounded experiments
   in 3.4? Experiment 1 needs an API key and sends original test images to a provider.
   Experiment 2 needs about an hour of GPU.
4. **First piece:** modern fill (sand or resin) with aluminium or copper wire on copper, and a
   full-size paper pattern for transfer? About how many wires would you be willing to place
   (a few hundred)?
5. **Enamel:** is a kiln available, and what size? Is a sectioned design acceptable?
6. **Styles:** from the candidates that worked (section 4), which would you want to see first
   on your own artwork? The sheets are in the scratchpad, sent with this report.
