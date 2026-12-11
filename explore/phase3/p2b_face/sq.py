"""squirrel: profile/three-quarter rodent face template fitted to maker anchors."""
from common import *

ANCH = dict(eye=(998, 702), nose=(944, 751), ear_near=(1010, 617), ear_far=(942, 618), chest_top=(1012, 762), chest_bot=(1095, 845))
# 'ear' flames: tuft added to the ear tip (mask edit, so the silhouette carries it)
def flame_poly(tip, axis, h, w, curl=0.12, grow=0.38):
    ax = unit(np.asarray(axis, float)); nx = np.array([-ax[1], ax[0]])
    P = lambda s, t: np.asarray(tip, float) + ax * (s * h) + nx * (t * w)
    # s measured from the existing tip (0) outwards; the polygon starts well inside the ear
    L = [(-0.9, -0.5), (-0.55, -0.55), (-0.2, -0.42), (0.35 * grow, -0.2 - 0.0), (grow, curl * 2.2),  # left edge up to the tuft tip
         (0.3 * grow, 0.18), (-0.2, 0.46), (-0.55, 0.56), (-0.9, 0.5)]
    return np.array([P(s, t) for s, t in L])

def edit_mask(mask, ears=True):
    m = mask.copy().astype(np.uint8); E = np.array(ANCH['eye'], float)
    if ears:
        for key, h, w in (('ear_near', 42, 38), ('ear_far', 40, 36)):
            T = np.array(ANCH[key], float); ax = unit(0.5 * unit(T - E) + 0.5 * np.array([0, -1.0]))
            cv2.fillPoly(m, [np.round(flame_poly(T, ax, h, w)).astype(np.int32)], 1)
    return m

def frame():
    E = np.array(ANCH['eye'], float); N = np.array(ANCH['nose'], float); a = N - E
    return Frame(E, a, np.array([-a[1], a[0]]))

def build(style, mask, S, mm, sil):
    F = frame(); L = np.linalg.norm(F.a); E = F.o; D = dist_in(mask); out = []
    sty = dict(minimalist=0, japanese=1, nouveau=2)[style]
    wk = 0.0035 * S
    # ---- eye: dark cell + highlight cell (+ eye ring)
    r = 0.15 * L
    out.append(curve('eye', circle_bz(E, r), True, 'eye'))
    hl = E + np.array([0.05, -0.05]) * L
    out.append(curve('highlight', circle_bz(hl, max(0.06 * L, 2.0 / mm)), True, 'pale'))
    if sty >= 1:
        out.append(curve('eye_ring', circle_bz(E, r + 0.13 * L), True, 'pale'))
        # brow: tapered stroke above the eye, flicking back
        pts = F.pts([(0.3, 0.42), (0.05, 0.47), (-0.22, 0.38), (-0.42, 0.2)])
        out.append(curve('brow', hermite(pts), False))
    # ---- nose: rounded cell at the muzzle tip
    nc = F(0.93, -0.03); ang = math.atan2(F.a[1], F.a[0])
    out.append(curve('nose', hermite(ellipse_pts(nc, 0.13 * L, 0.10 * L, ang, 10), closed=True), True, 'dark'))
    # ---- mouth / cheek lines
    mouth = F.pts([(0.86, -0.2), (0.62, -0.33), (0.4, -0.38), (0.22, -0.34)] + ([(0.1, -0.22)] if sty else []) + ([(0.05, -0.1), (0.14, -0.03), (0.24, -0.08)] if sty == 2 else []))
    out.append(curve('mouth', hermite(mouth), False))
    if sty >= 1:
        ck = F.pts([(-0.95, 0.3), (-1.0, -0.3), (-0.55, -0.85), (-0.05, -1.0)])
        out.append(curve('cheek', hermite(ck), False))
    if sty == 2:  # double cheek line
        ck2 = F.pts([(-1.12, 0.2), (-1.2, -0.45), (-0.7, -1.05), (-0.1, -1.2)])
        out.append(curve('cheek2', hermite(ck2), False))
    # ---- ears: inner flame line (offset of the outline, closed toward the head)
    E0 = E
    for key in (('ear_near', 'ear_far') if sty == 1 else ()):
        T = np.array(ANCH[key], float); ax = unit(0.5 * unit(T - E) + 0.5 * np.array([0, -1.0]))
        tip2 = T + ax * 0.38 * 42   # tuft tip
        seg = inner_ear(mask, tip2, tip2 - ax * 60, depth_px=(0.075 + 0.015 * sty) * S * 0.6 + 4, reach=1.05 * 40)
        if seg is not None and len(seg) > 8:
            seg = dl.gauss_open(seg, 1.5); seg = dl.resample_open(seg, 2.0)
            # close with a gentle chord toward the head
            a_, b_ = seg[0], seg[-1]; mid = 0.5 * (a_ + b_) - ax * 5
            poly = np.vstack([seg, mid[None]]);
            bz = closed_fit(poly, 0.9)
            out.append(curve('ear_inner', bz, True, 'mid'))
    # ---- chest / belly white cell: open arc from the throat to the leg, closed by the silhouette
    q = sil['q']; a0 = snap(ANCH['chest_top'], q); a1 = snap(ANCH['chest_bot'], q)
    mid = 0.5 * (a0 + a1); dirn = unit(a1 - a0); nrm = np.array([-dirn[1], dirn[0]])
    # bulge toward the back (away from the head): choose side with larger x
    if nrm[0] < 0: nrm = -nrm
    bul = 0.22 * np.linalg.norm(a1 - a0)
    pts = [a0, a0 + dirn * 0.25 * np.linalg.norm(a1 - a0) + nrm * 0.55 * bul, mid + nrm * bul, a0 + dirn * 0.8 * np.linalg.norm(a1 - a0) + nrm * 0.5 * bul, a1]
    if sty == 2:  # scalloped edge: 2 waves
        pts = [a0, a0 + dirn * 0.22 * np.linalg.norm(a1 - a0) + nrm * 0.9 * bul, a0 + dirn * 0.4 * np.linalg.norm(a1 - a0) + nrm * 0.25 * bul, a0 + dirn * 0.6 * np.linalg.norm(a1 - a0) + nrm * 1.0 * bul, a0 + dirn * 0.8 * np.linalg.norm(a1 - a0) + nrm * 0.35 * bul, a1]
    out.append(curve('chest', hermite(pts), False))
    # keep everything inside the silhouette
    res = []
    for c in out:
        if c['kind'] in ('chest',): res.append(c); continue
        P = samp(c['bz'], 16)
        if inside_frac(P, mask) < 0.97 and c['kind'] not in ('ear_inner',):
            if c['closed']:
                P2 = pull_inside(P, D, 3.0); res.append(curve(c['kind'], closed_fit(P2, 0.4), True, c['fill'])); continue
            P = trim_to_mask(P, D, 2.0)
            if len(P) < 6: continue
            c = curve(c['kind'], open_fit(P, 0.6), False)
        res.append(c)
    return res

if __name__ == '__main__':
    import faces_run
