"""Geometry, painter and colour helpers for the automatic Minimalist composer (phase 4).
All geometry is in millimetres on a 300 x 300 mm panel; pixels appear only inside Canvas (ppm = pixels per mm)."""
import numpy as np, cv2
from scipy.ndimage import gaussian_filter1d
PANEL = 300.0
WIRE_MM = 0.8


# ------------------------------------------------------------------ colour
def hex_rgb(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hex_lab(h):
    rgb = np.array([[hex_rgb(h)]], np.float32) / 255.0
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2Lab)[0, 0].astype(float)


def lab_hex(lab):
    lab = np.array([[lab]], np.float32)
    rgb = np.clip(cv2.cvtColor(lab, cv2.COLOR_Lab2RGB)[0, 0], 0, 1)
    return '#%02X%02X%02X' % tuple(int(round(v * 255)) for v in rgb)


def lch(lab):
    return lab[0], float(np.hypot(lab[1], lab[2])), float(np.degrees(np.arctan2(lab[2], lab[1])) % 360)


def from_lch(L, C, h):
    return np.array([L, C * np.cos(np.radians(h)), C * np.sin(np.radians(h))])


def with_L(hex_, L):
    """same hue and chroma, new lightness; chroma reduced when the gamut would clip (keeps the hue)"""
    L0, C, h = lch(hex_lab(hex_))
    for k in range(12):
        lab = from_lch(L, C * (0.85 ** k), h)
        if lab_hex(lab) is not None:
            rgb = cv2.cvtColor(np.array([[lab]], np.float32), cv2.COLOR_Lab2RGB)[0, 0]
            if rgb.min() >= -0.002 and rgb.max() <= 1.002: return lab_hex(lab)
    return lab_hex(from_lch(L, 0, h))


def L_of(hex_): return float(hex_lab(hex_)[0])


def dE(a, b): return float(np.linalg.norm(hex_lab(a) - hex_lab(b)))


# ------------------------------------------------------------------ curves
def bez_pts(curve, n=14):
    out = []
    for b in curve['beziers']:
        p0, p1, p2, p3 = [np.array(q, float) for q in b]
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3)
    out.append(np.array([curve['beziers'][-1][3]], float))
    p = np.vstack(out)
    if curve.get('closed', True) and np.linalg.norm(p[0] - p[-1]) < 1e-6: p = p[:-1]
    return p


def poly_area(p):
    x, y = p[:, 0], p[:, 1]; return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def resample_closed(p, step):
    p = np.vstack([p, p[:1]]); d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    n = max(12, int(d[-1] / step)); t = np.linspace(0, d[-1], n, endpoint=False)
    return np.c_[np.interp(t, d, p[:, 0]), np.interp(t, d, p[:, 1])]


def resample_open(p, step):
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    n = max(4, int(d[-1] / step)); t = np.linspace(0, d[-1], n)
    return np.c_[np.interp(t, d, p[:, 0]), np.interp(t, d, p[:, 1])]


def smooth_closed(p, s_fine, s_coarse):
    """tip-preserving smoothing: coarse on straight runs, fine at sharp turns (sigmas in samples)"""
    g = lambda q, s: np.c_[gaussian_filter1d(q[:, 0], s, mode='wrap'), gaussian_filter1d(q[:, 1], s, mode='wrap')]
    f, c = g(p, s_fine), g(p, s_coarse)
    k = max(1, int(round(s_coarse * 1.2))); a = np.roll(f, -k, 0) - f; b = f - np.roll(f, k, 0)
    ang = np.abs(np.arctan2(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], (a * b).sum(1)))
    w = np.clip((ang - 0.5) / 0.7, 0, 1); w = np.clip(gaussian_filter1d(w, s_fine * 1.5, mode='wrap') * 1.6, 0, 1)[:, None]
    return w * f + (1 - w) * c


def _raster(polys, lo, ppm, shape):
    m = np.zeros(shape, np.uint8)
    for p in polys:
        cv2.fillPoly(m, [np.round((p - lo) * ppm).astype(np.int32).reshape(-1, 1, 2)], 1)
    return m


def _largest_contour(m, lo, ppm, step=0.25, fine=5, coarse=22):
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cs: return None
    c = max(cs, key=cv2.contourArea)[:, 0, :].astype(float) / ppm + lo
    if len(c) < 12: return None
    return smooth_closed(resample_closed(c, step), fine, coarse)


def clean_poly(pts, close_mm, open_mm, fill_max_mm, ppm=4.0, blur_mm=0.8, fine=5, coarse=22):
    """Subject silhouette cleaning (rule based): blur, close notches narrower than 2*close_mm, but keep any filled gap whose
    extent exceeds fill_max_mm (the gap between two legs is long and thin; a ragged notch is short), open, smooth."""
    lo = pts.min(0) - 8; hi = pts.max(0) + 8
    W, H = [int(np.ceil(v)) for v in (hi - lo) * ppm]
    m0 = _raster([pts], lo, ppm, (H, W))
    m0 = (cv2.GaussianBlur(m0.astype(np.float32), (0, 0), blur_mm * ppm) > .5).astype(np.uint8)
    k = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    closed = cv2.morphologyEx(m0, cv2.MORPH_CLOSE, k(max(1, int(close_mm * ppm))))
    fill = (closed & (1 - m0)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(fill, connectivity=8)
    acc = np.zeros_like(m0)
    for i in range(1, n):
        ext = max(st[i, cv2.CC_STAT_WIDTH], st[i, cv2.CC_STAT_HEIGHT]) / ppm
        if ext <= fill_max_mm: acc[lab == i] = 1
    m = cv2.morphologyEx(m0 | acc, cv2.MORPH_OPEN, k(max(1, int(open_mm * ppm))))
    m = (cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.5 * ppm) > .5).astype(np.uint8)
    return _largest_contour(m, lo, ppm, fine=fine, coarse=coarse)


def clip_poly(poly, container, ppm=8.0, fine=3, coarse=8):
    """a designed shape clipped to a container polygon (keeps wires inside the silhouette)"""
    both = np.vstack([poly, container]); lo = both.min(0) - 4; hi = both.max(0) + 4
    W, H = [int(np.ceil(v)) for v in (hi - lo) * ppm]
    m = _raster([poly], lo, ppm, (H, W)) & _raster([container], lo, ppm, (H, W))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    return _largest_contour(m, lo, ppm, step=0.25, fine=fine, coarse=coarse)


def ellipse(cx, cy, rx, ry, rot=0.0, n=64):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False); x = rx * np.cos(t); y = ry * np.sin(t)
    c, s = np.cos(rot), np.sin(rot); return np.c_[cx + c * x - s * y, cy + s * x + c * y]


def ribbon(center, widths):
    d = np.gradient(center, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    n = np.c_[d[:, 1], -d[:, 0]]
    top = center + n * (widths[:, None] / 2); bot = center - n * (widths[:, None] / 2)
    return np.vstack([top, bot[::-1]]), top, bot


def stroke_ribbon(pts, w_mm, step=0.8):
    c = resample_open(pts, step)
    c = np.c_[gaussian_filter1d(c[:, 0], 3, mode='nearest'), gaussian_filter1d(c[:, 1], 3, mode='nearest')]
    t = np.linspace(0, 1, len(c)); w = w_mm * (1.0 - 0.35 * t)       # stems taper a little
    return ribbon(c, w)[0]


def wave(y_mm, amp=1.5, phase=0.0, period=260.0, n=160):
    xs = np.linspace(-30, PANEL + 30, n)
    return np.c_[xs, y_mm + amp * np.sin(2 * np.pi * xs / period + phase)]


def bar_polygon(x_ref, y_ref, theta_deg, thick, n=60, ext=40.0):
    """straight bar, top edge through (x_ref, y_ref), slope tan(theta) (y down), spanning the panel +-ext"""
    m = np.tan(np.radians(theta_deg)); xs = np.linspace(-ext, PANEL + ext, n)
    top = np.c_[xs, y_ref + m * (xs - x_ref)]; dy = thick / np.cos(np.radians(theta_deg))
    bot = top + [0, dy]
    return np.vstack([top, bot[::-1]]), top, m


# ------------------------------------------------------------------ painter
class Canvas:
    """layers painted back to front; label map holds the role id, ink holds the wires (0 = wire)"""
    def __init__(s, ppm):
        s.ppm = ppm; s.n = int(round(PANEL * ppm)); s.ink = np.full((s.n, s.n), 255, np.uint8)
        s.lab = np.zeros((s.n, s.n), np.int16); s.roles = ['field']; s.lw = max(1, int(round(WIRE_MM * ppm)))

    def rid(s, role):
        if role not in s.roles: s.roles.append(role)
        return s.roles.index(role)

    def _ip(s, p): return np.round(np.asarray(p, float) * s.ppm).astype(np.int32).reshape(-1, 1, 2)

    def fill(s, poly, role):
        ip = s._ip(poly); cv2.fillPoly(s.lab, [ip], s.rid(role)); cv2.fillPoly(s.ink, [ip], 255)

    def stroke(s, pts, closed=False):
        cv2.polylines(s.ink, [s._ip(pts)], closed, 0, s.lw, cv2.LINE_AA)

    def stroke_inside(s, pts, edge_mm=1.0):
        """polyline whose segments may leave the panel (clipped) but not run along the panel border"""
        pts = np.asarray(pts, float); E = edge_mm
        for a, b in zip(pts[:-1], pts[1:]):
            along = any((a[k] < E and b[k] < E) or (a[k] > PANEL - E and b[k] > PANEL - E) for k in (0, 1))
            if not along: s.stroke(np.array([a, b]))

    def shape(s, poly, role, line=True):
        s.fill(poly, role)
        if line: s.stroke(poly, True)

    def band_below(s, curve, role, line=True):
        pts = np.vstack([curve, [[PANEL + 40, PANEL + 40], [-40, PANEL + 40]]]); s.fill(pts, role)
        if line: s.stroke(curve)

    def mask(s, role): return s.lab == s.roles.index(role) if role in s.roles else np.zeros_like(s.lab, bool)

    def adjacency(s, min_mm=5.0):
        """boundary length (mm) between each pair of roles that touch"""
        out = {}
        for a, b in ((s.lab[:, :-1], s.lab[:, 1:]), (s.lab[:-1], s.lab[1:])):
            d = a != b; x, y = a[d].astype(np.int64), b[d].astype(np.int64)
            lo, hi = np.minimum(x, y), np.maximum(x, y); code = lo * 1000 + hi
            u, c = np.unique(code, return_counts=True)
            for k, cnt in zip(u, c): out[(int(k // 1000), int(k % 1000))] = out.get((int(k // 1000), int(k % 1000)), 0) + cnt / s.ppm
        return {(s.roles[a], s.roles[b]): v for (a, b), v in out.items() if v >= min_mm}

    def cells(s, min_mm2=3.0):
        n, lab, st, _ = cv2.connectedComponentsWithStats((s.ink > 127).astype(np.uint8), connectivity=4)
        areas = st[1:, cv2.CC_STAT_AREA] / s.ppm ** 2
        return areas[areas >= min_mm2]
