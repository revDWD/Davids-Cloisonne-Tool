# Phase 3 exploration code: composition and style generation

Scripts from phase 3 (2026-12-10 to 2026-12-11). **This is not the product.** It is kept so that the
plates can be made again and the ideas ported to the browser app. The synthesis is
`docs/DCT_PHASE3.md`; the research behind it is `docs/research/dct_p3_*.md`.

The same conventions as `explore/README.md` apply:
- The scripts ran in a scratch directory with absolute paths; those paths are left as they were.
- No images are in the repository. That covers the source pictures (two of them third-party), the
  masks and the renders.
- Every number in the reports is measured in software only. Nothing here is bench-tested.

## Pipeline

| Stage | Folder | What it does |
|---|---|---|
| 1. Scene | `p1_scene/` | Finds the subject, support, secondary animals and setting, and writes `scene.json` (`SCENE_CONTRACT.md`). Uses Grounding DINO tiny for boxes, SlimSAM for masks and Depth Anything V2 Small for depth. |
| 2. Designed line | `p2_line/` | Turns a subject mask into a designed silhouette. It fits Bézier curves section by section, with a tolerance set by local width, and exaggerates the identifying parts. |
| 2b. Face and identifiers | `p2b_face/` | Fits family face templates (cat, rodent, canid, wading bird) from 4 to 7 placed feature points. Also makes the leopard's designed rosettes, and writes one subject drawing per style. |
| 3. Composition and style | `style_minimalist/`, `style_japanese/`, `style_nouveau/` | Each style programme decides what to keep, drop and invent, then sets crop, placement, setting shapes, colours and wires. It renders through the outline engine harness (`explore/gallery/render/`). |

`COMPOSE_BRIEF.md` is the brief all three style programmes were written to. Each folder's
`REPORT.md` is the author's own account: what was made, what was tuned by hand, and a verdict.

## Environment

- Python venv with torch (CPU), transformers, opencv, scipy, scikit-image and PIL.
- Hugging Face models:
  - `IDEA-Research/grounding-dino-tiny`
  - `nielsr/slimsam-77-uniform`
  - `depth-anything/Depth-Anything-V2-Small-hf`
  - ViTPose++ was tried in `p2b_face/kp_vitpose.py` and found too inaccurate on these animals.
- Run offline with `HF_HUB_OFFLINE=1` once the models are cached. Set `HF_HUB_DISABLE_XET=1` if
  downloads hang.
