"""style_bridge.py - DCT23 Workstream 1 follow-on: phase4 style-plate adapter.

Bridges a DCT23 segmentation-ablation arm (``slimsam`` / ``sam2_large`` / ``birefnet``,
see ``arms.py``) into the three real Phase 4 composition styles (minimalist /
japanese / nouveau), so the segmentation-ablation question ("does swapping the
subject-segmentation step recover any of the failed ids?") can be judged on an actual
style plate, not just on harness cell/wire statistics.

This module writes NO stage/composer code of its own: it (a) computes a mask for
(id, arm) by calling ``arms.segment()`` unmodified, (b) stages that mask plus the id's
existing testset inputs into a scratch work directory laid out exactly as the real
Phase 4 stage scripts expect, then (c) runs the real, unmodified Phase 4 composer
module for that id's family (``explore/phase4/stage_mammals/design2.py`` or
``explore/phase4/stage_birds/birds.py``) in a fresh subprocess against that work
directory. No phase4 file is edited; no per-picture constant is introduced here -
every design decision lives in the phase4 modules already.

Why a mask is computed here instead of reusing run.py's persisted artifacts
----------------------------------------------------------------------------
``run.py`` (the segmentation-ablation runner) does not persist a raw boolean mask: it
only writes an "ink" raster (``ink.py``, built for the shared downstream engine) plus
harness cell/wire statistics JSON/SVG. Neither is a usable silhouette for Phase 4's
face-template / antler-removal / structural-cut composition code, which needs the
actual 0/1 mask. So style_bridge calls ``arms.segment(arm, image, box, clicks)``
itself - the exact same unmodified arm code the ablation runner uses - rather than
reinterpreting a lossy derived artifact. This keeps the two tools using identical
segmentation logic without one depending on the other's output format.

Why a subprocess per (family, arm)
-----------------------------------
Every Phase 4 stage script was written for one sandboxed session and does three
things at import time that cannot be done safely in this process:
  1. ``sys.path.insert(0, "/tmp/claude-0/.../phase4/stage_mammals")`` etc. - dead
     paths from that session. They are harmless no-ops (nonexistent directories are
     silently skipped by the import system), so long as the *real* directories are
     already earlier on sys.path - which this module arranges in the subprocess
     bootstrap, without editing any phase4 file.
  2. ``from ids import *`` (mammals) / ``from common_ids import *`` (birds) - tiny
     modules that define a dead ``ROOT`` and the family's id list. The bootstrap
     injects a stand-in module into ``sys.modules['ids']`` / ``sys.modules
     ['common_ids']`` *before* importing the real composer, so ``ROOT`` resolves to
     this run's scratch work directory instead. This is configuration injection
     (an in-memory stand-in module), never an edit to the file on disk.
  3. Both ``explore/bench_seg/p4ablation/common.py`` (this workstream's own paths
     module) and ``explore/phase3/p2b_face/common.py`` (phase4's shared structural-
     line helper, needed by both mammals and birds) are named ``common.py``. A
     subprocess with a clean sys.path (never including this directory) keeps the two
     apart; doing this import-juggling in-process would risk the wrong one winning
     depending on import order.
A subprocess also means one bad id cannot corrupt another id's run: each subprocess
call composes every id for one (family, arm) pair and reports its own id-by-id result
JSON, read back by the parent.

Per-family routing and coverage
--------------------------------
- mammal (24 ids, ``stage_mammals/ids.py``) and bird (21 ids, ``stage_birds/
  common_ids.py``) ids share the same "ablation arm produces one whole-subject mask"
  contract style_bridge needs, and are fully supported here.
- plant ids (14 ids) are NOT supported here: ``stage_plants/pl.py``'s ``plant_mask()``
  and per-part finders (``pick_point_mask``) consume a *set* of masks cached in
  ``scenes/<id>/raw_sam.npz`` - one whole-box+click mask AND one mask per individual
  maker.json click (flower heads, fruits, leaves...) - produced by a dedicated SAM
  embedding step (``stage_plants/seg.py`` + ``phase3/p1_scene/models.py``). The
  segmentation-ablation's ``arms.segment()`` API returns a single whole-subject mask
  per call and has no per-click multi-mask output; building that would mean adding
  new segmentation behaviour to ``arms.py`` (ablation-runner core, out of scope here)
  or reimplementing plant masking (explicitly disallowed). This is reported as a
  blocker, not worked around.
- landscape ids (12 ids) do not use a segmentation mask at all: ``stage_landscapes/
  ls.py`` builds its composition from a cached monocular depth map (``scenes/<id>/
  depth.png``, from a separate DepthAnything-V2-small model, "no SAM" per its own
  ``meta.json['route']`` field) plus maker.json clicks. There is no segmentation arm
  to compare for these ids; this module reports that explicitly (``family ==
  "landscape"`` -> ``blocked`` with reason ``"no_segmentation_arm_used"``) instead of
  fabricating a 3-arm comparison, and does not attempt the extra depth-model
  dependency within this ablation-scoped adapter.

Usage
-----
    python style_bridge.py --ids deer_photo,fox_photo --arms slimsam,birefnet
    python style_bridge.py --ids available --arms slimsam,sam2_large,birefnet
    python style_bridge.py --report   # summarize scratch/.../style_plates without running anything

All output (masks, staged testset copies, subject svg/json/png plates, per-run logs)
is written under ``scratch/session-external/p4ablation/style_plates/`` (gitignored);
nothing this module produces is committed.
"""
import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
import traceback

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import arms      # noqa: E402  (bench_seg/p4ablation's own module; reused unmodified)
import common    # noqa: E402  (bench_seg/p4ablation's own module; reused unmodified)

ROOT = common.ROOT
PHASE4 = os.path.join(ROOT, "explore", "phase4")
PHASE3 = os.path.join(ROOT, "explore", "phase3")
STAGE_MAMMALS = os.path.join(PHASE4, "stage_mammals")
STAGE_BIRDS = os.path.join(PHASE4, "stage_birds")
P2B_FACE = os.path.join(PHASE3, "p2b_face")
P2_LINE = os.path.join(PHASE3, "p2_line")

OUT_DIR = os.path.join(common.SCRATCH, "p4ablation", "style_plates")  # new, owned by style_bridge
STYLES = ("minimalist", "japanese", "nouveau")

SUPPORTED_FAMILIES = ("mammal", "bird")
UNSUPPORTED_FAMILIES = {
    "plant": "stage_plants needs a per-click multi-mask SAM cache (raw_sam.npz), not a "
             "single whole-subject mask; arms.segment() has no per-click API and adding "
             "one is ablation-runner-core scope, not style_bridge scope.",
    "landscape": "stage_landscapes composes from a cached monocular depth map, not a "
                 "segmentation mask ('no SAM' per its own meta.json route field); there "
                 "is no segmentation arm to ablate for these ids.",
}


def _load_ids_list(path):
    """Read a tiny phase4 ids.py/common_ids.py file's IDS list by loading it as a
    standalone module (not inserted into sys.modules), so this has no effect on the
    later sys.modules shadowing a composition subprocess performs for the same file."""
    spec = importlib.util.spec_from_file_location("_p4_ids_peek", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return list(mod.IDS)


MAMMAL_IDS = set(_load_ids_list(os.path.join(STAGE_MAMMALS, "ids.py")))
BIRD_IDS = set(_load_ids_list(os.path.join(STAGE_BIRDS, "common_ids.py")))


def family_of(id_, manifest):
    """Routes a phase4 id to the family whose stage/composer code applies. manifest[id_]
    ['kind'] is 'animal' for both mammals and birds, so mammal/bird is disambiguated by
    membership in the two family id lists (which are read, not guessed)."""
    kind = manifest[id_]["kind"]
    if kind == "animal":
        if id_ in MAMMAL_IDS:
            return "mammal"
        if id_ in BIRD_IDS:
            return "bird"
        return "animal_unrouted"
    return kind  # "plant" / "landscape"


def _load_source_rgb(id_):
    p = common.source_path(id_)
    im = cv2.imread(p)
    if im is None:
        raise FileNotFoundError(p)
    return cv2.cvtColor(im, cv2.COLOR_BGR2RGB)


def compute_mask(id_, arm):
    """Computes a boolean mask for (id_, arm) via arms.segment() (unmodified). Returns
    (mask, info, maker_dict). Raises on missing inputs or a segmentation failure -
    callers must catch and record, never hide."""
    mk = common.load_maker(id_)
    if mk is None:
        raise FileNotFoundError(common.maker_path(id_))
    img = _load_source_rgb(id_)
    box = mk["box"] if mk["box"] else [0, 0, img.shape[1], img.shape[0]]
    mask, info = arms.segment(arm, img, box, mk["clicks"])
    return mask, info, mk


def _link_or_copy(src, dst):
    if os.path.lexists(dst):
        os.remove(dst)
    try:
        os.link(src, dst)
    except OSError:
        shutil.copyfile(src, dst)


def _arm_workdir(arm):
    d = os.path.join(OUT_DIR, arm)
    for sub in ("testset", "scenes", "subjects", "_logs"):
        os.makedirs(os.path.join(d, sub), exist_ok=True)
    return d


def stage_inputs(id_, arm, family, workdir, manifest_path, mask):
    """Writes {workdir}/testset/{id}/{source.png,maker.json}, {workdir}/testset/
    manifest.json (hardlinked from the real, committed/scratch locations - same NTFS
    volume, no admin rights needed), and the arm mask at the exact path the family's
    (unmodified) seg-stage output would have used, so the family's (unmodified) load()
    finds it without any phase4 file knowing an ablation arm was involved."""
    td = os.path.join(workdir, "testset", id_)
    os.makedirs(td, exist_ok=True)
    _link_or_copy(common.source_path(id_), os.path.join(td, "source.png"))
    _link_or_copy(common.maker_path(id_), os.path.join(td, "maker.json"))
    _link_or_copy(manifest_path, os.path.join(workdir, "testset", "manifest.json"))
    sd = os.path.join(workdir, "scenes", id_)
    os.makedirs(sd, exist_ok=True)
    mask_name = "subject_raw.png" if family == "mammal" else "subject.png"
    cv2.imwrite(os.path.join(sd, mask_name), (mask.astype(np.uint8) * 255))


MAMMAL_BOOTSTRAP = """
import sys, os, json, types, traceback
ROOT = {root!r}
IDS = {ids!r}
fake_ids = types.ModuleType("ids")
fake_ids.ROOT = ROOT
fake_ids.IDS = IDS
sys.modules["ids"] = fake_ids
sys.path.insert(0, {stage_mammals!r})
sys.path.insert(0, {p2b_face!r})
sys.path.insert(0, {p2_line!r})
import design2
results = {{}}
for i in IDS:
    try:
        d = design2.design(i)
        design2.write_out(i, d)
        results[i] = dict(ok=True, notes=d.get("notes"),
                           stats={{s: v.get("n_curves") for s, v in d.get("stats", {{}}).items()}},
                           secs=round(d.get("secs", 0), 2))
    except Exception as e:
        results[i] = dict(ok=False, error="{{}}: {{}}".format(type(e).__name__, e),
                           traceback=traceback.format_exc())
json.dump(results, open({result_path!r}, "w"), indent=1)
"""

BIRD_BOOTSTRAP = """
import sys, os, json, types, traceback
ROOT = {root!r}
IDS = {ids!r}
fake_common_ids = types.ModuleType("common_ids")
fake_common_ids.ROOT = ROOT
fake_common_ids.IDS = IDS
sys.modules["common_ids"] = fake_common_ids
sys.path.insert(0, {p2b_face!r})
sys.path.insert(0, {stage_birds!r})
sys.path.insert(0, {p2_line!r})
import birds
results = {{}}
for i in IDS:
    try:
        r = birds.design(i)
        box, stats = birds.write_all(i, r)
        results[i] = dict(ok=True, notes=r.get("notes", [])[:5],
                           stats={{s: v.get("curves") for s, v in stats.items()}},
                           secs=round(r.get("t", 0), 2))
    except Exception as e:
        results[i] = dict(ok=False, error="{{}}: {{}}".format(type(e).__name__, e),
                           traceback=traceback.format_exc())
json.dump(results, open({result_path!r}, "w"), indent=1)
"""


def run_composer(family, ids, workdir):
    """Runs the real, unmodified phase4 composer for `family` against every id in
    `ids` inside `workdir` (ROOT), in one fresh subprocess with a clean sys.path (never
    including this directory, to avoid the common.py/ids.py name collisions described
    in the module docstring). Returns the per-id results dict; never raises for a
    per-id failure (that is captured in the dict), but does raise if the subprocess
    itself cannot be started or crashes before writing its result file."""
    result_path = os.path.join(workdir, "_logs", f"compose_{family}_{int(time.time()*1000)}.json")
    if family == "mammal":
        src = MAMMAL_BOOTSTRAP.format(root=workdir, ids=ids, stage_mammals=STAGE_MAMMALS,
                                       p2b_face=P2B_FACE, p2_line=P2_LINE, result_path=result_path)
    elif family == "bird":
        src = BIRD_BOOTSTRAP.format(root=workdir, ids=ids, p2b_face=P2B_FACE,
                                     stage_birds=STAGE_BIRDS, p2_line=P2_LINE, result_path=result_path)
    else:
        raise ValueError(f"no composer bootstrap for family {family!r}")
    boot_path = os.path.join(workdir, "_logs", f"_bootstrap_{family}.py")
    with open(boot_path, "w", encoding="utf-8") as f:
        f.write(src)
    proc = subprocess.run([sys.executable, "-I", boot_path], cwd=workdir,
                           capture_output=True, text=True, timeout=1800)
    if not os.path.exists(result_path):
        raise RuntimeError(
            f"{family} composer subprocess produced no result file (exit {proc.returncode}): "
            f"{(proc.stdout or '')[-2000:]}\n{(proc.stderr or '')[-2000:]}"
        )
    with open(result_path, encoding="utf-8") as f:
        return json.load(f)


def process_arm(arm, ids_by_family, manifest_path, log):
    """For one arm: computes masks for every requested mammal/bird id, stages them,
    then runs each family's composer once over all its staged ids. Returns a flat list
    of per-id outcome dicts."""
    workdir = _arm_workdir(arm)
    outcomes = []
    staged_by_family = {"mammal": [], "bird": []}
    for family in ("mammal", "bird"):
        for id_ in ids_by_family.get(family, []):
            entry = {"id": id_, "arm": arm, "family": family}
            try:
                mask, info, _mk = compute_mask(id_, arm)
                stage_inputs(id_, arm, family, workdir, manifest_path, mask)
                entry["mask_info"] = info
                entry["mask_area_px"] = int(mask.sum())
                staged_by_family[family].append(id_)
            except Exception as e:
                entry["ok"] = False
                entry["stage"] = "mask"
                entry["error"] = f"{type(e).__name__}: {e}"
                log(f"[{arm}] {id_}: mask computation failed: {entry['error']}")
                outcomes.append(entry)
        if not staged_by_family[family]:
            continue
        log(f"[{arm}] composing {family}: {staged_by_family[family]}")
        try:
            comp_results = run_composer(family, staged_by_family[family], workdir)
        except Exception as e:
            log(f"[{arm}] {family} composer subprocess failed entirely: {e}")
            comp_results = {i: {"ok": False, "error": f"composer subprocess failed: {e}"}
                             for i in staged_by_family[family]}
        for id_ in staged_by_family[family]:
            entry = {"id": id_, "arm": arm, "family": family}
            cr = comp_results.get(id_, {"ok": False, "error": "missing from composer result"})
            entry.update(cr)
            if entry.get("ok"):
                entry["plates"] = {
                    st: os.path.relpath(os.path.join(workdir, "subjects", id_, f"{st}.png"), OUT_DIR)
                    for st in STYLES
                }
            outcomes.append(entry)
    return outcomes


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ids", default="available",
                     help="comma-separated phase4 ids, or 'available' (every id with a "
                          "locally-fetched source.png), or 'mammals'/'birds' for the full "
                          "supported family list")
    ap.add_argument("--arms", default=",".join(common.ARMS))
    ap.add_argument("--out", default=os.path.join(OUT_DIR, "run_log.json"))
    args = ap.parse_args(argv)

    manifest = common.load_manifest()
    if args.ids == "available":
        ids = [i for i in common.all_ids() if common.availability(i)["has_source"]]
    elif args.ids == "mammals":
        ids = sorted(MAMMAL_IDS)
    elif args.ids == "birds":
        ids = sorted(BIRD_IDS)
    else:
        ids = [s.strip() for s in args.ids.split(",") if s.strip()]
    arm_names = [s.strip() for s in args.arms.split(",") if s.strip()]

    ids_by_family = {"mammal": [], "bird": []}
    blocked = []
    for id_ in ids:
        if id_ not in manifest:
            blocked.append({"id": id_, "reason": "not_in_manifest"})
            continue
        fam = family_of(id_, manifest)
        if fam in SUPPORTED_FAMILIES:
            avail = common.availability(id_)
            if not avail["has_source"]:
                blocked.append({"id": id_, "family": fam, "reason": "missing_source",
                                 "detail": "no scratch/session-external/images/<id>/source.png yet"})
                continue
            ids_by_family[fam].append(id_)
        elif fam in UNSUPPORTED_FAMILIES:
            blocked.append({"id": id_, "family": fam, "reason": "unsupported_family",
                             "detail": UNSUPPORTED_FAMILIES[fam]})
        else:
            blocked.append({"id": id_, "family": fam, "reason": "unrouted"})

    os.makedirs(OUT_DIR, exist_ok=True)
    log_lines = []

    def log(msg):
        print(msg, flush=True)
        log_lines.append(msg)

    log(f"requested ids: {ids}")
    log(f"arms: {arm_names}")
    log(f"blocked (not run): {blocked}")
    for b in blocked:
        log(f"  BLOCKED {b['id']}: {b.get('reason')} - {b.get('detail', '')}")

    all_outcomes = []
    for arm in arm_names:
        log(f"=== arm {arm} ===")
        t0 = time.time()
        outcomes = process_arm(arm, ids_by_family, common.MANIFEST, log)
        log(f"=== arm {arm} done in {round(time.time()-t0, 1)}s: "
            f"{sum(1 for o in outcomes if o.get('ok'))}/{len(outcomes)} ok ===")
        all_outcomes.extend(outcomes)

    run_log = {
        "requested_ids": ids,
        "arms": arm_names,
        "blocked": blocked,
        "outcomes": all_outcomes,
        "log": log_lines,
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(run_log, f, indent=1, default=str)
    log(f"wrote {args.out}")
    return run_log


if __name__ == "__main__":
    main()
