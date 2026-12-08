#!/usr/bin/env python
"""Art Nouveau compositions for DCT, on a canon dir (gallery/README.md "Canon layer contract").
  nouveau.py --canon gallery/canon/heron_s7 --out gallery/nouveau/heron_s7 [--variants HPFV] [--level 1.5] [--no-render]
Uses layers/subject.png, layers/subject_lines.png (skeleton), source.png. Background is designed (generated curves), not segmented.
Variants: H halo (rays + segmented ring)  P poster (arch + halo + vines + water)  F organic frame (one frame vine, connected leaves/blooms)  V vein leaf.
Output per variant: <out>/<name>/{ink.png, recomposed.png, pattern.*, fills/*.png, overrides.json, render_*.png} and <out>/stats.json."""
import sys, os, json, math, time, argparse, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nouveau_v1 import *          # helpers: Board, leaf, rosette, vine, wobble, bez, spiral_pts, thick, draw, gsmooth, ink_to_chains ...
from nvlib import *
G = "/tmp/claude-0/s/847422254891/scratchpad/dct/gallery"
PY = "/tmp/claude-0/s/847422254891/scratchpad/dct/venv/bin/python"
PAL = dict(teal="#1F6F6B", amber="#D9A03A", olive="#6F7332", plum="#5E2A4F", cream="#EFE3C2", terracotta="#B4572F", sage="#9CA989", deepgreen="#284B35", rose="#C78F8A")

# ------------------------------------------------------------------ canon + placement
def load_canon(canon):
    L = canon + "/layers/"
    src = cv2.imread(canon + "/source.png")
    S = cv2.imread(L + "subject.png", 0) > 127
    Ln = cv2.imread(L + "subject_lines.png", 0) > 127
    h, w = S.shape; r = max(5, int(round(h * 0.012)))                  # opening radius ~ 6 px at 512: removes legs, beak, wisps
    Sb = cv2.morphologyEx(S.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))) > 0
    cc, n = ndi.label(Sb)
    if n > 1: Sb = cc == (1 + np.bincount(cc.ravel())[1:].argmax())
    return dict(src=src, S=S, Sb=Sb, lines=Ln, name=os.path.basename(canon.rstrip('/')))

def place(C, tbox, bg=(194, 227, 239)):
    S = C['S']; ys, xs = np.nonzero(S); bx0, by0, bx1, by1 = xs.min(), ys.min(), xs.max(), ys.max()
    tw, th = (tbox[2] - tbox[0]) * W, (tbox[3] - tbox[1]) * H
    s = min(tw / (bx1 - bx0 + 1), th / (by1 - by0 + 1)); cx, cy = (tbox[0] + tbox[2]) * W / 2, (tbox[1] + tbox[3]) * H / 2
    M = np.array([[s, 0, cx - s * (bx0 + bx1) / 2], [0, s, cy - s * (by0 + by1) / 2]], np.float32)
    wp = lambda a, f=cv2.INTER_LINEAR: cv2.warpAffine(a, M, (W, H), flags=f)
    Sc = cv2.GaussianBlur(wp(S.astype(np.float32)), (0, 0), 2.5) > 0.5
    Sbc = cv2.GaussianBlur(wp(C['Sb'].astype(np.float32)), (0, 0), 4) > 0.5
    Lc = wp(cv2.dilate(C['lines'].astype(np.uint8) * 255, np.ones((3, 3), np.uint8))) > 90
    rec = np.zeros((H, W, 3), np.uint8); rec[:] = bg
    col = wp(C['src'], cv2.INTER_CUBIC); rec[Sc] = col[Sc]
    return Sc, Sbc, Lc, rec, s

# ------------------------------------------------------------------ subject ink
def subject_ink(ink, S, Sb, Lc, bgap=(14, 28), minlen=70, clip=None):
    inner = ndi.binary_erosion(S, iterations=7)
    ch, jc = ink_to_chains(Lc & inner)
    cont = np.zeros((H, W), np.uint8)
    cs, _ = cv2.findContours(S.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    for c in cs:
        if len(c) > 40: draw(cont, gsmooth(c.reshape(-1, 2).astype(float), 2.5, True), LW, True)
    ink[cont > 0] = 255
    dd, ii = ndi.distance_transform_edt(cont == 0, return_indices=True)
    n = 0
    for c in ch:
        if len(c['P']) * 2 < minlen: continue
        P = gsmooth(c['P'], 5, c['closed'])
        if not c['closed']:                                   # lines that end near the outline are joined to it (fewer free wires)
            for e in (0, -1):
                x, y = int(P[e][0]), int(P[e][1])
                if 0 <= x < W and 0 <= y < H and dd[y, x] < 45:
                    tgt = np.array([ii[1][y, x], ii[0][y, x]], float)
                    P = np.vstack([tgt, P]) if e == 0 else np.vstack([P, tgt])
        draw(ink, P, LW, c['closed']); n += 1
    cy, cx = ndi.center_of_mass(Sb); yy, xx = np.mgrid[:H, :W]; ang = np.arctan2(yy - cy, xx - cx)
    sd = ndi.distance_transform_edt(~Sb); mid = sum(bgap) / 2; amp = (bgap[1] - bgap[0]) / 2
    O = sd <= mid + amp * (0.7 * np.sin(2 * ang + 1.0) + 0.3 * np.sin(5 * ang))
    O = cv2.GaussianBlur(O.astype(np.float32), (0, 0), 6) > 0.5
    t = np.zeros((H, W), np.uint8)
    cs, _ = cv2.findContours(O.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    for c in cs:
        if len(c) > 60: draw(t, gsmooth(c.reshape(-1, 2).astype(float), 5, True), LW, True)
    t[thick(S, 3)] = 0                                # the band opens where legs and beak leave the body
    if clip is not None: t[~clip] = 0
    ink[t > 0] = 255
    return (O | S), O & ~S, n

def head_of(Sb):
    ys, xs = np.nonzero(Sb); y0 = ys.min(); sel = ys < y0 + 0.14 * (ys.max() - y0); return xs[sel].mean(), ys[sel].mean()

# ------------------------------------------------------------------ colour helpers (masks for the renderer)
def alt_masks(region, ink, key):
    """connected cells of `region` not cut by ink, alternately numbered by key(cx, cy); returns (even_mask, odd_mask)"""
    lab_, n = ndi.label(region & ~thick(ink > 0, 3))
    if n == 0: return np.zeros((H, W), bool), np.zeros((H, W), bool)
    cm = ndi.center_of_mass(np.ones_like(lab_), lab_, range(1, n + 1)); ar = np.bincount(lab_.ravel(), minlength=n + 1)[1:]
    order = sorted([i for i in range(n) if ar[i] > 300], key=lambda i: key(cm[i][1], cm[i][0]))
    ev = np.isin(lab_, [i + 1 for k, i in enumerate(order) if k % 2 == 0]); od = np.isin(lab_, [i + 1 for k, i in enumerate(order) if k % 2 == 1])
    return ev, od

def subject_fills(Sc, Sbc, ink, band, main, alt, thin, bandc):
    body = Sc & Sbc | (Sc & thick(Sbc, 6) & ~(Sc & ~thick(Sbc, 6)))
    thinm = Sc & ~thick(Sbc, 8)
    ev, od = alt_masks(Sc & ~thinm, ink, lambda x, y: x + 0.6 * y)
    lab_, n = ndi.label(Sc & ~thick(ink > 0, 3)); ar = np.bincount(lab_.ravel())
    smallc = np.isin(lab_, [i for i in range(1, n + 1) if ar[i] < 2600])
    return [(Sc, main), (smallc & od, alt), (thinm, thin), (band, bandc)]

def fill_poly_mask(polys):
    m = np.zeros((H, W), np.uint8)
    for P in polys: cv2.fillPoly(m, [np.round(np.asarray(P)).astype(np.int32)], 1)
    return m > 0

# ------------------------------------------------------------------ variants
def var_H(C, rng):
    Sc, Sbc, Lc, rec, sc = place(C, (0.2, 0.09, 0.8, 0.94))
    ink_s = np.zeros((H, W), np.uint8); occ, band, nl = subject_ink(ink_s, Sc, Sbc, Lc)
    B = Board(rect_mask(20)); B.occ |= thick(occ, 12)
    B.force([(np.array([[18, 18], [W - 18, 18], [W - 18, H - 18], [18, H - 18]], float), True)], 'border')
    B.force([(np.array([[34, 34], [W - 34, 34], [W - 34, H - 34], [34, H - 34]], float), True)], 'border2')
    hx, hy = W / 2, 0.40 * H; r = 0.40 * W
    t = np.linspace(0, 2 * math.pi, 400); circ = lambda rr: np.stack([hx + rr * np.cos(t), hy + rr * np.sin(t)], 1)
    B.force([(circ(r), True)], 'ring'); B.force([(circ(r - 46), True)], 'ring')
    nsp = 24
    for k in range(nsp):
        a = 2 * math.pi * (k + 0.5) / nsp; d = np.array([math.cos(a), math.sin(a)])
        B.force([(np.array([[hx, hy] + d * (r - 46), [hx, hy] + d * r]), False)], 'segment')
        B.force([(np.array([[hx, hy] + d * (r + 3), [hx, hy] + d * 1500]), False)], 'ray')
    ink = B.ink.copy(); ink[~B.allow] = 0; ink[thick(occ, 1)] = 0; ink |= ink_s
    yy, xx = np.mgrid[:H, :W]; rr = np.hypot(xx - hx, yy - hy); an = (np.arctan2(yy - hy, xx - hx) % (2 * math.pi))
    sect = (an / (2 * math.pi) * nsp - 0.5 + nsp).astype(int) % nsp
    fills = [(np.ones((H, W), bool), PAL['teal']),
             (rr < r - 46, PAL['amber']),
             ((rr >= r - 46) & (rr < r) & (sect % 2 == 0), PAL['plum']), ((rr >= r - 46) & (rr < r) & (sect % 2 == 1), PAL['terracotta']),
             ((rr >= r) & (sect % 2 == 1), PAL['deepgreen'])] + subject_fills(Sc, Sbc, ink, band, PAL['cream'], PAL['sage'], PAL['plum'], PAL['plum'])
    return ink, dict(subject_lines=nl, **B.n), rec, fills

def ripples(B, y0, n=2, gap=44, amp=16, lam=240):
    allow_x = np.nonzero(B.allow[y0])[0]
    if len(allow_x) == 0: return
    x = np.arange(allow_x.min() + 4, allow_x.max() - 3, 4.0)
    for k in range(n):
        y = y0 + k * gap + amp * np.sin(2 * math.pi * x / lam + k * 1.3)
        B.force([(np.stack([x, y], 1), False)], 'ripple', pad=5)

def var_P(C, rng):
    Sc, Sbc, Lc, rec, sc = place(C, (0.27, 0.23, 0.73, 0.86))
    ink_s = np.zeros((H, W), np.uint8); occ, band, nl = subject_ink(ink_s, Sc, Sbc, Lc)
    B = Board(rect_mask(20)); B.occ |= thick(occ, 12)
    B.force([(np.array([[18, 18], [W - 18, 18], [W - 18, H - 18], [18, H - 18]], float), True)], 'border')
    def arch(k, n=140):
        l, r_, t_, b = k, W - 1 - k, k, H - 1 - k - 40; R = (r_ - l) / 2; a = np.linspace(math.pi, 2 * math.pi, n)
        return np.vstack([[l, b], np.stack([(l + r_) / 2 + R * np.cos(a), t_ + R + R * np.sin(a)], 1), [r_, b]]), R
    Po, R = arch(80); Pi, _ = arch(80 + 46)
    B.force([(Po, False)], 'arch'); B.force([(Pi, False)], 'arch')
    inside = np.zeros((H, W), np.uint8); cv2.fillPoly(inside, [np.round(Pi).astype(np.int32)], 1); inside = inside > 0
    outer_arch = np.zeros((H, W), np.uint8); cv2.fillPoly(outer_arch, [np.round(Po).astype(np.int32)], 1); outer_arch = outer_arch > 0
    # halo behind the head
    hx0, hy0 = head_of(Sbc); hr = 0.27 * W; hx = min(max(hx0, 0.40 * W), 0.60 * W); hy = max(hy0, 80 + 46 + hr + 30)
    t = np.linspace(0, 2 * math.pi, 400); circ = lambda rr: np.stack([hx + rr * np.cos(t), hy + rr * np.sin(t)], 1)
    nsp = 20; hp = [(circ(hr), True), (circ(hr - 40), True)] + [(np.array([[hx, hy] + np.array([math.cos(a), math.sin(a)]) * (hr - 40), [hx, hy] + np.array([math.cos(a), math.sin(a)]) * hr]), False) for a in 2 * math.pi * (np.arange(nsp) + 0.5) / nsp]
    tmp = B.draw_polys(hp); tmp &= inside; B.ink[tmp] = 255; B.occ |= thick(tmp, 6)
    # water: ripples, then a base band
    B.allow = inside & rect_mask(20)
    ripples(B, int(H * 0.83), 2, 44)
    B.force([(np.array([[80, H - 121], [W - 81, H - 121]], float), False)], 'base')
    # flanking vines (leaves 120 to 210 px)
    VL = wobble(bez_chain([(80 + 60, H - 121), (80 + 130, H * 0.66), (80 + 40, H * 0.52), (80 + 120, H * 0.40)]), 22, 300, 0)
    VR = wobble(bez_chain([(W - 80 - 60, H - 121), (W - 80 - 120, H * 0.64), (W - 80 - 40, H * 0.50), (W - 80 - 110, H * 0.38)]), 22, 300, 2)
    nlv = vine(B, VL, 1, 140, 130, 210, 2, rng, gap=9, name='vineL') + vine(B, VR, -1, 140, 130, 210, 2, rng, gap=9, name='vineR')
    # spandrel vines, one in each top corner, hung from the arch
    B.allow = ~outer_arch & rect_mask(22)
    for sg in (1, -1):
        cx_ = 750; a0 = math.radians(205) if sg == 1 else math.radians(335)
        A = np.array([cx_ + 672 * math.cos(a0), 80 + 672 + 672 * math.sin(a0)])
        tx = 60 if sg == 1 else W - 60
        V = bez_chain([A + np.array([0, 0]), A + np.array([sg * -50.0, -80.0]), np.array([tx + sg * 40.0, 230.0]), np.array([tx + sg * 15.0, 110.0]),
                       np.array([tx - sg * 5.0, 50.0]), np.array([tx + sg * 140.0, 40.0]), np.array([cx_ + sg * -230.0, 52.0])])
        nlv += vine(B, wobble(V, 10, 200, 1.0), sg, 110, 80, 130, 2, rng, gap=9, name='spandrel')
    ink = B.ink.copy(); ink[thick(occ, 1)] = 0; ink |= ink_s
    yy, xx = np.mgrid[:H, :W]; rr = np.hypot(xx - hx, yy - hy)
    an = (np.arctan2(yy - hy, xx - hx) % (2 * math.pi)); sect = (an / (2 * math.pi) * nsp - 0.5 + nsp).astype(int) % nsp
    leafev, leafod = alt_masks(~outer_arch | inside, ink_s | B.ink, lambda x, y: y)   # coarse: leaves & flower cells are small closed cells
    small = np.zeros((H, W), bool)
    lab_, n = ndi.label(~thick(ink > 0, 2)); ar = np.bincount(lab_.ravel())
    small = np.isin(lab_, [i for i in range(1, n + 1) if ar[i] < 22000])
    fills = [(np.ones((H, W), bool), PAL['cream']),
             (~outer_arch, PAL['teal']), (outer_arch & ~inside, PAL['deepgreen']), (rr < hr - 40, PAL['amber']),
             ((rr >= hr - 40) & (rr < hr) & (sect % 2 == 0), PAL['plum']), ((rr >= hr - 40) & (rr < hr) & (sect % 2 == 1), PAL['teal']),
             (small & (xx % 2 == 0) & ~(rr < hr), PAL['olive']),
             (inside & (yy > H * 0.83 - 5) & (yy < H - 121), PAL['teal']), (inside & (yy >= H - 121), PAL['plum'])] + subject_fills(Sc, Sbc, ink, band, PAL['deepgreen'], PAL['teal'], PAL['plum'], PAL['plum'])
    return ink, dict(vine_leaves=nlv, subject_lines=nl, **B.n), rec, fills

def var_F(C, rng):
    Sc, Sbc, Lc, rec, sc = place(C, (0.27, 0.16, 0.73, 0.88))
    ink_s = np.zeros((H, W), np.uint8); occ, band, nl = subject_ink(ink_s, Sc, Sbc, Lc)
    B = Board(rect_mask(20)); B.occ |= thick(occ, 16)
    B.force([(np.array([[18, 18], [W - 18, 18], [W - 18, H - 18], [18, H - 18]], float), True)], 'border')
    m = 92; xs_ = (W - m)
    # one frame vine: bottom-left, up the left side, across the top, down the right side, bottom-right; both ends rest on the border
    P = bez_chain([(m + 10, H - 18), (m - 20, H * 0.80), (m + 90, H * 0.62), (m + 20, H * 0.46),
                   (m - 30, H * 0.30), (m + 60, H * 0.16), (m + 130, m + 20),
                   (W * 0.30, m - 40), (W * 0.42, m + 60), (W * 0.50, m + 20),
                   (W * 0.58, m + 60), (W * 0.70, m - 40), (xs_ - 130, m + 20),
                   (xs_ - 60, H * 0.16), (xs_ + 30, H * 0.30), (xs_ - 20, H * 0.46),
                   (xs_ - 90, H * 0.62), (xs_ + 20, H * 0.80), (xs_ - 10, H - 18)], 60)
    P = wobble(P, 20, 460, 0.6, taper=140)
    B.band(P, 11, 'frame_vine')
    # blooms on stems that hang from the vine (stem + flower placed together, attached)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; nb = 0; tried = 0
    cand = list(np.linspace(0.08, 0.92, 22) * d[-1]); rng.shuffle(cand)
    for s_ in cand:
        if nb >= 5 or tried > 80: break
        tried += 1; i = int(np.searchsorted(d, s_)); T = tang(P, i, 5); base = P[i]
        for side in (1, -1):
            nrm = np.array([-T[1], T[0]]) * side
            if base[0] < W / 2 and nrm[0] < 0: continue
            if base[0] >= W / 2 and nrm[0] > 0: continue
            ln = rng.uniform(150, 210); rad = rng.uniform(58, 74)
            tip = base + nrm * ln + T * rng.uniform(-30, 30)
            stem = bez([base + nrm * 11, base + nrm * ln * 0.4 + T * 55, tip - nrm * ln * 0.35 - T * 30, tip - nrm * rad * 0.2], 40)
            if B.place([(stem, False)] + rosette(tip, rad, 6, rng.uniform(0, 1)), attach=base, name='bloom', pad=12): nb += 1; break
    nlv = vine(B, P, 1, 118, 130, 220, 2, rng, gap=11, name='frame_vine', draw_stem=False)
    nc = connect(B, P, occ, 3, rng, maxd=330)
    ripples(B, int(H * 0.89), 1, 44)
    ink = B.ink.copy(); ink[thick(occ, 1)] = 0; ink |= ink_s
    inner_vine = thick(B.draw_polys([(P, False)]), 14)
    # regions for colour
    lab_, n = ndi.label(~thick(ink > 0, 2)); ar = np.bincount(lab_.ravel())
    small = np.isin(lab_, [i for i in range(1, n + 1) if ar[i] < 26000])
    yy, xx = np.mgrid[:H, :W]
    lv_ev, lv_od = alt_masks(small & ~occ, ink, lambda x, y: x + 0.3 * y)
    out_ring = np.zeros((H, W), bool)
    fills = [(np.ones((H, W), bool), PAL['cream']), (small, PAL['olive']), (lv_od, PAL['sage']), (lv_ev, PAL['olive']),
             (yy > H * 0.89 - 8, PAL['teal'])] + subject_fills(Sc, Sbc, ink, band, PAL['teal'], PAL['sage'], PAL['deepgreen'], PAL['plum'])
    return ink, dict(blooms=nb, connectors=nc, vine_leaves=nlv, subject_lines=nl, **B.n), rec, fills

def var_V(C, rng):
    Sc, Sbc, Lc, rec, sc = place(C, (0.27, 0.20, 0.73, 0.84))
    ink_s = np.zeros((H, W), np.uint8); occ, band, nl = subject_ink(ink_s, Sc, Sbc, Lc)
    y0, y1 = 70, H - 70
    def lens(inset, n=240):
        v = np.linspace(0, 1, n); y = y0 + v * (y1 - y0); h = np.maximum(1, 0.455 * W * np.sin(np.pi * v) ** 0.62 - inset)
        return np.vstack([np.stack([W / 2 - h, y], 1), np.stack([W / 2 + h, y], 1)[::-1]])
    out_p, in_p = lens(0), lens(34)
    inside = np.zeros((H, W), np.uint8); cv2.fillPoly(inside, [np.round(in_p).astype(np.int32)], 1); inside = inside > 0
    B = Board(inside); B.occ |= thick(occ, 12)
    B.allow = np.ones((H, W), bool); B.force([(out_p, True)], 'leaf_edge'); B.force([(in_p, True)], 'leaf_edge'); B.allow = inside
    spine = bez([(W / 2, y1 - 30), (W / 2 + 22, H * 0.66), (W / 2 - 22, H * 0.34), (W / 2, y0 + 30)], 300)
    B.force([(spine, False)], 'midrib')
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(spine, axis=0).T))]
    vocc = thick(B.draw_polys([(spine, False)]), 9) | thick(B.draw_polys([(out_p, True), (in_p, True)]), 3)
    nv = 0; s = 80.0; yy, xx = np.mgrid[:H, :W]
    while s < d[-1] - 60:
        i = int(np.searchsorted(d, s)); T = tang(spine, i, 4); base = spine[i]; f = s / d[-1]
        for sgn in (1, -1):
            hd = rot(T, sgn * math.radians(72 - 22 * f)); p = base.copy(); pts = [p.copy()]
            for step in range(520):
                cr = hd[0] * T[1] - hd[1] * T[0]
                if np.dot(hd, T) < 0.94: hd = rot(hd, math.copysign(0.0022 * (1 - 0.4 * f), cr))
                p = p + hd * 3.0; xi, yi = int(p[0]), int(p[1])
                if not (0 <= xi < W and 0 <= yi < H) or not inside[yi, xi]: pts.append(p.copy()); break
                if step > 6 and vocc[yi, xi]: pts.append(p.copy()); break
                pts.append(p.copy())
            if len(pts) > 14:
                t_ = B.draw_polys([(np.array(pts), False)]); B.ink[t_] = 255; vocc |= thick(t_, 9); nv += 1
        s += 92 - 18 * f
    B.allow = np.ones((H, W), bool)
    for cxy, a0 in (((18, 18), 0), ((W - 18, 18), 90), ((W - 18, H - 18), 180), ((18, H - 18), 270)):
        for rr_ in (100, 150, 200):
            aa = np.radians(np.linspace(a0, a0 + 90, 60)); B.force([(np.stack([cxy[0] + rr_ * np.cos(aa), cxy[1] + rr_ * np.sin(aa)], 1), False)], 'corner_fan', pad=4)
    B.force([(np.array([[18, 18], [W - 18, 18], [W - 18, H - 18], [18, H - 18]], float), True)], 'border')
    ink = B.ink.copy(); ink[thick(occ, 1)] = 0; ink |= ink_s
    pan = inside & ~occ
    ev, od = alt_masks(pan, ink, lambda x, y: abs(x - W / 2) * 0 + (np.hypot(x - W / 2, 0)) * 0 + y)
    # panels alternate by distance rank from the midrib; use sign of x so each side alternates outward
    sp_d = ndi.distance_transform_edt(~thick(B.draw_polys([(spine, False)]), 1))
    ev2, od2 = alt_masks(pan, ink, lambda x, y: float(sp_d[int(min(max(y, 0), H - 1)), int(min(max(x, 0), W - 1))]) * 0 + (x - W / 2) ** 2 * 0 + (y - 0.5 * H) * 0 + math.hypot(x - W / 2, 0.0) + 0.0 * y)
    lens_out = np.zeros((H, W), np.uint8); cv2.fillPoly(lens_out, [np.round(out_p).astype(np.int32)], 1)
    fills = [(np.ones((H, W), bool), PAL['plum']), (inside, PAL['sage']), (od2, PAL['olive']), (ev2, PAL['teal']),
             ((lens_out > 0) & ~inside, PAL['amber'])] + subject_fills(Sc, Sbc, ink, band, PAL['cream'], PAL['rose'], PAL['plum'], PAL['deepgreen'])
    return ink, dict(veins=nv, subject_lines=nl, **B.n), rec, fills

def outer_ring(m, w): return thick(m, w) & ~m
VARS = dict(H=var_H, P=var_P, F=var_F, V=var_V)
NAMES = dict(H='halo', P='poster', F='organic_frame', V='vein_leaf')

def harness(ink_png, d, level):
    r = subprocess.run(["npx", "tsx", "run.mjs", "--ink", ink_png, "--size", "300x300", "--level", str(level), "--name", "pattern", "--out", d], cwd=G + "/render", capture_output=True, text=True, timeout=500)
    f = d + "/pattern.json"; return json.load(open(f)) if os.path.exists(f) else {"error": (r.stderr or r.stdout)[-300:]}

def write_fills(d, fills):
    os.makedirs(d + "/fills", exist_ok=True); lay = []
    for k, (m, c) in enumerate(fills):
        f = f"{d}/fills/{k:02d}.png"; cv2.imwrite(f, (m * 255).astype(np.uint8)); lay.append(dict(mask=os.path.abspath(f), color=c, min_cover=0.5))
    json.dump(dict(layers=lay), open(d + "/overrides.json", "w"), indent=1)

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--canon", required=True); a.add_argument("--out", required=True)
    a.add_argument("--variants", default="HPFV"); a.add_argument("--level", type=float, default=1.5); a.add_argument("--no-render", action="store_true"); a = a.parse_args()
    C = load_canon(a.canon); stats = {}
    for v in a.variants:
        t = time.time(); rng = np.random.default_rng(7)
        ink, meta, rec, fills = VARS[v](C, rng); tg = time.time() - t
        d = os.path.abspath(f"{a.out}/{NAMES[v]}"); os.makedirs(d, exist_ok=True)
        cv2.imwrite(d + "/ink.png", 255 - ink); cv2.imwrite(d + "/recomposed.png", rec); write_fills(d, fills)
        st = dict(variant=NAMES[v], gen_s=round(tg, 1), gen=meta)
        t = time.time(); h = harness(d + "/ink.png", d, a.level); st['harness_s'] = round(time.time() - t, 1)
        st['harness'] = {k: h.get(k) for k in ('cells', 'wires', 'total_wire_length_mm', 'smallest_cell_mm2', 'median_cell_mm2', 'cells_under_3mm2', 'error')}
        try:
            wj = json.load(open(d + "/pattern_wires.json")); st['harness']['free_walls'] = sum(1 for w in wj['walls'] if w.get('free'))
        except Exception as e: st['harness']['free_walls'] = None
        if not a.no_render and 'error' not in h:
            t = time.time()
            r = subprocess.run([PY, "-I", G + "/render/render_cloisonne.py", "--harness", d + "/pattern", "--source", d + "/recomposed.png", "--out", d + "/render",
                                "--mode", "palette", "--palette", "nouveau", "--overrides", d + "/overrides.json"], capture_output=True, text=True)
            st['render_s'] = round(time.time() - t, 1)
            try: st['jars'] = json.load(open(d + "/render_plan.json")).get('stats', {}).get('palette')
            except Exception: st['jars'] = None
            if r.returncode: st['render_err'] = r.stderr[-300:]
        stats[NAMES[v]] = st; print(json.dumps(st), flush=True)
    json.dump(stats, open(a.out + "/stats.json", "w"), indent=1)
