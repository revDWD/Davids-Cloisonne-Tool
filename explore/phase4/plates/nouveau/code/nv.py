"""Art Nouveau composition library: region painting on a 3000 px (0.1 mm/px) plate.
All design coordinates are millimetres on the 300 x 300 mm panel, origin top-left.
Wires are derived from region boundaries (so cells are always closed) plus explicit strokes."""
import math, json
import numpy as np, cv2
from scipy import ndimage as ndi
cv2.setNumThreads(2)
S = 3000
K = 10.0           # px per mm
WIRE_PX = 7        # ink width, 0.7 mm in the plate drawing


def hexrgb(h):
    h = h.lstrip('#'); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


# ------------------------------------------------------------------ geometry helpers
def catmull(pts, n=24, closed=False, alpha=0.5):
    """centripetal Catmull-Rom through pts -> dense polyline (mm)."""
    P = np.asarray(pts, float)
    if closed:
        P = np.vstack([P[-1], P, P[0], P[1]])
    else:
        P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i-1], P[i], P[i+1], P[i+2]
        t0 = 0.0
        t1 = t0 + max(np.linalg.norm(p1 - p0), 1e-6) ** alpha
        t2 = t1 + max(np.linalg.norm(p2 - p1), 1e-6) ** alpha
        t3 = t2 + max(np.linalg.norm(p3 - p2), 1e-6) ** alpha
        ts = np.linspace(t1, t2, n, endpoint=False)[:, None]
        A1 = (t1 - ts) / (t1 - t0) * p0 + (ts - t0) / (t1 - t0) * p1
        A2 = (t2 - ts) / (t2 - t1) * p1 + (ts - t1) / (t2 - t1) * p2
        A3 = (t3 - ts) / (t3 - t2) * p2 + (ts - t2) / (t3 - t2) * p3
        B1 = (t2 - ts) / (t2 - t0) * A1 + (ts - t0) / (t2 - t0) * A2
        B2 = (t3 - ts) / (t3 - t1) * A2 + (ts - t1) / (t3 - t1) * A3
        C = (t2 - ts) / (t2 - t1) * B1 + (ts - t1) / (t2 - t1) * B2
        out.append(C)
    out = np.vstack(out)
    if not closed:
        out = np.vstack([out, P[-2]])
    return out


def resample(path, step=0.6):
    P = np.asarray(path, float)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    if d[-1] < 1e-6:
        return P
    n = max(int(d[-1] / step), 2)
    s = np.linspace(0, d[-1], n)
    return np.stack([np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])], 1)


def smooth_path(P, it=2):
    P = np.asarray(P, float)
    for _ in range(it):
        P = np.vstack([P[0], 0.25 * P[:-2] + 0.5 * P[1:-1] + 0.25 * P[2:], P[-1]])
    return P


def normals(P):
    T = np.gradient(P, axis=0)
    T /= np.maximum(np.hypot(T[:, 0], T[:, 1])[:, None], 1e-9)
    return T, np.stack([-T[:, 1], T[:, 0]], 1)


def band_poly(path, w):
    """polygon of a band along path with width w (scalar or array per point, mm)."""
    P = resample(path, 0.5)
    w = np.broadcast_to(np.asarray(w, float), (len(P),)) if np.ndim(w) == 0 else np.interp(
        np.linspace(0, 1, len(P)), np.linspace(0, 1, len(w)), w)
    _, N = normals(smooth_path(P, 3))
    L = P + N * (w / 2)[:, None]
    R = P - N * (w / 2)[:, None]
    return np.vstack([L, R[::-1]])


def taper(n, a=0.15, b=0.15, lo=0.0):
    t = np.linspace(0, 1, n)
    f = np.minimum(np.clip(t / max(a, 1e-6), 0, 1), np.clip((1 - t) / max(b, 1e-6), 0, 1))
    f = np.sin(f * math.pi / 2)
    return lo + (1 - lo) * f


def ellipse_pts(c, a, b, rot=0.0, n=48):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    x, y = a * np.cos(t), b * np.sin(t)
    cr, sr = math.cos(rot), math.sin(rot)
    return np.stack([c[0] + x * cr - y * sr, c[1] + x * sr + y * cr], 1)


def spiral_pts(c, r0, r1, a0, turns, direction=1, n=60):
    """spiral from radius r0 at angle a0 inward/outward to r1; direction +1 = clockwise on screen."""
    t = np.linspace(0, 1, n)
    r = r0 + (r1 - r0) * t
    a = a0 + direction * turns * 2 * math.pi * t
    return np.stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a)], 1)


def leaf_shape(base, tip, width, bend=0.0, n=30):
    """pointed leaf: returns (polygon, midrib polyline)."""
    base, tip = np.asarray(base, float), np.asarray(tip, float)
    d = tip - base; L = np.hypot(*d); u = d / L; nrm = np.array([-u[1], u[0]])
    t = np.linspace(0, 1, n)
    mid = base[None] + d[None] * t[:, None] + nrm[None] * (bend * L * np.sin(math.pi * t))[:, None]
    prof = width * (np.sin(math.pi * t ** 0.85)) ** 0.9
    _, N = normals(mid)
    left = mid + N * (prof / 2)[:, None]; right = mid - N * (prof / 2)[:, None]
    return np.vstack([left, right[::-1]]), mid


def arch_poly(inset, cx=150.0, apex=24.0, bottom=276.0, half=126.0, corner=14.0, n=90):
    """closed polygon of the arch (round-top, straight sides, rounded bottom corners) inset by `inset` mm
    (negative = outward)."""
    r = half - inset
    cy = apex + half                       # centre of the semicircle stays fixed
    bot = bottom - inset
    cr = max(corner - inset, 2.0)
    pts = []
    th = np.linspace(math.pi, 2 * math.pi, n)            # left -> top -> right
    pts += [(cx + r * math.cos(t), cy + r * math.sin(t)) for t in th]
    # right side down
    pts += [(cx + r, bot - cr)]
    for t in np.linspace(0, math.pi / 2, 12):
        pts.append((cx + r - cr + cr * math.cos(t), bot - cr + cr * math.sin(t)))
    for t in np.linspace(math.pi / 2, math.pi, 12):
        pts.append((cx - r + cr + cr * math.cos(t), bot - cr + cr * math.sin(t)))
    pts += [(cx - r, cy)]
    return np.array(pts)


def rrect_poly(inset, x0=24, y0=24, x1=276, y1=276, rad=40, n=16):
    x0 += inset; y0 += inset; x1 -= inset; y1 -= inset; rad = max(rad - inset, 3)
    pts = []
    for (cx, cy, a0) in [(x1 - rad, y0 + rad, -90), (x1 - rad, y1 - rad, 0), (x0 + rad, y1 - rad, 90), (x0 + rad, y0 + rad, 180)]:
        for a in np.linspace(a0, a0 + 90, n):
            pts.append((cx + rad * math.cos(math.radians(a)), cy + rad * math.sin(math.radians(a))))
    return np.array(pts)


def oval_poly(inset, c=(150, 150), a=126, b=126, n=240):
    return ellipse_pts(c, a - inset, b - inset, 0, n)


def poly_perimeter(P):
    Q = np.vstack([P, P[:1]])
    return resample(Q, 0.5)


def outward_normals_closed(P):
    """P closed polyline dense; returns tangent & outward-pointing normal (assuming screen coords, any orientation)."""
    T = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    T /= np.maximum(np.hypot(T[:, 0], T[:, 1])[:, None], 1e-9)
    N = np.stack([T[:, 1], -T[:, 0]], 1)
    area = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    if area < 0:
        N = -N
    # for y-down screen coords positive 'area' means clockwise on screen; N=(Ty,-Tx) is then outward
    return T, N


# ------------------------------------------------------------------ plate
class Plate:
    def __init__(self, bg):
        self.lab = np.zeros((S, S), np.int32)
        self.cols = [bg]
        self.stroke = np.zeros((S, S), np.uint8)
        self.names = ['ground']

    def new(self, colour, name=''):
        self.cols.append(colour); self.names.append(name)
        return len(self.cols) - 1

    @staticmethod
    def _poly_mask(pts):
        P = np.round(np.asarray(pts, float) * K * 16).astype(np.int64)
        x0, y0 = P.min(0) // 16 - 2; x1, y1 = P.max(0) // 16 + 3
        x0c, y0c, x1c, y1c = max(x0, 0), max(y0, 0), min(x1, S), min(y1, S)
        if x1c <= x0c or y1c <= y0c:
            return None
        m = np.zeros((y1c - y0c, x1c - x0c), np.uint8)
        cv2.fillPoly(m, [(P - np.array([x0c, y0c]) * 16).astype(np.int32)], 255, lineType=cv2.LINE_8, shift=4)
        return (y0c, y1c, x0c, x1c, m > 0)

    def mask(self, pts):
        """full-size bool mask of a polygon."""
        r = self._poly_mask(pts)
        full = np.zeros((S, S), bool)
        if r:
            y0, y1, x0, x1, m = r; full[y0:y1, x0:x1] = m
        return full

    def poly(self, pts, colour, rid=None, name='', within=None):
        """paint a polygon (mm). within: optional bool mask restricting the paint."""
        r = self._poly_mask(pts)
        if r is None:
            return None
        y0, y1, x0, x1, m = r
        if within is not None:
            m = m & within[y0:y1, x0:x1]
        if rid is None:
            rid = self.new(colour, name)
        self.lab[y0:y1, x0:x1][m] = rid
        self.stroke[y0:y1, x0:x1][m] = 0
        return rid

    def paint_mask(self, m, colour, rid=None, name=''):
        if rid is None:
            rid = self.new(colour, name)
        self.lab[m] = rid
        self.stroke[m] = 0
        return rid

    def line(self, pts, closed=False):
        P = np.round(np.asarray(pts, float) * K * 16).astype(np.int32)
        cv2.polylines(self.stroke, [P], closed, 255, 1, lineType=cv2.LINE_8, shift=4)

    # ----- outputs
    def boundaries(self):
        L = self.lab
        b = np.zeros((S, S), bool)
        b[:, :-1] |= L[:, :-1] != L[:, 1:]
        b[:-1, :] |= L[:-1, :] != L[1:, :]
        return b

    def ink(self, wire_px=WIRE_PX):
        b = self.boundaries() | (self.stroke > 0)
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (wire_px, wire_px))
        d = cv2.dilate(b.astype(np.uint8), k) > 0
        # soften jaggies a little
        g = cv2.GaussianBlur(d.astype(np.float32), (0, 0), 1.0) > 0.5
        return g

    def colour_image(self):
        pal = np.array([hexrgb(c) for c in self.cols], np.uint8)
        return pal[self.lab]


def save_ink(ink_bool, path):
    cv2.imwrite(path, np.where(ink_bool, 0, 255).astype(np.uint8))


def preview(plate, path, size=1000, ink=True):
    img = plate.colour_image()
    if ink:
        b = plate.boundaries() | (plate.stroke > 0)
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        b = cv2.dilate(b.astype(np.uint8), k) > 0
        img = img.copy(); img[b] = (200, 160, 60)
    img = cv2.resize(img, (size, size), interpolation=cv2.INTER_AREA)
    cv2.imwrite(path, img[:, :, ::-1])


# ------------------------------------------------------------------ subject drawing
def load_drawing(path):
    d = json.load(open(path))
    mm = d['mm_per_px']
    curves = []
    for c in d['curves']:
        pts = []
        for i, seg in enumerate(c['beziers']):
            p0, p1, p2, p3 = [np.array(p, float) for p in seg]
            t = np.linspace(0, 1, 14, endpoint=False)[:, None]
            pts.append((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3)
        pts = np.vstack(pts)
        if not c['closed']:
            pts = np.vstack([pts, np.array(c['beziers'][-1][3], float)])
        curves.append(dict(kind=c['kind'], closed=c['closed'], fill=c.get('fill'), pts=pts * mm))
    return curves, mm


def place_curves(curves, box_mm, target_w=None, target_h=None, center=None, mirror=False):
    """affine map of all drawing curves (in mm of the drawing, 180mm-subject units) so that the silhouette bbox
    has width target_w (or height target_h) and centre `center`. Returns (new curves, scale, offset)."""
    sil = [c for c in curves if c['kind'] == 'silhouette'][0]['pts']
    x0, y0 = sil.min(0); x1, y1 = sil.max(0)
    s = (target_w / (x1 - x0)) if target_w else (target_h / (y1 - y0))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    out = []
    for c in curves:
        p = (c['pts'] - [cx, cy]) * s
        if mirror:
            p[:, 0] = -p[:, 0]
        p = p + np.array(center)
        out.append(dict(c, pts=p))
    return out, s


def band_strip(Smask, wfun_px, thin_r_mm=3.0, fade_mm=3.0, min_w_mm=1.8):
    """dark contour strip inside Smask with varying width. wfun_px: array (S,S) of width in mm."""
    dist = cv2.distanceTransform(Smask.astype(np.uint8), cv2.DIST_L2, 5) / K       # mm to the outside
    # local half-thickness: max of dist within ~4 mm
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (81, 81))
    rloc = cv2.dilate(dist.astype(np.float32), k)
    f = np.clip((rloc - thin_r_mm) / fade_mm, 0, 1)
    w = wfun_px * f
    strip = Smask & (dist <= w) & (w >= min_w_mm)
    strip = cv2.morphologyEx(strip.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))) > 0
    return strip & Smask, dist, rloc


def _save(self, out, dec=None):
    import os
    os.makedirs(out, exist_ok=True)
    save_ink(self.ink(), out + '/plate_ink.png')
    cv2.imwrite(out + '/plate_cmap.png', self.colour_image()[:, :, ::-1])
    preview(self, out + '/prev.png', 1000)
    if dec is not None:
        used = sorted(set(self.cols[i] for i in np.unique(self.lab)))
        dec['colours_used'] = used
        json.dump(dec, open(out + '/decisions.json', 'w'), indent=1, default=float)
Plate.save = _save


def lancet_poly(inset, cx=150.0, apex=18.0, bottom=278.0, half=122.0, spring=188.0, corner=14.0, n=70):
    """pointed (gothic) arch: two arcs meeting at the apex, straight sides, rounded bottom corners."""
    h = half - inset
    d = spring - apex
    R = (half ** 2 + d ** 2) / (2 * half)            # radius of the outer arcs
    Ri = R - inset
    cl = np.array([cx - half + R, spring])            # centre of left arc (outer arc passes (cx-half, spring))
    cr_ = np.array([cx + half - R, spring])
    # intersection of the two inset arcs at x = cx
    dy = math.sqrt(max(Ri ** 2 - (cl[0] - cx) ** 2, 1e-6))
    yap = spring - dy
    a_end = math.atan2(yap - spring, cx - cl[0])      # angle of the apex seen from the left centre
    th = np.linspace(math.pi, a_end if a_end < 0 else a_end - 2 * math.pi, n) if False else np.linspace(math.pi, 2 * math.pi + a_end, n)
    left = [(cl[0] + Ri * math.cos(t), cl[1] + Ri * math.sin(t)) for t in th]
    # right arc: mirror
    right = [(2 * cx - x, y) for (x, y) in left][::-1]
    pts = left + right[1:]
    bot = bottom - inset
    cr = max(corner - inset, 2.0)
    pts += [(cx + h, bot - cr)]
    for t in np.linspace(0, math.pi / 2, 10):
        pts.append((cx + h - cr + cr * math.cos(t), bot - cr + cr * math.sin(t)))
    for t in np.linspace(math.pi / 2, math.pi, 10):
        pts.append((cx - h + cr + cr * math.cos(t), bot - cr + cr * math.sin(t)))
    pts += [(cx - h, spring)]
    return np.array(pts)


def circle_poly(inset, c=(150, 150), r=124, n=240):
    return ellipse_pts(c, r - inset, r - inset, 0, n)


def wide_oval_poly(inset, c=(150, 150), a=130, b=106, n=240):
    return ellipse_pts(c, a - inset, b - inset, 0, n)
