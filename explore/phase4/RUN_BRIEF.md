# Run brief (phase 4, wave 3): one integration agent per style

Read DISCOVERY_BRIEF.md first (rule 1 above all). Subject drawings now exist for plants (14 ids) and
landscapes (12 ids) in phase4/subjects/<id>/ (scenes in phase4/scenes/<id>/); the subject agents'
reports are phase4/stage_plants/REPORT.md and phase4/stage_landscapes/REPORT.md (read them: format
details such as extra curve keys `role` and `mean_colour`, accent kinds sun, moon, waterfall,
crest, crown, trunk, and the mm_per_px assumptions). Animal subjects (mammals, birds) are still
being made and will arrive later.

Your style's automatic composer is in phase4/plates/<style>/code/ (auto.py, run_all.sh, REPORT.md).
It has only ever run on the four phase 3 animals plus hand-written fixtures. Your job:
1. Run it on every plant and landscape id. Plates go in phase4/plates/<style>/<id>/ per the brief.
2. Fix BUGS and CONTRACT mismatches generically: crashes, wrong coordinate frames, misread fill
   roles, a kind-level rule that is plainly broken on real data (e.g. every landscape comes out
   blank). Any change must be a rule for the kind or style, checked on all ids of that kind, never
   tuned to one picture, and logged in code/CHANGES.md (what, why, which ids showed it).
3. Do NOT polish hard pictures into passing. If a plate is ugly because the subject drawing is weak
   or the picture is hard, leave it: that is the data we want. If the subject meta.json says
   "failed", still try to compose (the evaluators want to see what a failed subject produces),
   unless the drawing is unusable; then write status pipeline_failed with the reason.
4. Also re-run the four phase 3 reference ids under their phase 4 names (leopard_painting,
   squirrel_photo, heron_flat, fox_flat) once their phase 4 subject folders exist; until then skip.
5. Look at every render. In code/RUN_NOTES.md keep a one-line honest note per id (what it is,
   whether it works, the main failure), and a short section on patterns you see by kind, family,
   medium and so on.
Write only inside phase4/plates/<style>/. Set OMP_NUM_THREADS=2. When plants and landscapes are
done, return a short summary; you will be asked to continue with the animals later.
