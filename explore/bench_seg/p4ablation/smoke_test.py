"""Smoke test for all three segmentation arms end-to-end (segment -> ink -> harness),
on a synthetic image generated in-process (no fetched picture needed, so this always
runs regardless of what is locally cached under scratch/session-external/images/).
Also runs one real available phase4 id per arm if one is locally present, as a second,
non-synthetic check. Prints a pass/fail line per arm and exits non-zero if any arm fails,
so this can gate CI or a quick local check without reading JSON by hand.
"""
import os
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402


def make_synthetic(w=900, h=700):
    """A filled ellipse ("subject") on a textured background — enough structure that
    Otsu alone would pick up background texture, so the ink-conversion step is exercised
    meaningfully, not just a trivial blank canvas."""
    import numpy as np
    import cv2
    rng = np.random.default_rng(0)
    img = (120 + rng.normal(0, 18, (h, w, 3))).clip(0, 255).astype("uint8")
    for _ in range(40):
        x, y, r = rng.integers(0, w), rng.integers(0, h), rng.integers(3, 14)
        cv2.circle(img, (int(x), int(y)), int(r), tuple(int(v) for v in rng.integers(60, 200, 3)), -1)
    cx, cy, rx, ry = w // 2, h // 2, w // 3, h // 3
    cv2.ellipse(img, (cx, cy), (rx, ry), 0, 0, 360, (40, 30, 200), -1)
    box = [cx - rx - 10, cy - ry - 10, cx + rx + 10, cy + ry + 10]
    clicks = [("center", (cx, cy)), ("edge", (cx + rx - 5, cy))]
    return img, box, clicks


def run_one(arm_name, image_rgb, box, clicks, tag, out_root):
    import arms
    import ink as ink_mod
    import harness_bridge
    t0 = time.time()
    mask, seg_info = arms.segment(arm_name, image_rgb, box, clicks)
    frac = mask.mean()
    ink_mask, _baseline, stroke_px = ink_mod.ink_from_mask(image_rgb, mask)
    arm_dir = os.path.join(out_root, arm_name)
    os.makedirs(arm_dir, exist_ok=True)
    ink_png = os.path.join(arm_dir, f"{tag}_ink.png")
    ink_mod.write_ink_png(ink_png, ink_mask)
    stats, herr = harness_bridge.run_harness(ink_png, arm_dir, tag)
    dt = time.time() - t0
    return {
        "arm": arm_name, "tag": tag, "mask_frac": round(float(frac), 4),
        "seg_info": seg_info, "stroke_px": stroke_px, "harness_error": herr,
        "stats": stats, "elapsed_s": round(dt, 2),
    }


def main():
    out_root = os.path.join(common.OUT_DIR, "smoke")
    os.makedirs(out_root, exist_ok=True)
    img, box, clicks = make_synthetic()

    real_id = None
    for cand in common.all_ids():
        if common.availability(cand)["has_source"] and common.availability(cand)["has_maker"]:
            real_id = cand
            break

    results = []
    any_fail = False
    for arm in common.ARMS:
        print(f"--- {arm} ({common.ARM_LABEL[arm]}) ---", flush=True)
        try:
            r = run_one(arm, img, box, clicks, "synthetic", out_root)
            ok = r["harness_error"] is None and r["mask_frac"] > 0.01
            r["pass"] = ok
            print(f"  synthetic: {'PASS' if ok else 'FAIL'} "
                  f"mask_frac={r['mask_frac']} stats={r['stats'] and r['stats'].get('cells')} "
                  f"err={r['harness_error']}", flush=True)
            any_fail = any_fail or not ok
            results.append(r)
        except Exception as e:
            print(f"  synthetic: FAIL (exception) {e}", flush=True)
            print(traceback.format_exc(limit=6), flush=True)
            results.append({"arm": arm, "tag": "synthetic", "pass": False, "error": str(e)})
            any_fail = True
            continue

        if real_id is None:
            print("  (no locally-fetched phase4 id available; skipping real-image check)", flush=True)
            continue
        try:
            import cv2
            real_img = cv2.cvtColor(cv2.imread(common.source_path(real_id)), cv2.COLOR_BGR2RGB)
            mk = common.load_maker(real_id)
            rbox = mk["box"] or [0, 0, real_img.shape[1], real_img.shape[0]]
            r2 = run_one(arm, real_img, rbox, mk["clicks"], real_id, out_root)
            ok2 = r2["harness_error"] is None and r2["mask_frac"] > 0.01
            r2["pass"] = ok2
            print(f"  {real_id}: {'PASS' if ok2 else 'FAIL'} "
                  f"mask_frac={r2['mask_frac']} stats={r2['stats'] and r2['stats'].get('cells')} "
                  f"err={r2['harness_error']}", flush=True)
            any_fail = any_fail or not ok2
            results.append(r2)
        except Exception as e:
            print(f"  {real_id}: FAIL (exception) {e}", flush=True)
            print(traceback.format_exc(limit=6), flush=True)
            results.append({"arm": arm, "tag": real_id, "pass": False, "error": str(e)})
            any_fail = True

    import json
    with open(os.path.join(out_root, "smoke_results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=1, default=str)
    print(f"\n[smoke_test] {'FAIL' if any_fail else 'ALL PASS'} -> {out_root}\\smoke_results.json", flush=True)
    sys.exit(1 if any_fail else 0)


if __name__ == "__main__":
    main()
