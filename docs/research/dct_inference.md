# DCT inference architecture: download, serverless, or hosted

Desk research for "David's Cloisonne Tool" (DCT). Date 2026-12-05. No code changed.
Companion: a separate agent *measures* model quality on CPU; this note covers architecture,
cost, latency and published evidence. It does not claim any measurement of our own.

Labels: **[S url]** sourced (a search result or page read this session); **[S-sec]** sourced
only from a search-engine summary, not the primary page; **[C]** calculated here; **[O]**
opinion; **[U]** unverified, from memory or earlier repo reports. Several vendor sites
(replicate.com, fal.ai, developers.cloudflare.com) could not be fetched in this session
(network allow-list), so every price below is from search summaries and must be re-read on the
live page before anyone budgets. Prices in this field move monthly.

## 0. Direct answers to the owner's questions

**Why must the models be downloaded?** They need not. Downloading is the price of D13
("nothing leaves the browser"): if the picture stays on the device, the arithmetic has to run
on the device, so the weights must travel to it. Models that fit are small distilled ones
(about 1 to 250 MB). [O]

**Is server-side inference impossible, or merely excluded by D13?** Merely excluded by D13, a
decision and not a technical limit. A Cloudflare Worker can proxy to any GPU API and hold the
key as a secret [S-sec: Workers secrets are standard; Workers AI also callable from a Worker].
Cloudflare static assets cap at 25 MiB per file (cited in `STUDIO_PROPOSAL.md` 4.2), which is a
further practical pressure on in-browser weights, not on server-side. [S in repo]

**What does each model buy?** See sections 3 and 5. One line: *server-side buys capability
the browser cannot host* (diffusion restyling, text-prompted detection, a VLM that understands
the scene). It buys only a *few points of mask accuracy* over what already runs in the browser.

**How long do downloads take?** Section 2: a 14 MB click-segmenter is 2 to 11 s once; a
150 to 250 MB model is 6 s on fast broadband but 2 to 3 minutes at 10 Mbps. Cached after.

**Expected improvement** (one line each, [O], detail in section 5):
- Subject extraction: small for the same click workflow (a few mIoU points), large if
  "name the subject, get a mask without clicking" is wanted (needs detector or VLM, server-side).
- Candidate generation: large and qualitative. Only diffusion/ControlNet and a VLM make the
  *interpretations* differ in kind. Browser models cannot.
- Line fitting: ~none from models. Our engine, curve fitting and Clipper2 are the tools.
- Segmentation quality: modest on benchmarks, moderate on messy illustration and photos.

## 1. Architecture options compared

Per-image costs are for one typical interactive step (a segmentation or one restyle), not a
whole session. "Maintainer burden" assumes one person.

| | (a) In-browser | (b) Serverless GPU API | (c) Own GPU server | (d) Local helper | (e) Hosted frontier VLM |
|---|---|---|---|---|---|
| Per-image cost | $0 (user's device) | SAM-class: about $0.0007 (Replicate original SAM, 1492 runs/$ [S-sec replicate.com/cbx1/sam-vit-h]) to $0.005 (fal SAM 3, per unit [S-sec fal.ai/pricing]). Diffusion: FLUX dev $0.025/megapixel on fal [S-sec fal.ai/pricing.md]; BiRefNet $0.0025 on one list, conflicting with a $0 listing on fal [S-sec prodia.com/pricing]. Modal L4 $0.000222/s [S-sec morphllm.com/modal-pricing] so a 10 s job is about $0.002 [C] | Idle cost dominates: L4-class $0.80/h on Modal [S-sec], i.e. about $580/month always on [C]. Scale-to-zero reduces to the per-second rates in (b) | $0 to us | Claude: Haiku-class about $0.5 to $1 per M input tokens, Sonnet 5 $2/$10 per M [S-sec platform.claude.com pricing; the pages disagree on exact figures]. A 1000x1000 image is about 1300 input tokens (w*h/750, Anthropic's documented rule [U]) so [C] about $0.003 plus a 1k-token answer about $0.01. Gemini Flash image input listed at $0.0006 for 1120 tokens [S-sec cloud.google.com pricing] |
| Cold start | Download (section 2) plus model init 1 to 10 s [U, not measured] | 0 s on warm "run" APIs; tens of seconds on a cold custom container [U]; Modal bills per second and sources disagree on whether start-up is billed [S-sec] | None if always on; scale-to-zero same as (b) | Install once; none after | 0 |
| Per-call latency | SAM-style encoder: 0.1 to 1 s on WebGPU, several seconds on WASM [U; the CPU agent will measure]. SAM 2 ONNX READMEs quote 2 to 10 s encoder ranges unbenchmarked [S-sec huggingface.co/SharpAI/sam2-hiera-tiny-onnx, from studio_tools.md] | SAM-class 0.3 to 2 s plus upload; SDXL/FLUX-class restyle 3 to 15 s [O/U] | same | local GPU: like (c); CPU: slow | 2 to 15 s for a described scene [O] |
| Models | Distilled only, under about 250 MB practical | Anything on the platform's catalogue or a container you push (SAM 2.1 L, Grounded-SAM, BiRefNet, SDXL+ControlNet, IP-Adapter, Florence-2 L, open VLMs) | Anything | Anything the user's machine can hold | Closed VLMs only; read and describe, never trusted for pixels |
| Privacy | Best: nothing leaves | Image goes to a third party (and often to its GPU provider); retention terms vary per vendor [U] | Image goes to our server, plus its host | Leaves the tab, not the machine | Image goes to Anthropic/Google/OpenAI under API terms |
| Maintainer burden | Low-medium: model files, licences, WebGPU quirks, memory | Low for hosted "run model X" APIs; medium for custom containers | High: drivers, images, uptime, abuse control | High for users (install), low for us | Lowest: one HTTPS call |
| Failure modes | Tab OOM on 4 GB devices, WebGPU absent on Linux/Android/Intel Mac [S-sec web.dev, per proposal 4.2], slow first visit | Vendor price/model churn, queue delays, 2-request concurrency limits on entry tiers [S-sec markaicode fal pricing], cost abuse if the proxy is open | Uptime, a single point of failure, cost while idle | Support burden, OS differences, user must install | Hallucinated boxes and coordinates, refusals, non-determinism, price changes |
| Fit with Cloudflare static site | Native | Worker `fetch()` to vendor with key in Worker secret; need auth/rate limit/size cap to stop bill abuse. Workers AI is a catalogue option with no extra account | Worker proxies to it (tunnel or public URL) | Page talks to `127.0.0.1` | Worker proxies, key in secret; response cache by image hash |

Cloudflare Workers AI specifically (sourced, partial): the catalogue lists an object
detector (`@cf/facebook/detr-resnet-50`, Beta, COCO-trained), Llama 3.2 vision (11B), FLUX.2
text-to-image with multi-reference, third-party image-edit entries (Pruna P-Image-Edit,
P-Image-Upscale) and larger vision LLMs such as Kimi K2.6; billing is in neurons, $0.011 per
1,000 neurons on paid, with unit pricing per model [S-sec developers.cloudflare.com
workers-ai models and pricing pages]. I found **no SAM, Grounding DINO or ControlNet** in it
[S-sec; absence from search results is weak evidence, check the live catalogue]. So Workers
AI is convenient for "VLM art director" and maybe a restyle, but not a segmentation answer.
Custom models would need another vendor or Cloudflare "Run Any Model", whose availability I
could not confirm.

My reading [O]: for DCT, (b) plus (e) behind one Worker proxy dominate on capability per hour
of maintainer time. (c) only wins at sustained volume, which a prototype does not have. (d)
is a fallback for privacy-sensitive users, not a first build.

## 2. Download maths (in-browser candidates)

Time = size x 8 / bandwidth [C]; real throughput is typically 60 to 80% of nominal [O], so
add roughly a third. Sizes are the least certain column: marked [U] unless sourced.

| Model | Size (quantised) | 10 Mbps | 50 Mbps | 200 Mbps | Notes |
|---|---|---|---|---|---|
| TEED / PiDiNet edge net | under 1 MB [U, studio_tools.md] | <1 s | <1 s | <1 s | Trivial |
| SlimSAM-77 | about 14 MB INT8 [S-sec xevion.dev/projects/websam; the page calls it WASM-oriented] | 11 s | 2.2 s | 0.6 s | Apache-2.0 per repo report |
| Depth Anything V2 Small q8 | about 28 MB [U] | 22 s | 4.5 s | 1.1 s | Photos only; Small weights Apache-2.0 |
| MobileSAM | about 40 MB [U] | 32 s | 6.4 s | 1.6 s | 9.8M params [S-sec arxiv 2402.05008 table] |
| EfficientSAM-Ti | about 40 MB [U]; 25.3M params for the S variant [S-sec same table] | 32 s | 6.4 s | 1.6 s | |
| SAM 2.1 Tiny | about 150 MB [U] | 120 s | 24 s | 6 s | Community ONNX ports are fragile (an ORT optimizer crash was reported) [S-sec 11ty-site webgpu-sam2] |
| Florence-2 base q4 | not confirmed; a different INT8 base-ft export is about 270 MB [S-sec huggingface.co/Heliosoph]. Assume 150 to 300 MB [U] | 120 to 240 s | 24 to 48 s | 6 to 12 s | MIT |
| Small VLM (SmolVLM-class q4) | 250 to 600 MB [U] | 200 to 480 s | 40 to 96 s | 10 to 24 s | Weak at art direction [O] |

Returning visitors: cached in the Cache API/OPFS, load time becomes disk read plus session
creation, a few seconds [O]; the cache can be evicted under storage pressure [U].
Only cost is first visit, but a person who is deciding whether to try a new tool will often not
wait two minutes [O].

Device limits [O unless sourced]: a mobile or low-end laptop tab commonly dies around 2 to 4
GB; WebGPU buffer limits restrict single large tensors; SAM-class encoders working at
1024 px need hundreds of MB of activations. WebGPU coverage: Chrome/Edge, Safari 26, Firefox
(Windows, Apple silicon); gaps on Linux, Android, Intel Mac [S-sec web.dev Nov 2025, quoted in
`STUDIO_PROPOSAL.md` 4.2]. Static-asset limit: 25 MiB per file, so anything above that needs
sharding [S in repo].

Verdict [O]: under about 50 MB is tolerable as an opt-in. Above 150 MB the download is a
product decision, not a footnote. Everything that makes DCT *different* (diffusion, a good VLM)
is far above that line.

## 3. What only works server-side, and why it matters

| Capability | Why not in-browser | What it gives each of the four areas |
|---|---|---|
| SAM 2.1 Large | Hundreds of MB, multi-second encoder on a laptop | Subject: a few points better masks; cleaner thin structures (stems, antennae). Segmentation: finer boundaries |
| Grounded-SAM (Grounding DINO + SAM) | No reliable browser port; DINO about 700 MB [U, studio_tools.md] | Subject: **type "heron" or "the large leaf", get a mask**; no click needed. Segmentation: semantic groups |
| Florence-2 Large | 0.77B params [S huggingface.co/microsoft/Florence-2-large] | Subject: captions, phrase grounding, region masks in one model. Cheaper than a frontier VLM, less capable at "art direction" |
| BiRefNet | About 220M params [U]. Code and main weights MIT per a mirror card, which also warns some training data are research-only [S-sec huggingface.co/fastforks/birefnet]. **RMBG-2.0 is derived from it and is CC BY-NC** [S-sec huggingface.co/briaai/rmbg-2.0]: do not use. Read the official repo LICENSE before shipping | Subject: best-in-class salient-subject cut-out for photos and rich illustrations, fine hair/leaf edges |
| Diffusion + ControlNet (lineart, canny, scribble, depth) | 2 to 12 GB weights and a GPU | **Candidate generation**: take a photo or colour illustration and redraw it as line art or a simplified shape set while preserving composition. This is the only generic route to "photo to usable outline" |
| Style reference: IP-Adapter, style LoRAs, prompts | Same | **Candidate generation**: Art Nouveau (whiplash curves, flat fields), Japanese woodblock (bold keylines, flattened colour), Minimalist (few cells). These are genuinely different interpretations of one subject, not threshold sliders |
| Open vision-LLMs (Qwen-VL, Llama 3.2 Vision, etc.) | 8 to 70B params | Art-director role cheaply and privately-ish (self-hosted) |
| Frontier VLM API | Closed | Best scene understanding: subject list, hierarchy of importance, what to drop for a 12 x 12 in piece, "this lily has 6 petals; keep 4 for wires" |

Caveat on diffusion [O, important]: a model redrawing a picture changes it. Output lines wander
and cells appear that were not in the source. For a wired object the redraw must pass through
the same ink-to-cells pipeline and the maker must review it. "AI proposes, human decides" fits;
"AI draws final wires" does not. Training-data terms for some line-art models (Informative
Drawings, Anime2Sketch) are unclear [from studio_tools.md]; hosted diffusion licences vary
(FLUX dev is non-commercial; FLUX schnell Apache-2.0) [from STUDIO_PROPOSAL.md; recheck].

## 4. Published evidence

All numbers are from papers or leaderboards as returned by search, not rerun by us. Treat
cross-paper comparisons as indicative only (prompt protocols differ).

**Click/box segmentation**
- COCO single-click mIoU, SAM ViT-H: 58.4; LVIS: 59.2. EfficientViT-SAM-XL1 59.8 / 56.6
  [S-sec arxiv.org/html/2402.05008v2].
- COCO box-prompt AP (instance segmentation via detector boxes): SAM-H 46.5, EfficientSAM-S
  44.4, MobileSAM 38.7 [S-sec same table]. Params (M): SAM-H 641.1, EfficientSAM 25.3,
  MobileSAM 9.8.
- EfficientSAM-Ti beats MobileSAM by 1.9 mIoU on 1 click and 1.5 on 1 box on COCO
  [S arxiv.org/pdf/2312.00863]. EdgeSAM claims 1 to 2 mIoU over both [S-sec arxiv.org/pdf/2312.06660].
- SAM 2 vs SAM, SA-23 suite, 1-click mIoU: 58.9 vs 58.1 trained on SA-1B only; 61.9 with SAM 2's
  full data mix; a secondary summary gives 63.5 for Hiera-L [S-sec wizwand.com/sota/segment-anything-on-sa-23-image;
  emergentmind; arxiv.org/html/2408.00714v1]; the paper claims about 6x faster.
- **SlimSAM: I found no independent mIoU table.** Its own claim is pruning SAM to a few percent
  of parameters with small loss [S-sec survey arxiv.org/pdf/2410.04960]. The CPU agent's
  measurement is the best evidence available.

**Detection and grounding**
- Grounding DINO: 52.5 AP on COCO zero-shot, 26.1 mean AP on ODinW zero-shot
  [S-sec arxiv.org/abs/2303.05499]. DINO 1.5 Pro (hosted-API only): 54.3 COCO, 55.7 LVIS-minival
  [S-sec arxiv 2405.10300].
- Florence-2-large: 37.5 COCO val mAP zero-shot [S huggingface.co/microsoft/Florence-2-large].
- Grounded-SAM chains the two; no combined benchmark found [S-sec github.com/idea-research/grounded-segment-anything].

**Edges / line extraction**
- BSDS500 ODS: Canny 0.611 (OIS 0.676); human 0.800; HED about 0.798 (one paper), RCF 0.811,
  recent transformer edge nets about 0.84 [S-sec arxiv.org/pdf/2408.10527, arxiv 1807.06621,
  arxiv 2404.04856]. I could not retrieve TEED's and PiDiNet's own numbers this session (paper:
  arxiv 2308.06468); they are reported to be close to HED at a fraction of the size [U].
- Caution [O]: BSDS500 measures *natural-image object boundaries against human annotators*,
  not "usable cloisonné outline". Any edge-model benefit for DCT must be judged by eye on our
  test set (AGENTS.md rule 8).

**Salient-object / dichotomous segmentation**
- BiRefNet on DIS5K validation: MAE 0.0325, max F-beta 0.9074 (full), lite variant 0.0446 /
  0.8620 [S-sec huggingface.co/fastforks/birefnet]. No same-protocol number for a browser-sized
  model found.

**VLM scene understanding**
- No public benchmark measures "can this model pick the 5 subjects that should become wired
  cells". I found none and claim none. [O] Treat as a prototype experiment.

**Line fitting**: no model benchmark exists or is relevant. See below.

## 5. Translating the evidence into expected improvement for DCT [O throughout]

| Area | In-browser (SlimSAM, TEED, optional Florence base) | Server-side step up | Size of improvement | Why |
|---|---|---|---|---|
| **Subject extraction** | Click-to-mask works on clear subjects. SAM-family gap SAM-H to MobileSAM/EfficientSAM is about 2 to 8 points on COCO AP and about 1 to 2 mIoU between small variants [S-sec above] | SAM 2.1 L (+ a few mIoU); Grounded-SAM or a VLM turns "click" into "name it"; BiRefNet for photo cut-outs | Same workflow: **small**. Removing the click and handling multiple subjects: **large** (workflow, not metric) | Mask quality is already near the ceiling for a person who can click twice; what the owner lacks is automatic proposals. The repo's earlier automatic search found the subject on only 2 of 5 cards [from STUDIO_PROPOSAL.md 5] |
| **Candidate generation** | Classical colour/edge candidates only; edge nets add "photo to lines" | Diffusion+ControlNet restyle; IP-Adapter/style prompts; VLM proposes what to simplify | **Enormous for the stated goal.** In-browser cannot produce Art Nouveau vs woodblock vs minimalist from one subject | Style differences are semantic (line weight, ornament, flat fields), not thresholds. Only generative models and a VLM supply them |
| **Line fitting** | Our engine (`smooth.ts`, ink to graph), a Schneider-style curve fitter, Clipper2 offsets | Nothing | **~None from AI** | Fitting wires is geometry with manufacturing constraints (radius, spacing). Models output pixels; we already have the owner's measure ("fewer edits") [AGENTS.md]. Put effort in curve fitting, simplification, crossing checks, not models |
| **Segmentation quality (cells)** | Moderate for illustrations | SAM 2.1 L / BiRefNet for fine boundaries; a VLM for grouping | **Modest** on boundaries, **moderate-to-large** on grouping of regions into meaningful cells | Boundary accuracy is saturating at a few points between model sizes; deciding *which* regions matter is the unsolved part |

Honest limits: (1) I cannot predict SlimSAM versus SAM 2.1 L on *line art*; SAM-family models
were trained on photos [from studio_tools.md]. The CPU measurement should answer it.
(2) Redrawn art is only as good as the human's review step. (3) Photographs stay hard
whatever the architecture.

## 6. Privacy statement the owner could adopt (draft)

"DCT is an experimental tool. When you ask for AI-assisted suggestions, a reduced copy of your
artwork (at most 1024 pixels on its longest side) is sent over an encrypted connection to a
service that runs the model, and the result comes back to your browser. We do not keep your
image: the proxy holds it in memory only for the request, writes no copy, and logs only a
timestamp and the model used. The vendors we call process the image under their API terms and
may retain it for a short period for abuse monitoring; we name each one in the app. Nothing is
sent until you press a button that says so. Classical tools (outline, colour regions, editing,
kit) run entirely in your browser and send nothing. Do not upload artwork you do not have the
right to share. You can delete your local project at any time." [O: confirm each vendor's
retention terms before publishing; some API vendors offer zero-retention options, which should
be selected where available.]

## 7. Recommendation

Where is the improvement "enormous" enough to justify revisiting D13? **Only in candidate
generation (diffusion/ControlNet + style references, plus a VLM art director) and in
no-click subject finding (Grounded-SAM or VLM).** For mask accuracy, edge extraction and line
fitting, in-browser models or our own code are close to what a server would give, so complexity
is not justified there.

First DCT prototype (hybrid, minimal):
1. **Keep everything deterministic in the browser** (outline engine, editor, review, kit,
   classical candidates, curve fitting). No downloads at all by default.
2. **One Cloudflare Worker proxy** with secrets, per-IP rate limit, 1024 px/4 MB cap, a
   daily spend cap, and no image logging. Opt-in per call, with the privacy text above.
3. **(e) VLM art director first**: Claude (or Gemini Flash) returns JSON: subjects, importance,
   proposed simplifications, three style briefs. Roughly $0.01 to $0.02 per call [C]. Cheapest
   and most capable single addition, and it never touches pixels.
4. **(b) One hosted GPU endpoint for masks and for restyle**: SAM 2.1/Grounded-SAM on a
   "run model" API (Replicate/fal, cents or less per call), and SDXL or FLUX + lineart/canny
   ControlNet with a style prompt, 3 to 4 variants at roughly $0.02 to $0.10 per set [C from FLUX dev
   $0.025/MP; SDXL on Modal/fal cheaper]. Every output re-enters the existing ink pipeline.
   Prefer a vendor-hosted endpoint over our own container; avoid (c) until volume exists.
5. **Browser-optional**: SlimSAM-77 (14 MB) and TEED for click-refinement and offline use. Not
   required for the prototype; add only if the CPU test shows the quality is adequate.
6. Skip (d) unless privacy-sensitive users appear. Do not use RMBG (non-commercial), FLUX dev for
   commercial output, or Ultralytics/AGPL models.

Estimated per-session cost for the flagship vignette [C, rough]: 1 VLM call (0.01) + 2 to 3
masks (0.01) + 3 style sets (0.15) is about $0.20 to $0.40 per artwork. Cheap enough to
absorb in a prototype; set a daily cap.

## Questions for the owner

1. Is "image sent to a third-party AI vendor, on an explicit button, with a stated privacy
   text" acceptable, or must it be our own server only (then (c) and self-hosted open models)?
2. Is the artwork ever commercial or someone else's? That decides FLUX dev versus schnell,
   BiRefNet versus nothing, and whether retention terms matter.
3. Budget ceiling per month and per artwork for the prototype? And willingness to put a card
   on one vendor (fal/Replicate/Modal)?
4. Which vendors do you already have accounts or credits with (Anthropic, Google, Cloudflare)?
5. What counts as success for "style engine": three distinguishable candidates judged by you,
   or fewer edits to reach "ready"? (The former needs diffusion; the latter may not.)
6. Should the 12 x 12 in nature vignette be the first test input, and may we use it (with
   AGENTS.md rule 5: original art only in the repo) as a local-only evaluation file?
7. Is a first visit that downloads 15 MB acceptable for offline click-refinement, or should
   the prototype be download-free?
