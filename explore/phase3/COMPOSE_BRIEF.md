# Brief shared by the three style composers (phase 3, wave 2)

Goal (owner, DCT18): one source picture -> three recognisably different, intentionally designed
cloisonné compositions (Minimalist, Japanese-inspired, Art Nouveau). "A good candidate should feel
like something a cloisonné artist intentionally designed, not something a computer faithfully
traced." The panel is 300 x 300 mm square: gold wire on edge, cells of flat colour (sand).

## Read first
- /home/user/davids-cloisonne-tool/docs/DCT_FAILURE_ANALYSIS.md and docs/DECISIONS.md (DCT16-19).
- /tmp/claude-0/s/847422254891/scratchpad/dct/phase3/research/style_grammars.md: the style spec
  (your style's section, the differentiation test, the worked leopard and squirrel examples).
- /tmp/claude-0/s/847422254891/scratchpad/dct/phase3/research/wildlife_art.md and glass_cloisonne.md:
  the operational rules (sections with numbered rules).
- /home/user/davids-cloisonne-tool/docs/research/dct_fail_leopard_artist.md and dct_fail_squirrel_artist.md.
- /home/user/davids-cloisonne-tool/docs/DCT_GALLERY.md: what worked and failed on the heron.

## Inputs
- Scenes: /tmp/claude-0/s/847422254891/scratchpad/dct/phase3/scenes/<id>/ for id in leopard,
  squirrel, heron, fox: scene.json (contract: ../SCENE_CONTRACT.md; read p1_scene/REPORT.md for
  known errors), masks, depth.png, source.png. The detector's animal names are wrong: treat the
  labels as confirmed by the maker as leopard, squirrel, heron, fox (an allowed confirmation).
  Texture is marked "drop" by the scene rules; for the leopard the rosettes are a species
  identifier, so styles keep a designed rosette pattern.
- Designed subject drawings: /tmp/claude-0/s/847422254891/scratchpad/dct/phase3/p2b_face/out/
  <id>_<minimalist|japanese|nouveau>.{json,svg,png} (curves in source pixels; read
  p2b_face/REPORT.md and p2_line/REPORT.md for format and known weaknesses). Use your style's
  version as the subject. You may restyle it (scale, place, simplify further, mirror) but do not
  re-trace the picture.
- Existing gallery style programmes to reuse ideas or code from:
  /home/user/davids-cloisonne-tool/explore/gallery/{minimalist,japanese,nouveau}/ (+ notes.md).
- Rendering: /home/user/davids-cloisonne-tool/explore/gallery/README.md explains the harness
  (render/run.mjs, the real DCT engine via tsx: ink PNG -> cells, wires, stats) and the cloisonné
  renderer (render/render_cloisonne.py). The working copies are under
  /tmp/claude-0/s/847422254891/scratchpad/dct/gallery/render/. Python:
  /tmp/claude-0/s/847422254891/scratchpad/dct/venv/bin/python -I.

## What to build
A composition programme for your style that takes a scene directory + the subject drawing and
produces a plate, using only what scene.json and the drawing say (plus your style's rules). It
decides: which elements survive (from the importance ranking and your style's budget), crop and
placement of the subject in the square, what the style invents (disc, bands, frame, border),
how kept setting elements are drawn (designed shapes, not traced masks: e.g. a branch as a
smooth band, trees as a designed acacia motif, antelope as simplified silhouettes, moss as a
scalloped field), the colour plan by role (from scene palette, mapped to your style's palette),
and the wire drawing. Per-image hand tuning is allowed only if you report it; the point is to
learn whether rules can design, so keep it to a minimum and list every case.

## Outputs (per id, in your folder out/<id>/)
- plate_ink.png: the full 300 x 300 mm wire drawing at 3000 x 3000 px (black lines on white),
  suitable for the harness.
- plate_render.png: the cloisonné render (renderer with your colour plan), 1600 px.
- plate_wire.png: the line drawing (gold on cream) from the renderer.
- plate.json: stats from the harness (cells, wires, wire metres, short pieces) and your
  decisions (elements kept/dropped and why, placement, inventions, colours, hand tuning).
Make 1 plate per id, and a second variant only where you think the first is weak.
Also out/sheet.png: the four renders side by side with the source pictures.

## Rules
- LOOK at every render beside the source and iterate. Judge as a designer: would a cloisonné
  artist have designed this? Does the animal read? Is it beautiful? Is it unmistakably your style?
- Buildability is secondary this round but stay sane: no cells under about 2 mm wide where
  avoidable, wires in a plausible range for your style.
- Third-party pictures (leopard, squirrel) and all images stay in the scratchpad. Do not modify
  anything under /home/user/; work only in your style folder.
- Report (markdown, about 1500 words) at <your folder>/REPORT.md: per id what you made and why,
  what works, what fails, hand tuning, stats; and your honest verdict on whether rule-based
  composition can design, and what was missing. Return a summary in your final message.
