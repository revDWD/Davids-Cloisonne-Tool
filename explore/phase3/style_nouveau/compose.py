"""Art Nouveau composer. usage: venv/bin/python -I compose.py <id> [variant]
Reads scenes/<id>/scene.json (colours, facing, support, ranking) and p2b_face/out/<id>_nouveau.json (designed subject).
Writes out/<id>/plate_ink.png and plate_cmap.png (colour plan, used by the renderer) + decisions.json."""
import sys, os, json, math, time
import numpy as np, cv2
from scipy import ndimage as ndi
from skimage import measure
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nv import *

BASE = '/tmp/claude-0/s/847422254891/scratchpad/dct/phase3'
HERE = BASE + '/style_nouveau'

PAL = dict(teal='#1F5B5E', green='#2B5A3A', olive='#7B7A33', sage='#A9B88F', amber='#D9A03A', cream='#F1E7C6',
           plum='#5A2A4E', aub='#33192F', sienna='#C0762F', brown='#8A5128', terracotta='#B4572F', rose='#C98C86',
           blue='#4C5A8A', cocoa='#6B4426', ivory='#F6F0DC')

YY, XX = np.mgrid[0:S, 0:S]
XXm = XX.astype(np.float32) / K
YYm = YY.astype(np.float32) / K


def rng_for(id_, salt=0):
    return np.random.default_rng(abs(hash((id_, salt))) % (2 ** 32) if False else (sum(map(ord, id_)) * 7919 + salt))


# ============================================================ ornament
def vine_units(P, spacing, leaf_len, leaf_w, plate, c_leaf, c_leaf2, c_berry, c_stem, stem_w=2.6, side_alt=True, berry_r=2.8,
               start=0.0, skip=None, rng=None, veins=True, outward=True, angle=48):
    """garland along closed/open polyline P (mm): a stem band plus alternating leaves and berries.
    skip(pt) -> True to leave a gap. Returns count dict."""
    P = resample(P, 0.5)
    T, N = normals(P) if True else None
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    n_leaf = n_berry = 0
    # stem first (so leaves/berries overlap the stem edges)
    leaves = []
    s = start
    k = 0
    while s < d[-1] - leaf_len * 0.3:
        i = int(np.searchsorted(d, s)); i = min(i, len(P) - 1)
        if skip is not None and skip(P[i]):
            s += spacing; k += 1; continue
        t, nrm = T[i], N[i]
        for side in ((+1, -1) if not side_alt else (+1 if k % 2 == 0 else -1,)):
            ang = math.radians(angle)
            dirv = math.cos(ang) * t + side * math.sin(ang) * nrm
            tip = P[i] + dirv * leaf_len
            poly, mid = leaf_shape(P[i], tip, leaf_w, bend=0.10 * side)
            leaves.append((poly, mid, side))
        k += 1
        s += spacing
    return P, leaves


def draw_stem_and_leaves(plate, P, leaves, c_stem, c_a, c_b, stem_w=2.6, veins=True, berries=None, c_berry=None, berry_r=2.8):
    n = 0
    for j, (poly, mid, side) in enumerate(leaves):
        c = c_a if j % 2 == 0 else c_b
        plate.poly(poly, c, name='leaf'); n += 1
        if veins:
            plate.line(mid[2:-1] if len(mid) > 6 else mid)
    plate.poly(band_poly(P, stem_w * taper(len(P), 0.02, 0.02, 1.0)), c_stem, name='stem')
    return n


def leaf_fan(plate, origin, angles_deg, lengths, width, colours, veins=True, bend=0.08):
    for k, (a, L) in enumerate(zip(angles_deg, lengths)):
        r = math.radians(a)
        tip = (origin[0] + L * math.cos(r), origin[1] + L * math.sin(r))
        poly, mid = leaf_shape(origin, tip, width, bend=bend * (1 if k % 2 else -1))
        plate.poly(poly, colours[k % len(colours)], name='fanleaf')
        if veins:
            plate.line(mid[2:-1])


def petal_ring(plate, c, r_in, r_out, n, cols, phase=0.0, within=None, name='seg'):
    """ring of n wedge segments (alternating colours)."""
    for i in range(n):
        a0 = phase + 2 * math.pi * i / n; a1 = phase + 2 * math.pi * (i + 1) / n
        th = np.linspace(a0, a1, 12)
        outer = np.stack([c[0] + r_out * np.cos(th), c[1] + r_out * np.sin(th)], 1)
        inner = np.stack([c[0] + r_in * np.cos(th[::-1]), c[1] + r_in * np.sin(th[::-1])], 1)
        plate.poly(np.vstack([outer, inner]), cols[i % len(cols)], name=name, within=within)


def scallop_ring(plate, c, r, n, rad, colours, phase=0.0, inward=False, within=None):
    """row of n round petals (circles of radius rad) centred on circle radius r."""
    for i in range(n):
        a = phase + 2 * math.pi * i / n
        cc = (c[0] + r * math.cos(a), c[1] + r * math.sin(a))
        plate.poly(ellipse_pts(cc, rad, rad, 0, 28), colours[i % len(colours)], name='petal', within=within)


# ============================================================ subject
def subject_mask(plate, curves):
    sil = [c for c in curves if c['kind'] == 'silhouette'][0]
    return plate.mask(sil['pts'])


def contour_width_field(seed=0, lo=2.0, hi=4.6, cen=None):
    """smooth thick-thin width (mm) as a function of angle around the subject centre."""
    cx, cy = cen
    th = np.arctan2(YYm - cy, XXm - cx)
    ph = np.random.default_rng(seed).uniform(0, 6.28, 3)
    f = 0.55 * np.sin(2 * th + ph[0]) + 0.3 * np.sin(3 * th + ph[1]) + 0.15 * np.sin(5 * th + ph[2])
    return (lo + (hi - lo) * (0.5 + 0.5 * f)).astype(np.float32)


def place_rows(Smask, dist, rloc, rng, levels, spacing, size_fun, forbid=None, min_gap=0.8, step_px=5):
    """rosette / spot centres along iso-distance rows (rows follow the body form). Returns list of (x, y, tangent_angle, level)."""
    small = (dist[::step_px, ::step_px]).astype(np.float32)
    placed = []
    for lv in levels:
        cs = measure.find_contours(small, lv)
        cs = sorted(cs, key=len, reverse=True)
        for c in cs:
            if len(c) < 20:
                continue
            pts = np.stack([c[:, 1] * step_px / K, c[:, 0] * step_px / K], 1)    # (x,y) mm
            pts = resample(pts, 0.5)
            # walk along the contour placing centres at ~spacing
            T, _ = normals(smooth_path(pts, 4))
            dacc = 0.0 + rng.uniform(0, spacing * 0.5)
            for i in range(len(pts)):
                dacc -= 0.5
                if dacc > 0:
                    continue
                x, y = pts[i]
                ix, iy = int(x * K), int(y * K)
                if not (0 <= ix < S and 0 <= iy < S):
                    continue
                if forbid is not None and forbid[iy, ix]:
                    continue
                rl = rloc[iy, ix]
                a, b = size_fun(rl, dist[iy, ix])
                if a is None:
                    continue
                # keep away from already placed
                ok = True
                for (px_, py_, _, _, a2, b2) in placed:
                    if math.hypot(px_ - x, py_ - y) < (a + a2) * 0.92 + min_gap:
                        ok = False; break
                if not ok:
                    continue
                ang = math.atan2(T[i][1], T[i][0])
                placed.append((x, y, ang, lv, a, b))
                dacc = spacing
    return placed


def rosette(plate, x, y, ang, a, b, c_ring, c_centre, kind='rosette', rng=None):
    wob = 1.0 if rng is None else rng.uniform(0.92, 1.08)
    outer = ellipse_pts((x, y), a * wob, b, ang, 40)
    plate.poly(outer, c_ring, name='ros_ring')
    if kind == 'rosette':
        inner = ellipse_pts((x, y), a * 0.50, b * 0.46, ang, 32)
        plate.poly(inner, c_centre, name='ros_centre')


# ============================================================ run
if __name__ == '__main__':
    pass
