# DCT benchmark: candidate generation and line fitting (measured)

2026-12-05. Question from the owner: how much do models improve candidate generation and line fitting?
"Enormous" means revisit assumptions; "marginal" means avoid complexity. Repository code was not
modified. Scripts, inks, previews and the full 96-row table are in
`/tmp/claude-0/s/847422254891/scratchpad/dct/bench_gen/` (`table.md`, `metrics.jsonl`, `sheets/`).

Labels: **measured** (this session), **sourced** (model card / package metadata read), **opinion**.

## 1. Method

- 6 originals from the shared test set (all synthetic: sd-turbo T2I, one hand drawing simulated, one SVG):
  3 illustrations (`ill_fox_forest`, `ill_heron_reeds`, `ill_owl_branch`), 1 hand drawing (`hand_fox_ferns`),
  1 photo (`photo_deer_clearing`), 1 SVG art (`svg_leaf_branch`). 512 px working size.
- 16 generators per image, each producing an ink mask (thinned to a skeleton, redrawn 8-10 px wide at 2000 px),
  then through the shared harness: 305 mm, default detail, the repo's TypeScript engine (96 runs).
  - No model (8): adaptive threshold, Canny+close, k-means Lab k=4/8/12 (bilateral first, small-component merge),
    SLIC+RAG merge, Felzenszwalb, mean-shift+k-means(8). Region boundaries become ink.
  - Small learned (5): HED, PiDiNet, lineart (Informative-Drawings-style generator), lineart_anime, TEED, via
    `controlnet_aux` 0.0.10. One fixed threshold per detector (not tuned per image).
  - Diffusion (3 styles): SD-1.5 + ControlNet lineart (control = the `lineart` map of the source) + LCM-LoRA,
    6 steps, 512 px, guidance 1.0, CPU fp32, seed 7; three prompts (minimalist flat shapes, ukiyo-e woodblock
    contour, Art Nouveau stained-glass/botanical), ControlNet scale 0.9 / 0.75 / 0.6. Dark pixels thresholded to ink.
- Not run: Informative Drawings ONNX (`carolineec/informativedrawings` returns 401 on HF; the `lineart` annotator
  is that architecture, sourced from the controlnet_aux code, weights from `lllyasviel/Annotators`).
- Line-fitting metric: `pathMetrics` (`web/src/engine/smooth.ts`) on the engine's output walls versus the raw
  traced pixel arcs of the same label map: corners per metre, millimetres of curve tighter than 0.8 mm radius per
  metre ("tight"), minimum radius.
- First diffusion attempt (prompt said "red fox", no "monochrome") produced a coloured illustration, not line art
  (kept in `gen_v1/`). Fixed by prompt; this matters: guidance 1.0 ignores the negative prompt.

## 2. Weights, licences, time (hardware: 4 CPU cores shared with ~4 agents, 2 threads; timings are inflated)

| Model | Weights on disk | Licence (sourced from HF card) | Time per 512 px image (measured) | Browser? |
|---|---|---|---|---|
| TEED | 0.25 MB (`fal-ai/teed`) | MIT | 0.8-1.7 s PyTorch CPU | yes, trivially |
| PiDiNet | 2.9 MB | repo `lllyasviel/Annotators`: "other" | 2.5-4.5 s | yes |
| HED (ControlNetHED) | 29 MB | "other" | 1.3-2.1 s | yes |
| lineart (Informative Drawings arch.) | 17 MB | "other" | 1.8-2.7 s | yes |
| lineart_anime | 218 MB | "other" | 0.6-1.4 s | marginal (size) |
| SD-1.5 fp16 (unet 1.7 GB, TE 0.24, VAE 0.16) | ~2.1 GB | CreativeML OpenRAIL-M | 6 steps CPU | no |
| ControlNet lineart fp16 | 0.69 GB | OpenRAIL | | no |
| LCM-LoRA SD-1.5 | 0.13 GB | OpenRAIL++ | | no |
| SD stack total | ~2.9 GB | | **40-51 s** (median ~43 s), 6 steps; first try at guidance 1.5 was 31 s per step | no (GPU server) |
| Classical methods | 0 | n/a | 0.1-3.5 s | yes (opencv.js / own code) |

The Annotators repo licence is one "other" tag over many third-party weights; per-weight terms and training-data
caveats (HED/BSDS, PiDiNet/BSDS, Informative Drawings/photo+line sets, anime sketch data) are **not verified** and need
a legal read before shipping. The two diffusion checkpoints are research-usable but carry OpenRAIL use restrictions.
Memory: the SD stack peaked near 6.5 GB RSS and was OOM-killed twice on this 16 GB shared box (restart loop used).

GPU, sourced from the earlier desk note (`dct_inference.md`, not re-measured): serverless/GPU runs of this class are
quoted at a few seconds and roughly $0.002-0.03 per image; I did not verify a price this session.

## 3. Results (mean over 6 images; full per-image table in `table.md`)

Cells and wire length are what the engine produced at 305 mm. "Cells <3 mm2" is the sum over 6 images (the engine's
minimum feasible cell is 3 mm2; fewer is better). Smallest cell = mean of per-image minimum, mm2.

| Method | cells | wires | wire m | cells <3mm2 (sum) | smallest mm2 | gen s |
|---|---|---|---|---|---|---|
| adaptive threshold | 112 | 521 | 9.3 | 7 | 4.9 | 0.2 |
| Canny+close | 679 | 851 | 15.5 | 0 | 4.8 | 0.2 |
| k-means k=4 | 244 | 292 | 11.0 | 13 | 2.7 | 0.6 |
| k-means k=8 | 321 | 398 | 12.4 | 15 | 2.9 | 1.2 |
| k-means k=12 | 352 | 436 | 12.8 | 9 | 2.8 | 1.8 |
| SLIC+merge | 230 | 362 | 10.2 | 12 | 2.8 | 1.8 |
| Felzenszwalb | 407 | 523 | 12.9 | 52 | 2.5 | 0.7 |
| mean-shift+k8 | 330 | 428 | 12.2 | 16 | 2.5 | 2.8 |
| HED | 82 | 237 | 4.8 | 5 | 4.7 | 1.7 |
| PiDiNet | 39 | 104 | 3.2 | 5 | 6.0 | 3.4 |
| lineart | 600 | 999 | 13.5 | 117 | 2.1 | 2.5 |
| lineart_anime | 347 | 764 | 9.9 | 85 | 2.1 | 1.0 |
| TEED | 462 | 767 | 12.6 | 22 | 3.3 | 1.1 |
| SD1.5+CN+LCM minimalist | 227 | 408 | 9.6 | 2 | 6.2 | ~43 |
| SD1.5+CN+LCM ukiyo-e | 224 | 425 | 9.5 | 4 | 5.5 | ~43 |
| SD1.5+CN+LCM nouveau | 262 | 435 | 10.1 | 4 | 3.6 | ~43 |

Cells/length are not quality: a map can score "few cells" by missing the subject (PiDiNet on `hand_fox_ferns` gives 12
cells, a bare face outline) or "many cells" by drawing every leaf. The count that matters to a maker is how many of
them are meaningful, which is judged below by eye.

Photo and SVG rows (measured): on the SVG leaf-branch source (clean flat art) the simple routes win: k-means / threshold /
TEED give a faithful 18-110 cell design; HED/PiDiNet merge the leaf into blobs; the diffusion routes lose the leaves
(11-14 cells, nouveau adds a stray frame). Photo: classical region and Canny maps give hundreds of cells of
shadow/bark texture; PiDiNet/HED give 15-49 cells (deer outline plus big trees) but drop most of the scene.

## 4. What I saw (rule 8; sheets in `bench_gen/sheets/`, viewed: fox, owl, svg, hand_fox; heron and deer sheets generated but only skimmed through their numbers)

Sheets: `.../bench_gen/sheets/{ill_fox_forest,ill_heron_reeds,ill_owl_branch,hand_fox_ferns,photo_deer_clearing,svg_leaf_branch}.png`.
Each is a grid of engine previews labelled by method with cells/wires/length.

- **Noise:** Canny, adaptive, Felzenszwalb, lineart (hundreds of speckle cells; 31 cells under 3 mm2 on the fox),
  lineart_anime on busy art. These are not starting points; they need heavy merging.
- **Usable starting points, illustrations:** k-means 4/8 and mean-shift (fox/owl read clearly, subject cells are whole,
  but forest background is chopped into stripes); **HED and PiDiNet are the best "subject first" candidates**: the fox
  is one clean silhouette with face and tail lines and few background cells. They also delete detail a maker wanted
  (owl face spirals gone in PiDiNet).
- **Hand drawing:** classical gives dense hatching cells. HED/PiDiNet keep only the head outline. The three SD maps are
  the best here: face with ears, eyes, nose and a field of leaf-shaped cells, clean outlines, 0 cells under 3 mm2.
  This is the one place a generative route beat every other route visibly.
- **Are the three diffusion styles different interpretations? No, mostly texture changes.** Measured: cell counts
  224-262, wire length 9.5-10.1 m, mean smallest cell 3.6-6.2 mm2, the three share the same geometry because the
  control map pins topology (scale 0.6 to 0.9 did not free it). By eye on the fox and owl sheets, minimalist, ukiyo-e and
  nouveau are the same fox with slightly different line weight and hatching; nouveau at scale 0.6 changes the background
  cell pattern a little (honeycomb leaf cells) and adds stray frame marks; none redraws the animal in a flat/woodblock/
  whiplash manner. "Minimalist" is not minimal: it kept the busy forest. Opinion: to get kind-different results you need
  a much weaker control (img2img with low denoise or depth/segmentation control), longer prompts, an SDXL- or FLUX-class
  checkpoint or style LoRAs; I did not test those, so I cannot claim they would deliver.
- Prompt sensitivity is high: the first prompt returned colour art; the line map from a different annotator would
  change everything.

## 5. Line fitting (measured, 96 designs)

Mean over all designs, `pathMetrics` on engine output vs the raw traced arcs of the same ink:

| Source | corners/m output (raw trace) | tight curve mm per m output (raw) | min radius mm output (raw) |
|---|---|---|---|
| classical (48) | 36.6 (51.8) | 0.38 (4.27) | 0.68 (0.49) |
| learned maps (30) | 42.4 (57.9) | 0.74 (4.86) | 0.67 (0.49) |
| diffusion line art (18) | 13.9 (18.6) | 0.30 (2.33) | 0.75 (0.52) |

- The engine's own bend-aware smoothing removes about 90% of tight-curve length (4.3 to 0.4 mm/m) and a third of the
  corners whatever the source. That reduction is the same size for threshold, learned and diffusion inputs.
- Differences between sources are small compared to that: tight output is 0.3 (diffusion), 0.4 (classical), 0.7 (learned)
  mm/m; all are under 1 mm per metre. Learned maps are slightly worse than classical because their thin, faint lines
  produce more small wavy fragments (lineart tight/m is 0.7-1.1). Diffusion output has fewer corners because it draws
  fewer, longer strokes, a property of the picture, not better fitting of the same lines.
- Not covered: crossing/pinch checks (`findCrossings` ran inside the engine; no crossings reported to the harness),
  fit error to the "true" curve (no ground truth), and anything about copper-buildability.
- Conclusion: line fitting is determined by the engine (skeleton, smoothing, simplification). No model touched curve
  fitting here, and none of the 96 runs suggests one would help; a model only changes *which* lines exist.

## 6. Verdicts

**Candidate generation: moderate for browser-class models, large-but-conditional for diffusion, not enormous on this evidence.**
- Small learned edge nets (HED/PiDiNet/TEED, 0.25-29 MB, 1-4 s on CPU, fit a browser): moderate. HED/PiDiNet give a
  much better first candidate than a plain threshold on busy illustrations and photos (fox: 67-134 cells vs 205-1043;
  the subject is one clean shape) but fail on clean SVG art, where classical is as good or better, and they omit detail.
  A maker would use them as one extra tab, not as a pipeline. Gain over the best classical route: modest on 3 of 6 images,
  none on SVG, negative on small hand-drawn detail for PiDiNet.
- Diffusion + ControlNet: gives clean, closed, big-cell candidates on one image class (hand drawing: best of all 16
  routes), comparable results on illustrations, worse on SVG. The three styles were not genuinely different, which is
  what DCT7 asks for; so the "enormous diversity" prediction in the desk report is not supported by this setup. It costs
  2.9 GB, a GPU server (43 s/image on contended CPU), OpenRAIL conditions and an ops burden.
- So: the owner's "enormous" threshold is not met by what I could measure. The unmeasured upside (SDXL/FLUX-class, style
  LoRAs, low-control img2img) might change this; that would be a separate experiment.

**Line fitting: small.** The engine's smoothing does the work; the source of the ink moves the numbers by tenths of a
millimetre per metre. Spend effort on the engine (curve fitting, crossing checks), not models.

## 7. Caveats

- Test art is generated (sd-turbo) and from a simulated scan; 6 images; one seed; one threshold per detector; one
  control source; one prompt per style. Ink conversion (skeleton, 8-10 px) and the 305 mm / default-detail harness settings
  shape all numbers. Tuning per image could move any single entry.
- CPU timings are under 2-5x contention; GPU timings were not measured.
- Maker-quality judgments are mine, from sheets, not the owner's bench judgment (DCT note: AGENTS.md rule 8 is satisfied
  for four of six sheets in detail).
- Diffusion outputs from sd-1.5 are research artifacts only; none belong in the repository.
