"""Automatic composition checks on a low-resolution candidate (S=750). Thresholds are ASSUMED (style grammar), not bench-derived."""
import math, numpy as np, cv2
from scipy import ndimage as ndi
from jplib import *
from colours import MIN_NEIGH, MIN_FIELD

def rect_mask(P, r_mm, margin=0.0, ext=(0, 0, 0, 0)):
    """r_mm = x0,y0,x1,y1 in mm; ext = extra (left, top, right, bottom)"""
    m = np.zeros((P.S, P.S), bool); K = P.K
    x0 = int(max(0, (r_mm[0] - margin - ext[0]) * K)); y0 = int(max(0, (r_mm[1] - margin - ext[1]) * K))
    x1 = int(min(P.S, (r_mm[2] + margin + ext[2]) * K)); y1 = int(min(P.S, (r_mm[3] + margin + ext[3]) * K))
    if x1 > x0 and y1 > y0: m[y0:y1, x0:x1] = True
    return m

def evaluate(P, env, info):
    """returns (penalty, details). info: dict(front, head_mask, head_frac_ok, support, things, has_disc, subject_main, eye_mm, bbox, disc)"""
    K = P.K; S = P.S; d = {}; pen = 0.0; pa = lambda px: px / (K * K)        # px -> mm2
    ink = P.c > 0; sub = P.role.get("subject"); zero = np.zeros((S, S), bool)
    # ---- ink length per quadrant (mm); empty quadrant
    h = S // 2; quads = dict(UL=ink[:h, :h], UR=ink[:h, h:], LL=ink[h:, :h], LR=ink[h:, h:]); ql = {k: float(v.sum() / (P.LW * K)) for k, v in quads.items()}
    d["quadrant_ink_mm"] = {k: round(v) for k, v in ql.items()}; qmin = min(ql, key=ql.get); d["empty_quadrant"] = qmin
    pen += max(0.0, ql[qmin] - 150) / 30.0; d["empty_quadrant_ok"] = ql[qmin] <= 150
    # ---- plain field: share of the panel farther than 12 mm from any wire
    dt = cv2.distanceTransform((~ink).astype(np.uint8), cv2.DIST_L2, 3); emp = float((dt > 12 * K).mean()); d["plain_field_frac"] = round(emp, 3)
    pen += 25 * max(0, 0.22 - emp) + 15 * max(0, emp - 0.62)
    # ---- cells
    lab_, n = ndi.label(~ink); areas = np.bincount(lab_.ravel(), minlength=n + 1)[1:] / (K * K)
    keep = areas > 0.35; idxs = np.nonzero(keep)[0] + 1; mw = ndi.maximum(dt, lab_, idxs) * 2 / K
    small = int(((areas[keep] < 6.0)).sum()); thin = int((mw < 2.4).sum()); both = int(((areas[keep] < 6.0) | (mw < 2.4)).sum())
    d.update(cells=int(keep.sum()), cells_under_6mm2=small, cells_narrower_2_4mm=thin, smallest_cell_mm2=round(float(areas[keep].min()), 1) if keep.any() else 0)
    nc = int(keep.sum()); pen += 0.45 * max(0, 30 - nc) + 0.25 * max(0, nc - 70) + 1.2 * both
    wm = float(ink.sum() / (P.LW * K) / 1000.0); d["wire_m_est"] = round(wm, 2); pen += 5 * max(0, wm - 4.5) + 4 * max(0, 1.2 - wm)
    # ---- jars
    jars = len(P.pal); d["jars"] = jars; pen += 3 * max(0, jars - 8) + 3 * max(0, 5 - jars)
    # ---- contrast of neighbours (L* of jar colours); cells separated by one wire
    dd = P.LW + 2; I = P.idx; pairs = {}
    for a, b in ((I[:, :-dd], I[:, dd:]), (I[:-dd, :], I[dd:, :])):
        m = a != b
        if m.any():
            key = a[m].astype(np.int32) * 256 + b[m]; u, c = np.unique(key, return_counts=True)
            for kk, cc in zip(u, c):
                x, y = divmod(int(kk), 256); pairs[(min(x, y), max(x, y))] = pairs.get((min(x, y), max(x, y)), 0) + int(cc)
    Ls = [float(lab(h_)[0]) for h_ in P.pal]; bad = []; main_idx = P.pal.index(C.get(info["main"], info["main"])) if (C.get(info["main"], info["main"]) in P.pal) else None
    for (x, y), cc in pairs.items():
        if cc < 40: continue
        dl = abs(Ls[x] - Ls[y]); need = MIN_FIELD if (info.get("subject_pairs") and main_idx in (x, y)) else MIN_NEIGH
        if dl < need: bad.append((P.pal[x], P.pal[y], round(dl, 1), need)); pen += (need - dl) / 6.0
    d["low_contrast_pairs"] = bad
    # ---- subject-related (animal / plant)
    if sub is not None and sub.any():
        ys, xs = np.nonzero(sub); cx, cy = xs.mean() / K, ys.mean() / K; off = math.hypot(cx - 150, cy - 150) / 300.0; d["centroid_offset_pct"] = round(100 * off, 1)
        lo, hi = info.get("tension", (0.18, 0.40)); pen += 60 * max(0, lo - off) + 40 * max(0, off - hi)
        x0, x1, y0, y1 = xs.min() / K, xs.max() / K, ys.min() / K, ys.max() / K
        inside_m = min(x0, y0, 300 - x1, 300 - y1) if info.get("cut_all") else min(x0 if info.get("cut_all") else 99, 99)
        # frame cut: edges the subject must not touch
        marg = min(v for v, e in ((x0, "l"), (300 - x1, "r"), (y0, "t"), (300 - y1, "b")) if e not in info.get("bleed", ()))
        d["subject_margin_mm"] = round(marg, 1); pen += 15 * (marg < 5) + 1.2 * max(0, 5 - marg)
        d["subject_long_pct"] = round(100 * max(x1 - x0, y1 - y0) / 300, 1); pen += 1.0 * max(0, info.get("min_long", 40) - d["subject_long_pct"])
        # contact with the support
        sp = P.role.get("support")
        if info.get("support") and sp is not None and sp.any():
            near = cv2.dilate(sub.astype(np.uint8), np.ones((int(2.0 * K) | 1,) * 2, np.uint8)) > 0; ov = pa(float((near & sp).sum())); d["support_contact_mm2"] = round(ov, 1)
            d["support_contact_ok"] = ov >= 20; pen += 0 if ov >= 20 else 15
        # head clearance: nothing behind the face / gaze
        hm = info.get("head_mask")
        if hm is not None:
            scen = zero.copy()
            for r in ("disc", "mist", "motif", "ground"):
                if r in P.role: scen |= P.role[r]
            ho = pa(float((scen & hm).sum())); d["head_overlap_mm2"] = round(ho, 1)
            dm = P.role.get("disc"); frac_ok = info.get("head_disc_frac", 0.0)
            if dm is not None and dm.any() and frac_ok > 0:      # plant: the disc may sit partly behind the flower head
                other = zero.copy()
                for r in ("mist", "motif", "ground"):
                    if r in P.role: other |= P.role[r]
                ho2 = pa(float((other & hm).sum())); frac = float((dm & hm).sum()) / max(float(hm.sum()), 1); d["head_disc_frac"] = round(frac, 2)
                pen += min(25, ho2 / 8) + 30 * max(0, frac - frac_ok); d["head_clear_ok"] = (ho2 < 4 and frac <= frac_ok)
            else: pen += min(25, ho / 8); d["head_clear_ok"] = ho < 4
        # lead room
        if info.get("front") and info.get("eye_mm") is not None:
            ex = info["eye_mm"][0]; ahead = (300 - ex) if info["front"] > 0 else ex; behind = 300 - ahead; r = ahead / max(behind, 1.0); d["lead_room_ratio"] = round(r, 2); pen += 8 * max(0, 1.1 - r)
        # disc
        dm = P.role.get("disc")
        if dm is not None and dm.any():
            da = float(dm.sum()); mo = P.role.get("motif")
            if mo is not None: mf = float((dm & mo).sum()) / da; d["disc_motif_overlap_frac"] = round(mf, 2); pen += 40 * max(0, mf - 0.01)       # no stalks, reeds or sprigs on the disc
            ov = float((dm & sub).sum()) / da; d["disc_subject_overlap_frac"] = round(ov, 2); pen += 25 * max(0, ov - 0.35)
            dys, dxs = np.nonzero(dm); dmarg = min(dxs.min(), dys.min(), S - 1 - dxs.max(), S - 1 - dys.max()) / K; d["disc_margin_mm"] = round(dmarg, 1); pen += 10 * (dmarg < 3)
    elif info.get("need_subject"): pen += 50
    inv = getattr(P, "invisible", 0); d["shapes_on_own_colour"] = inv; pen += 6 * inv
    # ---- element budget
    things = info.get("things", set()); d["things"] = sorted(things); pen += 4 * max(0, len(things) - 6)
    atm = sum(1 for t in ("disc", "mist", "water", "ground", "sprig", "reeds", "grass", "far") if t in things); d["atmosphere_elements"] = atm; pen += 6 * max(0, 2 - atm) + 2.5 * max(0, 4 - len(things)) + 3 * max(0, 3 - atm)
    return pen, d
