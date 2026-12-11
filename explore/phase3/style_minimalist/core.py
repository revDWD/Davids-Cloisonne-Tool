"""Minimalist composition core: canvas, painter (shapes occlude, wires + colour plan together), helpers.
Canvas 3000 px = 300 mm (10 px / mm). Third-party pictures stay in the scratchpad."""
import json, os
import numpy as np, cv2
from scipy.ndimage import gaussian_filter1d
C = 3000
PX = C / 300.0
LW = 8          # 0.8 mm wire in ink px
P3 = '/tmp/claude-0/s/847422254891/scratchpad/dct/phase3'


def hexrgb(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def resample(p, step):
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    n = max(8, int(d[-1] / step)); t = np.linspace(0, d[-1], n)
    return np.c_[np.interp(t, d, p[:, 0]), np.interp(t, d, p[:, 1])]


def smooth_closed(p, s_fine, s_coarse):
    """tip-preserving smoothing (from the gallery programme): coarse on straight runs, fine at sharp turns"""
    f = np.c_[gaussian_filter1d(p[:, 0], s_fine, mode='wrap'), gaussian_filter1d(p[:, 1], s_fine, mode='wrap')]
    c = np.c_[gaussian_filter1d(p[:, 0], s_coarse, mode='wrap'), gaussian_filter1d(p[:, 1], s_coarse, mode='wrap')]
    k = int(round(s_coarse * 1.2)); a = np.roll(f, -k, 0) - f; b = f - np.roll(f, k, 0)
    ang = np.abs(np.arctan2(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], (a * b).sum(1)))
    w = np.clip((ang - 0.5) / 0.7, 0, 1); w = gaussian_filter1d(w, s_fine * 1.5, mode='wrap'); w = np.clip(w * 1.6, 0, 1)[:, None]
    return w * f + (1 - w) * c


def smooth_open(p, sig):
    q = np.c_[gaussian_filter1d(p[:, 0], sig, mode='nearest'), gaussian_filter1d(p[:, 1], sig, mode='nearest')]
    q[0], q[-1] = p[0], p[-1]; return q


def mask_of(pts):
    m = np.zeros((C, C), np.uint8); cv2.fillPoly(m, [np.round(pts).astype(np.int32).reshape(-1, 1, 2)], 1); return m


def clean_contour(pts, close_mm=2.0, open_mm=0.7, blur_px=8.0, fine=6, coarse=26, zone=None, zone_close_mm=1.5, extra=()):
    """polygon (canvas px) -> blur/close/open/threshold -> smooth contour (canvas px). Fills notches narrower than 2*close_mm.
    zone=(x0,x1,y0,y1) canvas px: inside it only zone_close_mm is used (keeps the gap between thin legs open)."""
    m0 = mask_of(pts).astype(np.float32)
    for e in extra: m0 = np.maximum(m0, mask_of(e).astype(np.float32))
    m0 = (cv2.GaussianBlur(m0, (0, 0), blur_px) > .5).astype(np.uint8)
    k = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    def pipe(cm):
        m = cv2.morphologyEx(m0, cv2.MORPH_CLOSE, k(int(cm * PX)))
        return cv2.morphologyEx(m, cv2.MORPH_OPEN, k(int(open_mm * PX)))
    m = pipe(close_mm)
    if zone is not None:
        x0, x1, y0, y1 = [int(v) for v in zone]
        m[y0:y1, x0:x1] = pipe(zone_close_mm)[y0:y1, x0:x1]
        m = (cv2.GaussianBlur(m.astype(np.float32), (0, 0), 6) > .5).astype(np.uint8)
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)[:, 0, :].astype(float); c = resample(np.r_[c, c[:1]], 2.0)[:-1]
    return smooth_closed(c, fine, coarse)


# ---- curves from the designed drawing (cubic Beziers, source px)
def bez_pts(curve, n=14):
    out = []
    for b in curve['beziers']:
        p0, p1, p2, p3 = [np.array(q, float) for q in b]
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3)
    out.append(np.array([curve['beziers'][-1][3]], float))
    return np.vstack(out)


def load_drawing(id_, style='minimalist'):
    return json.load(open(f'{P3}/p2b_face/out/{id_}_{style}.json'))


def curves(d, kind):
    return [c for c in d['curves'] if c['kind'] == kind]


class Xf:
    """source px -> canvas px: uniform scale about a source anchor, anchor placed at canvas point (in mm)"""
    def __init__(s, scale_mm_per_px, src_anchor, dst_anchor_mm, mirror_w=None):
        s.s = scale_mm_per_px * PX; s.a = np.array(src_anchor, float); s.d = np.array(dst_anchor_mm, float) * PX; s.mw = mirror_w

    def __call__(s, p):
        p = np.asarray(p, float)
        if s.mw is not None:
            p = p.copy(); p[..., 0] = s.mw - p[..., 0]
        return (p - s.a) * s.s + s.d


def ellipse_pts(cx, cy, rx, ry, rot=0.0, n=72):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    x = rx * np.cos(t); y = ry * np.sin(t); c, s_ = np.cos(rot), np.sin(rot)
    return np.c_[cx + c * x - s_ * y, cy + s_ * x + c * y]


def ribbon(center, widths):
    """smooth bar: centreline (n,2) px and widths (n,) px -> closed polygon (top edge then bottom edge reversed)"""
    d = np.gradient(center, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    n = np.c_[d[:, 1], -d[:, 0]]            # left normal in image coords: pointing 'up' for a rightward line
    top = center + n * (widths[:, None] / 2); bot = center - n * (widths[:, None] / 2)
    return np.vstack([top, bot[::-1]]), top, bot


class Plate:
    def __init__(s, field):
        s.ink = np.full((C, C), 255, np.uint8)
        s.col = np.zeros((C, C, 3), np.uint8); s.col[:] = hexrgb(field)
        s.log = []

    def shape(s, pts, color, line=True, name=''):
        pts = np.asarray(pts, float); ip = np.round(pts).astype(np.int32).reshape(-1, 1, 2)
        m = np.zeros((C, C), np.uint8); cv2.fillPoly(m, [ip], 1)
        s.ink[m > 0] = 255; s.col[m > 0] = hexrgb(color)
        if line: cv2.polylines(s.ink, [ip], True, 0, LW, cv2.LINE_AA)
        s.log.append(name or 'shape'); return m

    def line(s, pts, closed=False, lw=LW):
        cv2.polylines(s.ink, [np.round(np.asarray(pts, float)).astype(np.int32).reshape(-1, 1, 2)], closed, 0, lw, cv2.LINE_AA)

    def region_below(s, curve, color, line=True):
        """everything below an (x,y) curve, which should span beyond the canvas"""
        xs = np.arange(-20, C + 20)
        ys = np.interp(xs, curve[:, 0], curve[:, 1])
        pts = np.vstack([np.c_[xs, ys], [[C + 20, C + 20], [-20, C + 20]]])
        return s.shape(pts, color, line=False) if not line else s._band(pts, curve, color)

    def _band(s, pts, curve, color):
        m = s.shape(pts, color, line=False)
        s.line(curve); return m

    def save(s, outdir):
        os.makedirs(outdir, exist_ok=True)
        cv2.imwrite(f'{outdir}/plate_ink.png', s.ink)
        cols = {}
        flat = s.col.reshape(-1, 3)
        uniq, inv = np.unique(flat, axis=0, return_inverse=True)
        layers = []
        small = cv2.resize(s.col, (1500, 1500), interpolation=cv2.INTER_NEAREST)
        for k, u in enumerate(uniq):
            hx = '#%02X%02X%02X' % tuple(u)
            msk = (np.all(small == u, axis=2) * 255).astype(np.uint8)
            if msk.sum() == 0: continue
            fn = f'{outdir}/_mask_{hx[1:]}.png'; cv2.imwrite(fn, msk)
            layers.append(dict(mask=fn, color=hx, min_cover=0.5, area=int((msk > 0).sum())))
        layers.sort(key=lambda l: -l['area'])
        json.dump(dict(layers=[{k: v for k, v in l.items() if k != 'area'} for l in layers]), open(f'{outdir}/_plan.json', 'w'), indent=1)
        return {l['color']: round(l['area'] / 1500 ** 2, 4) for l in layers}


def bar_from_line(p0, p1, thick_mm, bow_mm=0.0, taper=(1.0, 1.0), n=80, extend_mm=40):
    """smooth straight-ish bar between canvas points (mm), extended beyond both ends. returns poly, top, bot (px)"""
    p0 = np.array(p0, float) * PX; p1 = np.array(p1, float) * PX
    d = (p1 - p0) / np.linalg.norm(p1 - p0); p0 = p0 - d * extend_mm * PX; p1 = p1 + d * extend_mm * PX
    t = np.linspace(0, 1, n)[:, None]; cen = p0 * (1 - t) + p1 * t
    nrm = np.array([d[1], -d[0]])
    cen = cen + nrm * (bow_mm * PX) * np.sin(np.pi * t)
    w = thick_mm * PX * (taper[0] * (1 - t[:, 0]) + taper[1] * t[:, 0])
    return ribbon(cen, w)
