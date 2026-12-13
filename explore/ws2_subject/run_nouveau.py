"""run_nouveau.py - Workstream 2: feed ws2 fixtures through the REAL Phase 4 Art Nouveau composer
(explore/phase4/plates/nouveau/code/auto.py, imported unmodified) and render an actual styled
plate PNG per id, to external session-state storage only.

What is real vs. glue:
  - compose()/make_C/make_geom/choose_frame/tendrils/border_vine/corner_fans/Plate (nv.py,
    motifs.py, place.py, colour.py) are the real composer: UNCHANGED, called via the real
    auto.run()/auto.compose() exactly as auto.py defines them.
  - load() and run_harness()/run_render() are environment-specific I/O (a HERE/fixtures/manifest.json
    + hardcoded /tmp/... sandbox paths from a prior unrelated session). This script replaces only
    those three functions, via monkeypatch, with versions that (a) read ws2's own fixture files
    (built by build_subject.py: manifest_entry.json/scene.json/nouveau.json/meta.json - already
    laid out in the exact shape load() expects), and (b) call the SAME DCT engine logic the real
    run_harness() calls - via explore/ws2_subject/node/run_harness.mjs (see run_japanese.py for why
    this trimmed copy of explore/gallery/render/run.mjs exists) and the real, unmodified
    explore/gallery/render/render_cloisonne.py for the styled PNG.

Usage: py -3.12 run_nouveau.py [id ...]     (default: every id in ws2's out/manifest.json)
Writes to DCT_WS2_RENDER (default: SESSION_WORK/render/nouveau/<id>/), never into the repo.
"""
import json
import os
import subprocess
import sys
import time
import traceback

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WS2 = os.path.dirname(os.path.abspath(__file__))
NOUVEAU_CODE = os.path.join(REPO_ROOT, "explore", "phase4", "plates", "nouveau", "code")
NODE_HARNESS_DIR = os.path.join(WS2, "node")
RENDER_CLOISONNE = os.path.join(REPO_ROOT, "explore", "gallery", "render", "render_cloisonne.py")
PC_REPO = os.path.join(REPO_ROOT, "web", "src")
PYTHON_EXE = os.environ.get("DCT_WS2_PYTHON", sys.executable)

SESSION_WORK = os.environ.get("DCT_WS2_WORK", os.path.join(
    os.path.expanduser("~"), ".copilot", "session-state",
    "e40be9fd-c696-426e-a477-f79e6332f3ef", "files", "ws2_work"))
OUT_DIR = os.environ.get("DCT_WS2_OUT", os.path.join(SESSION_WORK, "out"))
RENDER_DIR = os.environ.get("DCT_WS2_RENDER", os.path.join(SESSION_WORK, "render", "nouveau"))

sys.path.insert(0, NOUVEAU_CODE)
import auto  # noqa: E402  (real Phase 4 Art Nouveau composer, unmodified)


def _fixture_dir(pid):
    return os.path.join(OUT_DIR, pid)


def ws2_load(id_, scene_root=None):
    """Replaces auto.load(): returns the same dict shape, read from ws2's own fixture files
    instead of auto.load()'s HERE/fixtures/manifest.json + P4/P3 directory conventions. The
    fixture layout ws2's build_subject.py already writes (manifest_entry.json/scene.json/
    nouveau.json/meta.json per id) matches load()'s own fallback-fixture contract field for
    field; this loader reads those files directly rather than faking that directory layout."""
    b = _fixture_dir(id_)
    ent = json.load(open(os.path.join(b, "manifest_entry.json")))
    scene = json.load(open(os.path.join(b, "scene.json")))
    curves, mm = auto.load_drawing(os.path.join(b, "nouveau.json"))
    raw = json.load(open(os.path.join(b, "nouveau.json")))
    meta_p = os.path.join(b, "meta.json")
    meta = json.load(open(meta_p)) if os.path.exists(meta_p) else {}
    if not curves:
        raise auto.Fail("subject drawing has no curves")
    kind = raw.get("kind") or ent.get("kind") or "animal"
    return dict(id=id_, entry=ent, scene=scene, curves=curves, mm=mm, meta=meta, kind=ent.get("kind", kind),
                family=ent.get("family", raw.get("family", "other")), habitat=ent.get("habitat", "none") or "none",
                label=ent.get("label", ""), paths=dict(manifest="ws2 fixture", scene=os.path.join(b, "scene.json"),
                                                        subject=os.path.join(b, "nouveau.json")), raw=raw)


def ws2_run_harness(out):
    """Replaces auto.run_harness(out): same return-dict contract, but calls ws2's own node
    harness (see run_japanese.py for why) instead of the dead D + '/gallery/render' sandbox path."""
    os.makedirs(out + "/h", exist_ok=True)
    t = time.time()
    cmd = (f'npx tsx run_harness.mjs --ink "{out}/plate_ink.png" --size 300x300 --level 1.5 '
           f'--name plate --out "{out}/h"')
    r = subprocess.run(cmd, cwd=NODE_HARNESS_DIR, capture_output=True, text=True, shell=True,
                        env=dict(os.environ, PC_REPO=PC_REPO), timeout=240)
    open(out + "/h/log.txt", "w").write((r.stdout or "") + (r.stderr or ""))
    if r.returncode != 0:
        raise RuntimeError("ws2 node harness failed: " + ((r.stderr or r.stdout) or "")[-2000:])
    st = json.load(open(out + "/h/plate.json"))
    wj = json.load(open(out + "/h/plate_wires.json"))
    lens = [w["length_mm"] for w in wj["wires"]]
    areas = [c["area_mm2"] for c in wj["cells"]]
    return dict(cells=st["cells"], wires=st["wires"], wire_metres=round(st["total_wire_length_mm"] / 1000, 2),
                smallest_cell_mm2=st["smallest_cell_mm2"], median_cell_mm2=st["median_cell_mm2"],
                cells_under_3mm2=st["cells_under_3mm2"], cells_under_6mm2=int(sum(a < 6 for a in areas)),
                short_wires_under_8mm=int(sum(l < 8 for l in lens)), short_wires_under_10mm=int(sum(l < 10 for l in lens)),
                largest_cell_frac_of_panel=round(max(areas) / 90000, 3), harness_s=round(time.time() - t, 1), harness_level_mm=1.5)


def ws2_run_render(out, jars=10):
    """Replaces auto.run_render(out): same contract, calls the real, unmodified
    render_cloisonne.py via sys.executable instead of the dead PY sandbox venv path."""
    import shutil
    t = time.time()
    r = subprocess.run(
        [PYTHON_EXE, "-I", RENDER_CLOISONNE, "--harness", out + "/h/plate", "--source", out + "/plate_cmap.png",
         "--out", out + "/r", "--mode", "sample", "--jars", str(jars), "--px", "1600"],
        capture_output=True, text=True, timeout=240)
    open(out + "/r_log.txt", "w").write((r.stdout or "") + (r.stderr or ""))
    if r.returncode != 0:
        raise RuntimeError("render_cloisonne.py failed: " + ((r.stderr or r.stdout) or "")[-2000:])
    for a, b in (("r_render.png", "plate_render.png"), ("r_wire.png", "plate_wire.png")):
        shutil.copy(out + "/" + a, out + "/" + b)
    return round(time.time() - t, 1)


auto.load = ws2_load
auto.run_harness = ws2_run_harness
auto.run_render = ws2_run_render


def main():
    ids = sys.argv[1:]
    manifest_path = os.path.join(OUT_DIR, "manifest.json")
    if not ids:
        ids = [e["id"] for e in json.load(open(manifest_path))]
    os.makedirs(RENDER_DIR, exist_ok=True)
    results = []
    for pid in ids:
        print(f"[nouveau] {pid} ...")
        outdir = os.path.join(RENDER_DIR, pid)
        try:
            j = auto.run(pid, outdir, force=True)
            results.append(j)
            print(f"  status={j.get('status')} wires={j.get('harness', {}).get('wires')} -> {outdir}")
        except Exception as ex:
            tb = traceback.format_exc()
            print(f"  EXCEPTION: {ex}\n{tb[-1500:]}")
            results.append(dict(id=pid, style="nouveau", status="runner_exception", reason=str(ex)))
    json.dump(results, open(os.path.join(RENDER_DIR, "_run_summary.json"), "w"), indent=1, default=str)
    ok = sum(1 for r in results if r.get("status", "").startswith("ok"))
    print(f"\n[nouveau] {ok}/{len(results)} ok -> {RENDER_DIR}")


if __name__ == "__main__":
    main()
