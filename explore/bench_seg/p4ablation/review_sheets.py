"""Blind paired comparison sheets for human review (DCT23's gate: ">= 6 of 24 recoveries,
no new failures, judged by blind human comparison... never self-scored by an agent").

For each id with a successful "slimsam" (current) run and at least one successful
candidate-arm run, builds a side-by-side image labelled only "A" / "B" (left/right chosen
by a seeded RNG, not always old-left), plus:
  - scoring_template.csv: one blank row per sheet for a human reviewer to fill in
    (recognisable/appeal/ "which is better" / notes) — no scores pre-filled, no verdict
    computed here.
  - KEY_SEALED.csv: sheet -> (id, candidate_arm, which_side_is_old). Reviewers should not
    see this; it is what lets the key be revealed *after* independent scoring, not
    before. Keep it only under scratch/ (gitignored).

This script does not score, rank, or label anything "recovered" — it only prepares the
inputs a blind reviewer needs.
"""
import argparse
import csv
import json
import os
import random

from PIL import Image, ImageDraw


def _pick_image(arm_dir, id_):
    """Prefer the rendered cell/wire preview (what a maker would actually look at);
    fall back to the raw ink if no preview was produced."""
    for name in (f"{id_}_preview.png", f"{id_}_ink.png"):
        p = os.path.join(arm_dir, name)
        if os.path.exists(p):
            return p
    return None


def build_sheets(out_root, seed=1):
    results_path = os.path.join(out_root, "results.json")
    with open(results_path, encoding="utf-8") as f:
        data = json.load(f)
    ok = {}
    for r in data["results"]:
        if r["status"] == "ok":
            ok.setdefault(r["id"], {})[r["arm"]] = r

    review_dir = os.path.join(out_root, "review")
    os.makedirs(review_dir, exist_ok=True)
    rng = random.Random(seed)

    sheets, key_rows = [], []
    n = 0
    for id_, arms_ok in sorted(ok.items()):
        if "slimsam" not in arms_ok:
            continue
        old_img = _pick_image(os.path.join(out_root, "slimsam"), id_)
        if not old_img:
            continue
        for arm_name, r in arms_ok.items():
            if arm_name == "slimsam":
                continue
            new_img = _pick_image(os.path.join(out_root, arm_name), id_)
            if not new_img:
                continue
            n += 1
            sheet_name = f"sheet_{n:03d}"
            old_is_left = rng.random() < 0.5
            left, right = (old_img, new_img) if old_is_left else (new_img, old_img)
            _compose(left, right, os.path.join(review_dir, f"{sheet_name}.png"))
            sheets.append(sheet_name)
            key_rows.append({
                "sheet": sheet_name, "id": id_, "candidate_arm": arm_name,
                "old_side": "A" if old_is_left else "B",
            })

    with open(os.path.join(review_dir, "scoring_template.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=[
            "sheet", "recognisable_A", "recognisable_B", "appeal_A", "appeal_B",
            "prefer", "reviewer", "notes",
        ])
        w.writeheader()
        for s in sheets:
            w.writerow({"sheet": s, "recognisable_A": "", "recognisable_B": "",
                        "appeal_A": "", "appeal_B": "", "prefer": "", "reviewer": "", "notes": ""})

    key_path = os.path.join(review_dir, "KEY_SEALED.csv")
    with open(key_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["sheet", "id", "candidate_arm", "old_side"])
        w.writeheader()
        w.writerows(key_rows)

    print(f"[review_sheets] {len(sheets)} sheet(s) -> {review_dir}")
    print(f"[review_sheets] sealed key (do not show reviewers before scoring): {key_path}")
    return sheets


def _compose(left_path, right_path, out_path, pad=16, label_h=40):
    a, b = Image.open(left_path).convert("RGB"), Image.open(right_path).convert("RGB")
    h = max(a.height, b.height)
    a = a.resize((round(a.width * h / a.height), h))
    b = b.resize((round(b.width * h / b.height), h))
    w = a.width + b.width + pad * 3
    canvas = Image.new("RGB", (w, h + label_h + pad * 2), "white")
    canvas.paste(a, (pad, label_h + pad))
    canvas.paste(b, (a.width + pad * 2, label_h + pad))
    d = ImageDraw.Draw(canvas)
    d.text((pad, 8), "A", fill="black")
    d.text((a.width + pad * 2, 8), "B", fill="black")
    canvas.save(out_path)


if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import common
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=common.OUT_DIR)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()
    build_sheets(args.out, args.seed)
