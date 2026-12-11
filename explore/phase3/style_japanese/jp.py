"""Japanese-inspired composer library (phase 3). Units: mm on a 300 x 300 mm panel, 10 px per mm.
A Plate holds the wire drawing (c) and a colour-index image (idx) painted in painter's order:
every filled shape clears earlier wires inside it, so a later shape occludes an earlier one."""
import json, math, numpy as np, cv2
from scipy.interpolate import splprep, splev
from scipy.ndimage import gaussian_filter1d

S = 3000; W = 300.0; K = S / W; LW = 8
OUT = "/tmp/claude-0/s/847422254891/scratchpad/dct/phase3/style_japanese/"
FACE = "/tmp/claude-0/s/847422254891/scratchpad/dct/phase3/p2b_face/out/"

# colour vocabulary (jars): 8 at most per plate
C = dict(ground="#EFE6D2", ink="#1C1C1E", persimmon="#D9622B", vermilion="#B3302A", moss="#6B7A3A",
         ochre="#C99A2E", sea="#9DB4AE", indigo="#1F2F4F", lav="#B3A7C2", tawny="#C7954A", brown="#3A2B24",
         umber="#8A5A2B", gold="#E6C873", ash="#8A8A84", paleg="#E4D8B4", white="#F7F2E6", sage="#A9B28A")

class Plate:
    def __init__(s):
        s.c = np.zeros((S, S), np.uint8); s.idx = np.zeros((S, S), np.uint8); s.pal = [C["ground"]]
        s.log = {}
    def col(s, h):
        if h not in s.pal: s.pal.append(h)
        return s.pal.index(h)
    @staticmethod
    def px(p): return np.round(np.asarray(p, float) * K).astype(np.int32)
    def poly(s, pts, colour=None, line=True, hole=None):
        p = s.px(pts); x0, y0 = np.maximum(p.min(0) - LW - 2, 0); x1, y1 = np.minimum(p.max(0) + LW + 2, S)
        if x1 <= x0 or y1 <= y0: return None
        m = np.zeros((y1 - y0, x1 - x0), np.uint8); cv2.fillPoly(m, [p - [x0, y0]], 1); mm = m > 0
        s.c[y0:y1, x0:x1][mm] = 0
        if colour is not None: s.idx[y0:y1, x0:x1][mm] = s.col(C.get(colour, colour))
        if line: cv2.polylines(s.c, [p], True, 1, LW)
        full = np.zeros((S, S), bool); full[y0:y1, x0:x1] = mm; return full
    def line(s, pts, closed=False): cv2.polylines(s.c, [s.px(pts)], closed, 1, LW)
    def save_ink(s, path):
        cv2.imwrite(path, (255 - s.c * 255).astype(np.uint8))
    def layers(s, folder):
        import os; os.makedirs(folder, exist_ok=True); out = []
        base = {"mask": folder + "/_all.png", "color": s.pal[0], "min_cover": 0.0}
        cv2.imwrite(base["mask"], np.full((64, 64), 255, np.uint8)); out.append(base)
        for i, h in enumerate(s.pal):
            if i == 0: continue
            f = f"{folder}/c{i}.png"; cv2.imwrite(f, ((s.idx == i) * 255).astype(np.uint8)); out.append({"mask": f, "color": h, "min_cover": 0.5})
        return out

# ---------- geometry helpers ----------
def bez(bs, n=18):
    pts = []
    for b in bs:
        b = np.asarray(b, float); t = np.linspace(0, 1, n, endpoint=False)[:, None]
        pts.append((1 - t) ** 3 * b[0] + 3 * (1 - t) ** 2 * t * b[1] + 3 * (1 - t) * t * t * b[2] + t ** 3 * b[3])
    return np.vstack(pts)
def resample(p, step, closed=False):
    p = np.asarray(p, float); q = np.vstack([p, p[:1]]) if closed else p
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; n = max(4, int(d[-1] / step))
    t = np.linspace(0, d[-1], n, endpoint=not closed); return np.stack([np.interp(t, d, q[:, 0]), np.interp(t, d, q[:, 1])], 1)
def smooth(p, sig_mm, closed=False, step=0.25):
    q = resample(p, step, closed); sg = sig_mm / step
    m = "wrap" if closed else "nearest"
    return np.stack([gaussian_filter1d(q[:, 0], sg, mode=m), gaussian_filter1d(q[:, 1], sg, mode=m)], 1)
def spl(pts, n=160, closed=False, s=0):
    pts = np.asarray(pts, float)
    if closed: pts = np.vstack([pts, pts[:1]])
    tck, _ = splprep([pts[:, 0], pts[:, 1]], s=s, k=min(3, len(pts) - 1), per=closed)
    u = np.linspace(0, 1, n, endpoint=not closed); x, y = splev(u, tck); return np.stack([x, y], 1)
def normals(p):
    d = np.gradient(p, axis=0); n = np.hypot(*d.T)[:, None] + 1e-9; d = d / n; return np.stack([-d[:, 1], d[:, 0]], 1)
def ribbon(centre, w0, w1=None, prof=None):
    """closed polygon around a centre line with linear/profiled width (mm). prof(t)->0..1 multiplier"""
    w1 = w0 if w1 is None else w1; t = np.linspace(0, 1, len(centre)); w = w0 + (w1 - w0) * t
    if prof is not None: w = w * prof(t)
    nn = normals(centre); a = centre + nn * (w / 2)[:, None]; b = centre - nn * (w / 2)[:, None]
    return np.vstack([a, b[::-1]])
def circle(cx, cy, r, n=120): a = np.linspace(0, 2 * np.pi, n, endpoint=False); return np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1)
def ellipse(cx, cy, rx, ry, rot_deg=0, n=100):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); r = math.radians(rot_deg); x = rx * np.cos(a); y = ry * np.sin(a)
    return np.stack([cx + x * math.cos(r) - y * math.sin(r), cy + x * math.sin(r) + y * math.cos(r)], 1)
def lens(p0, p1, wid, bend=0.0, n=40):
    """pointed leaf between p0 and p1, widest 'wid' mm in the middle; bend curves the midrib sideways (fraction of length)"""
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float); d = p1 - p0; L = np.hypot(*d); u = d / L; nrm = np.array([-u[1], u[0]])
    t = np.linspace(0, 1, n); mid = p0[None] + d[None] * t[:, None] + nrm[None] * (bend * L * 4 * t * (1 - t))[:, None]
    nn = normals(mid); w = wid / 2 * np.sin(np.pi * t) ** 0.8
    return np.vstack([mid + nn * w[:, None], (mid - nn * w[:, None])[::-1]])

# ---------- subject drawing ----------
class Subject:
    def __init__(s, name, flip=False, long_mm=150, tl=(0, 0), sil_sigma=0.7, clean=None, keep=None):
        s.d = json.load(open(FACE + f"{name}_japanese.json")); s.name = name
        cur = s.d["curves"]; sil = [c for c in cur if c["kind"] == "silhouette"][0]; sp = bez(sil["beziers"])
        x0, y0 = sp.min(0); x1, y1 = sp.max(0); s.k = long_mm / max(x1 - x0, y1 - y0)
        s.w_mm = (x1 - x0) * s.k; s.h_mm = (y1 - y0) * s.k
        def T(p):
            p = np.asarray(p, float); q = (p - [x0, y0]) * s.k
            if flip: q[:, 0] = s.w_mm - q[:, 0]
            return q + np.array(tl)
        s.T = T; s.sil = smooth(T(sp), sil_sigma, True)
        if clean:                                   # morphological cleanup (mm): close slivers, open ragged tips; thin legs survive if > 2*open_mm
            cl, op = clean; m = np.zeros((S, S), np.uint8); cv2.fillPoly(m, [Plate.px(s.sil)], 1)
            ke = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(2 * r * K) | 1, int(2 * r * K) | 1))
            m0 = m.copy(); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, ke(cl)); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, ke(op))
            if keep: # thin parts (legs) restored from the unopened mask inside a box given as fractions of the bbox (y0,y1,x0,x1)
                xa, ya = s.sil.min(0); xb, yb = s.sil.max(0); r = np.zeros_like(m)
                r[int((ya + keep[0] * (yb - ya)) * K):int((ya + keep[1] * (yb - ya)) * K), int((xa + keep[2] * (xb - xa)) * K):int((xa + keep[3] * (xb - xa)) * K)] = 1
                m = m | (m0 & r)
            cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); c0 = max(cs, key=len)[:, 0, :] / K
            s.sil = smooth(c0, sil_sigma, True)
        s.curves = [c for c in cur if c["kind"] != "silhouette"]
        s.bbox = (tl[0], tl[1], tl[0] + s.w_mm, tl[1] + s.h_mm)
    def mask(s):
        m = np.zeros((S, S), np.uint8); cv2.fillPoly(m, [Plate.px(s.sil)], 1); return m > 0
    def draw(s, P, main, tagcol, skip=(), smooth_mm=0.0):
        P.poly(s.sil, main, True)
        for c in s.curves:
            if c["kind"] in skip: continue
            pts = s.T(bez(c["beziers"], 14))
            if smooth_mm: pts = smooth(pts, smooth_mm, c["closed"])
            if c["closed"]:
                col = tagcol.get(c["fill"] or c["kind"], tagcol.get(c["kind"]))
                P.poly(pts, col, True)
            else: P.line(pts, False)

# ---------- motifs ----------
def blade(base, h, lean_deg, bend, w):
    th = math.radians(lean_deg); bx, by = base; tip = (bx + h * math.sin(th), by - h * math.cos(th)); mid = ((bx + tip[0]) / 2, (by + tip[1]) / 2)
    nx, ny = math.cos(th), math.sin(th); ctl = (mid[0] + nx * bend * h, mid[1] + ny * bend * h); t = np.linspace(0, 0.975, 70)
    cx = (1 - t) ** 2 * bx + 2 * t * (1 - t) * ctl[0] + t * t * tip[0]; cy = (1 - t) ** 2 * by + 2 * t * (1 - t) * ctl[1] + t * t * tip[1]
    cen = np.stack([cx, cy], 1); nn = normals(cen); wt = w / 2 * np.sin(np.pi * t ** 0.8) ** 0.9
    return np.vstack([cen + nn * wt[:, None], (cen - nn * wt[:, None])[::-1]])
def reed_group(P, colour, xc, yb, n, hmin, hmax, spread, rng, lean=0.6, wmm=8):
    xs = np.linspace(-1, 1, n) + rng.uniform(-0.08, 0.08, n); order = np.argsort(np.abs(xs)); hs = np.sort(rng.uniform(hmin, hmax, n))[::-1]
    for rank, i in enumerate(order):
        x = xc + xs[i] * spread; side = np.sign(xs[i]) or 1
        P.poly(blade((x, yb + rng.uniform(-1, 1)), hs[rank], lean * xs[i] * 13 + rng.uniform(-1.5, 1.5), side * rng.uniform(0.04, 0.09), wmm * rng.uniform(0.85, 1.1)), colour, True)
def mist(P, colour, x0, x1, y, hmm, rng, wob=0.6, mp=0.5):
    xs = np.linspace(x0, x1, 140); t = (xs - x0) / (x1 - x0); env = np.sin(np.pi * t) ** mp
    top = np.stack([xs, y - hmm / 2 * env + wob * np.sin(8 * t + rng.uniform(0, 6))], 1); bot = np.stack([xs, y + hmm / 2 * env], 1)[::-1]
    P.poly(np.vstack([top, bot]), colour, True)
def scalloped_strip(P, colour, x0, x1, y, h, r, rng=None):
    """strip with a scalloped upper edge (arcs of radius r): moss / cloud field. y = baseline of the arcs' feet, lower edge y+h"""
    n = max(2, int((x1 - x0) / (2 * r))); top = []
    for i in range(n):
        a = np.linspace(np.pi, 2 * np.pi, 14, endpoint=False); cx = x0 + (i + 0.5) * (x1 - x0) / n; rr = (x1 - x0) / n / 2
        top += list(np.stack([cx + rr * np.cos(a), y - 0.85 * rr * np.sin(-a)], 1))
    top.append((x1, y)); poly = np.vstack([np.array(top), [[x1, y + h], [x0, y + h]]]); return poly
def scallop_band(path, bump_h, pitch, below, wob=0.8):
    """band along a path: scalloped upper edge (bumps rise bump_h above the path every 'pitch' mm), lower edge 'below' mm under the path"""
    cen = resample(path, 0.5); nn = normals(cen); sarc = np.r_[0, np.cumsum(np.hypot(*np.diff(cen, axis=0).T))]
    up = bump_h * np.abs(np.sin(np.pi * sarc / pitch)) ** 0.6; dn = below + wob * np.sin(sarc / 9.0)
    top = cen - nn * up[:, None]; bot = cen + nn * dn[:, None]; return np.vstack([top, bot[::-1]])
def waves(P, y0, y1, n, amp, wl, rng, colours=None):
    """n full-width wave wires, spacing growing downward; bands between them coloured alternately"""
    xs = np.linspace(-10, W + 10, 500); cur = []
    for i in range(n):
        f = (i + 0.5) / n; y = y0 + (y1 - y0) * f ** 1.35; a = amp * (0.5 + f); ph = rng.uniform(0, 6.28)
        yy = y + a * np.sin(2 * np.pi * xs / (wl * (0.8 + 0.5 * f)) + ph) + 0.4 * a * np.sin(2 * np.pi * xs / (wl * 0.43) + ph * 1.7)
        cur.append(np.stack([xs, yy], 1))
    for i, cv in enumerate(cur):
        lower = cur[i + 1] if i + 1 < len(cur) else np.stack([xs, np.full_like(xs, W + 10)], 1)
        poly = np.vstack([cv, lower[::-1]]); P.poly(poly, colours[i % len(colours)] if colours else None, True)
    return cur
def sprig(P, stem, leaves, colour, n_leaf=6, lmin=14, lmax=22, wid=7, side0=1, berries=None, bcol=None, rng=None, taper=True):
    """stem = control points (mm); leaves alternate sides, growing toward the tip; optional berries (small circles on short stalks)"""
    cen = spl(stem, 120); nn = normals(cen); P.line(cen)
    ts = np.linspace(0.18, 0.95, n_leaf)
    for i, t in enumerate(ts):
        j = int(t * (len(cen) - 1)); sd = side0 * (1 if i % 2 == 0 else -1)
        L = lmax - (lmax - lmin) * (1 - 0.0) * (i / max(1, n_leaf - 1)) * (1 if taper else 0)
        ang = nn[j] * sd * 0.8 + (cen[min(j + 3, len(cen) - 1)] - cen[j]) / (np.hypot(*(cen[min(j + 3, len(cen) - 1)] - cen[j])) + 1e-9)
        ang = ang / (np.hypot(*ang) + 1e-9); base = cen[j]; tip = base + ang * L
        P.poly(lens(base, tip, wid * (0.8 + 0.4 * rng.random()), bend=0.08 * sd), colour, True)
    tip = cen[-1]; d = cen[-1] - cen[-5]; d = d / np.hypot(*d); P.poly(lens(tip, tip + d * lmin, wid * 0.9), colour, True)
    return cen

def antelope(x, yg, h, face=-1):
    """designed antelope silhouette, facing left when face=-1; legs >= 0.12 h wide; returns polygon (mm)"""
    u = np.array([(0, .20), (.04, .12), (.11, .07), (.21, -.15), (.19, .10), (.22, .15), (.40, .34), (.65, .36), (1.08, .34), (1.22, .40), (1.28, .52), (1.22, .66),
                  (1.22, 1.0), (1.10, 1.0), (1.07, .74), (.95, .67), (.62, .67), (.55, .74), (.55, 1.0), (.43, 1.0), (.40, .72), (.34, .52), (.20, .33), (.12, .30), (.04, .27)])
    u = u * np.array([1.0, 1.0]); xs = u[:, 0] * h; ys = (u[:, 1] - 1) * h
    if face > 0: xs = -xs
    return np.stack([x + xs - (0 if face < 0 else 0), yg + ys], 1)

# ---------- build: ink -> harness -> renderer ----------
import subprocess, os, shutil
G = "/tmp/claude-0/s/847422254891/scratchpad/dct/gallery/"; VPY = "/tmp/claude-0/s/847422254891/scratchpad/dct/venv/bin/python"
def build(P, pid, source, tag="plate", extra=None):
    f = OUT + f"out/{pid}/"; os.makedirs(f, exist_ok=True)
    P.save_ink(f + tag + "_ink.png")
    subprocess.run(f"npx tsx run.mjs --ink {f}{tag}_ink.png --size 300x300 --level 1.5 --name {tag} --out {f}h", shell=True, cwd=G + "render", check=True, stdout=subprocess.DEVNULL)
    lay = P.layers(f + tag + "_layers"); json.dump({"layers": lay}, open(f + tag + "_plan_in.json", "w"))
    subprocess.run([VPY, "-I", G + "render/render_cloisonne.py", "--harness", f + "h/" + tag, "--source", source, "--out", f + tag, "--mode", "palette", "--palette", "japanese",
                    "--overrides", f + tag + "_plan_in.json", "--px", "1600"], check=True, stdout=subprocess.DEVNULL)
    h = json.load(open(f + "h/" + tag + ".json")); pl = json.load(open(f + tag + "_plan.json"))
    wj = json.load(open(f + "h/" + tag + "_wires.json"))
    free = sum(1 for w in wj["walls"] if w.get("free"))
    st = dict(cells=h["cells"], wires=len(wj["wires"]), wire_walls=h["wire_walls"], harness_wire_m=round(h["total_wire_length_mm"] / 1000, 2),
              smallest_cell_mm2=h["smallest_cell_mm2"], median_cell_mm2=h["median_cell_mm2"], cells_under_3mm2=h["cells_under_3mm2"],
              short_pieces_under_10mm=sum(1 for w in wj["wires"] if w["length_mm"] < 10), free_walls=free,
              cells_under_6mm2=sum(1 for c in wj["cells"] if c["area_mm2"] < 6), jars=len(P.pal), palette=P.pal)
    for k in ("wire_length_m", "wires", "jars", "total_wire_m"):
        if k in pl: st["render_" + k] = pl[k]
    return st
