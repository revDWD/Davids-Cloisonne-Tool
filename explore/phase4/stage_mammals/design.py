"""Mammal subject designer: one programme, family rules, no per-id values.
Reuses phase 3 toolkit (designline.py, fc.py). Inputs: source, raw mask, maker box/clicks/label."""
import sys, os, json, time, math
sys.path.insert(0, "/tmp/claude-0/s/847422254891/scratchpad/dct/phase4/stage_mammals")
sys.path.insert(0, "/tmp/claude-0/s/847422254891/scratchpad/dct/phase3/p2b_face")
os.environ['OMP_NUM_THREADS'] = '2'
from fc import *            # np, cv2, dl, hermite, Frame, circle_bz, ellipse_pts, closed_fit, open_fit, curve, render, ...
from scipy import ndimage as ndi
from ids import *

STYLES = ['minimalist', 'japanese', 'nouveau']
SI = {s: i for i, s in enumerate(STYLES)}
SPAN_MM = 180.0
import fc
fc.FILL.update({'light': (250, 250, 250), 'accent': (80, 140, 220)})
def write_svg(path, curves, box, stroke):
    x0, y0, x1, y1 = box
    fills = {'dark': '#4a3f3a', 'eye': '#1e1916', 'mid': '#c9a36a', 'light': '#ffffff', 'accent': '#dc8c50'}
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0} {y0} {x1-x0} {y1-y0}" width="{x1-x0}" height="{y1-y0}"><rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" fill="#fbf7ee"/><g stroke="#a06a1c" stroke-linecap="round" stroke-linejoin="round" stroke-width="{stroke:.1f}">']
    for c in curves:
        f = fills.get(c.get('fill'), 'none')
        s.append(f'<path data-kind="{c["kind"]}" fill="{f}" fill-opacity="{0.9 if f!="none" else 0}" d="{dl.bez_to_path(c["bz"], c["closed"])}"/>')
    s.append('</g></svg>'); open(path, 'w').write("\n".join(s))


# ------------------------------------------------------------------ inputs
def load(i):
    d = f'{ROOT}/testset/{i}'
    img = cv2.cvtColor(cv2.imread(d + '/source.png'), cv2.COLOR_BGR2RGB)
    mk = json.load(open(d + '/maker.json'))
    man = {e['id']: e for e in json.load(open(f'{ROOT}/testset/manifest.json'))}[i]
    raw = (cv2.imread(f'{ROOT}/scenes/{i}/subject_raw.png', 0) > 0).astype(np.uint8)
    ck = {}
    for c in mk['clicks']: ck.setdefault(c['name'], np.array(c['xy'], float))
    return img, raw, mk, man, ck

def P(ck, *names):
    return [ck[n] for n in names if n in ck]

def clean(m, S_ref=None):
    m = (m > 0).astype(np.uint8)
    n, l, st, _ = cv2.connectedComponentsWithStats(m)
    if n > 2:
        k = 1 + np.argmax(st[1:, 4]); m = (l == k).astype(np.uint8)
    m = ndi.binary_fill_holes(m).astype(np.uint8)
    S = math.sqrt(m.sum())
    r = max(int(0.006 * S), 1); k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*r+1, 2*r+1))
    m2 = cv2.morphologyEx(m, cv2.MORPH_OPEN, k); n, l, st, _ = cv2.connectedComponentsWithStats(m2)
    if n > 1: m = (l == 1 + np.argmax(st[1:, 4])).astype(np.uint8)
    return m

# ------------------------------------------------------------------ head geometry
class Head:
    def __init__(self, ck, fam):
        self.frontal = ('eye_l' in ck and 'eye_r' in ck) or ('eye_left_deer' in ck)
        if 'eye_l' in ck and 'eye_r' in ck:
            self.E1, self.E2 = ck['eye_l'], ck['eye_r']
        else:
            self.E1 = self.E2 = ck.get('eye', ck.get('eye_buck', None))
        self.E = 0.5 * (self.E1 + self.E2) if self.E1 is not None else None
        self.N = ck.get('nose', ck.get('nose_buck'))
        if self.N is None or self.E is None: raise ValueError('no eye/nose click')
        self.L = float(np.linalg.norm(self.N - self.E))
        self.centre = 0.5 * (self.E + self.N)
        self.R = 1.5 * self.L if not self.frontal else 1.25 * self.L + 0.5 * np.linalg.norm(self.E1 - self.E2)
        self.dir = unit(self.N - self.E)      # toward the nose
        # facing sign for profile: +1 right, -1 left
        self.face = 1 if self.dir[0] >= 0 else -1

def pframe(h):
    """profile frame: s along eye->nose, t = up (image -y)"""
    a = h.N - h.E; b = np.array([a[1], -a[0]])
    if b[1] > 0: b = -b
    return Frame(h.E, a, b)

def fframe(h):
    """frontal frame: s along eye-midpoint -> nose (down), t along the eye line (half spacing)"""
    a = h.N - h.E; b = (h.E2 - h.E1) * 0.5
    return Frame(h.E, a, b)

# ------------------------------------------------------------------ raster helpers
def raster_poly(pts, shape, scale=1):
    m = np.zeros(shape, np.uint8); cv2.fillPoly(m, [np.round(np.asarray(pts) * scale).astype(np.int32).reshape(-1, 1, 2)], 1); return m

def stroke_taper(canvas, pts, w0, w1, round_end=True):
    """tapered stroke as filled circles along a polyline (pixel units)"""
    pts = np.asarray(pts, float); seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); L = seg.sum()
    if L < 1: return
    t = np.r_[0, np.cumsum(seg)] / L
    n = max(int(L / 1.0), 2); u = np.linspace(0, 1, n)
    x = np.interp(u, t, pts[:, 0]); y = np.interp(u, t, pts[:, 1])
    for ui, xi, yi in zip(u, x, y):
        r = 0.5 * (w0 + (w1 - w0) * ui)
        cv2.circle(canvas, (int(round(xi)), int(round(yi))), max(int(round(r)), 1), 1, -1)

def cubic(p0, p1, p2, p3, n=60):
    t = np.linspace(0, 1, n)[:, None]
    return (1-t)**3*p0 + 3*(1-t)**2*t*p1 + 3*(1-t)*t**2*p2 + t**3*p3

def rot(v, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); return np.array([c*v[0]-s*v[1], s*v[0]+c*v[1]])

# ------------------------------------------------------------------ antlers (designed, not traced)
def design_antlers(canvas, h, ck, S, mm, style, label, mask):
    """Rule: one antler per cluster of 'antler_tip*' clicks (a click is a beam tip). Beam = S-curve from the crown,
    tines = tapering strokes up the concave side. Elk: long beams, 4-5 rays. Deer: 2-3 tines. Moose: palm (fan of fat tines)."""
    tips = [v for k, v in ck.items() if k.startswith('antler_tip')]
    if not tips: return 0
    si = SI[style]
    crown = h.E + (h.N - h.E) * (-0.35) if not h.frontal else h.E - unit(h.N - h.E) * h.L * 0.15
    # crown: above the eyes, away from the nose, in the head's "up" direction
    up = np.array([-h.dir[1], h.dir[0]]);
    if up[1] > 0: up = -up
    if h.frontal: up = -unit(h.N - h.E)
    headh = h.L * (1.0 if not h.frontal else 1.0)
    kind = 'moose' if label == 'moose' else ('elk' if label == 'elk' else 'deer')
    # group tips by side of the head axis
    def side(t):
        rel = t - h.E; return 1 if (rel[0] * (-up[1]) + rel[1] * up[0]) >= 0 else -1
    if h.frontal: groups = {}
    groups = {}
    for t in tips:
        k = (1 if t[0] >= h.E[0] else -1) if h.frontal else 0
        groups.setdefault(k, []).append(t)
    n_ant = 0
    wmin = 2.4 / mm
    for k, ts in groups.items():
        B = crown + up * 0.35 * h.L
        if h.frontal: B = h.E + up * 0.4 * h.L + np.array([k * 0.5 * np.linalg.norm(h.E1 - h.E2) * 0.9, 0])
        ts = sorted(ts, key=lambda t: -np.linalg.norm(t - B))
        T = ts[0]; extra = ts[1:]
        TB = T - B; Ld = np.linalg.norm(TB)
        if Ld < 1: continue
        nrm = np.array([-TB[1], TB[0]]) / Ld
        # bow away from the face (profile: backwards; frontal: outwards)
        back = -h.dir if not h.frontal else np.array([k, 0.0])
        sgn = 1 if np.dot(nrm, back) >= 0 else -1
        bow = 0.16 * Ld * [0.8, 1.0, 1.2][si]
        c1 = B + TB * 0.30 + sgn * nrm * bow * 1.4
        c2 = B + TB * 0.68 + sgn * nrm * bow * 0.1 - sgn * nrm * 0.0
        beam = cubic(B, c1, c2, T)
        wb = max(0.075 * Ld * (2.0 if kind == 'moose' else 1.0) * [1.1, 0.8, 0.95][si], wmin * 2.0)
        wt = max(wmin * 1.1, 0.3 * wb)
        stroke_taper(canvas, beam, wb, wt)
        tan = lambda u: unit(beam[min(int(u * (len(beam)-1)) + 3, len(beam)-1)] - beam[max(int(u * (len(beam)-1)) - 3, 0)])
        ntine = dict(deer=[2, 3, 3], elk=[4, 5, 5], moose=[5, 6, 7])[kind][si]
        # tines rise on the concave side: choose rotation sign giving more upward direction
        for j in range(ntine):
            u = (0.22 + 0.62 * (j + 0.5) / ntine) if kind != 'moose' else (0.35 + 0.55 * (j + 0.5) / ntine)
            p0 = beam[int(u * (len(beam)-1))]; tg = tan(u)
            ang = 32 + 11 * (j % 3) + 6 * si
            d1, d2 = rot(tg, ang), rot(tg, -ang)
            d = d1 if d1[1] < d2[1] else d2
            if kind == 'moose': d = unit(0.6 * d + 0.4 * tg)
            ln = Ld * ([0.30, 0.24, 0.22][['deer', 'elk', 'moose'].index(kind)]) * (1.0 - 0.45 * u) * (1 + 0.15 * ((j % 2) - 0.5))
            if kind == 'moose': ln = Ld * 0.2 * (1.0 + 0.5 * math.sin(math.pi * (j + 0.5) / ntine))
            p1 = p0 + d * ln
            bend = rot(d, 18 * (1 if d is d1 else -1)) * ln * 0.45
            tine = cubic(p0, p0 + d * ln * 0.4, p0 + d * ln * 0.75 + bend * 0.3, p1 + bend * 0.5, 30)
            w0 = wb * (0.75 if kind != 'moose' else 1.0) * (1 - 0.3 * u); stroke_taper(canvas, tine, max(w0, wmin * 1.6), wmin * 1.1)
        # brow tine: forward from the base
        fwd = h.dir if not h.frontal else unit(up + np.array([k * 0.2, 0]))
        if style != 'minimalist' or kind != 'moose':
            p0 = beam[int(0.08 * (len(beam)-1))]; d = unit(fwd * 0.75 + up * 0.5)
            ln = Ld * 0.2; stroke_taper(canvas, cubic(p0, p0 + d * ln * 0.4, p0 + d * ln * 0.8 + up * ln * 0.1, p0 + d * ln + up * ln * 0.2, 25), max(wb * 0.65, wmin * 1.3), wmin)
        # clicked extra tips become tines reaching them from the nearest beam point
        for t in extra:
            j = int(np.argmin(np.linalg.norm(beam - t, axis=1))); p0 = beam[j]
            dd = t - p0; ln = np.linalg.norm(dd)
            if ln > 2: stroke_taper(canvas, cubic(p0, p0 + dd * 0.35, p0 + dd * 0.7, t, 25), max(wb * 0.6, wmin * 1.3), wmin)
        n_ant += 1
    # nouveau: curl the beam tip is skipped (kept simple)
    return n_ant

def merge_antlers(sil_q, antler_canvas, S, style):
    """union of the smoothed body polygon and the antler raster -> one outline, fitted"""
    H, W = antler_canvas.shape
    body = raster_poly(sil_q, (H, W))
    u = np.clip(body + antler_canvas, 0, 1).astype(np.uint8)
    cs, _ = cv2.findContours(u, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=len)[:, 0, :].astype(float)
    c = dl.orient_ccw(c); p, ds = dl.resample_closed(c, 0.002 * S)
    p = dl.gauss_closed(p, 0.0035 * S / ds)
    tol = np.full(len(p), 0.004 * S)
    return dl.fit_closed(p, tol, []), u
