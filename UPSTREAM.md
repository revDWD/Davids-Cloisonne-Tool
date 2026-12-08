# Upstream ledger

DCT was started as a copy of the PokeCloisonne card app. This ledger records what came from which
card commit, so later fixes can be compared in either direction. Copying is one way: DCT never
changes the card repository (DCT1, DCT8).

| Date | From `revDWD/pokecloisonne_v2` | What | Changed on arrival |
|---|---|---|---|
| 2026-12-08 | `81eda00` (the card's default branch head; the deployed card app is at or before this commit) | `web/` whole: engine, core, editor UI, tests, CAD worker | `web/wrangler.jsonc` renamed to the `davids-cloisonne-tool` Worker, card route removed; package name changed. Nothing else |

The card repository's `cad/` (V1 fixtures) was not copied: at 300 mm no fixture fits a printer
bed, so DCT's kit is a full-size paper pattern (`docs/DCT_PROPOSAL.md` sections 5 and 7).
