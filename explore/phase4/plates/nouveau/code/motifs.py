"""Motif library for the automatic Art Nouveau composer. Every motif is a function of a palette dict and a
size; habitat tables choose which motifs are used. Painting is region-based (see nv.Plate)."""
import math
import numpy as np, cv2
from nv import *

# ------------------------------------------------------------------ painting with a clip rule
def paint(P, pts, colour, ok_ids, name='', max_clip=0.12, rid=None):
    """paint polygon only onto the cells in ok_ids; refuse (return None) if more than max_clip of it would be
    clipped away (stops sliced, half-hidden motifs)."""
    pa = np.asarray(pts, float)
    if pa.min() < 1.5 or pa.max() > 298.5:
        return None
    r = P._poly_mask(pts)
    if r is None:
        return None
    y0, y1, x0, x1, m = r
    tot = m.sum()
    if tot < 4:
        return None
    sub = P.lab[y0:y1, x0:x1]
    allowed = np.isin(sub, ok_ids)
    keep = m & allowed
    if 1.0 - keep.sum() / tot > max_clip:
        return None
    if rid is None:
        rid = P.new(colour, name)
    sub[keep] = rid
    P.stroke[y0:y1, x0:x1][keep] = 0
    return rid


def paintb(P, pts, colour, ok_ids, name='', max_clip=0.12, rid=None):
    """paint() for full-width bands: points are clamped to the panel (the cell rule keeps them inside the frame anyway)."""
    return paint(P, np.clip(np.asarray(pts, float), 1.6, 298.4), colour, ok_ids, name, max_clip, rid)


def stroke_in(P, pts, ok_ids):
    """wire stroke, kept only where it runs over ok cells (so it never crosses a later shape)."""
    tmp = np.zeros((S, S), np.uint8)
    Q = np.round(np.asarray(pts, float) * K * 16).astype(np.int32)
    cv2.polylines(tmp, [Q], False, 255, 1, lineType=cv2.LINE_8, shift=4)
    P.stroke |= ((tmp > 0) & np.isin(P.lab, ok_ids)).astype(np.uint8) * 255


def leaf(P, base, tip, w, colour, ok, vein=True, bend=0.0, name='leaf', max_clip=0.12):
    poly, mid = leaf_shape(base, tip, w, bend)
    rid = paint(P, poly, colour, ok, name, max_clip)
    if rid is not None and vein and np.hypot(*(np.asarray(tip) - np.asarray(base))) >= 14:
        stroke_in(P, mid[1:-1], [rid])
    return rid


def flower5(P, c, r, colours, ok, rot=0.0, n=5, centre=None, name='flower'):
    ids = []
    for j in range(n):
        a = rot + 2 * math.pi * j / n
        base = (c[0] + 0.15 * r * math.cos(a), c[1] + 0.15 * r * math.sin(a))
        tip = (c[0] + r * math.cos(a), c[1] + r * math.sin(a))
        poly, mid = leaf_shape(base, tip, r * 0.62, 0.0)
        rid = paint(P, poly, colours[0], ok, name + '_petal', 0.3)
        if rid:
            ids.append(rid)
    if centre:
        paint(P, ellipse_pts(c, r * 0.30, r * 0.30, 0, 20), centre, list(ok) + ids, name + '_centre', 0.5)
    return len(ids)


def scroll(P, c, r0, r1, a0, turns, d, colour, ok, w0=3.2, name='scroll'):
    pts = spiral_pts(c, r0, r1, a0, turns, d, 70)
    return pts, paint(P, band_poly(pts, w0 * taper(len(pts), 0.04, 0.6, 0.35)), colour, ok, name, 0.25)


# ------------------------------------------------------------------ vines along a path
def vine_along(P, path, ok, style, C, spacing, size, alt=True, berry='berry', start=0.5, angle=50, stem_w=3.0,
               end_clear=6.0, stem_colour=None):
    """garland along an open polyline. style in lens, blade, pinnate, fir, flower, scroll. Returns counts.
    The stem is painted last over the leaf bases; all leaves must sit on ok cells."""
    n0 = len(P.cols)
    path = resample(path, 0.5)
    T, N = normals(smooth_path(path, 3))
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(path, axis=0).T))]
    s = spacing * start
    k = 0
    n_leaf = n_ber = 0
    ids = []
    while s < d[-1] - end_clear:
        i = min(int(np.searchsorted(d, s)), len(path) - 1)
        side = 1 if k % 2 == 0 else -1
        col = C['leaf_a'] if k % 2 == 0 else C['leaf_b']
        t, nrm = T[i], N[i]
        if style == 'lens':
            dirv = math.cos(math.radians(angle)) * t + side * math.sin(math.radians(angle)) * nrm
            rid = leaf(P, path[i], path[i] + dirv * size, size * 0.40, col, ok, True, 0.08 * side)
            n_leaf += rid is not None
            if berry and k % 2 == 0:
                bp = path[i] - side * nrm * 4.6 + t * 5
                b = paint(P, ellipse_pts(bp, 3.1, 3.1, 0, 24), C['berry'], ok, 'berry', 0.3)
                n_ber += b is not None
        elif style == 'blade':
            dirv = math.cos(math.radians(30)) * t + side * math.sin(math.radians(30)) * nrm
            rid = leaf(P, path[i], path[i] + dirv * size * 1.35, size * 0.22, col, ok, True, 0.12 * side)
            n_leaf += rid is not None
            if k % 4 == 1:       # grain ear / cattail rod
                dirv2 = nrm * side
                bp = path[i] + dirv2 * 4
                rr = paint(P, ellipse_pts(bp + dirv2 * 6, 2.4, 6.5, math.atan2(dirv2[1], dirv2[0]) + math.pi / 2, 24), C['berry'], ok, 'ear', 0.3)
                n_ber += rr is not None
        elif style == 'pinnate':
            for sd in (1, -1):
                dirv = math.cos(math.radians(62)) * t + sd * math.sin(math.radians(62)) * nrm
                rid = leaf(P, path[i], path[i] + dirv * size * 0.7, size * 0.27, col, ok, False, 0.0, 'leaflet')
                n_leaf += rid is not None
            if berry and k % 3 == 0:
                bp = path[i] + side * nrm * 6
                b = paint(P, ellipse_pts(bp, 2.9, 2.9, 0, 22), C['berry'], ok, 'berry', 0.3); n_ber += b is not None
        elif style == 'fir':
            for sd in (1, -1):
                dirv = math.cos(math.radians(58)) * t + sd * math.sin(math.radians(58)) * nrm
                rid = leaf(P, path[i], path[i] + dirv * size * 0.82, size * 0.20, col, ok, False, 0.0, 'needle')
                n_leaf += rid is not None
            if berry and k % 3 == 1:
                b = paint(P, ellipse_pts(path[i] + side * nrm * 5.5, 3.0, 3.0, 0, 22), C['berry'], ok, 'berry', 0.3); n_ber += b is not None
        elif style == 'flower':
            if k % 2 == 0:
                c = path[i] + side * nrm * (size * 0.55)
                nn = flower5(P, c, size * 0.5, [C['bloom']], ok, rot=math.atan2(nrm[1], nrm[0]), centre=C['bloom_c'])
                n_leaf += nn > 0
                if nn:
                    P.line([path[i], c])
            else:
                dirv = math.cos(math.radians(50)) * t + side * math.sin(math.radians(50)) * nrm
                rid = leaf(P, path[i], path[i] + dirv * size * 0.9, size * 0.36, col, ok, True, 0.08 * side)
                n_leaf += rid is not None
        elif style == 'scroll':
            if k % 2 == 0:
                c = path[i] + side * nrm * size * 0.45
                a0 = math.atan2(-side * nrm[1], -side * nrm[0])
                _, rid = scroll(P, c, size * 0.42, size * 0.07, a0, 1.15, side, col, ok, 2.6)
                n_leaf += rid is not None
        k += 1
        s += spacing
    paint(P, band_poly(path, stem_w * taper(len(path), 0.01, 0.01, 1.0)), stem_colour or C['stem'], list(ok) + list(range(n0, len(P.cols))), 'stem', 0.5)
    return n_leaf, n_ber


def fan(P, origin, angles, lengths, width, cols, ok, vein=True, style='lens'):
    n = 0
    for k, (a, L) in enumerate(zip(angles, lengths)):
        r = math.radians(a)
        tip = (origin[0] + L * math.cos(r), origin[1] + L * math.sin(r))
        if style == 'blade':
            rid = leaf(P, origin, tip, width * 0.62, cols[k % len(cols)], ok, vein, 0.10 * (1 if k % 2 else -1), 'fan_blade')
        else:
            rid = leaf(P, origin, tip, width, cols[k % len(cols)], ok, vein, 0.07 * (1 if k % 2 else -1), 'fan_leaf')
        n += rid is not None
    return n


# ------------------------------------------------------------------ halo rings
def ring_crown(P, c, R, n, w, ext, cols, ok, half=False, name='crown'):
    n_ok = 0
    for i in range(n):
        a = (math.pi + math.pi * (i + 0.5) / n) if half else 2 * math.pi * (i + 0.5) / n
        base = (c[0] + (R - 2) * math.cos(a), c[1] + (R - 2) * math.sin(a))
        tip = (c[0] + (R + ext) * math.cos(a), c[1] + (R + ext) * math.sin(a))
        poly, mid = leaf_shape(base, tip, w, 0.0)
        rid = paint(P, poly, cols[i % len(cols)], ok, name, 0.2)
        if rid:
            stroke_in(P, mid[3:-3], [rid]); n_ok += 1
    return n_ok


def ring_segments(P, c, r_in, r_out, n, cols, ok, phase=0.0):
    k = 0
    for i in range(n):
        a0 = phase + 2 * math.pi * i / n; a1 = phase + 2 * math.pi * (i + 1) / n
        th = np.linspace(a0, a1, 12)
        outer = np.stack([c[0] + r_out * np.cos(th), c[1] + r_out * np.sin(th)], 1)
        inner = np.stack([c[0] + r_in * np.cos(th[::-1]), c[1] + r_in * np.sin(th[::-1])], 1)
        k += paint(P, np.vstack([outer, inner]), cols[i % len(cols)], ok, 'seg', 0.5) is not None
    return k


def ring_scallops(P, c, R, n, rad, cols, ok):
    k = 0
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        cc = (c[0] + R * math.cos(a), c[1] + R * math.sin(a))
        k += paint(P, ellipse_pts(cc, rad, rad, 0, 28), cols[i % len(cols)], ok, 'scallop', 0.35) is not None
    return k


def inward_petals(P, c, r_tip, r_base, n, w, colour, ok, avoid=None, phase=0.0):
    k = 0
    for i in range(n):
        a = phase + 2 * math.pi * (i + 0.5) / n
        base = (c[0] + r_base * math.cos(a), c[1] + r_base * math.sin(a))
        tip = (c[0] + r_tip * math.cos(a), c[1] + r_tip * math.sin(a))
        poly, mid = leaf_shape(base, tip, w, 0.0)
        if avoid is not None:
            r = P._poly_mask(poly)
            if r is None: continue
            y0, y1, x0, x1, m = r
            if (m & avoid[y0:y1, x0:x1]).any():
                continue
        k += paint(P, poly, colour, ok, 'petal_in', 0.3) is not None
    return k


# ------------------------------------------------------------------ secondary figures
ANTELOPE = np.array([(0.0,6.4),(1.0,4.9),(2.7,4.0),(3.0,1.2),(3.8,-0.8),(4.6,2.6),(5.5,3.4),(6.2,0.6),(7.0,-1.2),(7.4,3.2),(8.6,5.8),(11,8.0),(19,7.6),(27,7.2),
 (30.8,10.8),(28.6,11.2),(28.0,15),(27.0,19.5),(27.9,28),(24.9,28),(24.8,20),(23.6,17),(22.0,14),(18,13.2),(13.6,14.2),(13.6,20),(13.4,28),(10.4,28),(10.6,20.5),(9.6,14.5),
 (8.3,11),(5.6,8.2),(3.2,7.0)], float)
BIRD = np.array([(0,12),(3,9),(7,8),(12,6),(17,3),(24,1),(29,2),(25,5),(23,9),(26,16),(22,17),(21,13),(16,15),(14,22),(16,27),(12,27),(10,23),(8,17),(5,15),(1,14)], float)
LEAFSPRIG = None


def chaikin(P_, it=1):
    P_ = np.asarray(P_, float)
    for _ in range(it):
        Q = []
        for i in range(len(P_)):
            a, b = P_[i], P_[(i + 1) % len(P_)]
            Q += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
        P_ = np.array(Q)
    return P_


def figure_poly(kind, x, ground_y, h, mirror=False, pose=0):
    """a small secondary silhouette. kind: 'hoof' or 'bird'. pose 1 = head lowered (hoof)."""
    if kind == 'hoof':
        A = ANTELOPE.copy()
        if pose == 1:    # lower the head: rotate head points (first 11 + last 3) about the neck base
            nb = np.array([11.0, 8.0]); ang = math.radians(48)
            R = np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]])
            idx = list(range(0, 11)) + [30, 31, 32]
            A[idx] = (A[idx] - nb) @ R.T + nb
            A[:, 1] += 0.0
        top = A[:, 1].min(); bot = A[:, 1].max()
        A[:, 1] -= bot; hh = bot - top
        A = A * (h / hh)
        A[:, 0] -= A[:, 0].mean()
    else:
        A = BIRD.copy()
        top = A[:, 1].min(); bot = A[:, 1].max()
        A[:, 1] -= bot; A = A * (h / (bot - top)); A[:, 0] -= A[:, 0].mean()
    if mirror:
        A[:, 0] = -A[:, 0]
    return chaikin(A + np.array([x, ground_y]), 1)


# ------------------------------------------------------------------ base bands (bottom of the field)
def ground(P, y, C, ok_ids, amp=2.2, period=58.0):
    """ground below y: a gently waving top edge with a lighter lip, so a flat strip never reads as an empty block."""
    xs = np.linspace(0, 300, 400)
    top = y + amp * np.sin(2 * math.pi * xs / period)
    lip = np.vstack([np.stack([xs, top - 3.2], 1), np.stack([xs, top + 0.0], 1)[::-1]])
    paintb(P, lip, C['leaf_b'], ok_ids, 'ground_lip', 1.0)
    paintb(P, np.vstack([np.stack([xs, top], 1), [[300, 300], [0, 300]]]), C['near'], ok_ids, 'ground', 1.0)


def base_band(P, kind, y0, y1, C, ok_ids, rng, x0=20, x1=280):
    """habitat band across the bottom of the field. kind: water, waves, peaks, grass, acacia, scallop, flowers, drift, moss, plain."""
    xs = np.linspace(0, 300, 500)
    n = 0
    if kind in ('water', 'waves'):
        top = y1 - 9 + 2.2 * np.sin(2 * math.pi * xs / 46.0)
        rail = np.vstack([np.stack([xs, top - 2.6], 1), np.stack([xs, top], 1)[::-1]])
        paintb(P, rail, C['gold'], ok_ids, 'water_rail', 1.0)
        paintb(P, np.vstack([np.stack([xs, top], 1), [[300, 300], [0, 300]]]), C['water'], ok_ids, 'water', 1.0)
        if kind == 'waves':      # second ripple line = scalloped swell
            for j, yy in enumerate((y1 + 2, y1 + 10)):
                t2 = yy + 2.2 * np.sin(2 * math.pi * xs / 34.0 + j)
                paintb(P, np.vstack([np.stack([xs, t2], 1), [[300, 300], [0, 300]]]), C['water2'] if j == 0 else C['water'], ok_ids, 'wave', 1.0)
    elif kind == 'peaks':
        pts = [(0, y1)]
        x = -10.0
        k = 0
        while x < 310:
            h = rng.uniform(10, 22) * (1.0 + 0.3 * math.cos(x / 60.0))
            w = rng.uniform(22, 34)
            pts += [(x + w / 2, y1 - h), (x + w, y1 - h * 0.35 if k % 2 else y1 - h * 0.1)]
            x += w; k += 1
        pts += [(300, y1), (300, 300), (0, 300)]
        paintb(P, np.array(pts), C['far'], ok_ids, 'range', 1.0)
        pts2 = [(0, y1 + 6)]
        x = -20.0
        while x < 320:
            h = rng.uniform(5, 11); w = rng.uniform(26, 40)
            pts2 += [(x + w / 2, y1 + 5 - h), (x + w, y1 + 6 - h * 0.2)]; x += w
        pts2 += [(300, 300), (0, 300)]
        paintb(P, np.array(pts2), C['near'], ok_ids, 'range_near', 1.0)
    elif kind == 'grass':
        ground(P, y1 + 3, C, ok_ids)
        x = 16.0; k = 0
        while x < 290:
            L = 15 + 12 * (0.5 + 0.5 * math.sin(x / 13.0 + 1.3 * math.sin(x / 31.0)))
            lean = 3.0 * math.sin(x / 9.0)
            leaf(P, (x, y1 + 5), (x + lean, y1 + 5 - L), 5.6, C['leaf_a'] if k % 2 else C['leaf_b'], ok_ids, True, 0.12 * (1 if k % 2 else -1), 'blade', 0.6)
            x += 10.5 + rng.uniform(-1, 1); k += 1
    elif kind == 'acacia':
        ground(P, y1 - 1, C, ok_ids)
        for x in np.linspace(34, 266, 5):
            hh = rng.uniform(22, 30)
            paintb(P, band_poly(np.array([(x, y1), (x + rng.uniform(-2, 2), y1 - hh * 0.55), (x + rng.uniform(-3, 3), y1 - hh)]), 3.0), C['brown'], ok_ids, 'trunk', 0.6)
            cc = (x + 2, y1 - hh - 1.5)
            paintb(P, ellipse_pts(cc, hh * 0.62, hh * 0.20, 0, 40), C['leaf_a'], ok_ids, 'canopy', 0.5)
            paintb(P, ellipse_pts((cc[0] + hh * 0.1, cc[1] - 3.2), hh * 0.38, hh * 0.1, 0, 30), C['leaf_b'], list(ok_ids) + [P.lab[int(cc[1] * K), int(cc[0] * K)]], 'canopy2', 0.9)
    elif kind in ('scallop', 'drift'):
        ground(P, y1 - 4, C, ok_ids, amp=0.0)
        r = 9.0
        for k, x in enumerate(np.arange(8, 300, r * 1.7)):
            paintb(P, ellipse_pts((x, y1 - 4), r, r * 0.8, 0, 28), C['tint'] if k % 2 else C['leaf_b'], ok_ids, 'cloud', 0.6)
    elif kind == 'flowers':
        ground(P, y1 - 2, C, ok_ids)
        for k, x in enumerate(np.arange(22, 290, 28)):
            h = 16 + 7 * math.sin(k * 1.7)
            paintb(P, band_poly(np.array([(x, y1 + 2), (x + 2 * math.sin(k), y1 - h * 0.5), (x, y1 - h)]), 2.2), C['leaf_a'], ok_ids, 'stem', 0.6)
            flower5(P, (x, y1 - h - 4), 8.0, [C['bloom']], ok_ids, rot=k * 0.5, centre=C['bloom_c'])
            leaf(P, (x, y1 - h * 0.35), (x + 11 * (1 if k % 2 else -1), y1 - h * 0.7), 5.0, C['leaf_b'], ok_ids, False, 0.1)
    elif kind == 'moss':
        lp = catmull([(14, y1 - 3), (70, y1 - 7), (130, y1 - 2), (190, y1 - 8), (250, y1 - 3), (286, y1 - 6)], 24)
        paintb(P, band_poly(lp, 16), C['brown'], ok_ids, 'log', 1.0)
        lpr = resample(lp, 0.5); T_, N_ = normals(smooth_path(lpr, 3))
        up = N_ * (-1 if np.mean(N_[:, 1]) > 0 else 1)
        s_ = np.r_[0, np.cumsum(np.hypot(*np.diff(lpr, axis=0).T))]
        paintb(P, np.vstack([lpr + up * (8 + 3 + 2.4 * np.abs(np.sin(np.pi * s_ / 11.0)))[:, None], (lpr + up * 5.5)[::-1]]), C['tint'], ok_ids, 'moss', 0.8)
    else:   # plain
        ground(P, y1 - 2, C, ok_ids)


# habitat -> motif plan
MOTIF = {
    'forest':   dict(border='lens', fan='lens', base='moss', sprig='lens'),
    'wetland':  dict(border='blade', fan='blade', base='water', sprig='blade'),
    'river':    dict(border='lens', fan='blade', base='waves', sprig='blade'),
    'mountain': dict(border='fir', fan='fir', base='peaks', sprig='fir'),
    'prairie':  dict(border='blade', fan='blade', base='grass', sprig='blade'),
    'savanna':  dict(border='pinnate', fan='pinnate', base='acacia', sprig='pinnate'),
    'garden':   dict(border='flower', fan='lens', base='flowers', sprig='flower'),
    'sky':      dict(border='scroll', fan='lens', base='scallop', sprig='scroll'),
    'snow':     dict(border='fir', fan='fir', base='drift', sprig='fir'),
    'none':     dict(border='lens', fan='lens', base='plain', sprig='lens'),
}
# family -> halo ring style (variation by subject, not by picture)
RING = {'felid': 'segments', 'canid': 'segments', 'ursid': 'scallops', 'ungulate': 'scallops', 'rodent': 'sun', 'owl': 'crown_half',
        'raptor': 'crown_half', 'wader': 'crown_half', 'songbird': 'sun', 'flower': 'sun', 'leaf': 'segments', 'tree': 'scallops',
        'branch': 'sun', 'landscape': 'sun'}
