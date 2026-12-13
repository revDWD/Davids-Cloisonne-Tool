"""pathshim.py - make phase3 exploration modules importable without editing them.
Inserts repo-relative paths for designline.py (phase3/p2_line) and fc.py (phase3/p2b_face)
into sys.path, then imports them. Read-only reuse: no files under explore/phase3 are modified.
Composer-specific (phase4 japanese/nouveau) path setup is done per-runner script (run_japanese.py,
run_nouveau.py) because both composers define same-named modules (auto.py, motifs.py) and must
not be imported into the same process at once.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
P2_LINE = os.path.join(REPO, "explore", "phase3", "p2_line")
P2B_FACE = os.path.join(REPO, "explore", "phase3", "p2b_face")
PHASE4_JAPANESE_CODE = os.path.join(REPO, "explore", "phase4", "plates", "japanese", "code")
PHASE4_NOUVEAU_CODE = os.path.join(REPO, "explore", "phase4", "plates", "nouveau", "code")

for _p in (P2_LINE, P2B_FACE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import designline as dl  # noqa: E402
import fc  # noqa: E402  (fc.py inserts a dead scratchpad path at import time; harmless no-op here)

