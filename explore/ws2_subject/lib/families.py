"""families.py - per-family / per-pose subject feature rules (Workstream 2).

Phase 4 discovery (explore/phase4/DISCOVERY_BRIEF.md) found canids, bears and antlered
ungulates were correctly located and segmented but drawn badly: generic silhouette + a
few interior cut lines read as "a mammal", not "this fox" / "this bear" / "this stag".
draw_subject() (explore/phase3/p2_line/designline.py) supplies the generic part (silhouette,
eye, interior cuts, echo line, offset band) from the mask alone, with no family knowledge.

These functions add the missing family-specific INTERIOR curves on top of that generic base,
from the same maker clicks Phase 4 already uses for mammals (explore/phase4/stage_mammals/
design2.py uses `ear_tip*`/`antler_tip*` click keys; this module follows that convention).
Every parameter below is a *rule* (a ratio of head_r, S or mm), the same for every picture in
a family/pose - never a per-image constant. No image is read here; this module only takes
click points + two scalars (head_r, mm) and returns curve dicts in the same
{kind, bz, closed} schema draw_subject() produces, ready to append to its per-style curve list.

Curve `kind` strings are chosen to fall through explore/phase4/plates/japanese/code/colours.py
Cols.fill_for()'s kind-based default (no fill field needed): 'nose' -> dark, 'blaze' -> pale,
anything else -> mid. 'ear_dark'/'antler' get an explicit fill below for clarity across both
composers (nouveau's own colours.py uses the same convention, see REPORT.md).
"""
import math

import numpy as np

import pathshim as _ps  # noqa: F401  (ensures designline/fc are importable as dl/fc below)
import designline as dl
import fc


def _hermite_closed(pts):
    return dl.closed_bez_from_pts(np.asarray(pts, float))


def _hermite_open(pts):
    return fc.hermite(np.asarray(pts, float), closed=False)


def head_radius(eye, nose, ear_tips):
    """generic proxy for head_r from clicks alone: 1.5x the eye-nose distance if a nose
    click exists (muzzle length is a stable fraction of head size across mammals), else
    0.9x the eye-to-nearest-ear-tip distance. One rule, applied to every image the same way."""
    eye = np.asarray(eye, float)
    if nose is not None:
        return 1.5 * float(np.linalg.norm(np.asarray(nose, float) - eye))
    if ear_tips:
        d = min(float(np.linalg.norm(np.asarray(t, float) - eye)) for t in ear_tips)
        return 0.9 * d
    return 40.0


def nose_patch(eye, nose, head_r, mm, kind="nose"):
    """small dark muzzle/nose patch, long axis along the eye->nose direction.
    Used by canid and ursid families alike (every muzzled mammal has one)."""
    if nose is None or eye is None:
        return []
    eye = np.asarray(eye, float); nose = np.asarray(nose, float)
    axis = dl.unit(nose - eye)
    ang = math.atan2(axis[1], axis[0])
    rx = max(0.24 * head_r, 3.4 / mm)
    ry = rx * 0.6
    pts = fc.ellipse_pts(nose, rx, ry, ang, k=12)
    return [dict(kind=kind, bz=_hermite_closed(pts), closed=True, fill=None)]


def pointed_ear_insets(eye, ear_tips, head_r, mm, inset=0.14, reach=0.60, halfw_ratio=0.16):
    """dark inner-ear triangle for each clicked ear tip, base near the tip, apex toward the
    eye. 'pointed' = canid/fox/wolf family rule: the inset is a narrow triangle.
    inset/reach/halfw_ratio are family constants (same for every picture), not per-image."""
    out = []
    if eye is None:
        return out
    eye = np.asarray(eye, float)
    for tip in ear_tips:
        tip = np.asarray(tip, float)
        d = tip - eye
        n = float(np.linalg.norm(d))
        if n < 1e-3:
            continue
        dirv = d / n
        perp = np.array([-dirv[1], dirv[0]])
        apex = eye + dirv * n * (1.0 - reach)
        far = eye + dirv * n * (1.0 - inset)
        halfw = max(halfw_ratio * head_r, 1.4 / mm)
        poly = [apex, far + perp * halfw, far - perp * halfw]
        out.append(dict(kind="ear_dark", bz=_hermite_closed(poly), closed=True, fill="dark"))
    return out


def round_ear_insets(eye, ear_tips, head_r, mm, inset=0.22, reach=0.55, r_ratio=0.17):
    """rounded inner-ear patch for each clicked ear tip - ursid family rule (bear ears read
    as small round cups, not fox triangles). Same constants for every bear picture."""
    out = []
    if eye is None:
        return out
    eye = np.asarray(eye, float)
    for tip in ear_tips:
        tip = np.asarray(tip, float)
        d = tip - eye
        n = float(np.linalg.norm(d))
        if n < 1e-3:
            continue
        dirv = d / n
        c = eye + dirv * n * (1.0 - inset)
        r = max(r_ratio * head_r, 1.6 / mm)
        ang = math.atan2(dirv[1], dirv[0])
        pts = fc.ellipse_pts(c, r, r * 0.82, ang, k=10)
        out.append(dict(kind="ear_dark", bz=_hermite_closed(pts), closed=True, fill="dark"))
    return out


def muzzle_blaze(eye, nose, head_r, mm):
    """pale patch over the muzzle, wider than nose_patch - ursid family rule: addresses the
    "anteater / egg" complaint from explore/phase4/DISCOVERY_BRIEF.md (a bear muzzle is paler
    than the rest of the coat; without it the snout reads as a featureless tube)."""
    if nose is None or eye is None:
        return []
    eye = np.asarray(eye, float); nose = np.asarray(nose, float)
    axis = dl.unit(nose - eye)
    ang = math.atan2(axis[1], axis[0])
    c = eye + (nose - eye) * 0.55
    rx = max(0.5 * head_r, 6.5 / mm)
    ry = rx * 0.5
    pts = fc.ellipse_pts(c, rx, ry, ang, k=14)
    return [dict(kind="blaze", bz=_hermite_closed(pts), closed=True, fill=None)]


def antler_beams(anchor, pairs, head_r, mm, branch_frac=0.55):
    """open beam line(s) from a head anchor to each clicked antler tip, with an optional tine
    branch to a second ('fork') click on the same antler. Ungulate-antlered family rule:
    Phase 4 found antlers collapse into the smoothed silhouette blob ("carries 'deer' but not
    'this deer'", DISCOVERY_BRIEF.md); explicit beam + tine lines restore the branching
    structure as interior lines, independent of how well the mask captured the thin tines.
    `pairs` is a list of (tip, tip_b_or_None) in image pixel coords. `anchor` is the beam base
    (e.g. the midpoint of the ear-tip clicks, nudged toward the skull - see build_subject.py)."""
    out = []
    anchor = np.asarray(anchor, float)
    for tip, tip_b in pairs:
        tip = np.asarray(tip, float)
        mid = anchor + (tip - anchor) * 0.5
        beam = [anchor, mid, tip]
        out.append(dict(kind="antler", bz=_hermite_open(beam), closed=False, fill=None))
        if tip_b is not None:
            tip_b = np.asarray(tip_b, float)
            branch_from = anchor + (tip - anchor) * branch_frac
            tine = [branch_from, tip_b]
            out.append(dict(kind="antler", bz=_hermite_open(tine), closed=False, fill=None))
    return out
