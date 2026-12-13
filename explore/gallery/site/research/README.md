# Research: compare phase 4 candidates (usability research, not generator-quality evidence)

A small, static, browser-only page for one reviewer to look at a source picture plus whichever
phase 4 candidate plates exist for it (wire view and finished view, per style), and record a
preference: one style, or "none of these work". It exists to gather reviewer usability signal
*fast*, side by side with `docs/DCT_DISCOVERY.md`'s blind, scored review process -- it is not a
replacement for that process and is labelled as such on the page.

This is exploration code (see `explore/README.md`), separate from the production editor in
`web/`. It does not touch or depend on `explore/gallery/site/index.html` (the existing style
gallery), which is unchanged.

## What it needs

No build step, no server, no dependencies, no network calls once the page is open. It needs:

- A static file server or `file://` access to this folder (`index.html`, `app.mjs`, `logic.mjs`).
- A Chromium-based browser for the folder-import input (`webkitdirectory`); Firefox/Safari can
  still use the `manifest.json` single-file import path.
- Phase 4 output *outside this repository* (see AGENTS.md rule 3: no generated or third-party
  images in this public repo; nothing under `explore/**/*.png|jpg|jpeg|webp` is tracked).

## Run it

```
cd explore/gallery/site/research
npx --yes serve .          # or: python -m http.server, or open index.html directly
```
Then open the printed URL (or `index.html` directly) in a browser.

## Importing candidates

Two ways to load candidates, both entirely local (nothing is uploaded):

1. **Import a folder** that follows the phase 4 on-disk layout used by
   `explore/phase4/plates/<style>/code/run_all.sh` and `auto.py`:
   ```
   <root>/testset/<id>/source.png
   <root>/plates/<style>/<id>/plate_render.png   (finished view)
   <root>/plates/<style>/<id>/plate_wire.png     (wire-only view)
   <root>/plates/<style>/<id>/plate.json         (status, kind, stats.wires, ...)
   ```
   `<style>` is expected to be `minimalist`, `japanese` or `nouveau` (the phase 4 plates
   directories); any folder name is grouped and shown, just without a friendly label.
   The folder picker recognises this layout regardless of how deep the chosen root is, and
   silently skips anything else (code, READMEs, fixtures).

2. **Import a `manifest.json`** for a hand-picked or lighter-weight set, e.g.:
   ```json
   {
     "sources": [
       {
         "id": "heron_photo",
         "source": "file-or-url-to-source-image",
         "candidates": [
           { "style": "japanese", "render": "path/to/plate_render.png",
             "wire": "path/to/plate_wire.png", "meta": { "status": "ok", "stats": { "wires": 128 } } }
         ]
       }
     ]
   }
   ```
   Paths can be `file://` URLs, relative paths served alongside the manifest, or any URL the
   browser can load; `meta` may be inline JSON (as above) or omitted.

## Recording a preference

For each source, pick a style radio button ("Prefer Minimalist" etc.) or "None of these work".
Only one choice is kept per source (choosing again replaces it). The toggle button on each
candidate switches between its finished and wire-only view when both exist.

Records are kept in `localStorage` (`dct_research_compare_v1`) so they survive a reload, and can
be exported at any time with **Download JSON**, which produces a file shaped like:
```json
{
  "schemaVersion": 1,
  "kind": "dct-research-compare-export",
  "purpose": "usability research only (reviewer preference), not generator-quality evidence",
  "exportedAt": "...",
  "manifestSummary": { "kind": "directory", "files": 42, "ignored": 6, "sources": 3 },
  "reviewer": "",
  "records": [ { "sourceId": "heron_photo", "choice": "japanese", "note": "", "reviewer": "", "recordedAt": "..." } ]
}
```
**Clear local records** wipes the localStorage copy (does not affect any already-downloaded file).

## Files

- `index.html` -- markup, inline styles, labelling as research.
- `app.mjs` -- DOM wiring: file inputs, rendering, localStorage, JSON export.
- `logic.mjs` -- pure, DOM-free grouping/record logic, importable from both the browser and Node.
- `test/smoke.mjs` -- deterministic smoke test against synthetic paths/records (no images, no
  fixtures, no DOM). Run with `node test/smoke.mjs`.

## Limitations

- Records a reviewer's pick, not a blind score; order and presentation are not randomised or
  controlled the way `explore/phase4/eval/reviews/` is. Treat results as directional usability
  signal only, not as a rerun of the phase 4 discovery review.
- Shows only what you import; a curated or small set will look stronger than the full 71-picture,
  213-plate discovery corpus. Compare against `docs/DCT_DISCOVERY.md` before drawing conclusions.
- Candidates missing `plate_render.png`/`plate_wire.png` or an unreadable `plate.json` are shown
  partially (toggle disabled, meta blank) rather than hidden, so a reviewer can see what's missing.
- No sample images or manifests ship in this repository, by design (AGENTS.md rule 3); you must
  point it at local phase 4 output or build your own `manifest.json`.
