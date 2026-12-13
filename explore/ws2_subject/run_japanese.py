"""run_japanese.py - Workstream 2: feed ws2 fixtures through the REAL Phase 4 Japanese-inspired
composer (explore/phase4/plates/japanese/code/auto.py, imported unmodified) and render an actual
styled plate PNG per id, to external session-state storage only.

What is real vs. glue:
  - search()/BUILD[kind]/Animal/Plate/plan_animal/etc. in auto.py are the real composer: UNCHANGED.
  - load_inputs() and harness() are environment-specific I/O (file layout + subprocess paths from a
    prior unrelated sandbox session, pointing at dead /tmp/... paths). This script replaces only
    those two functions, via monkeypatch, with versions that (a) read ws2's own fixture files
    instead of phase4/phase3's directory conventions, and (b) call the SAME DCT engine logic the
    real harness() calls - via explore/ws2_subject/node/run_harness.mjs, a trimmed copy of
    explore/gallery/render/run.mjs with only the Playwright/Chromium SVG-preview step removed
    (explore/gallery/render itself has no node_modules in this environment) - and the real,
    unmodified explore/gallery/render/render_cloisonne.py for the styled PNG.

Usage: py -3.12 run_japanese.py [id ...]     (default: every id in ws2's out/manifest.json)
Writes to DCT_WS2_RENDER (default: SESSION_WORK/render/japanese/<id>/), never into the repo.
"""
import json
import os
import subprocess
import sys
import traceback

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WS2 = os.path.dirname(os.path.abspath(__file__))
JAPANESE_CODE = os.path.join(REPO_ROOT, "explore", "phase4", "plates", "japanese", "code")
NODE_HARNESS_DIR = os.path.join(WS2, "node")
RENDER_CLOISONNE = os.path.join(REPO_ROOT, "explore", "gallery", "render", "render_cloisonne.py")
PC_REPO = os.path.join(REPO_ROOT, "web", "src")
PYTHON_EXE = os.environ.get("DCT_WS2_PYTHON", sys.executable)

SESSION_WORK = os.environ.get("DCT_WS2_WORK", os.path.join(
    os.path.expanduser("~"), ".copilot", "session-state",
    "e40be9fd-c696-426e-a477-f79e6332f3ef", "files", "ws2_work"))
OUT_DIR = os.environ.get("DCT_WS2_OUT", os.path.join(SESSION_WORK, "out"))
RENDER_DIR = os.environ.get("DCT_WS2_RENDER", os.path.join(SESSION_WORK, "render", "japanese"))

sys.path.insert(0, JAPANESE_CODE)
import auto  # noqa: E402  (real Phase 4 Japanese composer, unmodified)


def _fixture_dir(pid):
    return os.path.join(OUT_DIR, pid)


def ws2_load_inputs(pid, fixture=None):
    """Replaces auto.load_inputs: same returned Env() shape, but reads ws2's own fixture files
    (built by build_subject.py) instead of phase4/phase3's hardcoded directory layout, and
    writes its working/output files to external session-state storage instead of inside the
    repo's fixtures_out/ (which the original fixture-mode load_inputs used)."""
    fid = fixture or pid
    b = _fixture_dir(fid)
    e = auto.Env()
    e.pid = fid
    e.notes = ["ws2 fixture: " + b]
    e.entry = json.load(open(os.path.join(b, "manifest_entry.json")))
    e.scene = json.load(open(os.path.join(b, "scene.json")))
    e.drawing = json.load(open(os.path.join(b, "japanese.json")))
    meta_p = os.path.join(b, "meta.json")
    e.meta = json.load(open(meta_p)) if os.path.exists(meta_p) else {}
    src = os.path.join(SESSION_WORK, fid, "source.png")
    e.source = src if os.path.exists(src) else None
    e.outdir = os.path.join(RENDER_DIR, fid) + os.sep
    e.fallback = "ws2 fixture (external, reconstructed this session - see REPORT.md)"
    return e


def ws2_harness(P, e, outdir, source):
    """Replaces auto.harness: same inputs/outputs/contract (stats dict; writes outdir/plate_*
    files), but shells out to ws2's own node harness + the real render_cloisonne.py instead of
    the dead SCR/G/VPY sandbox paths. Composition (P, the Plate already built by the real
    search()/BUILD[kind]) is untouched; this only replaces the render subprocess glue."""
    tag = "plate"
    work = outdir + "work/"
    os.makedirs(work, exist_ok=True)
    P.save_ink(outdir + tag + "_ink.png")
    cmd = (f'npx tsx run_harness.mjs --ink "{outdir}{tag}_ink.png" --size 300x300 --level 1.5 '
           f'--name {tag} --out "{work}h"')
    r = subprocess.run(cmd, cwd=NODE_HARNESS_DIR, capture_output=True, text=True, shell=True,
                        env=dict(os.environ, PC_REPO=PC_REPO), timeout=240)
    if r.returncode != 0:
        raise RuntimeError("ws2 node harness failed: " + (r.stderr or r.stdout)[-2000:])
    lay = P.layers(work + "layers")
    json.dump({"layers": lay}, open(work + "plan_in.json", "w"))
    if source is None:
        import numpy as np, cv2
        source = work + "blank.png"
        cv2.imwrite(source, np.full((64, 64, 3), (210, 230, 239), np.uint8))
    rr = subprocess.run(
        [PYTHON_EXE, "-I", RENDER_CLOISONNE, "--harness", work + "h/" + tag, "--source", source,
         "--out", outdir + tag, "--mode", "palette", "--palette", "japanese",
         "--overrides", work + "plan_in.json", "--px", "1600"],
        capture_output=True, text=True, timeout=240)
    if rr.returncode != 0:
        raise RuntimeError("render_cloisonne.py failed: " + (rr.stderr or rr.stdout)[-2000:])
    h = json.load(open(work + "h/" + tag + ".json"))
    wj = json.load(open(work + "h/" + tag + "_wires.json"))
    st = dict(cells=h["cells"], wires=len(wj["wires"]), harness_wire_m=round(h["total_wire_length_mm"] / 1000, 2),
              smallest_cell_mm2=h["smallest_cell_mm2"], median_cell_mm2=h["median_cell_mm2"],
              cells_under_6mm2=sum(1 for c in wj["cells"] if c["area_mm2"] < 6), cells_under_3mm2=h["cells_under_3mm2"],
              short_pieces_under_10mm=sum(1 for w in wj["wires"] if w["length_mm"] < 10),
              free_walls=sum(1 for w in wj["walls"] if w.get("free")), jars=len(P.pal), palette=P.pal)
    import shutil
    shutil.rmtree(work + "layers", ignore_errors=True)
    if os.path.exists(work + "plan_in.json"):
        os.remove(work + "plan_in.json")
    return st


auto.load_inputs = ws2_load_inputs
auto.harness = ws2_harness


def main():
    ids = sys.argv[1:]
    manifest_path = os.path.join(OUT_DIR, "manifest.json")
    if not ids:
        ids = [e["id"] for e in json.load(open(manifest_path))]
    os.makedirs(RENDER_DIR, exist_ok=True)
    results = []
    for pid in ids:
        print(f"[japanese] {pid} ...")
        try:
            j = auto.make_plate(pid, fixture=pid, harness_on=True)
            results.append(j)
            print(f"  status={j.get('status')} wires={j.get('harness', {}).get('wires')} "
                  f"-> {os.path.join(RENDER_DIR, pid)}")
        except Exception as ex:
            tb = traceback.format_exc()
            print(f"  EXCEPTION: {ex}\n{tb[-1500:]}")
            results.append(dict(id=pid, style="japanese", status="runner_exception", reason=str(ex)))
    json.dump(results, open(os.path.join(RENDER_DIR, "_run_summary.json"), "w"), indent=1, default=str)
    ok = sum(1 for r in results if r.get("status", "").startswith("ok"))
    print(f"\n[japanese] {ok}/{len(results)} ok -> {RENDER_DIR}")


if __name__ == "__main__":
    main()
