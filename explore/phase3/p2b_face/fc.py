"""fc.py - small toolkit for designed face parts: Hermite curves as cubic Beziers, frames, clipping, rendering.
Imports designline.py from p2_line (read only)."""
import sys, math, json, os
import numpy as np, cv2
from scipy import ndimage as ndi
sys.path.insert(0, '/tmp/claude-0/s/847422254891/scratchpad/dct/phase3/p2_line')
import designline as dl
unit = dl.unit

# ---------------------------------------------------------------- Hermite -> cubic Bezier
def hermite(P, closed=False, corners=(), tens=1.0):
    """smooth cubic Beziers through points P. 'corners' = indices where the tangent breaks.
    open curves: end tangents point to neighbour. returns list of 4x2 arrays."""
    P = np.asarray(P, float); n = len(P); cs = set(int(c) % n for c in corners)
    def tg(i, side):  # side +1 : tangent leaving i toward i+1 ; -1 : arriving from i-1
        if closed:
            a, b = P[(i - 1) % n], P[(i + 1) % n]
        else:
            a = P[i - 1] if i > 0 else P[i]; b = P[i + 1] if i < n - 1 else P[i]
        if i in cs or (not closed and (i == 0 or i == n - 1)):
            if side > 0: return (P[(i + 1) % n] - P[i]) * 0.5 if (closed or i < n - 1) else (P[i] - P[i - 1]) * 0.5
            return (P[i] - P[(i - 1) % n]) * 0.5 if (closed or i > 0) else (P[i + 1] - P[i]) * 0.5
        return (b - a) * 0.5
    out = []; m = n if closed else n - 1
    for i in range(m):
        j = (i + 1) % n
        d = np.linalg.norm(P[j] - P[i])
        t0 = tg(i, +1) * tens; t1 = tg(j, -1) * tens
        # limit tangent magnitude relative to chord to avoid loops
        for t in (t0, t1):
            l = np.linalg.norm(t)
            if l > 0.9 * d: t *= 0.9 * d / l
        out.append(np.array([P[i], P[i] + t0 * 2 / 3, P[j] - t1 * 2 / 3, P[j]]))
    return out

def samp(bz, per=16):
    return dl.sample_beziers(bz, per)

def circle_bz(c, r, k=12):
    t = np.arange(k) * 2 * np.pi / k
    return hermite(np.c_[c[0] + r * np.cos(t), c[1] + r * np.sin(t)], closed=True)

def ellipse_pts(c, rx, ry, ang, k=8, jitter=None):
    t = np.arange(k) * 2 * np.pi / k
    r = np.ones(k) if jitter is None else 1 + jitter
    p = np.c_[rx * r * np.cos(t), ry * r * np.sin(t)]
    R = np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]])
    return np.asarray(c) + p @ R.T

class Frame:
    """P(s,t) = o + s*a + t*b"""
    def __init__(self, o, a, b): self.o = np.asarray(o, float); self.a = np.asarray(a, float); self.b = np.asarray(b, float)
    def __call__(self, s, t=None):
        if t is None:
            s = np.asarray(s, float); return self.o + s[..., 0:1] * self.a + s[..., 1:2] * self.b
        return self.o + s * self.a + t * self.b
    def pts(self, L): return np.array([self(s, t) for s, t in L])
    def inv(self, p):
        M = np.c_[self.a, self.b]; return np.linalg.solve(M, np.asarray(p, float) - self.o)

# ---------------------------------------------------------------- mask helpers
def dist_in(mask): return cv2.distanceTransform(mask.astype(np.uint8), cv2.DIST_L2, 5)

def pull_inside(pts, D, margin, iters=6):
    """move points with D < margin inward along the gradient of D"""
    gy, gx = np.gradient(cv2.GaussianBlur(D, (0, 0), 2.0))
    p = np.array(pts, float).copy(); H, W = D.shape
    for _ in range(iters):
        x = np.clip(p[:, 0], 0, W - 1); y = np.clip(p[:, 1], 0, H - 1)
        d = ndi.map_coordinates(D, [y, x], order=1)
        g = np.c_[ndi.map_coordinates(gx, [y, x], order=1), ndi.map_coordinates(gy, [y, x], order=1)]
        g = unit(g); need = np.clip(margin - d, 0, None)[:, None]
        p += g * need
    return p

def inside_frac(pts, mask, margin=0):
    H, W = mask.shape; x = np.clip(np.round(pts[:, 0]).astype(int), 0, W - 1); y = np.clip(np.round(pts[:, 1]).astype(int), 0, H - 1)
    return float(np.mean(mask[y, x] > 0))

def trim_to_mask(pts, D, margin):
    """longest run of an open polyline with D >= margin (returns run, may be shorter)"""
    H, W = D.shape; x = np.clip(np.round(pts[:, 0]).astype(int), 0, W - 1); y = np.clip(np.round(pts[:, 1]).astype(int), 0, H - 1)
    ok = D[y, x] >= margin; best = (0, 0, 0); i = 0
    while i < len(ok):
        if ok[i]:
            j = i
            while j < len(ok) and ok[j]: j += 1
            if j - i > best[0]: best = (j - i, i, j)
            i = j
        else: i += 1
    return pts[best[1]:best[2]]

def extend_to_edge(pts, mask, end, maxlen):
    """extend a polyline's start (end=0) or finish (end=-1) along its tangent until it leaves the mask (T junction with the outline)"""
    p = np.array(pts, float)
    a, b = (p[0], p[min(3, len(p) - 1)]) if end == 0 else (p[-1], p[max(-4, -len(p))])
    d = unit(a - b); H, W = mask.shape; q = a.copy()
    for _ in range(int(maxlen)):
        q = q + d
        x, y = int(round(q[0])), int(round(q[1]))
        if not (0 <= x < W and 0 <= y < H) or mask[y, x] == 0: break
    new = np.vstack([p, q]) if end == -1 else np.vstack([q, p])
    return new

# ---------------------------------------------------------------- inner ear line by inward offset
def inner_ear(mask, tip, base_ref, depth_px, reach, n_close=0.25):
    """closed shape: inward offset of the outline near the ear tip, closed by a chord toward base_ref.
    mask: uint8, tip: ear tip (x,y), base_ref: point toward the head centre, reach: radius around the tip (px)"""
    D = dist_in(mask)
    inner = (D > depth_px).astype(np.uint8)
    cs, _ = cv2.findContours(inner, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    best = None
    for c in cs:
        c = c[:, 0, :].astype(float)
        d = np.linalg.norm(c - tip, axis=1)
        if d.min() < reach and (best is None or d.min() < best[0]): best = (d.min(), c)
    if best is None: return None
    c = best[1]; n = len(c)
    ax = unit(np.asarray(base_ref, float) - np.asarray(tip, float))
    rel = c - tip; dist = np.linalg.norm(rel, axis=1); along = rel @ ax
    sel = (dist < reach) & (along < 0.95 * reach)
    if sel.sum() < 6: return None
    # longest circular run of sel
    idx = np.nonzero(sel)[0]; runs = []; cur = [idx[0]]
    for i in idx[1:]:
        if i == cur[-1] + 1: cur.append(i)
        else: runs.append(cur); cur = [i]
    runs.append(cur)
    if len(runs) > 1 and runs[0][0] == 0 and runs[-1][-1] == n - 1: runs[0] = runs[-1] + runs[0]; runs.pop()
    run = max(runs, key=len); seg = c[run]
    if len(seg) < 6: return None
    return seg

# ---------------------------------------------------------------- render
BG = (232, 240, 246); GOLD = (24, 96, 160); FILL = {'dark': (52, 44, 40), 'mid': (96, 120, 150), 'pale': (252, 252, 252), 'eye': (30, 25, 22)}
def render(curves, box, width_px, wire_px, fills=True, S=1.0):
    x0, y0, x1, y1 = box; sc = width_px / (x1 - x0)
    out = np.full((int((y1 - y0) * sc), int((x1 - x0) * sc), 3), BG, np.uint8)
    polys = []
    for c in curves:
        P = (samp(c['bz'], 18) - [x0, y0]) * sc; polys.append(P.astype(np.int32).reshape(-1, 1, 2))
    if fills:
        for c, P in zip(curves, polys):
            if c.get('fill') and c['closed']: cv2.fillPoly(out, [P], FILL[c['fill']], cv2.LINE_AA)
    for c, P in zip(curves, polys):
        w = wire_px * (1.5 if c['kind'] == 'silhouette' else 1.0)
        cv2.polylines(out, [P], c['closed'], GOLD if c.get('fill') not in ('dark', 'eye') else (110, 190, 230), max(int(round(w)), 1), cv2.LINE_AA)
    return out

def curve(kind, bz, closed, fill=None): return dict(kind=kind, bz=bz, closed=closed, fill=fill)
def bz_from_poly_closed(P, tol, corners=()): return dl.fit_closed(np.asarray(P, float), np.full(len(P), tol), list(corners))
def bz_from_poly_open(P, tol): return dl.fit_open(np.asarray(P, float), tol)

def write_svg(path, curves, box, stroke):
    x0, y0, x1, y1 = box
    fills = {'dark': '#4a3f3a', 'eye': '#1e1916', 'mid': '#c9a36a', 'pale': '#ffffff'}
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0} {y0} {x1-x0} {y1-y0}" width="{x1-x0}" height="{y1-y0}"><rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" fill="#fbf7ee"/><g stroke="#a06a1c" stroke-linecap="round" stroke-linejoin="round" stroke-width="{stroke:.1f}">']
    for c in curves:
        f = fills.get(c.get('fill'), 'none')
        s.append(f'<path data-kind="{c["kind"]}" fill="{f}" fill-opacity="{0.9 if f!="none" else 0}" d="{dl.bez_to_path(c["bz"], c["closed"])}"/>')
    s.append('</g></svg>'); open(path, 'w').write("\n".join(s))

def write_json(path, name, style, curves, mm):
    js = [dict(kind=c['kind'], closed=c['closed'], fill=c.get('fill'), beziers=[np.round(b, 2).tolist() for b in c['bz']]) for c in curves]
    json.dump(dict(subject=name, style=style, units='source pixels', mm_per_px=mm, curves=js), open(path, 'w'))

def closed_fit(P, tol, step=1.5, corners=()):
    P = np.asarray(P, float)
    if np.allclose(P[0], P[-1]): P = P[:-1]
    Q, _ = dl.resample_closed(P, step)
    return dl.fit_closed(Q, np.full(len(Q), float(tol)), list(corners))
def open_fit(P, tol, step=1.5):
    return dl.fit_open(dl.resample_open(np.asarray(P, float), step), tol)
