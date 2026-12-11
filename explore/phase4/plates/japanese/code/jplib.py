"""Phase 4 Japanese-inspired library: Plate (painter's order wires + colour index), geometry, colour (Lab, jars).
Adapted from phase3/style_japanese/jp.py; Plate is now resolution-independent so the composition search can
run at low resolution (S=750) and the final plate at S=3000. Units: mm on a 300 x 300 mm panel."""
import json, math, numpy as np, cv2
from scipy.interpolate import splprep, splev
from scipy.ndimage import gaussian_filter1d

W = 300.0

# colour vocabulary (jars). Hex values as phase 3; a few additions for night / snow grounds.
C = dict(ground="#EFE6D2", ink="#1C1C1E", persimmon="#D9622B", vermilion="#B3302A", moss="#6B7A3A",
         ochre="#C99A2E", sea="#9DB4AE", indigo="#1F2F4F", lav="#B3A7C2", tawny="#C7954A", brown="#3A2B24",
         umber="#8A5A2B", gold="#E6C873", ash="#8A8A84", paleg="#E4D8B4", white="#F7F2E6", sage="#A9B28A",
         plum="#6E3B5A", rose="#D9A0A0")

def hex2rgb(h): h = h.lstrip("#"); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)
def rgb2lab(rgb):
    c = np.asarray(rgb, float) / 255.0; c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]); xyz = (M @ c) / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116.0)
    return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])
def lab(hexc): return rgb2lab(hex2rgb(hexc))
def jar_lab(name): return lab(C.get(name, name))
def L(name): return float(jar_lab(name)[0])
def chroma(hexc): l = lab(hexc); return float(math.hypot(l[1], l[2]))
def dE(a, b): return float(np.linalg.norm(lab(C.get(a, a)) - lab(C.get(b, b))))
def nearest_jar(hexc, names, w=(1.0, 1.0, 1.0)):
    t = lab(hexc); best = None
    for n in names:
        d = float(np.linalg.norm((jar_lab(n) - t) * np.array(w)))
        if best is None or d < best[0]: best = (d, n)
    return best[1]

class Plate:
    def __init__(s, S=3000, lw_mm=0.8):
        s.S = S; s.K = S / W; s.LW = max(1, int(round(lw_mm * s.K)))
        s.c = np.zeros((S, S), np.uint8); s.idx = np.zeros((S, S), np.uint8); s.pal = [C["ground"]]
        s.role = {}; s.track = False; s.jarname = {}
    def col(s, h):
        h = C.get(h, h)
        if h not in s.pal: s.pal.append(h)
        return s.pal.index(h)
    def px(s, p): return np.round(np.asarray(p, float) * s.K).astype(np.int32)
    def rmask(s, role):
        if role not in s.role: s.role[role] = np.zeros((s.S, s.S), bool)
        return s.role[role]
    def poly(s, pts, colour=None, line=True, role=None):
        p = s.px(pts); S = s.S; LW = s.LW
        x0, y0 = np.maximum(p.min(0) - LW - 2, 0); x1, y1 = np.minimum(p.max(0) + LW + 2, S)
        if x1 <= x0 or y1 <= y0: return None
        m = np.zeros((y1 - y0, x1 - x0), np.uint8); cv2.fillPoly(m, [p - [x0, y0]], 1); mm = m > 0
        s.c[y0:y1, x0:x1][mm] = 0
        if colour is not None:
            ci = s.col(colour); under = s.idx[y0:y1, x0:x1][mm]
            if ci != 0 and under.size and role and (under == ci).mean() > 0.5 and under.size / (s.K * s.K) > 10: s.invisible = getattr(s, "invisible", 0) + 1     # shape painted mostly over its own colour
            s.idx[y0:y1, x0:x1][mm] = ci
        if line: cv2.polylines(s.c, [p], True, 1, LW)
        if role and s.track: s.rmask(role)[y0:y1, x0:x1] |= mm
        return (x0, y0, x1, y1, mm)
    def line(s, pts, closed=False, role=None):
        p = s.px(pts); cv2.polylines(s.c, [p], closed, 1, s.LW)
        if role and s.track:
            m = np.zeros((s.S, s.S), np.uint8); cv2.polylines(m, [p], closed, 1, s.LW + 2); s.rmask(role)[m > 0] = True
    def save_ink(s, path): cv2.imwrite(path, (255 - s.c * 255).astype(np.uint8))
    def layers(s, folder):
        import os; os.makedirs(folder, exist_ok=True); out = []
        base = {"mask": folder + "/_all.png", "color": s.pal[0], "min_cover": 0.0}
        cv2.imwrite(base["mask"], np.full((64, 64), 255, np.uint8)); out.append(base)
        for i, h in enumerate(s.pal):
            if i == 0: continue
            f = f"{folder}/c{i}.png"; cv2.imwrite(f, ((s.idx == i) * 255).astype(np.uint8)); out.append({"mask": f, "color": h, "min_cover": 0.5})
        return out

# ---------- geometry ----------
def bez(bs, n=18):
    pts = []
    for b in bs:
        b = np.asarray(b, float); t = np.linspace(0, 1, n, endpoint=False)[:, None]
        pts.append((1 - t) ** 3 * b[0] + 3 * (1 - t) ** 2 * t * b[1] + 3 * (1 - t) * t * t * b[2] + t ** 3 * b[3])
    pts = np.vstack(pts); last = np.asarray(bs[-1][3], float)
    return np.vstack([pts, last[None]])
def resample(p, step, closed=False):
    p = np.asarray(p, float); q = np.vstack([p, p[:1]]) if closed else p
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    if d[-1] < 1e-9: return p
    n = max(4, int(d[-1] / step)); t = np.linspace(0, d[-1], n, endpoint=not closed)
    return np.stack([np.interp(t, d, q[:, 0]), np.interp(t, d, q[:, 1])], 1)
def smooth(p, sig_mm, closed=False, step=0.25):
    q = resample(p, step, closed); sg = max(sig_mm / step, 1e-3); m = "wrap" if closed else "nearest"
    return np.stack([gaussian_filter1d(q[:, 0], sg, mode=m), gaussian_filter1d(q[:, 1], sg, mode=m)], 1)
def spl(pts, n=160, closed=False, s=0):
    pts = np.asarray(pts, float)
    if closed: pts = np.vstack([pts, pts[:1]])
    tck, _ = splprep([pts[:, 0], pts[:, 1]], s=s, k=min(3, len(pts) - 1), per=closed)
    u = np.linspace(0, 1, n, endpoint=not closed); x, y = splev(u, tck); return np.stack([x, y], 1)
def normals(p):
    d = np.gradient(p, axis=0); n = np.hypot(*d.T)[:, None] + 1e-9; d = d / n; return np.stack([-d[:, 1], d[:, 0]], 1)
def ribbon(centre, w0, w1=None, prof=None):
    w1 = w0 if w1 is None else w1; t = np.linspace(0, 1, len(centre)); w = w0 + (w1 - w0) * t
    if prof is not None: w = w * prof(t)
    nn = normals(centre); a = centre + nn * (w / 2)[:, None]; b = centre - nn * (w / 2)[:, None]
    return np.vstack([a, b[::-1]])
def circle(cx, cy, r, n=120): a = np.linspace(0, 2 * np.pi, n, endpoint=False); return np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1)
def ellipse(cx, cy, rx, ry, rot_deg=0, n=100):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); r = math.radians(rot_deg); x = rx * np.cos(a); y = ry * np.sin(a)
    return np.stack([cx + x * math.cos(r) - y * math.sin(r), cy + x * math.sin(r) + y * math.cos(r)], 1)
def lens(p0, p1, wid, bend=0.0, n=40):
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float); d = p1 - p0; Ln = np.hypot(*d) + 1e-9; u = d / Ln; nrm = np.array([-u[1], u[0]])
    t = np.linspace(0, 1, n); mid = p0[None] + d[None] * t[:, None] + nrm[None] * (bend * Ln * 4 * t * (1 - t))[:, None]
    nn = normals(mid); w = wid / 2 * np.sin(np.pi * t) ** 0.8
    return np.vstack([mid + nn * w[:, None], (mid - nn * w[:, None])[::-1]])
def poly_area(p): x, y = p[:, 0], p[:, 1]; return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))
def poly_perim(p, closed=True):
    q = np.vstack([p, p[:1]]) if closed else p; return float(np.hypot(*np.diff(q, axis=0).T).sum())
