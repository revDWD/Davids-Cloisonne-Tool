# Exploration code

Python and node scripts from the research rounds of 2026-12-05 to 2026-12-08. **This is not the
product.** It is kept so that results can be reproduced and ideas ported to the browser app.

It was run in a scratch directory with absolute paths (`/tmp/claude-0/s/.../scratchpad/dct/...`).
Those paths are left as they were; change them when you run a script elsewhere. `SCRATCH_NOTES.md`
is the scratch directory's own README (environment, conventions).

Images (source test art, masks, renders) are not in this repository (AGENTS.md rule 3). Most
scripts need their inputs made again first: `gen_testset.py`, `gallery/gen_candidates.py`, then
`gallery/canon_subject.py` and `gallery/canon_layers.py`.

## Environment used

- CPU only. Python 3 with torch (PyPI build), transformers, diffusers, opencv, scipy,
  scikit-image and PIL.
- Hugging Face models:
  - SlimSAM (`nielsr/slimsam-77-uniform`)
  - PiDiNet/HED (`lllyasviel/Annotators`)
  - TEED (`fal-ai/teed`)
  - SD 1.5 (`stable-diffusion-v1-5/stable-diffusion-v1-5`, OpenRAIL-M) with
    `latent-consistency/lcm-lora-sdv1-5`
- Set `HF_HUB_DISABLE_XET=1` if downloads hang.
- `gallery/minimalist` imported a vendored copy of `controlnet_aux` (Apache-2.0) from `pylib/`.
  That copy is not included; install `controlnet_aux` instead.
- The node scripts (`harness/`, `gallery/render/run.mjs`) run the PokeCloisonne outline engine
  directly from a checkout of `revDWD/pokecloisonne_v2`. Set `PC_REPO`; the default is
  `/home/user/pokecloisonne_v2/web/src`. Run them with `npx tsx`. Their dependencies are in
  `harness/package.json`.

## Layout

| Folder | What |
|---|---|
| `gallery/` | Round 3, the style gallery. `README.md` documents the renderer and the canon layer contract |
| `gallery/minimalist/`, `gallery/japanese/`, `gallery/nouveau/` | The style programmes, with a `notes.md` per style |
| `gallery/render/` | The harness extension and the gold-on-sand renderer |
| `gallery/site/` | The gallery page |
| `harness/` | Runs the card app's outline engine on an ink mask at any size; writes stats, SVG and previews |
| `bench_seg/`, `bench_gen/` | Round 2 measurements: subject extraction and candidate generation (`docs/research/dct_bench_*.md`) |
| `style_minimalist/`, `style_japanese/`, `style_nouveau/` | Round 2 style prototypes (`docs/research/dct_style_*.md`) |
| `scale/` | Round 2, the engine at 305 mm (`docs/research/dct_scale.md`) |
