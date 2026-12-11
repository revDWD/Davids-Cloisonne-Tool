"""Motif vocabulary for the automatic Japanese-inspired composer. Every generator draws into a Plate (mm) and takes the
subject context (ctx) so that motifs relate to the subject: a perch under the feet, water at the feet, grasses at the
feet on the open side, a sprig growing from the perch. No generator knows any picture id."""
import math, numpy as np
from jplib import *

# ---------- small primitives (from phase 3) ----------
def blade(base, h, lean_deg, bend, w):
    th = math.radians(lean_deg); bx, by = base; tip = (bx + h * math.sin(th), by - h * math.cos(th)); mid = ((bx + tip[0]) / 2, (by + tip[1]) / 2)
    nx, ny = math.cos(th), math.sin(th); ctl = (mid[0] + nx * bend * h, mid[1] + ny * bend * h); t = np.linspace(0, 0.975, 50)
    cx = (1 - t) ** 2 * bx + 2 * t * (1 - t) * ctl[0] + t * t * tip[0]; cy = (1 - t) ** 2 * by + 2 * t * (1 - t) * ctl[1] + t * t * tip[1]
    cen = np.stack([cx, cy], 1); nn = normals(cen); wt = w / 2 * np.sin(np.pi * t ** 0.8) ** 0.9
    return np.vstack([cen + nn * wt[:, None], (cen - nn * wt[:, None])[::-1]])
def reed_group(P, colour, xc, yb, n, hmin, hmax, spread, rng, lean=0.6, wmm=8, role="motif"):
    xs = np.linspace(-1, 1, n) + rng.uniform(-0.08, 0.08, n); order = np.argsort(np.abs(xs)); hs = np.sort(rng.uniform(hmin, hmax, n))[::-1]
    for rank, i in enumerate(order):
        x = xc + xs[i] * spread; side = np.sign(xs[i]) or 1
        P.poly(blade((x, yb + rng.uniform(-1, 1)), hs[rank], lean * xs[i] * 13 + rng.uniform(-1.5, 1.5), side * rng.uniform(0.04, 0.09), wmm * rng.uniform(0.85, 1.1)), colour, True, role)
def mist_lens(P, colour, x0, x1, y, hmm, rng, wob=0.6, mp=0.5, role="mist"):
    xs = np.linspace(x0, x1, 140); t = (xs - x0) / (x1 - x0); env = np.sin(np.pi * t) ** mp
    top = np.stack([xs, y - hmm / 2 * env + wob * np.sin(8 * t + rng.uniform(0, 6))], 1); bot = np.stack([xs, y + hmm / 2 * env], 1)[::-1]
    P.poly(np.vstack([top, bot]), colour, True, role)
def mist_cloud(P, colour, x0, x1, y, hmm, rng, role="mist"):
    """cloud bank: flat underside, 3 to 5 scalloped lobes of unequal size on top, tapering ends"""
    n = int(rng.integers(3, 6)); w = rng.dirichlet(np.ones(n) * 3) * (x1 - x0); xs = x0 + np.r_[0, np.cumsum(w)]; top = []
    for i in range(n):
        a = np.linspace(np.pi, 2 * np.pi, 12, endpoint=False); cx = (xs[i] + xs[i + 1]) / 2; rr = (xs[i + 1] - xs[i]) / 2
        hh = hmm * rng.uniform(0.55, 1.0) * (0.55 + 0.45 * math.sin(math.pi * (i + 0.5) / n))
        top += list(np.stack([cx + rr * np.cos(a), y - hh * np.sin(-a)], 1))
    top.append((x1, y)); P.poly(np.vstack([np.array(top), [[x1 - w[-1] * 0.1, y + hmm * 0.18], [x0 + w[0] * 0.1, y + hmm * 0.18]]]), colour, True, role)
def mist_streak(P, colour, x0, x1, y, hmm, rng, role="mist"):
    """long asymmetric streak: sharp left tip, blunt swelling, long right taper (or mirrored)"""
    xs = np.linspace(x0, x1, 150); t = (xs - x0) / (x1 - x0); pk = rng.uniform(0.25, 0.7); env = np.where(t < pk, (t / pk) ** 0.7, ((1 - t) / (1 - pk)) ** 1.3)
    sag = rng.uniform(-1, 1) * 2.0 * np.sin(np.pi * t)
    P.poly(np.vstack([np.stack([xs, y - hmm * 0.5 * env + sag], 1), np.stack([xs, y + hmm * 0.5 * env + sag], 1)[::-1]]), colour, True, role)
MIST = [mist_lens, mist_cloud, mist_streak]
def waves(P, y0, y1, n, amp, wl, rng, colours, role="motif"):
    xs = np.linspace(-10, W + 10, 400); cur = []
    for i in range(n):
        f = (i + 0.5) / n; y = y0 + (y1 - y0) * f ** 1.35; a = amp * (0.5 + f); ph = rng.uniform(0, 6.28)
        yy = y + a * np.sin(2 * np.pi * xs / (wl * (0.8 + 0.5 * f)) + ph) + 0.4 * a * np.sin(2 * np.pi * xs / (wl * 0.43) + ph * 1.7)
        cur.append(np.stack([xs, yy], 1))
    for i, cv in enumerate(cur):
        lower = cur[i + 1] if i + 1 < len(cur) else np.stack([xs, np.full_like(xs, W + 10)], 1)
        P.poly(np.vstack([cv, lower[::-1]]), colours[i % len(colours)], True, role)
    return cur
def ground_band(P, y, colour, rng, amp=2.0, drift=False, role="ground"):
    xs = np.linspace(-5, 305, 200); gy = y + amp * np.sin(xs / rng.uniform(26, 34) + rng.uniform(0, 6)) + 0.45 * amp * np.sin(xs / 9.0 + rng.uniform(0, 6))
    if drift:                                           # snow: soft scalloped drift edge
        gy = gy - 1.6 * np.abs(np.sin(xs / 7.0))
    P.poly(np.vstack([np.stack([xs, gy], 1), [[305, 305], [-5, 305]]]), colour, True, role); return xs, gy
def scallop_band(path, bump_h, pitch, below, wob=0.8):
    cen = resample(path, 0.5); nn = normals(cen); sarc = np.r_[0, np.cumsum(np.hypot(*np.diff(cen, axis=0).T))]
    up = bump_h * np.abs(np.sin(np.pi * sarc / pitch)) ** 0.6; dn = below + wob * np.sin(sarc / 9.0)
    return np.vstack([cen - nn * up[:, None], (cen + nn * dn[:, None])[::-1]])

# ---------- perches (the support), built relative to the subject ----------
def perch_branch(P, ctx, rng):
    """tapering ribbon entering from the behind-side frame edge, top edge touching the subject's contact line, tip beyond the front"""
    bx0, by0, bx1, by1 = ctx["bbox"]; f = ctx["front"]; cy = ctx["contact_y"]; hs = ctx["h"]
    w0 = float(np.clip(0.2 * hs, 14, 28)); w1 = 3.5
    xe = -8.0 if f > 0 else W + 8.0                                   # behind edge
    xt = (bx1 if f > 0 else bx0) + f * rng.uniform(0.0, 0.18) * ctx["w"]   # tip near the subject's front edge
    xm = (xe + xt) / 2; sag = rng.uniform(-6, 8)
    pts = [(xe, cy + w0 / 2 - 1.5 + rng.uniform(4, 14)), (xe + (xm - xe) * 0.6, cy + w0 * 0.42 + rng.uniform(-2, 3)), (xm, cy + w0 * 0.34 + sag * 0.4), (xt - f * 0.2 * abs(xt - xe) * 0.3, cy + w1 / 2 - 0.5 + sag * 0.2), (xt, cy + 1.0 + sag * 0.3)]
    cen = spl(pts, 120); P.poly(ribbon(cen, w0, w1), ctx["col"]["support"], True, "support")
    return dict(kind="branch", centre=cen, width=w0, edge=-f)
def perch_log(P, ctx, rng, moss=False):
    bx0, by0, bx1, by1 = ctx["bbox"]; f = ctx["front"]; cy = ctx["contact_y"]; hs = ctx["h"]
    wl = float(np.clip(0.38 * hs, 24, 44)); xe = -8.0 if f > 0 else W + 8.0
    xt = (bx1 if f > 0 else bx0) + f * rng.uniform(0.05, 0.3) * ctx["w"]
    rise = rng.uniform(-8, 3)
    cen = spl([(xe, cy + wl / 2 + 6 - rise * 0.5), (xe + (xt - xe) * 0.4, cy + wl / 2 + 2 - rise * 0.2), (xe + (xt - xe) * 0.75, cy + wl / 2 + 0.5 + rise * 0.1), (xt - f * 3, cy + wl / 2 + rise)], 100)
    P.poly(ribbon(cen, wl, wl * 0.92), ctx["col"]["support"], True, "support")
    e = cen[-1]; nn = normals(cen)[-1]; ang = math.degrees(math.atan2(nn[0], -nn[1])) if False else -4 * f
    P.poly(ellipse(e[0] + f * 1.5, e[1], wl * 0.23, wl * 0.46, ang), ctx["col"]["endgrain"], True, "support")
    P.poly(ellipse(e[0] + f * 1.5, e[1], wl * 0.1, wl * 0.26, ang), "ground", True, "support")
    for k in (0.25, 0.62):                                                         # two brush-like grain wires entering from the frame edge
        y = float(cen[int(len(cen) * 0.3)][1]) - wl / 2 + wl * k; xs = np.linspace(xe + 4 * -f, xe + (xt - xe) * (0.55 + 0.2 * k), 30)
        P.line(np.stack([xs, y + 1.4 * np.sin(np.linspace(0, 2.6, 30))], 1), role="support")
    if moss:
        top = cen + np.array([0, -wl / 2 + 1.0]); sel = np.arange(0, len(top) - 12)
        P.poly(scallop_band(top[sel], 3.0, 12.0, 6.0), ctx["col"]["leaf"], True, "support")
    return dict(kind="log", centre=cen, width=wl, edge=-f)
def perch_rock(P, ctx, rng):
    bx0, by0, bx1, by1 = ctx["bbox"]; cy = ctx["contact_y"]; cx = (bx0 + bx1) / 2; hw = ctx["w"] * rng.uniform(0.62, 0.8); hh = float(np.clip(0.22 * ctx["h"], 14, 30))
    pts = [(cx - hw, cy + hh), (cx - hw * 0.95, cy + hh * 0.35), (cx - hw * 0.5, cy + 0.5), (cx + hw * 0.1, cy + 1.0), (cx + hw * 0.7, cy + hh * 0.18), (cx + hw, cy + hh * 0.8), (cx + hw * 0.9, cy + hh * 1.15), (cx - hw * 0.2, cy + hh * 1.25)]
    P.poly(spl(pts, 90, closed=True), ctx["col"]["support"], True, "support")
    P.line(spl([(cx - hw * 0.35, cy + hh * 0.5), (cx - hw * 0.05, cy + hh * 0.85), (cx + hw * 0.35, cy + hh * 0.75)], 30), role="support")
    return dict(kind="rock", edge=None)

# ---------- sprigs ----------
def leaf_sprig(P, stem, colour, rng, n_leaf=6, lmin=13, lmax=20, wid=7, side0=1, role="motif", stem_line=True):
    cen = spl(stem, 100); nn = normals(cen)
    if stem_line: P.line(cen, role=role)
    for i, t in enumerate(np.linspace(0.18, 0.95, n_leaf)):
        j = int(t * (len(cen) - 1)); sd = side0 * (1 if i % 2 == 0 else -1); Ln = lmax - (lmax - lmin) * (i / max(1, n_leaf - 1))
        d = cen[min(j + 3, len(cen) - 1)] - cen[j]; d = d / (np.hypot(*d) + 1e-9); ang = nn[j] * sd * 0.8 + d; ang = ang / (np.hypot(*ang) + 1e-9)
        P.poly(lens(cen[j], cen[j] + ang * Ln, wid * (0.8 + 0.4 * rng.random()), bend=0.08 * sd), colour, True, role)
    d = cen[-1] - cen[-5]; d = d / np.hypot(*d); P.poly(lens(cen[-1], cen[-1] + d * lmin, wid * 0.9), colour, True, role); return cen
def pine_sprig(P, stem, colour, rng, n_tuft=3, role="motif"):
    cen = spl(stem, 100); P.line(cen, role=role)
    for t in np.linspace(0.3, 0.97, n_tuft):
        j = int(t * (len(cen) - 1)); b = cen[j]; d = cen[min(j + 3, len(cen) - 1)] - cen[j]; a0 = math.atan2(d[1], d[0])
        for k, da in enumerate((-0.9, -0.3, 0.3, 0.9)):
            a = a0 + da + 1.57 * 0 + rng.uniform(-0.1, 0.1); Ln = rng.uniform(13, 18) * (1 - 0.2 * abs(da))
            P.poly(lens(b, b + Ln * np.array([math.cos(a), math.sin(a)]), 3.4, bend=0.03), colour, True, role)
    return cen
def blossom_sprig(P, stem, petal, centre, rng, n=3, r=7.5, role="motif"):
    cen = spl(stem, 100); P.line(cen, role=role)
    for t in np.linspace(0.45, 0.97, n):
        j = int(t * (len(cen) - 1)); c = cen[j] + normals(cen)[j] * rng.uniform(-3, 3) * (1 if j % 2 else -1); ph = rng.uniform(0, 1.2)
        for k in range(5):
            a = ph + 2 * math.pi * k / 5; P.poly(circle(c[0] + 0.62 * r * math.cos(a), c[1] + 0.62 * r * math.sin(a), 0.5 * r, 24), petal, True, role)
        P.poly(circle(c[0], c[1], 0.3 * r, 20), centre, True, role)
    return cen
def susuki(P, base, tip_dx, height, colour, rng, role="motif"):
    bx, by = base; stem = spl([(bx, by), (bx - tip_dx * 0.1, by - height * 0.5), (bx + tip_dx * 0.7, by - height * 0.85), (bx + tip_dx, by - height)], 60); P.line(stem, role=role)
    d = stem[-1] - stem[-6]; d /= np.hypot(*d); P.poly(lens(stem[-1] - d * 2, stem[-1] + d * 30, 8.5, bend=0.06), colour, True, role)
def trunk_edge(P, ctx, rng, colour, side):
    """cropped trunk: tapering ribbon entering from the top edge at x just inside the side edge, runs off the bottom"""
    x = (rng.uniform(8, 24) if side < 0 else W - rng.uniform(8, 24)); w = rng.uniform(15, 22)
    cen = spl([(x + side * -2, -8), (x + side * 3, 80), (x - side * 2, 190), (x + side * 2, 310)], 80); P.poly(ribbon(cen, w * 0.8, w), colour, True, "motif"); return x, w
def acacia(P, x, y, s, colour_trunk, colour_crown, rng, role="motif"):
    """flat-topped far tree: slim trunk and a layered flat crown (2 lenses)"""
    P.poly(ribbon(spl([(x, y), (x + 1.2 * s * 0.1, y - 0.5 * s), (x - 0.04 * s, y - 0.9 * s)], 20), 0.09 * s * 3, 0.05 * s * 3), colour_trunk, True, role)
    P.poly(lens((x - 0.9 * s, y - 0.95 * s), (x + 0.9 * s, y - 0.95 * s), 0.38 * s, bend=0.05), colour_crown, True, role)
def mountain(P, x0, x1, ybase, peak_h, colour, rng, role="motif"):
    """soft far ridge: smooth peaked lens-like silhouette (one wire)"""
    xs = np.linspace(x0, x1, 120); t = (xs - x0) / (x1 - x0); pk = rng.uniform(0.3, 0.7)
    prof = np.where(t < pk, np.sin(0.5 * np.pi * np.clip(t / pk, 0, 1)) ** 1.3, np.cos(0.5 * np.pi * np.clip((t - pk) / (1 - pk), 0, 1)) ** 1.3)
    top = np.stack([xs, ybase - peak_h * prof], 1); P.poly(np.vstack([top, [[x1, ybase], [x0, ybase]]]), colour, True, role)
def disc(P, cx, cy, r, colour): P.poly(circle(cx, cy, r, 160), colour, True, "disc")
