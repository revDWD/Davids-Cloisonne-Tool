"""designline.py - subject mask (+ picture, eye point) -> designed subject drawing in three line characters.
Output units: source pixels. Python: numpy, scipy, cv2, skimage, PIL only."""
import json, os, sys, math
import numpy as np, cv2
from scipy import ndimage as ndi
from skimage.graph import MCP_Geometric
from PIL import Image

# ----------------------------------------------------------------------------- basics
def unit(v):
    n = np.linalg.norm(v, axis=-1, keepdims=True); return v / np.maximum(n, 1e-9)

def clean_mask(m, close_r=0):
    m = (m > 0).astype(np.uint8)
    if close_r:
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*close_r+1, 2*close_r+1))
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k)
    n, l, st, _ = cv2.connectedComponentsWithStats(m)
    m = (l == 1 + np.argmax(st[1:, 4])).astype(np.uint8)
    return ndi.binary_fill_holes(m).astype(np.uint8)

def contour_of(m):
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=len)[:, 0, :].astype(float)
    return c

def resample_closed(p, ds):
    q = np.vstack([p, p[:1]]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    L = d[-1]; n = max(int(L / ds), 16); t = np.linspace(0, L, n, endpoint=False)
    return np.c_[np.interp(t, d, q[:, 0]), np.interp(t, d, q[:, 1])], L / n

def resample_open(p, ds):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    n = max(int(d[-1] / ds), 4); t = np.linspace(0, d[-1], n)
    return np.c_[np.interp(t, d, p[:, 0]), np.interp(t, d, p[:, 1])]

def orient_ccw(p):  # image coords (y down): make signed area positive in this convention
    x, y = p[:, 0], p[:, 1]
    a = 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)
    return p if a > 0 else p[::-1].copy()

def gauss_closed(p, sig):  # sig in samples (scalar)
    return ndi.gaussian_filter1d(p, sig, axis=0, mode='wrap') if sig > 0.3 else p.copy()

def var_smooth_closed(p, sig):
    """smoothing with a per-point sigma (samples). Gaussian-weighted window."""
    n = len(p); out = np.empty_like(p)
    sig = np.maximum(sig, 0.3)
    for i in range(n):
        w = int(min(3 * sig[i], n // 2 - 1)); idx = (np.arange(i - w, i + w + 1)) % n
        g = np.exp(-0.5 * ((np.arange(-w, w + 1)) / sig[i]) ** 2); g /= g.sum()
        out[i] = (p[idx] * g[:, None]).sum(0)
    return out

def arc_dist_to(n, idxs, ds):
    """distance (in samples) from each index to nearest of idxs on a cycle"""
    if len(idxs) == 0: return np.full(n, 1e9)
    i = np.arange(n)[:, None]; d = np.abs(i - np.array(idxs)[None, :]); d = np.minimum(d, n - d)
    return d.min(1).astype(float)

def turning(p, w):
    """signed turning angle (deg) between chord directions behind and ahead of each point, window w samples"""
    a = unit(p - np.roll(p, w, 0)); b = unit(np.roll(p, -w, 0) - p)
    return np.degrees(np.arctan2(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], (a * b).sum(1)))

# ----------------------------------------------------------------------------- bezier fitting (Schneider, per-point tolerance)
def _bez(b, t):
    t = np.asarray(t)[:, None]; mt = 1 - t
    return mt**3 * b[0] + 3*mt**2*t * b[1] + 3*mt*t**2 * b[2] + t**3 * b[3]

def _gen(pts, u, t1, t2):
    p0, p3 = pts[0], pts[-1]
    b0 = (1-u)**3; b1 = 3*u*(1-u)**2; b2 = 3*u**2*(1-u); b3 = u**3
    A1 = t1[None, :] * b1[:, None]; A2 = t2[None, :] * b2[:, None]
    C = np.array([[np.sum(A1*A1), np.sum(A1*A2)], [np.sum(A1*A2), np.sum(A2*A2)]])
    tmp = pts - (p0[None, :]*(b0+b1)[:, None] + p3[None, :]*(b2+b3)[:, None])
    X = np.array([np.sum(A1*tmp), np.sum(A2*tmp)])
    seg = np.linalg.norm(p3 - p0); det = C[0, 0]*C[1, 1] - C[0, 1]**2
    a1 = a2 = seg / 3
    if abs(det) > 1e-12:
        a1 = (X[0]*C[1, 1] - X[1]*C[0, 1]) / det; a2 = (C[0, 0]*X[1] - C[0, 1]*X[0]) / det
    if a1 < 1e-6*seg or a2 < 1e-6*seg or a1 > 2*seg or a2 > 2*seg: a1 = a2 = seg / 3
    return np.array([p0, p0 + t1*a1, p3 + t2*a2, p3])

def _reparam(b, pts, u):
    for _ in range(1):
        d1 = 3*(b[1:] - b[:-1]); d2 = 2*(d1[1:] - d1[:-1])
        t = u[:, None]; mt = 1 - t
        q = _bez(b, u)
        q1 = 3*(mt**2*(b[1]-b[0]) + 2*mt*t*(b[2]-b[1]) + t**2*(b[3]-b[2]))
        q2 = 6*(mt*(b[2]-2*b[1]+b[0]) + t*(b[3]-2*b[2]+b[1]))
        num = ((q - pts)*q1).sum(1); den = (q1*q1).sum(1) + ((q - pts)*q2).sum(1)
        u = np.clip(u - np.where(np.abs(den) > 1e-9, num/den, 0), 0, 1)
    return u

def fit_cubic(pts, tol, t1, t2, depth=0):
    n = len(pts)
    if n < 3:
        s = np.linalg.norm(pts[-1]-pts[0])/3; return [np.array([pts[0], pts[0]+t1*s, pts[-1]+t2*s, pts[-1]])]
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; u = d/max(d[-1], 1e-9)
    b = _gen(pts, u, t1, t2)
    for it in range(8):
        e = np.linalg.norm(_bez(b, u) - pts, axis=1)/tol
        if e.max() <= 1: return [b]
        if it == 7 or e.max() > 6: break
        u = _reparam(b, pts, u); b = _gen(pts, u, t1, t2)
    e = np.linalg.norm(_bez(b, u) - pts, axis=1)/tol
    if e.max() <= 1: return [b]
    k = int(np.clip(np.argmax(e), 1, n-2)); kk = min(4, k, n-1-k)
    tc = unit(pts[k-kk] - pts[k+kk]); 
    return fit_cubic(pts[:k+1], tol[:k+1], t1, tc, depth+1) + fit_cubic(pts[k:], tol[k:], -tc, t2, depth+1)

def _tan(pts, i, forward, k=5):
    k = min(k, len(pts)-1)
    return unit(pts[min(i+k, len(pts)-1)] - pts[i]) if forward else unit(pts[max(i-k, 0)] - pts[i])

def fit_open(pts, tol):
    tol = np.broadcast_to(tol, (len(pts),)).astype(float)
    return fit_cubic(pts, tol, _tan(pts, 0, True), _tan(pts, len(pts)-1, False))

def fit_closed(pts, tol, corners):
    """pts: closed polyline (no repeated endpoint). corners: sorted indices where tangent may break."""
    n = len(pts); tol = np.broadcast_to(tol, (n,)).astype(float)
    cs = sorted(set(int(c) % n for c in corners))
    smooth_cut = False
    if len(cs) == 0:
        cs = [0, n//2]; smooth_cut = True
    elif len(cs) == 1:
        cs = sorted([cs[0], (cs[0] + n//2) % n]); smooth_cut = None
    corner_set = set(corners) if not smooth_cut else set()
    out = []
    for a, b in zip(cs, cs[1:] + [cs[0] + n]):
        idx = np.arange(a, b + 1) % n; P = pts[idx]; T = tol[idx]
        def tg(i, fwd, is_corner):
            if is_corner: return _tan(P, 0 if fwd else len(P)-1, fwd)
            j = idx[0 if fwd else -1]; return unit(pts[(j+4) % n] - pts[(j-4) % n]) * (1 if fwd else -1)
        t1 = tg(0, True, (a % n) in corner_set); t2 = tg(0, False, (b % n) in corner_set)
        out += fit_cubic(P, T, t1, t2)
    return out

def sample_beziers(bz, per=24):
    t = np.linspace(0, 1, per)
    return np.vstack([_bez(b, t) for b in bz])

def bez_to_path(bz, closed):
    s = "M%.1f,%.1f" % tuple(bz[0][0])
    for b in bz: s += " C%.1f,%.1f %.1f,%.1f %.1f,%.1f" % (*b[1], *b[2], *b[3])
    return s + (" Z" if closed else "")

# ----------------------------------------------------------------------------- silhouette design
CHAR = {
  # sig: smoothing sigma / S ; tol: body bezier tol / S ; n_corn: how many corners kept ; ex: ear exaggeration ; amp: curvature amplification
  'minimalist': dict(sig=0.030, kt=0.45, smax=0.10, tol=0.016, tol_id=0.006, n_corn=5, ex=1.15, amp=0.0, amp_sc=0.06, bump_keep=0.20, corner_deg=55, close=0.012),
  'japanese':   dict(sig=0.012, kt=0.30, smax=0.075, tol=0.008, tol_id=0.0025, n_corn=9, ex=1.2, amp=0.40, amp_sc=0.07, bump_keep=0.10, corner_deg=50, close=0.01),
  'nouveau':    dict(sig=0.016, kt=0.36, smax=0.085, tol=0.010, tol_id=0.003, n_corn=7, ex=1.25, amp=0.60, amp_sc=0.10, bump_keep=0.12, corner_deg=60, close=0.01),
}

def detect_corners(p, ds, S, deg, w_rel=0.022, minsep_rel=0.05):
    """returns list of (idx, signed_turn_deg). signed: + = convex for CCW(oriented) contour"""
    n = len(p); w = max(int(w_rel*S/ds), 3)
    ps = gauss_closed(p, 0.004*S/ds)
    t = turning(ps, w)   # sign convention fixed below
    a = np.abs(t); out = []
    # local maxima within +-minsep
    ms = int(minsep_rel*S/ds)
    cand = [i for i in range(n) if a[i] >= deg and a[i] == a[np.arange(i-ms, i+ms+1) % n].max()]
    return [(i, t[i]) for i in cand]

def local_thickness(mask, p, S):
    """half-width of the shape seen from each contour point: march inward along the normal to the first local max of D"""
    D = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
    n = len(p); t = unit(np.roll(p, -3, 0) - np.roll(p, 3, 0)); nrm = np.c_[t[:, 1], -t[:, 0]]  # outward for positive-area contours
    best = np.zeros(n); steps = np.arange(1, 160)*1.5
    X = p[:, 0:1] - nrm[:, 0:1]*steps[None]; Y = p[:, 1:2] - nrm[:, 1:2]*steps[None]
    V = ndi.map_coordinates(D, [Y.ravel().clip(0, D.shape[0]-1), X.ravel().clip(0, D.shape[1]-1)], order=1).reshape(n, -1)
    # first local maximum of D along the inward march (within reach)
    cm = np.maximum.accumulate(V, axis=1); drop = (cm - V) > 2.5
    first = np.where(drop.any(1), drop.argmax(1), V.shape[1]-1)
    return np.array([V[i, :first[i]+1].max() for i in range(n)])

def find_bumps(p, ds, S, tot, h_min=0.04, w_max=0.30, notch_deg=12, h_max=0.2):
    """convex bumps (ears, horns, beak, tail tip) bracketed by two concave notches. returns dict list"""
    n = len(p); w = max(int(0.012*S/ds), 3); ps = gauss_closed(p, 0.006*S/ds)
    t = turning(ps, w)*tot                 # >0 convex
    conc = [i for i in range(n) if t[i] < -notch_deg and t[i] == t[np.arange(i-int(0.03*S/ds), i+int(0.03*S/ds)+1) % n].min()]
    out = []
    if len(conc) < 2: return out
    for a, b in zip(conc, conc[1:] + [conc[0]+n]):
        idx = np.arange(a, b+1) % n; arc = p[idx]
        chord = arc[-1] - arc[0]; L = np.linalg.norm(chord)
        if L < 1e-6 or L > w_max*S: continue
        nrm = np.array([-chord[1], chord[0]])/L
        hh = np.abs((arc - arc[0]) @ nrm); k = int(np.argmax(hh)); h = hh[k]
        if h < h_min*S or h > h_max*S: continue
        out.append(dict(a=a, b=b % n, tip=int(idx[k]), h=float(h), w=float(L), n=len(idx)))
    return out

def smooth_silhouette(mask, ch, S, ds_rel=0.002, ear_hint=True):
    if ch.get('close'):
        r = max(int(ch['close']*S), 1); k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*r+1, 2*r+1))
        mask = ndi.binary_fill_holes(cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k)).astype(np.uint8)
    c = orient_ccw(contour_of(mask)); ds0 = ds_rel*S
    p, ds = resample_closed(c, ds0)
    # raw polygon ripple removal first (pixel staircase)
    p = gauss_closed(p, 0.004*S/ds)
    cors = detect_corners(p, ds, S, ch['corner_deg'])
    # orientation: for CCW in (x right, y down) image coords turning positive => ??? decide by test on convexity
    n = len(p)
    # convex = turning sign equal to the sign of the total turning (about +-360)
    tot = np.sign(np.sum(turning(gauss_closed(p, 0.02*S/ds), 3)))
    cors = [(i, t, np.sign(t) == tot) for i, t in cors]
    cors = [c for c in cors if c[2]]       # concave notches are rounded, not kept as V cuts
    cors.sort(key=lambda c: -(abs(c[1]) + (15 if c[2] else 0)))
    cors = sorted(cors[:ch['n_corn']], key=lambda c: c[0])
    cidx = [c[0] for c in cors]
    d = arc_dist_to(n, cidx, ds)              # samples to nearest corner
    ramp = np.clip(d*ds/(0.05*S), 0, 1)       # 0 at corner, 1 beyond 0.05 S
    bumps = find_bumps(p, ds, S, tot)
    th = local_thickness(mask, p, S)
    th = ndi.uniform_filter1d(th, max(int(0.03*S/ds), 3), mode='wrap')
    sg = np.clip(ch['kt']*th, ch['sig']*S*0.6, ch['smax']*S)
    for bp in bumps:    # a part keeps its shape: cap sigma inside the bump (tapering at its roots)
        idx = np.arange(bp['a'], bp['a']+bp['n']) % n; u = np.linspace(0, 1, len(idx)); taper = np.clip(1 - 4*np.minimum(u, 1-u), 0, 1)
        cap = np.maximum(ch['bump_keep']*bp['w'], 0.006*S)
        sg[idx] = np.minimum(sg[idx], cap + (sg[idx]-cap)*taper)
    sig = (0.003*S + (sg - 0.003*S)*ramp)/ds
    q = var_smooth_closed(p, sig)
    q = gauss_closed(q, 0.008*S/ds)   # light final pass: no residual ripple between sigma regimes
    return q, ds, cors, cidx, bumps

def exaggerate_bumps(q, ds, S, bumps, k, max_rel=0.12):
    n = len(q); q = q.copy(); boosted = []
    for bp in bumps:
        if bp['h'] > max_rel*S: continue
        a, b, i = bp['a'], bp['b'], bp['tip']
        base = 0.5*(q[a] + q[b]); half = max(bp['n']//2, 4)
        j = np.arange(-half, half+1); idx = (i + j) % n
        bump = np.cos(0.5*np.pi*j/half)**2
        q[idx] = base + (q[idx] - base)*(1 + (k-1)*bump[:, None]); boosted.append(i)
    return q, boosted

def exaggerate_peaks(q, ds, S, cors, k, max_rel=0.14, min_rel=0.015):
    """scale small convex peaks (ear tufts, small horns) about their base; returns new q, list of boosted idx"""
    n = len(q); boosted = []; q = q.copy()
    for (i, t, convex) in cors:
        if not convex: continue
        W = int(0.06*S/ds); a, b = (i-W) % n, (i+W) % n
        base = 0.5*(q[a] + q[b]); h = np.linalg.norm(q[i] - base)
        if not (min_rel*S < h < max_rel*S): continue
        j = np.arange(-W, W+1); idx = (i + j) % n
        bump = np.cos(0.5*np.pi*j/W)**2
        q[idx] = base + (q[idx] - base)*(1 + (k-1)*bump[:, None])
        boosted.append(i)
    return q, boosted

def amplify(q, ds, S, amp, sc_rel, cidx):
    """unsharp-mask on the contour: exaggerates curvature rhythm, freezes corners"""
    if amp <= 0: return q
    base = gauss_closed(q, sc_rel*S/ds)
    d = arc_dist_to(len(q), cidx, ds); wgt = np.clip(d*ds/(0.04*S), 0, 1)[:, None]
    return q + amp*wgt*(q - base)*1.0

def self_intersects(p):
    """crude check using cv2 drawing: compare polygon area filled vs shoelace area"""
    return False

def design_silhouette(mask, name, S):
    ch = CHAR[name]
    q, ds, cors, cidx, bumps = smooth_silhouette(mask, ch, S)
    q, boosted = exaggerate_bumps(q, ds, S, bumps, ch['ex'])
    q = amplify(q, ds, S, ch['amp'], ch['amp_sc'], cidx)
    n = len(q)
    # curvature-based tolerance: tight at convex high-curvature (identifier) zones, loose on body
    k = np.abs(turning(gauss_closed(q, 0.004*S/ds), max(int(0.012*S/ds), 2)))/ (0.024*S)  # deg per px approx
    tight = np.clip((k - 1.5)/2.5, 0, 1)
    dc = arc_dist_to(n, cidx, ds)*ds/S
    tight = np.maximum(tight, np.clip(1 - dc/0.04, 0, 1))
    for bp in bumps:
        idx = (np.arange(bp['n']) + bp['a']) % n; tight[idx] = np.maximum(tight[idx], 0.85)
    tol = ch['tol']*S*(1 - tight) + ch['tol_id']*S*tight
    bz = fit_closed(q, tol, cidx)
    return dict(bz=bz, q=q, corners=cidx, boosted=boosted, ds=ds, bumps=bumps)

# ----------------------------------------------------------------------------- interior lines
def edge_strength(img, mask, S):
    lab = cv2.cvtColor(img, cv2.COLOR_RGB2LAB).astype(np.float32)
    sg = max(0.008*S, 1.5)
    lab = cv2.GaussianBlur(lab, (0, 0), sg)
    g = np.zeros(mask.shape, np.float32)
    for c in range(3):
        gx = cv2.Sobel(lab[..., c], cv2.CV_32F, 1, 0); gy = cv2.Sobel(lab[..., c], cv2.CV_32F, 0, 1)
        g += gx**2 + gy**2
    g = np.sqrt(g); g /= (np.percentile(g[mask > 0], 99) + 1e-6)
    return np.clip(g, 0, 1.5)

def concave_notches(p_poly, ds, S, min_depth_rel=0.05):
    """deep convexity defects of the (smooth) silhouette: returns list of dict(pt, depth, dir_in)"""
    pi = np.round(p_poly).astype(np.int32).reshape(-1, 1, 2)
    hull = cv2.convexHull(pi, returnPoints=False)
    defects = cv2.convexityDefects(pi, hull)
    out = []
    if defects is None: return out
    for s, e, f, dep in defects.reshape(-1, 4):
        depth = dep/256.0
        if depth < min_depth_rel*S: continue
        fp = p_poly[f]; a = p_poly[s]; b = p_poly[e]; mid = 0.5*(a + b)
        out.append(dict(pt=fp, depth=depth, mouth=mid, width=float(np.linalg.norm(a-b))))
    return out

def trace_line(start, direction, g, mask, D, step, maxlen, minstr=0.12):
    """greedy ridge-following on edge strength with direction persistence; stays inside the mask"""
    pts = [np.array(start, float)]; d = unit(np.array(direction, float)); cur = pts[0].copy(); lens = 0; strs = []
    H, W = g.shape
    while lens < maxlen:
        best = None
        for ang in np.radians(np.arange(-40, 41, 10)):
            ca, sa = math.cos(ang), math.sin(ang); dd = np.array([d[0]*ca - d[1]*sa, d[0]*sa + d[1]*ca])
            for lk in (1.0, 2.0):
                q = cur + dd*step*lk; x, y = int(round(q[0])), int(round(q[1]))
                if not (0 <= x < W and 0 <= y < H) or mask[y, x] == 0 or D[y, x] < 0.018*maxlen/6: continue
                s = g[y, x] - 0.004*abs(math.degrees(ang))
                if best is None or s > best[0]: best = (s, dd, q)
        if best is None or best[0] < minstr*0.5: break
        strs.append(g[int(round(best[2][1])), int(round(best[2][0]))])
        d = unit(0.55*d + 0.45*best[1]); cur = cur + d*step; pts.append(cur.copy()); lens += step
    return np.array(pts), (float(np.mean(strs)) if strs else 0)

def close_mask(mask, ch, S):
    if not ch.get('close'): return mask
    r = max(int(ch['close']*S), 1); k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*r+1, 2*r+1))
    return ndi.binary_fill_holes(cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k)).astype(np.uint8)

def shoelace(P):
    x, y = P[:, 0], P[:, 1]; return 0.5*abs(np.sum(x*np.roll(y, -1) - np.roll(x, -1)*y))

def part_cuts(mask, q, ds, S, budget, head, Rh, min_depth=0.04, kb=0.2):
    """Part decomposition (minima rule): from each deep concave notch, a chord to the nearest far boundary point
    separates a lobe (tail, leg, head). The chord is drawn as a bowed arc, convex toward the body."""
    n = len(q); pi = np.round(q).astype(np.int32).reshape(-1, 1, 2)
    hull = cv2.convexHull(pi, returnPoints=False); defects = cv2.convexityDefects(pi, hull)
    if defects is None: return []
    out = []; A = S*S
    for s_, e_, f, dep in defects.reshape(-1, 4):
        depth = dep/256.0
        if depth < min_depth*S: continue
        d = np.linalg.norm(q - q[f], axis=1); ad = np.abs(np.arange(n) - f); ad = np.minimum(ad, n-ad)
        d[ad < 0.12*n/ (1.0)] = 1e9
        d[ad*ds < 0.10*S] = 1e9
        j = int(np.argmin(d)); L = d[j]
        if L > 0.65*S: continue
        i0, j0 = sorted((f, j)); 
        arc1 = q[i0:j0+1]; arc2 = np.vstack([q[j0:], q[:i0+1]])
        a1, a2 = shoelace(arc1), shoelace(arc2)
        lobe, side = (arc1, a1) if a1 < a2 else (arc2, a2)
        if not (0.012*A < side < 0.5*A): continue
        ratio = L/math.sqrt(side)
        if ratio > 1.15: continue
        a_, b_ = q[f], q[j]
        # chord must stay inside the mask
        tt = np.linspace(0, 1, 25)[:, None]; ch_ = a_*(1-tt) + b_*tt
        ins = np.mean([mask[int(p[1]), int(p[0])] > 0 for p in ch_ if 0 <= p[0] < mask.shape[1] and 0 <= p[1] < mask.shape[0]])
        if ins < 0.9: continue
        cl = lobe.mean(0); mid = 0.5*(a_ + b_); bd = unit(mid - cl)
        ctrl = mid + bd*kb*L
        t2 = np.linspace(0, 1, 40)[:, None]; curve = (1-t2)**2*a_ + 2*(1-t2)*t2*ctrl + t2**2*b_
        score = (depth/S + 0.02)*(1.25 - ratio)*math.sqrt(side/A)
        out.append(dict(kind='cut', pts=curve, score=score, depth=depth, mid=mid, lobe_frac=side/A))
    out.sort(key=lambda c: -c['score'])
    chosen = []
    for c in out:
        if len(chosen) >= budget: break
        if any(np.linalg.norm(c['mid'] - o['mid']) < 0.12*S for o in chosen): continue
        chosen.append(c)
    return chosen

def echo_line(mask, S, off_rel=0.05, ny_max=-0.35, keep=0.84):
    """a long flowing line offset inside the back (the part of the offset contour facing up), like a brush stroke"""
    cs = offset_contour(mask, off_rel*S, S)
    if not cs: return None
    c = max(cs, key=len); p, ds = resample_closed(orient_ccw(c), 0.004*S); p = gauss_closed(p, 0.035*S/ds)
    t = unit(np.roll(p, -2, 0) - np.roll(p, 2, 0)); ny = -t[:, 0]
    up = ny < ny_max; n = len(p)
    if up.all() or not up.any(): return None
    st = (np.argmax(~up) + 1) % n; pr = np.roll(p, -st, 0); ur = np.roll(up, -st)
    best = (0, 0, 0); i = 0
    while i < n:
        if ur[i]:
            j = i
            while j < n and ur[j]: j += 1
            if j-i > best[0]: best = (j-i, i, j)
            i = j
        else: i += 1
    seg = pr[best[1]:best[2]]
    if len(seg)*ds < 0.3*S: return None
    k = int((1-keep)/2*len(seg)); seg = seg[k:len(seg)-k]
    return seg

def interior_lines(img, mask, S, q, ds, budget, head, Rh, mm, want_neck):
    return part_cuts(mask, q, ds, S, budget, head, Rh)

# ----------------------------------------------------------------------------- eye
def eye_shape(c, r, style, ang=0):
    t = np.linspace(0, 2*np.pi, 60, endpoint=False)
    if style == 'circle':
        pts = np.c_[np.cos(t), np.sin(t)]*r
    else:  # almond with pointed corners
        pts = np.c_[np.cos(t)*1.7*r, np.sign(np.sin(t))*np.abs(np.sin(t))**1.4*0.8*r]
    R = np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]])
    return c + pts @ R.T

# ----------------------------------------------------------------------------- texture motif
def detect_spots(img, mask, S):
    gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(np.float32)
    r = max(int(0.02*S), 3)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*r+1, 2*r+1))
    th = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, k) - gray
    th = th*(cv2.erode(mask, np.ones((5, 5), np.uint8)) > 0)
    bw = (th > 28).astype(np.uint8)
    n, l, st, cen = cv2.connectedComponentsWithStats(bw)
    spots = [(cen[i], math.sqrt(st[i, 4]/math.pi)) for i in range(1, n) if st[i, 4] >= 30]
    return spots

def spot_params(mm):
    return {}

def closed_bez_from_pts(P):
    """closed Catmull-Rom through points -> cubic Beziers"""
    n = len(P); out = []
    for i in range(n):
        p0, p1, p2, p3 = P[(i-1) % n], P[i], P[(i+1) % n], P[(i+2) % n]
        out.append(np.array([p1, p1 + (p2-p0)/6, p2 - (p3-p1)/6, p2]))
    return out

def mark_blob(c, r, ang, asp, rng, k=6):
    t = np.arange(k)*2*np.pi/k + rng.uniform(-0.2, 0.2)
    rr = r*(1 + rng.uniform(-0.18, 0.18, k))
    P = np.c_[np.cos(t)*rr*asp, np.sin(t)*rr]
    R = np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]])
    return closed_bez_from_pts(c + P @ R.T)

def mark_ring(c, r, ang, asp, rng):
    """annulus: two closed loops (outer and inner, ink band between)"""
    out = []
    for f in (1.0, 0.52):
        out.append(mark_blob(c, r*f, ang, asp, rng, k=5)) 
    return out

def mark_triple(c, r, ang, asp, rng):
    """rosette as 3 separate crescent cells around a ring (each a closed loop)"""
    out = []; off = rng.uniform(0, 2*np.pi)
    for k in range(3):
        a0 = off + k*2*np.pi/3 + 0.2; a1 = off + (k+1)*2*np.pi/3 - 0.2
        out.append(_crescent(c, r, ang, asp, a0, a1))
    return out

def mark_crescent_rosette(c, r, ang, asp, rng):
    gap = np.radians(rng.uniform(55, 85)); return _crescent(c, r, ang, asp, gap/2, 2*np.pi-gap/2)

def _crescent(c, r, ang, asp, a0, a1):
    """C-shaped rosette: one closed loop, thick arc with a gap; polyline then fitted"""
    ri = 0.52*r; rm = 0.5*(r + ri); hw = 0.5*(r - ri)
    ta = np.linspace(a0, a1, 40)
    outer = np.c_[np.cos(ta), np.sin(ta)]*r
    capb = np.array([np.cos(a1), np.sin(a1)])*rm; capa = np.array([np.cos(a0), np.sin(a0)])*rm
    def cap(centre, a, sgn):
        th = np.linspace(0, np.pi, 8)
        v = np.array([math.cos(a), math.sin(a)]); tg = np.array([-v[1], v[0]])*sgn
        return np.array([centre + v*hw*math.cos(x) + tg*hw*math.sin(x) for x in th])
    inner = (np.c_[np.cos(ta), np.sin(ta)]*ri)[::-1]
    poly = np.vstack([outer, cap(capb, a1, 1)[1:-1], inner, cap(capa, a0, -1)[1:-1]])
    poly[:, 0] *= asp
    R = np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]])
    poly = c + poly @ R.T
    pr, ds = resample_closed(poly, max(r/14, 0.6))
    return fit_closed(pr, np.full(len(pr), 0.07*r), [])

def design_marks(img, mask, S, N, head, Rh, mm, qpoly, style, rng, flow_dir, spots):
    """Poisson-disc placement of N designed marks, size by zone, oriented along body axis near the edge tangent"""
    D = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
    H, W = mask.shape
    dmax = D.max()
    ys, xs = np.nonzero(mask)
    # base radius from detected spots (median) bounded by mm limits; designed marks are larger than the traced noise
    med = np.median([r for _, r in spots]) if spots else 0.02*S
    r_min = 2.6/mm; r_max = 8.0/mm   # outer radius: >=5.2 mm round, <= 16 mm wide
    bodyR = {'minimalist': 6.0, 'japanese': 5.2, 'nouveau': 4.4}[style]/mm
    edgeT = None
    # direction field: the edge tangent from the distance-transform gradient, blended with the body axis
    gy, gx = np.gradient(cv2.GaussianBlur(D, (0, 0), 0.03*S))
    def radius_at(x, y):
        d = D[y, x]
        z = 1.0
        if head is not None:
            hd = np.hypot(x - head[0], y - head[1])/Rh
            if hd < 1.0: return 0
            z *= np.clip((hd - 1.0)/1.0, 0.25, 1.0)   # head fades: tiny marks near head
        # thin parts (legs): solid blotches limited by thickness
        r = bodyR*z
        r = min(r, 0.42*d)
        return r if r >= r_min*0.8 else 0
    def place(k):
        placed = []; tries = 0
        order = rng.permutation(len(xs)); 
        for oi in order[:60000]:
            x, y = xs[oi], ys[oi]
            if D[y, x] < 1.4*r_min: continue
            r = radius_at(x, y)
            if r == 0: continue
            r *= rng.uniform(0.8, 1.12)
            ok = True
            for (px, py, pr) in placed:
                if math.hypot(px-x, py-y) < k*(r + pr): ok = False; break
            if ok:
                if D[y, x] < r*1.35: r = D[y, x]/1.35
                if r >= r_min*0.8: placed.append((x, y, r))
            if len(placed) >= N*1.4: break
        return placed
    lo, hi = 1.0, 4.5; best = None
    for _ in range(14):
        k = 0.5*(lo+hi); pl = place(k)
        if len(pl) > N: lo = k
        else: hi = k
        if best is None or abs(len(pl)-N) < abs(len(best)-N): best = pl
    pl = best
    if len(pl) > N:  # drop smallest extras
        pl = sorted(pl, key=lambda p: -p[2])[:N]
    # global axis
    cen = np.array(ndi.center_of_mass(mask))[::-1]
    out = []
    for (x, y, r) in pl:
        # edge tangent
        nrm = unit(np.array([gx[y, x], gy[y, x]])); tg = np.array([-nrm[1], nrm[0]])
        near = np.clip(1 - D[y, x]/(0.25*dmax), 0, 1)
        ax = flow_dir
        ang_v = unit(near*tg*np.sign(np.dot(tg, ax) + 1e-9) + (1-near)*ax)
        ang = math.atan2(ang_v[1], ang_v[0])
        asp = 1.0 + 0.35*(1 - near*0.4)*(0.5 + 0.5*(r > 0.5*r_max)) if style != 'minimalist' else 1.0
        out.append(dict(c=np.array([x, y], float), r=float(r), ang=ang, asp=asp))
    return out

# ----------------------------------------------------------------------------- tail axis and ornamental spiral
def medial_path(mask, head):
    D = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
    cost = np.where(mask > 0, 1.0/(D + 2.0)**2, 1e6)
    m = MCP_Geometric(cost, fully_connected=True)
    hy, hx = int(head[1]), int(head[0])
    cum, _ = m.find_costs([(hy, hx)])
    cum = np.where(mask > 0, cum, -1)
    # farthest in Euclidean terms among mask pixels (tail tip) from the head
    ys, xs = np.nonzero(mask); dist = np.hypot(xs-head[0], ys-head[1]); i = np.argmax(dist)
    end = (ys[i], xs[i])
    path = np.array(m.traceback(end))[:, ::-1].astype(float)
    return path, D

def tail_axis(mask, head, S):
    path, D = medial_path(mask, head)
    path = resample_open(gauss_open(path, 0.02*S), 0.005*S); n = len(path)
    wl = np.array([D[int(p[1]), int(p[0])] for p in path])
    i0 = int(n*0.55); i1 = int(n*0.93)
    ax = gauss_open(path[i0:i1], 4)
    return (resample_open(ax, 0.004*S), D) if len(ax) > 6 else (None, D)

def tail_spiral(mask, head, S, turns=1.3):
    path, D = medial_path(mask, head)
    path = resample_open(gauss_open(path, 0.02*S), 0.005*S); n = len(path)
    wl = np.array([D[int(p[1]), int(p[0])] for p in path])
    i_lo = int(n*0.5)
    ic = i_lo + int(np.argmax(wl[i_lo:]))              # broadest part of the far lobe
    ic = min(max(ic, i_lo+8), n-6)
    axis = path[max(ic-int(0.2*n), 0):ic+1]
    w = wl[ic]; r0 = 0.6*w
    dir_end = unit(axis[-1] - axis[-5])
    best = None
    for sgn in (1, -1):
        nrm = np.array([-dir_end[1], dir_end[0]])*sgn
        C = axis[-1] + dir_end*0.1*r0 + nrm*r0
        a0 = math.atan2(*(axis[-1] - C)[::-1]); pts = []
        for t in np.linspace(0, turns*2*np.pi, 80):
            rr = r0*np.exp(-0.75*t/(2*np.pi)); a = a0 - sgn*t
            pts.append(C + rr*np.array([math.cos(a), math.sin(a)]))
        pts = np.array(pts)
        inside = np.mean([mask[int(p[1]), int(p[0])] > 0 for p in pts])
        if best is None or inside > best[0]: best = (inside, pts, sgn)
    spir = best[1]
    line = np.vstack([axis[:-1], spir])
    return line, dict(w=float(w), r0=float(r0), inside=float(best[0]))

def gauss_open(p, sig_px):
    return ndi.gaussian_filter1d(p, max(sig_px/1.0, 0.3), axis=0, mode='nearest')

# ----------------------------------------------------------------------------- offset band
def offset_contour(mask, off_px, S):
    D = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
    inner = (D > off_px).astype(np.uint8)
    cs, _ = cv2.findContours(inner, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cs = [c[:, 0, :].astype(float) for c in cs if len(c) > 0.3*S]
    return cs

# ----------------------------------------------------------------------------- main drawing assembly
def draw_subject(name, img, mask, eye, head_r, opts, outdir):
    H, W = mask.shape
    ys, xs = np.nonzero(mask); bw, bh = xs.max()-xs.min(), ys.max()-ys.min()
    S = math.sqrt(mask.sum())                       # body size (px)
    mm = 180.0/max(bw, bh)                           # mm per source px if the subject spans 180 mm (60 %) of a 300 mm panel
    rng = np.random.default_rng(opts.get('seed', 3))
    res = {}
    spots = detect_spots(img, mask, S) if opts.get('spotted') else []
    flow = unit(np.array([1.0, 0.0])) if bw >= bh else unit(np.array([0.0, 1.0]))
    for style in ('minimalist', 'japanese', 'nouveau'):
        curves = []   # dict(kind, bez(list), closed)
        mk = close_mask(mask, CHAR[style], S)
        sil = design_silhouette(mask, style, S)
        curves.append(dict(kind='silhouette', bz=sil['bz'], closed=True))
        qpoly = sil['q']
        # eye
        if eye is not None:
            er = max(2.6/mm, 0.095*head_r if False else 0.075*head_r)
            es = eye_shape(np.array(eye, float), er, 'circle' if style == 'minimalist' else 'almond', ang=opts.get('eye_ang', 0.0)) 
            pr, _ = resample_closed(es, max(er/10, 0.5))
            curves.append(dict(kind='eye', bz=fit_closed(pr, np.full(len(pr), 0.05*er), [0] if style != 'minimalist' else []), closed=True))
        # interior lines
        budget = {'minimalist': 1, 'japanese': 3, 'nouveau': 4}[style]
        lines = interior_lines(img, mk, S, qpoly, sil['ds'], budget, eye, head_r, mm, want_neck=False)
        for ln in lines:
            pts = resample_open(ln['pts'], 0.003*S)
            curves.append(dict(kind='interior_'+ln['kind'], bz=fit_open(pts, 0.004*S), closed=False))
        if style == 'japanese':
            e = echo_line(mk, S)
            if e is not None: curves.append(dict(kind='interior_echo', bz=fit_open(resample_open(e, 0.004*S), 0.005*S), closed=False))
            if opts.get('tail_spiral') and eye is not None:
                ax, info = tail_axis(mk, eye, S)
                if ax is not None: curves.append(dict(kind='interior_taildline', bz=fit_open(ax, 0.004*S), closed=False))
        # nouveau ornaments
        if style == 'nouveau':
            if opts.get('tail_spiral') and eye is not None:
                sp, info = tail_spiral(mk, eye, S)
                spl = resample_open(gauss_open(resample_open(sp, 0.003*S), 3), 0.004*S)
                curves.append(dict(kind='ornament_spiral', bz=fit_open(spl, 0.004*S), closed=False))
                res['spiral_info'] = info
            if opts.get('band', True):
                for c in offset_contour(mk, 0.028*S, S):
                    p, ds = resample_closed(orient_ccw(c), 0.003*S)
                    p = gauss_closed(p, 0.03*S/ds)
                    curves.append(dict(kind='band', bz=fit_closed(p, np.full(len(p), 0.007*S), []), closed=True))
        # texture marks
        if opts.get('spotted'):
            N = {'minimalist': 14, 'japanese': 34, 'nouveau': 54}[style]
            marks = design_marks(img, mask, S, N, eye, head_r, mm, qpoly, style, np.random.default_rng(opts.get('seed', 3) + hash(style) % 97), flow, spots)
            for mk in marks:
                if style == 'minimalist': bzs = [mark_blob(mk['c'], mk['r']*0.95, mk['ang'], mk['asp'], rng, 5)]
                elif style == 'japanese': bzs = [fit_closed(*[resample_closed(np.array([mk['c']]), 1)[0]]*0, [])] if False else mark_triple(mk['c'], mk['r']*1.15, mk['ang'], mk['asp'], rng) if mk['r'] > 0.8*np.percentile([m['r'] for m in marks], 40) else [mark_blob(mk['c'], mk['r']*0.8, mk['ang'], mk['asp'], rng, 5)]
                else:
                    big = mk['r'] > np.percentile([m['r'] for m in marks], 55)
                    bzs = mark_ring(mk['c'], mk['r']*1.1, mk['ang'], mk['asp'], rng) if big else mark_triple(mk['c'], mk['r']*1.05, mk['ang'], mk['asp'], rng)
                    if mk['r'] < 0.6*np.percentile([m['r'] for m in marks], 60): bzs = [mark_blob(mk['c'], mk['r']*0.8, mk['ang'], mk['asp'], rng, 5)]
                for b in bzs: curves.append(dict(kind='mark', bz=b, closed=True))
            res.setdefault('marks_info', {})[style] = dict(n=len(marks), r_mm=[round(float(np.min([m['r'] for m in marks]))*mm, 1), round(float(np.max([m['r'] for m in marks]))*mm, 1)])
        res[style] = curves
    return res, S, mm

# ----------------------------------------------------------------------------- output
GOLD = (30, 110, 160)  # BGR dark gold
def render(img, curves_by_kind, W, H, scale, bg=None, box=None, lw=2.0):
    x0, y0, x1, y1 = box
    out = np.full((int((y1-y0)*scale), int((x1-x0)*scale), 3), 250, np.uint8) if bg is None else bg
    for cv_ in curves_by_kind:
        pts = (sample_beziers(cv_['bz'], 20) - [x0, y0])*scale
        col = {'silhouette': (20, 90, 150), 'eye': (30, 30, 30), 'mark': (20, 60, 120)}.get(cv_['kind'], (20, 90, 150))
        w = lw*(1.4 if cv_['kind'] == 'silhouette' else 1.0)
        cv2.polylines(out, [pts.astype(np.int32).reshape(-1, 1, 2)], cv_['closed'], col, max(int(round(w*scale/2)), 1), cv2.LINE_AA)
    return out

def stats(curves):
    d = {}
    for c in curves: d.setdefault(c['kind'], [0, 0]); d[c['kind']][0] += len(c['bz']); d[c['kind']][1] += 1
    return d

def write_outputs(name, res, mask, img, S, mm, outdir, pad=0.04):
    os.makedirs(outdir, exist_ok=True)
    ys, xs = np.nonzero(mask); p = int(pad*max(xs.max()-xs.min(), ys.max()-ys.min()))
    box = (max(xs.min()-p, 0), max(ys.min()-p, 0), min(xs.max()+p, mask.shape[1]), min(ys.max()+p, mask.shape[0]))
    summary = {}
    pngs = {}
    for style in ('minimalist', 'japanese', 'nouveau'):
        curves = res[style]
        js = [dict(kind=c['kind'], closed=c['closed'], beziers=[np.round(b, 2).tolist() for b in c['bz']]) for c in curves]
        json.dump(dict(subject=name, style=style, units='source pixels', mm_per_px=mm, curves=js), open(f"{outdir}/{name}_{style}.json", 'w'))
        x0, y0, x1, y1 = box
        sv = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0} {y0} {x1-x0} {y1-y0}" width="{x1-x0}" height="{y1-y0}"><rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" fill="#fbf7ee"/><g fill="none" stroke="#a06a1c" stroke-linecap="round" stroke-linejoin="round" stroke-width="{max(S*0.0035,1.5):.1f}">']
        for c in curves: sv.append(f'<path d="{bez_to_path(c["bz"], c["closed"])}"/>')
        sv.append('</g></svg>')
        open(f"{outdir}/{name}_{style}.svg", 'w').write("\n".join(sv))
        sc = 900/(x1-x0)
        png = render(img, curves, 0, 0, sc, box=box, lw=max(S*0.0035, 1.5))
        cv2.imwrite(f"{outdir}/{name}_{style}.png", png); pngs[style] = png
        st = stats(curves); summary[style] = dict(total_beziers=sum(v[0] for v in st.values()), by_kind=st)
    return box, pngs, summary

def raw_png(mask, box, S):
    x0, y0, x1, y1 = box; sc = 900/(x1-x0)
    out = np.full(((y1-y0)*sc.__int__() if False else int((y1-y0)*sc), int((x1-x0)*sc), 3), 250, np.uint8)
    cs, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    for c in cs:
        pts = ((c[:, 0, :].astype(float) - [x0, y0])*sc).astype(np.int32).reshape(-1, 1, 2)
        cv2.polylines(out, [pts], True, (20, 90, 150), max(int(max(S*0.0035, 1.5)*sc/2*1.4), 1), cv2.LINE_AA)
    return out, sum(len(c) for c in cs)

def sheet(name, img, mask, box, raw, pngs, outdir):
    x0, y0, x1, y1 = box; sc = 900/(x1-x0)
    pic = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_RGB2BGR); pic = cv2.resize(pic, (int((x1-x0)*sc), int((y1-y0)*sc)))
    panels = [raw, pngs['minimalist'], pngs['japanese'], pngs['nouveau']]
    labs = ['raw mask outline', 'Minimalist', 'Japanese-inspired', 'Art Nouveau']
    h = panels[0].shape[0]; tw = 700
    def fit(im, lab):
        im = cv2.resize(im, (tw, int(im.shape[0]*tw/im.shape[1])), interpolation=cv2.INTER_AREA)
        cv2.putText(im, lab, (12, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (60, 60, 60), 2, cv2.LINE_AA); return im
    ims = [fit(pic, 'picture')] + [fit(p, l) for p, l in zip(panels, labs)]
    hh = max(i.shape[0] for i in ims)
    ims = [cv2.copyMakeBorder(i, 0, hh-i.shape[0], 0, 4, cv2.BORDER_CONSTANT, value=(255, 255, 255)) for i in ims]
    row1 = np.hstack([ims[0], ims[1]]); 
    top = np.hstack(ims[:2] + [np.full_like(ims[0], 255)]) if False else None
    sheet_ = np.vstack([np.hstack(ims[1:3]), np.hstack([ims[3], ims[4]])])
    cv2.imwrite(f"{outdir}/{name}_contact.png", sheet_)
    cv2.imwrite(f"{outdir}/{name}_contact_with_picture.png", np.hstack([ims[0], ims[1], ims[2], ims[3], ims[4]]))

SUBJECTS = {}
def load_subjects():
    F = "/tmp/claude-0/s/847422254891/scratchpad/fail"; G = "/tmp/claude-0/s/847422254891/scratchpad/dct/gallery/canon"
    P = os.path.dirname(os.path.abspath(__file__))
    rd = lambda p: np.array(Image.open(p).convert('RGB'))
    rm = lambda p: np.array(Image.open(p).convert('L'))
    return {
      'squirrel': dict(img=rd(F+'/squirrel_full.png'), mask=clean_mask(rm(F+'/squirrel_subject_mask.png')), eye=(998, 702), head_r=85, opts=dict(spotted=False, neck=True, tail_spiral=True, seed=1)),
      'leopard': dict(img=rd(F+'/leopard_full.png'), mask=clean_mask(cv2.morphologyEx((rm(P+'/leopard_mask_B1.png')>0).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11))), close_r=10), eye=(958, 278), head_r=120, opts=dict(spotted=True, neck=False, tail_spiral=False, seed=2)),
      'heron': dict(img=rd(G+'/heron_s7/source.png'), mask=clean_mask(rm(G+'/heron_s7/layers/subject.png')), eye=None, head_r=40, opts=dict(spotted=False, tail_spiral=False, seed=3)),
      'fox': dict(img=rd(G+'/fox_s6/source.png'), mask=clean_mask(rm(G+'/fox_s6/layers/subject.png')), eye=None, head_r=60, opts=dict(spotted=False, tail_spiral=True, seed=4)),
    }

if __name__ == '__main__':
    P = os.path.dirname(os.path.abspath(__file__)); outdir = P + '/out'
    subs = load_subjects(); names = sys.argv[1:] or list(subs)
    allsum = {}
    for nm in names:
        s = subs[nm]
        res, S, mm = draw_subject(nm, s['img'], s['mask'], s['eye'], s['head_r'], s['opts'], outdir)
        box, pngs, summary = write_outputs(nm, res, s['mask'], s['img'], S, mm, outdir)
        raw, npts = raw_png(s['mask'], box, S)
        cv2.imwrite(f"{outdir}/{nm}_raw.png", raw)
        sheet(nm, s['img'], s['mask'], box, raw, pngs, outdir)
        summary['raw_outline_points'] = npts; summary['S_px'] = S; summary['mm_per_px'] = mm
        summary.update({k: v for k, v in res.items() if k.endswith('_info')})
        allsum[nm] = summary
        print(nm, json.dumps({k: (v['total_beziers'] if isinstance(v, dict) and 'total_beziers' in v else v) for k, v in summary.items()}))
    json.dump(allsum, open(f"{outdir}/summary_{'_'.join(names)}.json", 'w'), indent=1, default=float)
