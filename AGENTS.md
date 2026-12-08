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
| Exploration code (Python and node scripts, not the product) | [explore/README.md](explore/README.md) |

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
- Not built: the browser app (roadmap phase 1 in `docs/DCT_PROPOSAL.md` section 8).
