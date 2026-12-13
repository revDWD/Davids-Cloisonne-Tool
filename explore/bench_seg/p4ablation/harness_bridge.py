"""Bridge to the shared downstream engine harness (explore/harness/run.mjs): the same
Node + Playwright harness other DCT workstreams use, loading the actual product engine
(web/src/engine/outline.ts, web/src/core/graph.ts), not a reimplementation. Styles
(Minimalist/Japanese/Nouveau) are not implemented in web/ yet (docs/DCT_DISCOVERY.md,
AGENTS.md "Not built"), so there is one shared-engine run per (id, arm), not three
per-style runs; see README.md in this folder for why the "x3 styles" axis does not apply
to this diagnostic, stated once there rather than re-derived by every caller.
"""
import json
import os
import pathlib
import subprocess

import common


def _repo_file_url(path):
    """Windows needs a file:// URL for PC_REPO (ESM loader rejects a raw path); POSIX
    paths work either way, so always build the URL form."""
    p = pathlib.Path(path).resolve().as_posix()
    if not p.startswith("/"):
        p = "/" + p
    return "file://" + p


def run_harness(ink_png_path, out_dir, name, size_mm="305", timeout_s=120):
    """Runs the harness on one ink PNG. Returns (stats: dict|None, error: str|None).
    Never raises: a harness failure is recorded, not propagated, so one bad id does not
    stop the batch."""
    os.makedirs(out_dir, exist_ok=True)
    env = dict(os.environ)
    env["PC_REPO"] = _repo_file_url(os.path.join(common.ROOT, "web", "src"))
    parts = [
        "npx", "tsx", "run.mjs",
        "--ink", os.path.abspath(ink_png_path),
        "--size", size_mm,
        "--out", os.path.abspath(out_dir),
        "--name", name,
    ]
    cmd = " ".join('"' + p + '"' if " " in p else p for p in parts)
    try:
        proc = subprocess.run(
            cmd, cwd=common.HARNESS_DIR, env=env, capture_output=True, text=True,
            timeout=timeout_s, shell=True,  # shell=True + string cmd: npx is a .cmd shim on Windows
        )
    except Exception as e:
        return None, f"harness subprocess failed to start: {e}"
    stats_path = os.path.join(out_dir, f"{name}.json")
    if not os.path.exists(stats_path):
        tail = (proc.stdout or "")[-2000:] + (proc.stderr or "")[-2000:]
        return None, f"harness produced no stats file (exit {proc.returncode}): {tail}"
    with open(stats_path, encoding="utf-8") as f:
        stats = json.load(f)
    if "error" in stats:
        return stats, f"engine error: {stats['error']}"
    return stats, None


