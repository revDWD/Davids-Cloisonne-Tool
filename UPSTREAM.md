# Upstream ledger

DCT was started as a copy of the PokeCloisonne card app. This ledger records what came from which
card commit, so later fixes can be compared in either direction. Copying is one way: DCT never
changes the card repository (DCT1, DCT8).

| Date | From `revDWD/pokecloisonne_v2` | What | Changed on arrival |
|---|---|---|---|
| 2026-12-08 | `81eda00` (the card's default branch head; the deployed card app is at or before this commit) | `web/` whole: engine, core, editor UI, tests, CAD worker | `web/wrangler.jsonc` renamed to the `davids-cloisonne-tool` Worker, card route removed; package name changed. Nothing else |

Phase 1 then changed the copy as follows (2026-12-08). Fixes to the shared engine should still be
compared with the card app; everything listed here is DCT's own.

- **Removed:** `web/src/cad/` (OpenSCAD worker), `public/fixtures`, `public/openscad`,
  `scripts/prepare-openscad.mjs`, `core/{card,gate,guide,kit,scad,sheet}.ts` and their tests.
- **Moved:** `stitch()` from `core/scad.ts` to `core/stitch.ts` (used by `review.ts`). The card's
  crash on crossing strokes ("wire walls do not form one continuous chain") is avoided in the
  package because `core/wires.ts` rebuilds wires from walls and never throws; `review.ts` still uses
  `stitch()`.
- **New:** `core/piece.ts`, `pdf.ts`, `wires.ts`, `labels.ts`, `fullsize.ts`, `buildsheet.ts`,
  `kitfiles.ts` (DCT's `dctKit`, unrelated to the card's `kitFiles`), `derive.worker.ts`,
  `deriver.ts`, `engine/spatial.ts`.
- **Changed:** `engine/ingest.ts` takes the piece instead of the card window; `engine/outline.ts`
  snaps free-stroke ends through a segment grid (the card's loop is quadratic); `session.ts` uses
  format `dct-project/0.1`, autosave key `dct:project/0.1` and a 40 Mpx cap; `main.ts`, `index.html`
  and `style.css` show the panel, zoom and pan, and DCT wording.

The card repository's `cad/` (V1 fixtures) was not copied: at 300 mm no fixture fits a printer
bed, so DCT's kit is a full-size paper pattern (`docs/DCT_PROPOSAL.md` sections 5 and 7).
