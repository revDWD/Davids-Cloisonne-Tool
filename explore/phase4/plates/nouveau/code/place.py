"""Frame family rule and the placement search (halo, subject size and position), on a 1 mm raster.
Everything here is a rule or a scored search; nothing is keyed to a picture."""
import math
import numpy as np, cv2
from nv import *

CS = 300       # coarse raster: 1 mm per px
RING_W, BAND_W = 3.5, 5.5
OPEN_INSET = RING_W + BAND_W
FRAMES = dict(arch=arch_poly, lancet=lancet_poly, circle=circle_poly, oval=wide_oval_poly, rrect=rrect_poly)


def frame_poly(kind, inset):
    return FRAMES[kind](inset)


def cmask(pts, size=CS):
    P = np.round(np.asarray(pts, float) * 16).astype(np.int32)
    m = np.zeros((size, size), np.uint8)
    cv2.fillPoly(m, [P], 1, lineType=cv2.LINE_8, shift=4)
    return m > 0


def choose_frame(kind, family, aspect, img_aspect=None, frieze=False):
    """frame family from the subject's shape. aspect = height / width of the subject box.
    Returns (frame, why)."""
    if kind == 'landscape':
        a = img_aspect or 0.7
        if a >= 1.1:
            return 'arch', f'landscape picture is tall (h/w {a:.2f}): arched window'
        if a <= 0.9:
            return 'rrect', f'landscape picture is wide (h/w {a:.2f}): rounded-rectangle window'
        return 'arch', f'landscape picture is squarish (h/w {a:.2f}): arched window'
    if aspect >= 1.2:
        if kind == 'plant' or aspect >= 1.7:
            return 'lancet', f'tall subject (h/w {aspect:.2f}): pointed arch'
        return 'arch', f'tall subject (h/w {aspect:.2f}): round arch'
    if frieze and aspect <= 1.2:
        # a frieze needs a flat base to stand on: wide or round subjects with secondary figures get a flat-bottomed frame
        return ('rrect', f'wide subject with a frieze (h/w {aspect:.2f}): rounded rectangle, flat base') if aspect <= 0.82 else \
            ('arch', f'round subject with a frieze (h/w {aspect:.2f}): arch, flat base')
    if aspect > 0.82:
        if kind == 'plant':
            return 'arch', f'compact plant (h/w {aspect:.2f}): round arch'
        return 'circle', f'round subject (h/w {aspect:.2f}): circle'
    if aspect > 0.5:
        return 'oval', f'wide subject (h/w {aspect:.2f}): wide oval'
    return 'rrect', f'very wide subject (h/w {aspect:.2f}): rounded rectangle'


def ring_ext(style, R):
    return dict(sun=min(29.0, 0.38 * R), crown_half=min(27.0, 0.33 * R), segments=12.0, scallops=9.0)[style]


def ell_pts(c, a, b, n=120):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return np.stack([c[0] + a * np.cos(t), c[1] + b * np.sin(t)], 1)


def search(geom, frame, ring_style, mode_hint=None, kind='animal', y_limit=None):
    """geom: dict(pts Nx2 drawing mm (silhouette / union outline, dense), head (x,y), head_r, area_pts (list of polygons
    for area), want_head: bool). Returns best candidate dict and the number tried.
    Candidates: halo mode 'whole' (ellipse round the whole subject) or 'head' (disc round the head)."""
    O = cmask(frame_poly(frame, OPEN_INSET))
    if y_limit is not None:
        O[int(y_limit):, :] = False       # a frieze band occupies the bottom: subject and halo stay above it
    Oe = cv2.erode(O.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    dout = cv2.distanceTransform(O.astype(np.uint8), cv2.DIST_L2, 5)
    ys, xs = np.nonzero(O)
    ox0, ox1, oy0, oy1 = xs.min(), xs.max(), ys.min(), ys.max()
    Ow, Oh = ox1 - ox0, oy1 - oy0
    ocx, ocy = (ox0 + ox1) / 2, (oy0 + oy1) / 2
    pts = geom['pts']
    bx0, by0 = pts.min(0); bx1, by1 = pts.max(0)
    bw, bh = bx1 - bx0, by1 - by0
    bc = np.array([(bx0 + bx1) / 2, (by0 + by1) / 2])
    polys = geom['polys']
    Oarea = O.sum()
    best, tried = None, 0
    bym = {}

    def place_mask(s, c):
        m = np.zeros((CS, CS), np.uint8)
        for p in polys:
            Q = np.round(((p - bc) * s + c) * 16).astype(np.int32)
            cv2.fillPoly(m, [Q], 1, lineType=cv2.LINE_8, shift=4)
        return m > 0

    def ring_room(c, a, b, upper_only):
        P_ = ell_pts(c, a, b, 90)
        if upper_only:
            P_ = P_[P_[:, 1] <= c[1] + 0.2 * b]
        ix = np.clip(P_[:, 0].round().astype(int), 0, CS - 1); iy = np.clip(P_[:, 1].round().astype(int), 0, CS - 1)
        return float(dout[iy, ix].min())

    def finish(mode, s, c, halo_c, a, b, M):
        Mi = M.sum()
        if Mi == 0 or (M & ~Oe).sum() > 0.002 * Mi:          # nothing important cut: subject inside the opening
            return None
        yy, xx = np.mgrid[0:CS, 0:CS]
        H = (((xx - halo_c[0]) / a) ** 2 + ((yy - halo_c[1]) / b) ** 2) <= 1.0
        ext_w = ring_ext(ring_style, 0.5 * (a + b))
        room = ring_room(halo_c, a + 5.5, b + 5.5, ring_style == 'crown_half') - 3.0   # 5.5 = gold ring + gap
        if room < 0:
            return None
        ext_ok = min(1.0, max(room, 0.0) / ext_w) if ext_w > 0 else 1.0
        fill = float((M & H).sum()) / max(H.sum(), 1)
        inside = float((M & H).sum()) / Mi
        long_frac = max((M.any(0).sum()) / Ow, (M.any(1).sum()) / Oh)
        area_frac = Mi / Oarea
        # empty space left in the opening: biggest inscribed circle outside halo ring, subject
        occ = M | cv2.dilate(H.astype(np.uint8), np.ones((int(2 * (ext_w * min(ext_ok, 1) + 6) + 1),) * 2, np.uint8)) > 0
        free = O & ~occ
        emp = float(cv2.distanceTransform(free.astype(np.uint8), cv2.DIST_L2, 5).max()) if free.any() else 0.0
        ys_, xs_ = np.nonzero(M)
        cx_m = xs_.mean()
        terms = dict(size=min(1.0, area_frac / 0.20), long=min(1.0, long_frac / 0.78), ext=ext_ok,
                     empty=1.0 - float(np.clip((emp - 32) / 30, 0, 1)), balance=1.0 - min(1.0, abs(cx_m - 150) / 60),
                     halo_y=1.0 - min(1.0, abs(halo_c[1] - (ocy if mode == 'whole' else ocy - 40)) / 45))
        if mode == 'whole':
            terms['fill'] = float(np.clip(1 - abs(fill - 0.42) / 0.28, 0, 1))
            terms['inside'] = float(np.clip((inside - 0.85) / 0.15, 0, 1))
            sc = 1.6 * terms['size'] + 0.8 * terms['long'] + 1.2 * terms['fill'] + 0.9 * terms['ext'] + 0.7 * terms['empty'] + 0.5 * terms['balance'] + 0.4 * terms['halo_y'] + 1.0 * terms['inside']
        else:
            head_in = 1.0     # by construction the head circle lies inside the disc
            hfill = float((M & H).sum()) / max(H.sum(), 1)
            terms['fill'] = float(np.clip(1 - abs(hfill - 0.5) / 0.3, 0, 1))
            terms['inside'] = 1.0
            sc = 1.6 * terms['size'] + 0.8 * terms['long'] + 1.0 * terms['fill'] + 0.9 * terms['ext'] + 0.7 * terms['empty'] + 0.5 * terms['balance'] + 0.4 * terms['halo_y'] + 0.2
        return dict(mode=mode, score=float(sc), terms={k: round(float(v), 3) for k, v in terms.items()}, s=float(s), c=[float(c[0]), float(c[1])],
                    halo_c=[float(halo_c[0]), float(halo_c[1])], a=float(a), b=float(b), fill=round(fill, 3), inside=round(inside, 3),
                    empty_r=round(emp, 1), ext=round(ext_w * ext_ok, 1), area_frac=round(area_frac, 3), bc=[float(bc[0]), float(bc[1])])

    # ---- whole-subject halo: ellipse round the subject
    base = min(Ow / bw, Oh / bh)
    for frac in np.linspace(0.40, 1.0, 13):
        s = frac * base
        for dy in (-14, -7, 0, 7, 14):
            for dx in (-10, 0, 10):
                c = np.array([ocx + dx, ocy + dy])
                if kind == 'plant':      # plants grow from the bottom of the opening: anchor the foot, not the centre
                    c = np.array([ocx + dx, oy1 - 30 - bh * s / 2 + dy * 0.4])
                M = place_mask(s, c)
                P0 = (pts - bc) * s + c
                hpp = (np.asarray(geom['head'], float) - bc) * s + c
                for r_ in (0.7, 0.85, 1.0, 1.2, 1.45):
                    for mg in (5.0, 9.0):
                        for q in (1.0, 0.92):
                            # smallest ellipse of ratio r_ centred on the subject box that holds q of the outline points
                            # (q < 1 lets thin extremities, a beak or a tail tip, break the halo)
                            d = P0 - c
                            dd = d[:, 0] ** 2 + (d[:, 1] / r_) ** 2
                            a = math.sqrt(np.max(dd) if q >= 1 else np.quantile(dd, q)) + mg
                            b = a * r_
                            if ((hpp[0] - c[0]) / a) ** 2 + ((hpp[1] - c[1]) / b) ** 2 > 0.8:
                                continue         # the head must sit inside the halo
                            tried += 1
                            res = finish('whole', s, c, c, a, b, M)
                            if res and res['score'] > bym.get('whole', {'score': -1})['score']:
                                res['q'] = q
                                bym['whole'] = res
    # ---- head halo: disc round the head, body larger
    hp, hr = np.asarray(geom['head'], float), geom['head_r']
    if geom.get('allow_head', True):
        for R in (34, 40, 46, 52, 58, 64):
            s = (R - 6.0) / max(hr, 1e-3)
            for hx in (-40, -20, 0, 20, 40):
                for hy in (100, 112, 124, 136, 148):
                    halo_c = np.array([150.0 + hx, float(hy)])
                    c = halo_c - (hp - bc) * s
                    M = place_mask(s, c)
                    tried += 1
                    res = finish('head', s, c, halo_c, R, R, M)
                    if res and res['score'] > bym.get('head', {'score': -1})['score']:
                        bym['head'] = res
    best = max(bym.values(), key=lambda r: r['score']) if bym else None
    if best is not None:
        best['alternatives'] = {k: dict(score=round(v['score'], 2), terms=v['terms'], fill=v['fill']) for k, v in bym.items()}
    return best, tried, dict(opening=[int(ox0), int(oy0), int(ox1), int(oy1)], opening_area=int(Oarea))
