r"""DCT23 Workstream 1 runner: identical maker.json box/click prompts -> one of three
segmentation arms (SlimSAM/current, SAM 2.1 Large, BiRefNet) -> mask-to-ink -> the shared
product engine harness. Targets all 71 phase4 ids x the 3 arms; any id missing its source
picture or its maker.json prompt is reported as "missing", never fabricated or skipped
silently. Writes one machine-readable results file per run under
scratch/session-external/p4ablation/ (gitignored, nothing here is committed).

Usage (from repo root, after activating/HF-pointing the venv):
    $env:HF_HOME = "...\scratch\session-external\hf_cache"
    $env:HF_HUB_OFFLINE = "1"
    .\explore\bench_seg\venv\Scripts\python.exe explore\bench_seg\p4ablation\run.py ^
        --ids all --arms slimsam,sam2_large,birefnet

    # or just the ids that already have a local source picture:
    ...\run.py --ids available --arms slimsam

See README.md in this folder for scope, the "x3 styles" note, and known blockers.
"""
import argparse
import csv
import json
import os
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402  (must set HF_HOME/HF_HUB_OFFLINE before any model import)


def _load_image(id_):
    import cv2
    p = common.source_path(id_)
    img = cv2.imread(p, cv2.IMREAD_COLOR)
    if img is None:
        return None
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)


def process_one(id_, arm_name, out_root):
    """Returns a result dict; never raises (all failure modes are captured fields)."""
    t0 = time.time()
    result = {
        "id": id_, "arm": arm_name, "model_id": common.ARM_MODEL_ID[arm_name],
        "status": None, "error": None, "stats": None, "seg_info": None,
    }
    avail = common.availability(id_)
    if not avail["has_maker"]:
        result["status"] = "missing_prompt"
        result["error"] = f"no maker.json at {avail['maker_path']}"
        return result
    if not avail["has_source"]:
        result["status"] = "missing_source"
        result["error"] = f"no local source picture at {avail['source_path']} (not fetched this session)"
        return result

    mk = common.load_maker(id_)
    img = _load_image(id_)
    if img is None:
        result["status"] = "error"
        result["error"] = f"source picture exists but could not be decoded: {avail['source_path']}"
        return result

    box = mk["box"] or [0, 0, img.shape[1], img.shape[0]]

    try:
        import arms
        mask, seg_info = arms.segment(arm_name, img, box, mk["clicks"])
    except Exception as e:
        result["status"] = "error"
        result["error"] = f"segmentation failed: {e}\n{traceback.format_exc(limit=4)}"
        return result
    result["seg_info"] = seg_info

    if mask.sum() < 500:
        result["status"] = "error"
        result["error"] = f"mask degenerate ({int(mask.sum())} px) — not run through the engine"
        return result

    try:
        import ink as ink_mod
        ink_mask, _baseline, stroke_px = ink_mod.ink_from_mask(img, mask)
    except Exception as e:
        result["status"] = "error"
        result["error"] = f"ink conversion failed: {e}"
        return result

    arm_dir = os.path.join(out_root, arm_name)
    os.makedirs(arm_dir, exist_ok=True)
    ink_png = os.path.join(arm_dir, f"{id_}_ink.png")
    ink_mod.write_ink_png(ink_png, ink_mask)
    result["stroke_px"] = stroke_px

    import harness_bridge
    stats, herr = harness_bridge.run_harness(ink_png, arm_dir, id_)
    result["stats"] = stats
    if herr:
        result["status"] = "error"
        result["error"] = herr
    else:
        result["status"] = "ok"
    result["elapsed_s"] = round(time.time() - t0, 2)
    return result


def resolve_ids(spec):
    all_ = common.all_ids()
    if spec in ("all", None):
        return all_
    if spec == "available":
        return [i for i in all_ if common.availability(i)["has_source"]]
    if spec == "failed24":
        # the 24 ids docs/DCT_SEGMENTATION_ABLATION.md / DCT_DISCOVERY.md call out
        import csv as _csv
        merged = os.path.join(common.ROOT, "explore", "phase4", "eval", "analysis", "merged.csv")
        ids = set()
        with open(merged, encoding="utf-8") as f:
            for row in _csv.DictReader(f):
                if row.get("subj_quality") == "failed":
                    ids.add(row["id"])
        return [i for i in all_ if i in ids]
    return [s.strip() for s in spec.split(",") if s.strip()]


def checkpoint_path(out_root, id_, arm):
    safe_id = id_.replace(os.sep, "_").replace("/", "_")
    return os.path.join(out_root, "calls", f"{safe_id}__{arm}.json")


def read_checkpoint(path, resume_ok):
    if not resume_ok or not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            result = json.load(f)
        return result if result.get("status") == "ok" else None
    except (OSError, json.JSONDecodeError):
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", default="available",
                     help="'all' | 'available' (has a local source picture) | 'failed24' | comma-separated ids")
    ap.add_argument("--arms", default=",".join(common.ARMS))
    ap.add_argument("--out", default=common.OUT_DIR)
    ap.add_argument("--force", action="store_true", help="rerun calls even when a successful checkpoint exists")
    args = ap.parse_args()

    ids = resolve_ids(args.ids)
    arm_names = [a.strip() for a in args.arms.split(",") if a.strip()]
    for a in arm_names:
        if a not in common.ARM_MODEL_ID:
            sys.exit(f"unknown arm {a!r}; choices: {', '.join(common.ARMS)}")

    os.makedirs(args.out, exist_ok=True)
    os.makedirs(os.path.join(args.out, "calls"), exist_ok=True)
    results = []
    print(f"[p4ablation] {len(ids)} id(s) x {len(arm_names)} arm(s) requested", flush=True)
    for id_ in ids:
        for arm in arm_names:
            cp = checkpoint_path(args.out, id_, arm)
            r = read_checkpoint(cp, not args.force)
            if r is None:
                r = process_one(id_, arm, args.out)
                with open(cp, "w", encoding="utf-8") as f:
                    json.dump(r, f, indent=1)
            else:
                print(f"  {id_:28s} {arm:12s} resumed successful checkpoint", flush=True)
            results.append(r)
            print(f"  {id_:28s} {arm:12s} {r['status']:16s} {r['error'] or ''}"[:160], flush=True)

    out_json = os.path.join(args.out, "results.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump({
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "ids_requested": ids, "arms_requested": arm_names,
            "note_styles": "shared engine only; styles (Minimalist/Japanese/Nouveau) are "
                            "not implemented in web/ yet, so there is one run per (id, arm), "
                            "not three per-style runs — see README.md",
            "results": results,
        }, f, indent=1)

    out_csv = os.path.join(args.out, "results.csv")
    fields = ["id", "arm", "status", "error", "elapsed_s", "stroke_px",
              "cells", "wires", "total_wire_length_mm", "smallest_cell_mm2",
              "route", "model_score_kind", "model_score"]
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in results:
            row = {"id": r["id"], "arm": r["arm"], "status": r["status"], "error": r["error"],
                   "elapsed_s": r.get("elapsed_s"), "stroke_px": r.get("stroke_px")}
            if r.get("stats"):
                for k in ("cells", "wires", "total_wire_length_mm", "smallest_cell_mm2"):
                    row[k] = r["stats"].get(k)
            if r.get("seg_info"):
                row["route"] = r["seg_info"].get("route")
                row["model_score_kind"] = r["seg_info"].get("model_score_kind")
                row["model_score"] = r["seg_info"].get("model_score")
            w.writerow(row)

    n_ok = sum(1 for r in results if r["status"] == "ok")
    n_missing = sum(1 for r in results if r["status"] in ("missing_source", "missing_prompt"))
    n_err = sum(1 for r in results if r["status"] == "error")
    print(f"[p4ablation] done: {n_ok} ok, {n_missing} missing, {n_err} error "
          f"-> {out_json}", flush=True)


if __name__ == "__main__":
    main()
