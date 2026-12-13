# AGENTS.md: orientation for AI agents and new contributors

Read this first. Update section 5 whenever the state changes.

## 1. What this is

**David's Cloisonne Tool (DCT)** turns artwork into cloisonné you can build: gold wire bent along a
full-size pattern on a panel (first target 300 x 300 mm on 12 in copper), with cells filled with
coloured sand or other modern fills. Enamel comes later and must stay possible.

- **AI proposes, the human decides** (DCT2). The tool offers interpretations; the maker picks and
  edits.
- **Style comes from composition, not filters.** A style is a composition programme over scene
  layers (subject, horizon, water, supporting elements), not an image effect
  (`docs/DCT_PROPOSAL.md` section 4, `docs/DCT_GALLERY.md`).
- Three styles only, for now (DCT11): **Minimalist**, **Japanese-inspired**, **Art Nouveau**.
- DCT is a separate product from PokeCloisonne (`revDWD/pokecloisonne_v2`, the trading-card app).
  Borrow its ideas and code by copying; never change the card app for DCT's sake (DCT1, DCT8).

## 2. Map

| You need | Go to |
|---|---|
| Decisions so far | [docs/DECISIONS.md](docs/DECISIONS.md) |
| Proposal: models, styles, the 12 in piece, scale, architecture, roadmap | [docs/DCT_PROPOSAL.md](docs/DCT_PROPOSAL.md) |
| The style gallery (one heron, three styles) and the owner's verdict | [docs/DCT_GALLERY.md](docs/DCT_GALLERY.md) |
| Raw research behind the proposal | [docs/research/](docs/research/) |
| The first build: two heron plates, outline cleanup, build packages | [docs/FIRST_BUILD.md](docs/FIRST_BUILD.md) |
| Failure analysis on real pictures (leopard, squirrel): what matters, product assumptions | [docs/DCT_FAILURE_ANALYSIS.md](docs/DCT_FAILURE_ANALYSIS.md) |
| Phase 3: composed plates in three styles from four pictures; what works, what limits it, the candidate generator | [docs/DCT_PHASE3.md](docs/DCT_PHASE3.md) |
| Phase 4 discovery: 71 pictures, 213 automatic plates; which subjects, media and styles work | [docs/DCT_DISCOVERY.md](docs/DCT_DISCOVERY.md) |
| Exploration code (Python and node scripts, not the product) | [explore/README.md](explore/README.md), phase 3 in [explore/phase3/](explore/phase3/README.md), phase 4 in `explore/phase4/` |
| Deployment (static Cloudflare Worker, owner steps) | [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) |
| What came from the card app, and what changed | [UPSTREAM.md](UPSTREAM.md) |

| Code (`web/`, TypeScript, Vite) | Where |
|---|---|
| The piece profile (300 x 300 mm panel, 10 px/mm) | `web/src/core/piece.ts` |
| Outline engine, no DOM (picture -> ink -> design graph) | `web/src/engine/`: `ingest.ts`, `outline.ts`, `arcs.ts`, `raster.ts`, `gaps.ts`, `smooth.ts`, `spatial.ts` (segment grid) |
| Engine off the main thread | `web/src/core/derive.worker.ts`, `deriver.ts` |
| Editor model, review, checks, project file | `web/src/core/graph.ts`, `review.ts`, `checks.ts`, `crop.ts`, `session.ts` |
| Build package: wires from walls, labels, PDF writer, full-size pattern and tiles, build sheet, zip contents | `web/src/core/wires.ts`, `labels.ts`, `pdf.ts`, `fullsize.ts`, `buildsheet.ts`, `kitfiles.ts` |
| Editor UI | `web/src/main.ts`, `web/index.html`, `web/src/style.css` |

## 3. Rules that matter

1. **Browser only.** No API-dependent architecture, no server inference, no cloud-hosted model
   workflow (DCT9). Keep a seam where a server could plug in, but spend no effort on it.
2. **Say what is validated.** Label every claim bench-tested, measured in software, calculated or
   assumed. Nothing physical about DCT is bench-tested yet.
3. **No generated or third-party images in this repository.** It is public. Test art (original,
   generated with SD 1.5 under OpenRAIL-M) stays outside it; describe results in words and numbers.
   `.gitignore` blocks images under `explore/`.
4. **Look at the picture.** After any change to a style programme or the outline cleanup, render
   it and look. Scores are necessary, not sufficient.
5. **Fill is data.** Fill medium and colour are per-cell attributes; nothing may assume sand only
   (DCT6, DCT13).
6. **Anything that will be printed** (patterns, build sheets) gets an independent review by an
   agent that has not seen the work.

## 4. How work is organised

One lead agent delegates research, exploration and independent review to sub-agents. The owner
prefers sub-agent work on less expensive models where possible. Sub-agents get non-overlapping file
ownership. Commit small, one concern per commit, and say whether the change was software-checked
only.

## 5. Current state

- 2026-12-05 to 2026-12-07: research and exploration happened in the card repository (its
  `docs/STUDIO_PROPOSAL.md`, then `docs/DCT_PROPOSAL.md` and `docs/research/dct_*.md`, copied here).
- 2026-12-07: style gallery. Four plates per style from one heron, plus reliability runs on a
  painted heron and a fox; independent review. The styles are clearly different; the weak link is
  the shared subject outline (`docs/DCT_GALLERY.md`).
- 2026-12-08: owner's verdict (DCT14, DCT15). The direction is right. The owner will build
  **Minimalist M3** and **Japanese-inspired J3a** first. This repository was seeded with the
  exploration code (`explore/`).
- 2026-12-08: heron outline cleaned (smooth tail, deliberate J3a wing wires) and full-size build
  packages made for M3 and J3a (`docs/FIRST_BUILD.md`; code in `explore/gallery/build/` and
  `explore/gallery/kit/`). Independently reviewed twice; delivered to the owner. Waiting on the
  owner's build.
- 2026-12-08: roadmap phase 1 (`docs/DCT_PROPOSAL.md` section 8). The card app's `web/` was copied
  (`UPSTREAM.md`) and turned into DCT: a 300 mm piece profile at 10 px/mm, the engine in a Web
  Worker, zoom and pan, a 40 Mpx project cap, and a build package made in the browser (full-size
  pattern on 13 x 19 in and on Letter tiles, build sheet, pattern SVG, project file) in place of the
  card's fixtures. The package's PDFs were independently reviewed. Software-checked only.
- 2026-12-10: the owner deployed DCT at `dct.abbydavid.com` (`docs/DEPLOYMENT.md`). Deploy only from
  this repository's `web/`: the same commands in the card repository deploy the card site.
- 2026-12-10: the owner tried two real pictures (a leopard painting, a squirrel photo) and both
  failed. Failure analysis in `docs/DCT_FAILURE_ANALYSIS.md`: the tool has never made a design
  decision; finding the subject is easy, deciding what matters and drawing it is not. No
  implementation change until the owner has seen the analysis and the proposed experiment.
- 2026-12-11: phase 3 (DCT16 to DCT19), offline prototypes only. The stages are scene, designed
  line, faces and identifiers, then one composition programme per style. Together they made twelve
  plates: leopard, squirrel, heron and fox in three styles. Result in `docs/DCT_PHASE3.md`:
  - The styles are clearly different, and the composition decisions work. The average independent
    score is 3.2 of 5.
  - The limit is the subject drawing, which is still a smoothed trace.
  - Every plate was hand-tuned, so generality is unproven.
  - Waiting on the owner's answers in its section 6 (which subject route to test next).
- 2026-12-11: the owner chose discovery before architecture (DCT20 to DCT22). Phase 4 ran the
  automated approach, with no per-picture tuning, on 71 pictures in three styles: 213 plates. They
  were scored by four blind reviewers and by measurement. Result in `docs/DCT_DISCOVERY.md`:
  - Landscapes and bold single silhouettes work; groups, vintage cards, ink, plants with sprays,
    and canids or bears fail.
  - The subject drawing, mostly the cut-out, decides the plate.
  - Japanese-inspired and Art Nouveau tie, and Minimalist is weakest.
  - The choice between templates and AI redraw is still open.
- 2026-12-13: the first manufacturability pass now flags cells that vanish or split under assumed
  inward wire-thickness and fill-clearance offsets, and a research-only local compare-and-choose
  page was added for imported Phase 4 candidates. Software-checked only; no physical claims.
- 2026-12-13: DCT23 permits one time-boxed segmentation diagnostic to separate subject finding
  from subject drawing without reopening DCT9. The session prepared the external data/model
  handoff but did not run an arm or reach its blind-review gate. In parallel, per-family canid,
  ursid and antlered-ungulate subject rules were prototyped from maker clicks; their composer
  renders and blind review remain unrun. These picture-derived fixtures stay outside the repo.
- Not built: regional re-derivation (the whole ink is derived again after each edit), a
  piece-scaled default for the detail slider (still the card's), styles and the subject layer in
  the app (phase 3), fill media other than sand.
