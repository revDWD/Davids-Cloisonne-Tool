"""build_subject.py - Workstream 2 pipeline: maker clicks + source image -> family-aware
subject drawings (japanese.json / nouveau.json) + scene.json / manifest_entry.json / meta.json
fixtures, ready for the real Phase 4 plate composers (see run_japanese.py, run_nouveau.py).

Usage: py -3.12 build_subject.py [id ...]     (default: build every external maker/*.json)

Reads maker inputs and source images from the session-state work folder (outside the repo -
see SESSION_WORK), never from the repo. Writes fixtures and quick-preview PNGs to that same
external folder.
"""
import json
import math
import os
import re
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "lib"))
import pathshim  # noqa: E402  (inserts phase3 p2_line/p2b_face onto sys.path)
import designline as dl  # noqa: E402
import families as fam  # noqa: E402
from mask import box_grabcut  # noqa: E402

SESSION_WORK = os.environ.get("DCT_WS2_WORK", os.path.join(
    os.path.expanduser("~"), ".copilot", "session-state",
    "e40be9fd-c696-426e-a477-f79e6332f3ef", "files", "ws2_work"))
MAKER_DIR = os.environ.get("DCT_WS2_MAKER", os.path.join(SESSION_WORK, "maker"))
OUT_DIR = os.environ.get("DCT_WS2_OUT", os.path.join(SESSION_WORK, "out"))

# species-representative colour defaults (not pixel-sampled - documented assumption, see REPORT.md)
SPECIES_HEX = {
    "canid_profile_fox": dict(main="#b5461e", secondary="#f2ede0"),
    "canid_frontal_wolf": dict(main="#8a8378", secondary="#4a4640"),
    "ursid_profile_bear": dict(main="#5c4530", secondary="#3a2b1e"),
    "ungulate_antler_stag": dict(main="#8a6a44", secondary="#4a3a28"),
    "ungulate_antler_elk": dict(main="#9c7a4e", secondary="#5c4228"),
}

# per-family pose used only when the maker.json pose does not already say so explicitly
FRONTAL_FAMILIES_DEFAULT_POSE = "other"      # head/chest portrait: no feet in frame
PROFILE_FAMILIES_DEFAULT_POSE = "standing"   # full body in frame: feet set ground contact


def _eye_point(clicks):
    if "eye" in clicks:
        return np.array(clicks["eye"], float)
    return np.mean([clicks["eye_l"], clicks["eye_r"]], axis=0)


def _ear_tips(clicks):
    return [np.array(v, float) for k, v in sorted(clicks.items()) if re.match(r"^ear_tip\d+$", k)]


def _antler_pairs(clicks):
    idx = sorted(set(int(m.group(1)) for k in clicks for m in [re.match(r"^antler_tip(\d+)$", k)] if m))
    pairs = []
    for i in idx:
        tip = np.array(clicks[f"antler_tip{i}"], float)
        bk = f"antler_tip{i}b"
        tip_b = np.array(clicks[bk], float) if bk in clicks else None
        pairs.append((tip, tip_b))
    return pairs


def _facing(eye, nose):
    if nose is None:
        return None
    return "right" if nose[0] >= eye[0] else "left"


def family_curves(family, pose, eye, nose, ear_tips, antler_pairs, head_r, mm, mask):
    """Pose rule (applies to every picture, not tuned per image): a profile view shows one
    dominant ear clearly, so only the first clicked ear_tip is used; a frontal view shows two
    separated ears, so all clicked ear_tips are used. This also avoids two near-identical
    ear_tip clicks (common in profile, where the far ear is barely offset from the near one)
    producing two overlapping inset shapes."""
    ears = ear_tips if "frontal" in pose else ear_tips[:1]
    extra = []
    if family == "canid":
        extra += fam.nose_patch(eye, nose, head_r, mm)
        extra += fam.pointed_ear_insets(eye, ears, head_r, mm)
    elif family == "ursid":
        extra += fam.nose_patch(eye, nose, head_r, mm)
        extra += fam.round_ear_insets(eye, ears, head_r, mm)
        extra += fam.muzzle_blaze(eye, nose, head_r, mm)
    elif family == "ungulate":
        if ears:
            extra += fam.round_ear_insets(eye, ears[:1], head_r, mm, inset=0.3, reach=0.6, r_ratio=0.14)
        if antler_pairs:
            # anchor near the skull/antler base: along the eye->ear direction, not the mask
            # centroid, which is unreliable for a head-down grazing pose (the centroid can sit
            # below the eye, inverting "up"). Ears and antler bases sit close together on a
            # deer/elk skull, so this is a stable per-family proxy for every antlered pose.
            ear_ref = ear_tips[0] if ear_tips else eye
            toward_ear = dl.unit(np.asarray(ear_ref, float) - eye)
            anchor = eye + toward_ear * head_r * 1.1
            extra += fam.antler_beams(anchor, antler_pairs, head_r, mm)
    return extra


def build_one(mk):
    id_ = mk["id"]
    family = mk["family"]
    src_path = os.path.join(SESSION_WORK, id_, "source.png")
    if not os.path.exists(src_path):
        raise FileNotFoundError(
            f"source image not found at {src_path}. Source images live outside the repo "
            f"(session-state ws2_work); regenerate with the phase3b step before building fixtures.")
    img_bgr = cv2.imread(src_path)
    if img_bgr is None:
        raise RuntimeError(f"failed to read {src_path}")
    img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    mask = box_grabcut(img_bgr, mk["box"])

    clicks = mk["clicks"]
    eye = _eye_point(clicks)
    nose = np.array(clicks["nose"], float) if "nose" in clicks else None
    ear_tips = _ear_tips(clicks)
    antler_pairs = _antler_pairs(clicks)
    head_r = fam.head_radius(eye, nose, ear_tips)

    opts = dict(seed=3, spotted=False, band=True)
    res, S, mm = dl.draw_subject(id_, img_rgb, mask, tuple(eye), float(head_r), opts, outdir=".")

    extra = family_curves(family, mk["pose"], eye, nose, ear_tips, antler_pairs, head_r, mm, mask)
    for style in ("minimalist", "japanese", "nouveau"):
        res[style] = res[style] + extra

    return dict(id=id_, mk=mk, res=res, S=S, mm=mm, mask=mask, img=img_rgb, eye=eye, nose=nose,
                head_r=head_r, extra_count=len(extra))


def write_fixture(built):
    id_ = built["id"]; mk = built["mk"]; res = built["res"]; mm = built["mm"]
    outdir = os.path.join(OUT_DIR, id_)
    os.makedirs(outdir, exist_ok=True)

    def curves_json(style):
        return [dict(kind=c["kind"], closed=bool(c["closed"]), fill=c.get("fill"),
                      beziers=[np.round(b, 2).tolist() for b in c["bz"]]) for c in res[style]]

    for style, fname in (("minimalist", "minimalist.json"), ("japanese", "japanese.json"), ("nouveau", "nouveau.json")):
        json.dump(dict(subject=id_, kind="animal", family=mk["family"], style=style,
                        units="source pixels", mm_per_px=mm, curves=curves_json(style)),
                  open(os.path.join(outdir, fname), "w"), indent=1)

    eye = built["eye"]; head_r = built["head_r"]; nose = built["nose"]
    pose = mk.get("pose_override") or (FRONTAL_FAMILIES_DEFAULT_POSE if "frontal" in mk["pose"] else PROFILE_FAMILIES_DEFAULT_POSE)
    subj = dict(eye=[round(float(eye[0]), 1), round(float(eye[1]), 1)],
                head=dict(box=[round(float(eye[0] - head_r), 1), round(float(eye[1] - head_r), 1),
                               round(float(eye[0] + head_r), 1), round(float(eye[1] + head_r), 1)]),
                pose=pose, colours=SPECIES_HEX.get(id_, dict(main="#8a5a2b", secondary="#3a2b24")))
    facing = _facing(eye, nose)
    if facing is not None and "frontal" not in mk["pose"]:
        subj["facing"] = facing
    json.dump(dict(subject=subj, support=dict(label="ground")), open(os.path.join(outdir, "scene.json"), "w"), indent=1)

    json.dump(dict(id=id_, kind="animal", family=mk["family"], habitat="none", label=mk["species"]),
              open(os.path.join(outdir, "manifest_entry.json"), "w"), indent=1)

    json.dump(dict(source=mk["source"], licence=mk["licence"], pose=mk["pose"], species=mk["species"],
                    note="agent-placed maker clicks (prototype evidence); see explore/ws2_subject/REPORT.md"),
              open(os.path.join(outdir, "meta.json"), "w"), indent=1)

    # also keep a manifest.json list (nouveau's fixture loader wants one; see run_nouveau.py)
    return outdir


def preview_png(built):
    """phase3-style quick preview (fast sanity check, not the deliverable render) saved to
    session-state only - not committed."""
    out = os.path.join(SESSION_WORK, built["id"])
    os.makedirs(out, exist_ok=True)
    mask = built["mask"]; img = built["img"]
    ys, xs = np.nonzero(mask)
    pad = int(0.04 * max(xs.max() - xs.min(), ys.max() - ys.min()))
    box = (max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + pad, mask.shape[1]), min(ys.max() + pad, mask.shape[0]))
    x0, y0, x1, y1 = box
    sc = 900 / (x1 - x0)
    for style in ("minimalist", "japanese", "nouveau"):
        png = dl.render(img, built["res"][style], 0, 0, sc, box=box, lw=max(built["S"] * 0.0035, 1.5))
        cv2.imwrite(os.path.join(out, f"preview_{style}.png"), png)


def main():
    ids = sys.argv[1:]
    makers = []
    if not os.path.isdir(MAKER_DIR):
        raise FileNotFoundError(f"maker directory not found at {MAKER_DIR}; set DCT_WS2_MAKER or DCT_WS2_WORK")
    os.makedirs(OUT_DIR, exist_ok=True)
    for fn in sorted(os.listdir(MAKER_DIR)):
        if not fn.endswith(".json"):
            continue
        mid = fn[:-5]
        if ids and mid not in ids:
            continue
        makers.append(json.load(open(os.path.join(MAKER_DIR, fn))))

    manifest = []
    for mk in makers:
        print(f"building {mk['id']} ({mk['family']}, {mk['pose']}) ...")
        built = build_one(mk)
        outdir = write_fixture(built)
        preview_png(built)
        manifest.append(dict(id=mk["id"], kind="animal", family=mk["family"], habitat="none", label=mk["species"]))
        print(f"  S={built['S']:.1f}px mm_per_px={built['mm']:.4f} head_r={built['head_r']:.1f}px "
              f"family_curves={built['extra_count']} -> {outdir}")
    json.dump(manifest, open(os.path.join(OUT_DIR, "manifest.json"), "w"), indent=1)


if __name__ == "__main__":
    main()


