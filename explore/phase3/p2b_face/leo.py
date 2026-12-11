"""leopard: cat face template (affine frame from ears+nose), designed rosettes, solid head/leg spots, tail rings."""
from common import *
from skimage.graph import MCP_Geometric

ANCH = dict(ear_l=(878, 175), ear_r=(1045, 160), nose=(905, 362), eye_l=(890, 272), eye_r=(962, 278), tail_base=(1625, 385), tail_tip=(1735, 655))

EARS = dict(ear_l=((900, 207), 28, 34), ear_r=((1040, 206), 40, 47))
def edit_mask(mask):
    m = mask.copy().astype(np.uint8)
    for k, (c, rx, ry) in EARS.items(): cv2.ellipse(m, c, (rx, ry), 0, 0, 360, 1, -1)
    return m

def head_frame():
    L = np.array(ANCH['ear_l'], float); R = np.array(ANCH['ear_r'], float); N = np.array(ANCH['nose'], float)
    O = (L + R) / 2; e1 = (R - L) / 2; e2 = (N - O) / 2.45
    return Frame(O, e1, e2)

def warp(u, v, far=-1, k=0.55):
    """three-quarter foreshortening: squeeze the far (u<0) muzzle side"""
    f = np.clip((v - 1.7) / 0.6, 0, 1)
    return np.where(u * far > 0, u * (1 - k * f), u)

def cat_face(style, mask, S, mm):
    G = head_frame(); sty = dict(minimalist=0, japanese=1, nouveau=2)[style]; out = []; D = dist_in(mask)
    P = lambda L: G.pts([(warp(np.array(u), np.array(v)), v) for u, v in L])
    # eyes use the clicked positions (canonical coordinates)
    for side, key in ((1, 'eye_r'), (-1, 'eye_l')):
        cu, cv_ = G.inv(ANCH[key]); sh = lambda u, v: (cu + side * u, cv_ + v)
        # almond: inner corner toward the nose bridge, outer corner raised
        pts = [sh(-0.30 * 1, 0.10), sh(-0.06, -0.15), sh(0.30, -0.12), sh(0.40, -0.02 - 0.05 * sty), sh(0.18, 0.12)]
        # (side flips u so that 'inner' is toward the face centre)
        pts = [(cu + side * (-a), cv_ + b) for (a_, b_), (a, b) in zip([(0, 0)] * 5, [(-0.30, 0.10), (-0.06, -0.15), (0.30, -0.12), (0.42 + 0.06 * sty, -0.04 - 0.05 * sty), (0.18, 0.12)])]
        # NB: side*(-a) means a<0 -> toward +side*0.3, i.e. outward for the near eye; fixed below by sign choice
        pts = [(cu + side * a, cv_ + b) for a, b in [(-0.30, 0.10), (-0.06, -0.15), (0.30, -0.12), (0.42 + 0.06 * sty, -0.04 - 0.05 * sty), (0.18, 0.12)]]
        # inner corner = toward centre: for side=+1 (right eye) centre is at smaller u -> a negative: ok
        poly = G.pts(pts)
        out.append(curve('eye', hermite(poly, closed=True, corners=[0, 3]), True, 'mid'))
        ic = G(cu + side * 0.06, cv_ + 0.0); out.append(curve('iris', circle_bz(ic, (0.105 + 0.015 * sty) * np.linalg.norm(G.a)), True, 'eye'))
        # tear line from the inner corner down along the muzzle
        a0 = (cu - side * 0.30, cv_ + 0.10)
        tl = [a0, (a0[0] - side * 0.02, a0[1] + 0.34), (a0[0] + side * 0.08, a0[1] + 0.68), (a0[0] + side * 0.22, a0[1] + 0.92)]
        if sty == 2: tl += [(a0[0] + side * 0.38, a0[1] + 0.9), (a0[0] + side * 0.40, a0[1] + 0.74)]  # curl
        tp = G.pts([(warp(np.array(u), np.array(v)), v) for u, v in tl])
        out.append(curve('tear', hermite(tp), False))
    # nose
    npts = [(-0.20, 2.24), (0.0, 2.2), (0.20, 2.24), (0.0, 2.48)]
    out.append(curve('nose', hermite(G.pts([(warp(np.array(u), np.array(v)), v) for u, v in npts]), closed=True, corners=[0, 2]), True, 'dark'))
    # mouth: philtrum + W
    for side in (1, -1):
        m = [(0.0, 2.50), (side * 0.04, 2.64), (side * 0.20, 2.80), (side * 0.42, 2.76)]
        if sty == 2: m += [(side * 0.50, 2.66)]
        mp = G.pts([(warp(np.array(u), np.array(v)), v) for u, v in m])
        out.append(curve('mouth', hermite(mp), False))
    # muzzle pad outlines
    if sty >= 1:
        for side in (1, -1):
            m = [(side * 0.18, 2.34), (side * 0.40, 2.42), (side * 0.50, 2.62), (side * 0.38, 2.78)]
            out.append(curve('muzzle', hermite(G.pts([(warp(np.array(u), np.array(v)), v) for u, v in m])), False))
    # cheek / jaw ruff line on the near side from the ear base to the chin
    jl = [(1.25, 0.55), (1.2, 1.45), (0.9, 2.35), (0.4, 2.95)]
    out.append(curve('jaw', hermite(G.pts(jl)), False))
    if sty == 2:
        out.append(curve('jaw2', hermite(G.pts([(1.38, 0.6), (1.38, 1.5), (1.05, 2.5), (0.5, 3.15)])), False))
    # inner ears: smaller dome inside each ear
    for key, (c, rx, ry) in EARS.items():
        c = np.array(c, float) + [0, 0.12 * ry]
        pts = ellipse_pts(c, 0.52 * rx, 0.58 * ry, 0, 10)
        out.append(curve('ear_inner', hermite(pts, closed=True), True, 'mid'))
        if sty == 2: out.append(curve('ear_inner2', hermite(ellipse_pts(c + [0, 0.1 * ry], 0.26 * rx, 0.32 * ry, 0, 8), closed=True), True, 'dark'))
    # keep inside silhouette
    res = []
    for c in out:
        Pp = samp(c['bz'], 14)
        if inside_frac(Pp, mask) < 0.98:
            if c['closed']: res.append(curve(c['kind'], closed_fit(pull_inside(Pp, D, 3.0), 0.5), True, c['fill']))
            else:
                Pt = trim_to_mask(Pp, D, 3.0)
                if len(Pt) > 8: res.append(curve(c['kind'], open_fit(Pt, 0.6), False))
        else: res.append(c)
    return res

# ------------------------------------------------------------------ rosettes
def crescent_poly(c, R, ang, a0, a1, w0, asp, rng, wend=0.56):
    """one dark crescent fragment on the ring of outer radius R, from angle a0 to a1 (radians, before rotation)"""
    n = 24; t = np.linspace(0, 1, n); a = a0 + (a1 - a0) * t
    w = w0 * (wend + (1 - wend) * np.sin(np.pi * t) ** 0.8)
    rm = R - w0 / 2 + 0.08 * w0 * np.sin(2 * np.pi * t + rng.uniform(0, 6))
    ro = rm + w / 2 + (w0 - w) * 0.0; ri = rm - w / 2
    outer = np.c_[np.cos(a) * ro, np.sin(a) * ro]; inner = np.c_[np.cos(a) * ri, np.sin(a) * ri][::-1]
    # round caps
    def cap(a_, sgn):
        r_ = rm[0 if sgn < 0 else -1]; wl = w[0 if sgn < 0 else -1] / 2; ctr = np.array([np.cos(a_), np.sin(a_)]) * r_
        v = np.array([np.cos(a_), np.sin(a_)]); tg = np.array([-v[1], v[0]]) * (1 if sgn > 0 else -1)
        th = np.linspace(0, np.pi, 7)[1:-1]
        return np.array([ctr + v * wl * math.cos(x) + tg * wl * math.sin(x) for x in th])
    poly = np.vstack([outer, cap(a1, +1), inner, cap(a0, -1)])
    poly[:, 0] *= asp
    Rm = np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]])
    return np.asarray(c) + poly @ Rm.T

def rosette(c, R, ang, style, rng, asp=1.15, mm=0.17):
    """3-5 crescents around a centre blob; returns list of curves"""
    sty = dict(minimalist=0, japanese=1, nouveau=2)[style]; out = []
    w0 = 0.50 * R
    gapmin = np.radians(36)
    ncres = 3 if (sty == 0 or R < 40) else int(rng.choice([3, 4, 4, 5], p=[0.3, 0.4, 0.2, 0.1])) if sty == 1 else int(rng.choice([4, 5], p=[0.55, 0.45]))
    if ncres == 5 and R < 48: ncres = 4
    # distribute arcs: random weights; gaps >= gapmin
    total = 2 * np.pi - ncres * gapmin
    arcs = rng.dirichlet(np.full(ncres, 6.0)) * total * 0.98
    gaps = np.full(ncres, gapmin) + (total * 0.02 / ncres)
    gaps *= rng.uniform(1.0, 1.25, ncres); gaps *= (2 * np.pi - arcs.sum()) / gaps.sum()
    a = rng.uniform(0, 2 * np.pi)
    for k in range(ncres):
        a0 = a + 0.5 * gaps[k]; a1 = a0 + arcs[k]; a = a1 + 0.5 * gaps[k]
        P = crescent_poly(c, R, ang, a0, a1, w0 * rng.uniform(0.9, 1.1), asp, rng)
        out.append(curve('crescent', closed_fit(P, 0.5), True, 'dark'))
    if sty >= 1 and R >= 34:
        rc = 0.30 * R; blob = ellipse_pts(c, rc * asp, rc, ang, 7, rng.uniform(-0.08, 0.08, 7))
        out.append(curve('rosette_centre', hermite(blob, closed=True), True, 'mid'))
    return out

def spot(c, r, ang, rng, k=7):
    return curve('spot', hermite(ellipse_pts(c, r * rng.uniform(1.0, 1.3), r, ang, k, rng.uniform(-0.15, 0.15, k)), closed=True), True, 'dark')

def tail_axis(mask, a, b):
    D = dist_in(mask); cost = np.where(mask > 0, 1.0 / (D + 3.0) ** 2, 1e6)
    m = MCP_Geometric(cost, fully_connected=True); m.find_costs([(int(a[1]), int(a[0]))])
    path = np.array(m.traceback((int(b[1]), int(b[0]))))[:, ::-1].astype(float)
    path = dl.resample_open(dl.gauss_open(path, 12), 3.0); return path

def tail_rings(mask, S, mm, style, axis):
    sty = dict(minimalist=0, japanese=1, nouveau=2)[style]; n_b = [2, 3, 4][sty]; out = []; D = dist_in(mask)
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(axis, axis=0), axis=1))]; Ltot = seg[-1]
    band_w = max(3.0 / mm, 18); gap_w = 2.6 * band_w; s = Ltot - 0.55 * gap_w - 34  # distance from the tail tip
    lines = []; pos = Ltot - 40
    for k in range(n_b + 1):
        # each ring boundary at arc position 'pos' measured from the base; two lines per band
        lines.append(pos); pos -= band_w
        if k < n_b: lines.append(pos); pos -= gap_w
    ends = []
    for li, sp in enumerate(lines):
        i = int(np.searchsorted(seg, sp)); i = min(max(i, 2), len(axis) - 3)
        t = unit(axis[i + 2] - axis[i - 2]); nrm = np.array([-t[1], t[0]]); pts = []
        for sgn in (-1, 1):
            q = axis[i].copy()
            for _ in range(400):
                q2 = q + nrm * sgn; x, y = int(round(q2[0])), int(round(q2[1]))
                if mask[y, x] == 0: break
                q = q2
            pts.append(q)
        a, b = pts; mid = 0.5 * (a + b) + t * (0.12 * np.linalg.norm(b - a)); ends.append((a, mid, b, sp))
    for k in range(0, len(ends) - 1, 2):
        (a1, m1, b1, s1), (a2, m2, b2, s2) = ends[k], ends[k + 1]
        if s2 < 0.1 * Ltot: continue
        out.append(curve('tail_ring', hermite([a1, m1, b1, b2, m2, a2], closed=True, corners=[0, 2, 3, 5]), True, 'dark'))
    return out

def place_marks(mask, S, mm, style, rng, G, keep_pts, tail_zone):
    sty = dict(minimalist=0, japanese=1, nouveau=2)[style]
    D = dist_in(mask); H, W = mask.shape
    Rnom = [7.6, 6.4, 6.0][sty] / mm
    head_c = G(0.0, 1.35); head_r = 1.9 * np.linalg.norm(G.a)
    ys, xs = np.nonzero((D > 14) & (tail_zone == 0)); order = np.arange(len(xs)); rng.shuffle(order)
    # priority: near the edge-hugging row level, then interior
    lvl = 1.3 * Rnom
    prio = np.abs(D[ys, xs] - lvl) + rng.uniform(0, 0.8 * Rnom, len(xs))
    order = np.argsort(prio)
    placed = []
    kp = keep_pts
    for oi in order:
        x, y = xs[oi], ys[oi]; d = D[y, x]
        hd = math.hypot(x - head_c[0], y - head_c[1]) / head_r
        if hd < 1.0:  # head zone: solid spots only, small
            R = 0.62 * [0.0, 0.40, 0.36][sty] * Rnom if sty else 0.0
            R = [0.52, 0.42, 0.40][sty] * Rnom * 0.55
        else:
            zf = np.clip(0.55 + 0.45 * (hd - 1.0) / 1.3, 0.55, 1.0); R = Rnom * zf
        R = min(R, d / 1.3)
        if R < 14: continue
        # solid spot or rosette
        rosette_ok = R >= 31 and hd >= 1.0
        Rr = R * (rng.uniform(0.9, 1.05) if rosette_ok else rng.uniform(0.75, 1.0))
        if not rosette_ok: Rr = float(np.clip(Rr, 11, 19)) if hd >= 1.0 else float(np.clip(Rr * 0.5, 10, 14))
        good = True
        for (px, py, pr, _) in placed:
            if math.hypot(px - x, py - y) < Rr + pr + (12 if rosette_ok else 9) : good = False; break
        if good and kp is not None and len(kp):
            dk = np.min(np.hypot(kp[:, 0] - x, kp[:, 1] - y))
            if dk < Rr + 12: good = False
        if good: placed.append((x, y, Rr, rosette_ok))
    # thin the count by style
    limit = [12, 30, 42][sty]
    rosettes = [p for p in placed if p[3]]; solids = [p for p in placed if not p[3]]
    rng.shuffle(rosettes); 
    nr = {0: 11, 1: 18, 2: 20}[sty]
    rosettes = sorted(rosettes, key=lambda p: -p[2])[:nr]
    ns = {0: 7, 1: 14, 2: 16}[sty]
    rng.shuffle(solids); solids = solids[:ns]
    return rosettes, solids
