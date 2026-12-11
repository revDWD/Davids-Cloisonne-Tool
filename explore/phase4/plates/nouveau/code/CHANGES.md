# CHANGES (phase 4 integration)
1. auto.py load(): a subject with meta quality "failed" no longer raises Fail; it is composed anyway (run brief rule 3). Showed on: flowers_photo, leaves_botanical, trees_botanical, trees_flat, branches_botanical, branches_flat, ink_plum, ink_landscape (all pipeline_failed before). Only an empty drawing still fails.
2. No other generic fix was needed: bird scenes without a support, plant and landscape kinds ran unchanged. branches_photo (plant on bare blue slab) and the under-budget flying birds are left as failures (data).
