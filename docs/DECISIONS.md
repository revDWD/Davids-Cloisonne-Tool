# Decisions

Copied from `revDWD/pokecloisonne_v2` `docs/DECISIONS.md` on 2026-12-08; from here on this file is the
record for David's Cloisonne Tool. Decisions D1 to D31 there belong to the card app and apply here only
where a DCT decision says so.

## David's Cloisonne Tool: a separate product (owner, 2026-12-05)

The owner's answers to `STUDIO_PROPOSAL.md` section 10. They apply to the new product only; **none
of them changes a PokeCloisonne decision above.** PokeCloisonne stays as it is: the specialised,
validated card product.

| # | Decision | Notes |
|---|---|---|
| DCT1 | **Separate product, separate deployment.** PokeCloisonne (pokecloisonne.abbydavid.com) is kept as is. A second project on its own subdomain, working name **David's Cloisonne Tool**, is the experimental platform. Technology, workflow, editor, review, build sheets, tooling generation and project concepts are reused wherever possible | Reverses the proposal's "same product" recommendation. Generalisation work must not destabilise the card workflow. Repository form (separate repo, shared-core monorepo, or fork with shared libraries) under evaluation: `research/dct_repo_strategy.md` |
| DCT2 | **D11 reopened for David's Cloisonne Tool:** model-assisted candidate generation is in scope. AI proposes; the human decides | D11 still holds for PokeCloisonne |
| DCT3 | D13 (nothing leaves the browser) and model downloads: **not decided.** The owner wants a practical comparison of in-browser and server-side inference first, and values capability over purity: revisit assumptions if the gain is large, avoid complexity if it is marginal | `research/dct_inference.md`, `research/dct_bench_segmentation.md`, `research/dct_bench_generation.md`; synthesis and recommendation in `DCT_PROPOSAL.md` section 3 |
| DCT4 | Input priority: 1 illustrations, 2 hand drawings, 3 SVG artwork, 4 logos, 5 photographs. Photographs stay in scope as a long-term objective, not a launch requirement | |
| DCT5 | First piece: about **12 x 12 in (305 x 305 mm), nature vignette (forest, wildlife, botanical), on copper.** Do not optimise around card dimensions | `research/dct_manufacturing.md`, `research/dct_scale.md` |
| DCT6 | **Fill media: both modern (coloured sand, resin, other modern fills) and traditional (vitreous enamel).** The architecture must not assume one filling method, even if early manufacturing assumptions differ | |
| DCT7 | Flagship styles, in order: **Minimalist, Japanese-inspired, Art Nouveau.** The goal is genuinely different artistic interpretations of the same source image, not smoothing | `research/dct_style_*.md` |

### Owner's decisions on the round-2 findings (2026-12-07)

| # | Decision | Notes |
|---|---|---|
| DCT8 | Repository: separate project, **`Davids-Cloisonne-Tool`** (created by the owner). PokeCloisonne is not restructured; ideas and code are borrowed where useful; any shared core waits until both mature | `research/dct_repo_strategy.md` |
| DCT9 | **No API-dependent architecture, no server inference, no cloud-hosted model workflow.** Browser-first. Keep investigating SlimSAM, PiDiNet and TEED. Keep the server seam in the architecture, but spend no implementation effort on it | `DCT_PROPOSAL.md` section 3 |
| DCT10 | The first milestone is **artistic**: can the tool generate compelling cloisonné interpretations? The 12 in tooling workflow is the long-term goal, not the current focus | |
| DCT11 | **No new styles for now.** Develop only what showed promise: Minimalist (silhouette; subject + horizon), Japanese-inspired (sparse off-centre; emblem; wave treatments), Art Nouveau (halo; poster; vein structures; organic framing). Three excellent styles over ten mediocre ones | `research/dct_style_*.md` |
| DCT12 | **First demonstration:** one canonical source image (heron, stork, crane, fox, woodland or marsh) that reliably becomes a Minimalist, a Japanese-inspired and an Art Nouveau interpretation, meaningfully different from each other | Next step: a gallery from one source image, judged on composition and manufacturability |
| DCT13 | Fill stays data-driven and medium-agnostic. The owner's current workflow: **gold wire and coloured sand / modern fills**; no kiln yet. Nothing may lock out enamel later | |

### Owner's verdict on the style gallery (2026-12-08)

| # | Decision | Notes |
|---|---|---|
| DCT14 | The three styles are **the right direction**. The artistic milestone (DCT10, DCT12) is met | `DCT_GALLERY.md` |
| DCT15 | The owner will **build two plates first**: Minimalist M3 (silhouette on a low horizon with a water band, the "two horizon wires" plate) and Japanese-inspired J3a (off-centre heron, red sun, reeds, flowing water). Work now moves to the `Davids-Cloisonne-Tool` repository: clean the subject outline, then full-size build packages for these two plates | Choice of J3a over J4a (also with a red sun) is read from "the japanese one with the red sun"; J3a was the one shown in the gallery's top row |


### Owner's direction after the failure analysis (2026-12-10)

| # | Decision | Notes |
|---|---|---|
| DCT16 | The diagnosis is accepted: the failure was a lack of **artistic interpretation**, not manufacturability, segmentation or tracing quality. "An accurate outline is not a designed line" is the core challenge of DCT | `DCT_FAILURE_ANALYSIS.md` |
| DCT17 | **No user-tracing workflow as the primary direction.** DCT exists to find out whether artistic interpretation itself can be assisted; "the user draws, the tool manufactures" is PokeCloisonne's job. A click or box to confirm the subject remains acceptable (DCT2) | Overrides the recommendation in `DCT_FAILURE_ANALYSIS.md` section 7 |
| DCT18 | The goal is **"generate artistic cloisonné compositions from identified subjects"**, not "convert photos into outlines": one source image, three recognisably different interpretations (Minimalist, Japanese-inspired, Art Nouveau), the user chooses. A good candidate feels intentionally designed, not faithfully traced | |
| DCT19 | Phase 3 continues with a shift in emphasis: subject identification, layer identification, **composition generation**, **style generation**. For now, no significant effort on improving photo tracing or on manufacturing systems | Work is artistic first; aggressively delegated |
| DCT20 | **Product discovery before architecture.** Neither subject route (designed templates or AI redraw, `DCT_PHASE3.md` 5b) is chosen yet: four pictures are too few. Phase 4 runs the automated approach on a broad test set (wildlife, nature scenes, botanical, artwork) in all three styles, and looks for patterns. Which subjects, media and styles work, and which fail? The question is "what does this system naturally excel at?" | Owner, 2026-12-11 |
| DCT21 | Server inference is **not** reopened (DCT9 stands) | Owner, 2026-12-11 |
| DCT22 | Four to seven feature clicks per picture are acceptable **during research**, as maker input, if they help us learn. This does not change DCT17 for the product | Owner, 2026-12-11 |

### Diagnostic follow-up to phase 4 (2026-12-13)

| # | Decision | Notes |
|---|---|---|
| DCT23 | **DCT16 and DCT19 are relaxed for one segmentation diagnostic only:** run SlimSAM, SAM 2.1 Large and BiRefNet on the same Phase 4 inputs to separate a subject-finding failure from a subject-drawing failure. This does not change DCT9 (browser only) or make server inference a product direction; a server-only model remains diagnostic only | Evidence: Phase 4 has 24/71 subject failures, but mask leakage and poor family/pose drawing are currently mixed together (`DCT_DISCOVERY.md`). Continue into browser-sized variants only if at least 6/24 recover with recognisability and appeal >=3 and there are no new failures. Reverse this relaxation if the gate fails: stop segmentation emphasis and return to designed-subject recovery; the diagnostic cannot become an open-ended photo-tracing programme without a new decision |
