#!/usr/bin/env python
"""Art Nouveau compositions for DCT.  nouveau.py --canon <dir> --out <dir> [--variants PHFV] [--level mm] [--no-harness]
canon dir: source.png, layers/subject.png (white = subject), layers/subject_lines.png (white lines on black), optional box.json.
Writes <out>/<variant>/ink.png (black ink on white, 1500 px, 300 mm square), harness stats/preview, and <out>/stats.json.
Variants:  P poster (arch + halo + flanking vines)  H halo (sunburst ring behind the subject + corner fans)
           F organic frame (two vines, leaves, flowers, tendrils reaching the subject)  V vein leaf (leaf-shaped window, spine and veins)"""
import sys, os, json, math, time, argparse, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nvlib import *
W = H = CANVAS
HARNESS = "/tmp/claude-0/s/847422254891/scratchpad/dct/harness"
rng_seed = 7

# ---------------------------------------------------------------- subject placement
def load_layers(canon):
    src = cv2.imread(canon + "/source.png")
    S = cv2.imread(canon + "/layers/subject.png", 0) > 127
    L = cv2.imread(canon + "/layers/subject_lines.png", 0)
    S = cv2.morphologyEx(S.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    cc, n = ndi.label(S)
    if n > 1: S = cc == (1 + np.bincount(cc.ravel())[1:].argmax())
    S = ndi.binary_fill_holes(S)
    return src, S, L

def place(S, L, tbox):
    """scale the subject's bounding box into tbox=(x0,y0,x1,y1) fractions of the canvas, centred. Returns canvas mask and lines."""
    ys, xs = np.nonzero(S); bx0, by0, bx1, by1 = xs.min(), ys.min(), xs.max(), ys.max()
    bw, bh = bx1 - bx0 + 1, by1 - by0 + 1
    tw, th = (tbox[2] - tbox[0]) * W, (tbox[3] - tbox[1]) * H
    s = min(tw / bw, th / bh); cx, cy = (tbox[0] + tbox[2]) * W / 2, (tbox[1] + tbox[3]) * H / 2
    M = np.array([[s, 0, cx - s * (bx0 + bx1) / 2], [0, s, cy - s * (by0 + by1) / 2]], np.float32)
    Sc = cv2.warpAffine(S.astype(np.float32), M, (W, H), flags=cv2.INTER_LINEAR)
    Sc = cv2.GaussianBlur(Sc, (0, 0), 4) > 0.5
    Lc = cv2.warpAffine(L, M, (W, H), flags=cv2.INTER_LINEAR)
    return Sc, Lc

# ---------------------------------------------------------------- subject ink
def subject_ink(ink, S, Lc, detail=0.7, band=True, bgap=(14, 28), minlen=60):
    """interior lines from PiDiNet (strong, long, smoothed) and a swelling band contour. Returns occupancy mask (subject + band)."""
    inner = ndi.binary_erosion(S, iterations=9)
    vals = Lc[inner]
    thr = max(40, np.percentile(vals, 100 - 100 * detail * 0.55)) if vals.size else 255
    m = (Lc >= thr) & inner
    ch, jc = ink_to_chains(m)
    nlines = 0
    for c in ch:
        if len(c['P']) * 2 < minlen: continue
        P = gsmooth(c['P'], 6, c['closed']); draw(ink, P, LW, c['closed']); nlines += 1
    cy, cx = ndi.center_of_mass(S)
    yy, xx = np.mgrid[:H, :W]; ang = np.arctan2(yy - cy, xx - cx)
    sd = ndi.distance_transform_edt(~S)
    mid = (bgap[0] + bgap[1]) / 2; amp = (bgap[1] - bgap[0]) / 2
    outer = sd <= mid + amp * (0.7 * np.sin(2 * ang + 1.0) + 0.3 * np.sin(5 * ang))
    outer = cv2.GaussianBlur(outer.astype(np.float32), (0, 0), 5) > 0.5
    for m_ in (S, outer):
        cs, _ = cv2.findContours(m_.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        for c in cs:
            if len(c) < 60: continue
            P = gsmooth(c.reshape(-1, 2).astype(float), 5, True); draw(ink, P, LW, True)
    occ = (outer if band else S) | S
    return occ, nlines

# ---------------------------------------------------------------- generators
def bez(c, n=60):
    c = np.asarray(c, float); t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * c[0] + 3 * (1 - t) ** 2 * t * c[1] + 3 * (1 - t) * t ** 2 * c[2] + t ** 3 * c[3]

def bez_chain(pts, n=50):
    """smooth path through control polygon of cubic segments: pts = [p0,c1,c2,p1,c3,c4,p2,...]"""
    out = []
    for i in range(0, len(pts) - 3, 3): out.append(bez(pts[i:i + 4], n))
    return np.vstack(out)

def wobble(P, amp=26, lam=360, phase=0.0, taper=60):
    P = resample(P, 3.0); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    T = np.gradient(P, axis=0); T /= (np.hypot(T[:, 0], T[:, 1])[:, None] + 1e-9); N = np.stack([-T[:, 1], T[:, 0]], 1)
    f = np.clip(np.minimum(d, d[-1] - d) / taper, 0, 1)
    return P + N * (amp * f * np.sin(2 * math.pi * d / lam + phase))[:, None]

def tang(P, i, k=6):
    a, b = P[max(i - k, 0)], P[min(i + k, len(P) - 1)]; t = b - a; return t / (np.hypot(*t) + 1e-9)

def rot(v, a): c, s = math.cos(a), math.sin(a); return np.array([v[0] * c - v[1] * s, v[0] * s + v[1] * c])

def leaf(base, direction, length, width, bend=0.0, vein_gap=34, ang=42):
    """polylines for a leaf: closed outline, midrib, side veins reaching the edge. direction is a unit vector."""
    d = np.asarray(direction, float); d /= np.hypot(*d); nrm = np.array([-d[1], d[0]])
    t = np.linspace(0, 1, 40)
    prof = width * np.sin(np.pi * t ** 0.8) ** 0.9
    ax = base[None] + t[:, None] * length * d[None] + (bend * length * np.sin(np.pi * t))[:, None] * nrm[None]
    top = ax + prof[:, None] * nrm[None]; bot = ax - prof[:, None] * nrm[None]
    outline = np.vstack([top, bot[::-1]])
    rib = ax[:int(0.93 * len(ax))]
    veins = []
    nv = int(max(0, (length * 0.72) // vein_gap))
    for k in range(nv):
        ti = 0.2 + 0.62 * k / max(nv - 1, 1) if nv > 1 else 0.45
        i = int(ti * 39); j = min(39, i + max(3, int(0.14 * 39)))
        p0 = ax[i]
        for sgn, edge in ((1, top), (-1, bot)): veins.append(np.array([p0, edge[j]]))
    return outline, rib, veins

def rosette(c, r, n=6, rot0=0.0):
    polys = []
    for k in range(n):
        a = rot0 + 2 * math.pi * k / n; d = np.array([math.cos(a), math.sin(a)])
        o, rib, _ = leaf(np.asarray(c) + d * r * 0.28, d, r, r * 0.30, 0, 1e9)
        polys.append((o, True)); polys.append((rib, False))
    t = np.linspace(0, 2 * math.pi, 40); polys.append((np.asarray(c) + r * 0.2 * np.stack([np.cos(t), np.sin(t)], 1), True))
    return polys

class Board:
    """ink canvas plus an occupancy mask; elements are only placed if they do not touch existing ink (crossings are forbidden)."""
    def __init__(s, allow):
        s.ink = np.zeros((H, W), np.uint8); s.occ = np.zeros((H, W), bool); s.allow = allow; s.n = {}
    def draw_polys(s, polys, w=LW):
        t = np.zeros((H, W), np.uint8)
        for P, closed in polys: draw(t, P, w, closed)
        return t > 0
    def place(s, polys, attach=None, name='x', pad=9, w=LW):
        t = s.draw_polys(polys, w)
        if (t & ~s.allow).sum() > 0: return False
        chk = t.copy()
        if attach is not None:
            yy0, yy1 = int(max(attach[1] - 36, 0)), int(min(attach[1] + 36, H)); xx0, xx1 = int(max(attach[0] - 36, 0)), int(min(attach[0] + 36, W))
            chk[yy0:yy1, xx0:xx1] = False
        if (chk & s.occ).sum() > 12: return False
        s.ink[t] = 255; s.occ |= thick(t, pad); s.n[name] = s.n.get(name, 0) + 1; return True
    def force(s, polys, name='x', pad=9, w=LW):
        t = s.draw_polys(polys, w); s.ink[t] = 255; s.occ |= thick(t, pad); s.n[name] = s.n.get(name, 0) + 1
    def band(s, P, gap=12, name='band'):
        t = np.zeros((H, W), np.uint8); draw(t, P, gap + 2 * LW); u = np.zeros((H, W), np.uint8); draw(u, P, gap)
        ring = (t > 0) & (u == 0); s.ink[ring] = 255; s.occ |= thick(t > 0, 9); s.n[name] = s.n.get(name, 0) + 1

def put_leaf(B, base, d, length, width, bend=0.1, name='leaf'):
    o, rib, vs = leaf(base, d, length, width, bend)
    return B.place([(o, True), (rib, False)] + [(v, False) for v in vs], attach=base, name=name)

def vine(B, P, side0=1, leaf_every=130, lmin=95, lmax=170, tend_every=2, rng=None, gap=0, name='vine', skip=(), draw_stem=True):
    """draw P as a stem (band if gap>0), hang alternating leaves, and curl tendrils off every few leaves"""
    if draw_stem:
        if gap: B.band(P, gap, name)
        else: B.force([(P, False)], name)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    k = 0; s = leaf_every * 0.6; side = side0; nleaf = 0
    while s < d[-1] - 30:
        i = int(np.searchsorted(d, s)); T = tang(P, min(i, len(P) - 1)); base = P[min(i, len(P) - 1)]
        if (round(s / leaf_every)) in skip: s += leaf_every; continue
        L = rng.uniform(lmin, lmax); w = L * rng.uniform(0.26, 0.34)
        ok = False
        for sc in (1, 0.8, 0.62):
            for a in (50, 62, 38):
                dd = rot(T, side * math.radians(a)); ok = put_leaf(B, base + dd * (11 if gap else 3), dd, L * sc, w * sc, side * 0.12, 'leaf')
                if ok: break
            if ok: break
        nleaf += ok
        if ok and (k % tend_every == tend_every - 1):
            for turn in (-side, side):
                for Lc_ in (130, 95, 70):
                    cu = curl(base, rot(T, -side * math.radians(40)), turn, Lc_, 0.002, 0.07)
                    if B.place([(cu, False)], attach=base, name='tendril', pad=7): break
        side = -side; k += 1; s += leaf_every * rng.uniform(0.85, 1.15)
    return nleaf

def connect(B, P, target_occ_mask, n=4, rng=None, maxd=420):
    """S-curve tendrils from the vine to the subject band"""
    ys, xs = np.nonzero(thick(target_occ_mask, 3) & ~ndi.binary_erosion(thick(target_occ_mask, 3), iterations=2))
    if len(xs) == 0: return 0
    done = 0; idx = np.arange(20, len(P) - 20, 25); rng.shuffle(idx)
    for i in idx:
        if done >= n: break
        p = P[i]; dd = np.hypot(xs - p[0], ys - p[1]); j = dd.argmin()
        if dd[j] > maxd or dd[j] < 80: continue
        q = np.array([xs[j], ys[j]], float); v = q - p; nv = np.array([-v[1], v[0]]) / (np.hypot(*v) + 1e-9)
        sg = rng.choice([-1, 1])
        c = [p, p + v * 0.3 + nv * 0.35 * dd[j] * sg, p + v * 0.7 - nv * 0.30 * dd[j] * sg, q]
        cur = bez(c, 60)
        # stop just short of the band so it ends touching it
        if B.place([(cur[:-4], False)], attach=p, name='connector', pad=7): done += 1
    return done

def spiral_pts(c, r0, gap, turns, sign, rot0=0.0):
    th = np.linspace(0, 2 * math.pi * turns, int(turns * 70)); r = r0 + gap * th / (2 * math.pi)
    return np.stack([c[0] + r * np.cos(sign * th + rot0), c[1] + r * np.sin(sign * th + rot0)], 1)

def window_border(B, inset=18, gap=0):
    B.force([(np.array([[inset, inset], [W - inset, inset], [W - inset, H - inset], [inset, H - inset]], float), True)], 'border')
    if gap:
        k = inset + gap; B.force([(np.array([[k, k], [W - k, k], [W - k, H - k], [k, H - k]], float), True)], 'border2')

def rect_mask(inset):
    m = np.zeros((H, W), bool); m[inset:H - inset, inset:W - inset] = True; return m

# ---------------------------------------------------------------- variants
def var_F(S0, L0, rng):
    """organic frame: two asymmetric vines up the sides and over the top, leaves, flowers, tendrils reaching the subject"""
    S, Lc = place(S0, L0, (0.24, 0.2, 0.76, 0.84))
    ink_s = np.zeros((H, W), np.uint8); occ_s, nl = subject_ink(ink_s, S, Lc)
    B = Board(rect_mask(20)); B.occ |= thick(occ_s, 14)
    window_border(B, 18)
    m = 85
    VL = bez_chain([(m, H - m + 20), (m + 170, H * 0.74), (m - 30, H * 0.42), (m + 70, H * 0.28),
                    (m + 150, H * 0.14), (m + 40, m + 10), (W * 0.30, m + 40),
                    (W * 0.40, m + 70), (W * 0.46, m + 5), (W * 0.52, m + 40)])
    VR = bez_chain([(W - m, H - m + 10), (W - m - 130, H * 0.70), (W - m + 20, H * 0.45), (W - m - 60, H * 0.30),
                    (W - m - 160, H * 0.12), (W - m - 20, m), (W * 0.72, m + 60),
                    (W * 0.62, m + 80), (W * 0.58, m + 20), (W * 0.54, m + 55)])
    VL = wobble(VL, 30, 420, 0.0); VR = wobble(VR, 26, 380, 2.0)
    nlv = vine(B, VL, 1, 120, 130, 230, 2, rng, gap=11, name='vineL'); nrv = vine(B, VR, -1, 125, 120, 220, 2, rng, gap=11, name='vineR')
    # flowers near the bottom corners and the crown
    nf = 0
    for r in (78, 70, 64):
        for _ in range(200):
            c = (rng.uniform(0.12, 0.88) * W, rng.uniform(0.10, 0.92) * H)
            if B.place(rosette(c, r, 6, rng.uniform(0, 1)), name='flower', pad=14): nf += 1; break
    nc = connect(B, VL, occ_s, 3, rng) + connect(B, VR, occ_s, 3, rng)
    ink = B.ink.copy(); ink[thick(occ_s, 1)] = 0; ink |= ink_s
    return ink, dict(vine_leaves=nlv + nrv, connectors=nc, subject_lines=nl, **B.n)

def var_H(S0, L0, rng):
    """halo: sunburst ring behind the whole subject, corner fans, plain double border"""
    S, Lc = place(S0, L0, (0.2, 0.16, 0.8, 0.88))
    ink_s = np.zeros((H, W), np.uint8); occ_s, nl = subject_ink(ink_s, S, Lc)
    B = Board(rect_mask(20)); B.occ |= thick(occ_s, 12)
    window_border(B, 18, 14)
    ys, xs = np.nonzero(S); cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    r = min(0.5 * math.hypot(xs.max() - xs.min(), ys.max() - ys.min()) * 1.08, 0.46 * W)
    r = max(r, 0.36 * W); cy = min(max(cy, r + 60), H - r - 60); cx = W / 2
    t = np.linspace(0, 2 * math.pi, 300); circ = lambda rr: np.stack([cx + rr * np.cos(t), cy + rr * np.sin(t)], 1)
    B.force([(circ(r), True)], 'ring', pad=4); B.force([(circ(r - 44), True)], 'ring', pad=4)
    for a in np.linspace(0, 2 * math.pi, 28, endpoint=False):
        d = np.array([math.cos(a), math.sin(a)]); B.force([(np.array([[cx, cy] + d * (r - 44), [cx, cy] + d * r]), False)], 'spoke', pad=4)
    for rr in (r + 40, r + 80):                      # outer ripple rings, broken by the window
        B.force([(circ(rr), True)], 'ripple', pad=4)
    # corner fans (quarter circles)
    for cxy, a0 in (((18, 18), 0), ((W - 18, 18), 90), ((W - 18, H - 18), 180), ((18, H - 18), 270)):
        for rr in (110, 160, 210):
            a = np.radians(np.linspace(a0, a0 + 90, 50)); B.force([(np.stack([cxy[0] + rr * np.cos(a), cxy[1] + rr * np.sin(a)], 1), False)], 'fan', pad=4)
    ink = B.ink.copy(); ink[~B.allow] = 0
    ink[thick(occ_s, 1)] = 0; ink |= ink_s
    return ink, dict(subject_lines=nl, halo_r_mm=round(r * 0.2), **B.n)

def var_P(S0, L0, rng):
    """poster: arch window with banded frame, halo behind the head, vines flanking the subject, base band"""
    S, Lc = place(S0, L0, (0.28, 0.27, 0.72, 0.84))
    ink_s = np.zeros((H, W), np.uint8); occ_s, nl = subject_ink(ink_s, S, Lc, band=True)
    ys, xs = np.nonzero(S)
    B = Board(rect_mask(20)); B.occ |= thick(occ_s, 12)
    window_border(B, 18)
    def arch(k, n=120):
        l, r_, t_, b = k, W - 1 - k, k, H - 1 - k - 40; R = (r_ - l) / 2; a = np.linspace(math.pi, 2 * math.pi, n)
        return np.vstack([[l, b], np.stack([(l + r_) / 2 + R * np.cos(a), t_ + R + R * np.sin(a)], 1), [r_, b]]), R
    Po, R = arch(80); Pi, _ = arch(80 + 46)
    B.force([(Po, False)], 'arch', pad=4); B.force([(Pi, False)], 'arch', pad=4)
    B.force([(np.array([[80, H - 121], [W - 81, H - 121]], float), False)], 'base', pad=4)
    B.force([(np.array([[80 + 46, H - 121 - 40], [W - 81 - 46, H - 121 - 40]], float), False)], 'base', pad=4)
    inside = np.zeros((H, W), np.uint8); cv2.fillPoly(inside, [np.round(Pi).astype(np.int32)], 1)
    # halo behind the head
    hy = ys.min() + 0.20 * (ys.max() - ys.min()); hx = xs.mean(); hr = 0.30 * W
    hy = max(hy, 80 + 46 + hr * 0.95)
    t = np.linspace(0, 2 * math.pi, 300); circ = lambda rr: np.stack([hx + rr * np.cos(t), hy + rr * np.sin(t)], 1)
    halo_polys = [(circ(hr), True), (circ(hr - 40), True)] + [(np.array([[hx, hy] + np.array([math.cos(a), math.sin(a)]) * (hr - 40), [hx, hy] + np.array([math.cos(a), math.sin(a)]) * hr]), False) for a in np.linspace(0, 2 * math.pi, 20, endpoint=False)]
    for p_, c_ in halo_polys: pass
    tmp = B.draw_polys(halo_polys); tmp &= inside > 0; B.ink[tmp] = 255; B.occ |= thick(tmp, 6)
    # vines flanking the subject, rising from the bottom corners of the arch
    B.allow = (inside > 0) & rect_mask(20)
    VL = bez_chain([(80 + 70, H - 121 - 50), (80 + 130, H * 0.62), (80 + 40, H * 0.5), (80 + 105, H * 0.40)])
    VR = bez_chain([(W - 80 - 70, H - 121 - 50), (W - 80 - 120, H * 0.60), (W - 80 - 30, H * 0.48), (W - 80 - 100, H * 0.37)])
    nlv = vine(B, VL, 1, 120, 85, 140, 3, rng, name='vineL') + vine(B, VR, -1, 125, 80, 135, 3, rng, name='vineR')
    # spandrel scrolls (outside the arch, inside the window)
    B.allow = (inside == 0) & rect_mask(20) & ~thick(np.isin(np.zeros((H, W), np.uint8), [1]), 1)
    archfill = np.zeros((H, W), np.uint8); cv2.fillPoly(archfill, [np.round(Po).astype(np.int32)], 1)
    B.allow = (archfill == 0) & rect_mask(24)
    for sgn, c in ((1, (0.13 * W, 0.12 * H)), (-1, (0.87 * W, 0.12 * H))):
        sp = spiral_pts(c, 10, 20, 2.4, sgn, 0 if sgn == 1 else math.pi); B.place([(sp, False)], name='scroll', pad=6)
        e = sp[-1]; tgt = (80 + 6 if sgn == 1 else W - 86, 80 + R * 0.75)
        stem = bez([e, e + np.array([0, 90.0]), np.array(tgt) - np.array([0, 90.0]), np.array(tgt)], 50); B.place([(stem, False)], attach=e, name='scroll_stem', pad=6)
    ink = B.ink.copy(); ink[thick(occ_s, 1)] = 0; ink |= ink_s
    return ink, dict(vine_leaves=nlv, subject_lines=nl, **B.n)

def var_V(S0, L0, rng):
    """vein leaf: the window is a leaf; a midrib runs behind the subject and veins sweep to the edge"""
    S, Lc = place(S0, L0, (0.3, 0.26, 0.7, 0.8))
    ink_s = np.zeros((H, W), np.uint8); occ_s, nl = subject_ink(ink_s, S, Lc)
    y0, y1 = 75, H - 75; yy = np.arange(H); u = np.clip((yy - y0) / (y1 - y0), 0, 1)
    def hw(inset): return np.maximum(0.0, 0.41 * W * np.sin(np.pi * u) ** 0.58 - inset)
    def lens(inset, n=200):
        v = np.linspace(0, 1, n); y = y0 + v * (y1 - y0); h = np.maximum(1, 0.41 * W * np.sin(np.pi * v) ** 0.58 - inset)
        return np.vstack([np.stack([W / 2 - h, y], 1), np.stack([W / 2 + h, y], 1)[::-1]])
    out_p, in_p = lens(0), lens(30)
    inside = np.zeros((H, W), np.uint8); cv2.fillPoly(inside, [np.round(in_p).astype(np.int32)], 1)
    B = Board(inside > 0); B.occ |= thick(occ_s, 12)
    B.allow = np.ones((H, W), bool)
    B.force([(out_p, True)], 'leaf_edge', pad=4); B.force([(in_p, True)], 'leaf_edge', pad=4)
    B.allow = inside > 0
    spine = bez([(W / 2, y1 - 24), (W / 2 + 90, H * 0.68), (W / 2 - 90, H * 0.32), (W / 2, y0 + 24)], 300)
    B.force([(spine, False)], 'midrib', pad=4)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(spine, axis=0).T))]
    nv = 0; s = 90.0
    vocc = thick(B.draw_polys([(spine, False)]), 9) | thick(B.draw_polys([(out_p, True), (in_p, True)]), 3)
    while s < d[-1] - 70:
        i = int(np.searchsorted(d, s)); T = tang(spine, i, 4); base = spine[i]
        f = s / d[-1]
        for sgn in (1, -1):
            hd = rot(T, sgn * math.radians(60 - 16 * f)); p = base.copy(); pts = [p.copy()]
            for step in range(420):
                cr = hd[0] * T[1] - hd[1] * T[0]
                if np.dot(hd, T) < 0.93: hd = rot(hd, math.copysign(0.0045 * (1 - 0.4 * f), cr))
                p = p + hd * 3.0; xi, yi = int(p[0]), int(p[1])
                if not (0 <= xi < W and 0 <= yi < H) or inside[yi, xi] == 0: pts.append(p.copy()); break
                if step > 6 and vocc[yi, xi]: pts.append(p.copy()); break    # ends on a neighbouring vein: no crossings
                pts.append(p.copy())
            pts = np.array(pts)
            if len(pts) > 14:
                t_ = B.draw_polys([(pts, False)]); B.ink[t_] = 255; vocc |= thick(t_, 9); nv += 1
        s += 74 - 14 * f
    # corner tendrils outside the leaf
    B.allow = (inside == 0) & rect_mask(24)
    for sgn, c in ((1, (120, 130)), (-1, (W - 120, 130)), (1, (120, H - 150)), (-1, (W - 120, H - 150))):
        sp = spiral_pts(c, 8, 17, 2.2, sgn, rng.uniform(0, 6)); B.place([(sp, False)], name='corner_curl', pad=6)
    ink = B.ink.copy(); ink[thick(occ_s, 1)] = 0; ink |= ink_s
    return ink, dict(veins=nv, subject_lines=nl, **B.n)

VARS = dict(P=var_P, H=var_H, F=var_F, V=var_V)
NAMES = dict(P='poster', H='halo', F='organic_frame', V='vein_leaf')

def run_harness(ink_png, outdir, name, level=None):
    cmd = ["npx", "tsx", "run.mjs", "--ink", ink_png, "--size", "300", "--out", outdir, "--name", name]
    if level: cmd += ["--level", str(level)]
    r = subprocess.run(cmd, cwd=HARNESS, capture_output=True, text=True, timeout=400)
    f = f"{outdir}/{name}.json"
    return json.load(open(f)) if os.path.exists(f) else {"error": (r.stderr or r.stdout)[-300:]}

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--canon", required=True); a.add_argument("--out", required=True)
    a.add_argument("--variants", default="PHFV"); a.add_argument("--level", type=float, default=0); a.add_argument("--no-harness", action="store_true"); a = a.parse_args()
    src, S0, L0 = load_layers(a.canon); stats = {}
    for v in a.variants:
        t = time.time(); rng = np.random.default_rng(rng_seed)
        ink, meta = VARS[v](S0, L0, rng); tg = time.time() - t
        d = f"{a.out}/{NAMES[v]}"; os.makedirs(d, exist_ok=True)
        cv2.imwrite(d + "/ink.png", 255 - ink)
        st = dict(variant=NAMES[v], gen_s=round(tg, 1), gen=meta)
        if not a.no_harness:
            t = time.time(); h = run_harness(os.path.abspath(d + "/ink.png"), os.path.abspath(d), "pattern", a.level or None); st['harness_s'] = round(time.time() - t, 1)
            st['harness'] = {k: h.get(k) for k in ('cells', 'wires', 'wire_walls', 'total_wire_length_mm', 'smallest_cell_mm2', 'median_cell_mm2', 'cells_under_3mm2', 'level_used_mm', 'error')}
        stats[NAMES[v]] = st; print(json.dumps(st), flush=True)
    json.dump(stats, open(a.out + "/stats.json", "w"), indent=1)
