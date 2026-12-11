"""heron: closed dagger beak (the open mouth gap is closed), eye, gape line, lore, crest plumes."""
from common import *
ANCH = dict(eye=(212, 57), tip=(53, 108), beak_top=(161, 64), throat=(252, 109))
DAG = np.array([(53, 108), (110, 89), (165, 67), (215, 66), (256, 100), (252, 110), (230, 104), (175, 100), (110, 106)], float)

def plume(p0, p1, p2, w0, n=24):
    t = np.linspace(0, 1, n)[:, None]; c = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t ** 2 * p2
    d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); nr = np.c_[-d[:, 1], d[:, 0]]
    w = (w0 * (1 - t[:, 0]) ** 0.8 + 1.4)[:, None]
    return np.vstack([c + nr * w / 2, (c - nr * w / 2)[::-1]])

def plumes(style):
    sty = dict(minimalist=0, japanese=1, nouveau=2)[style]
    P = [plume(np.array([232., 40.]), np.array([278., 26.]), np.array([326., 46.]), 9)]
    if sty >= 1: P.append(plume(np.array([238., 46.]), np.array([284., 40.]), np.array([322., 64.]), 8))
    if sty == 2: P.append(plume(np.array([244., 52.]), np.array([290., 54.]), np.array([316., 82.]), 7))
    return P

def edit_mask(mask, style):
    m = mask.copy().astype(np.uint8); H, W = m.shape
    reg = np.zeros_like(m); reg[:176, :252] = 1; reg[:110, :] = 0
    reg[110:176, :252] = 1; m[(reg > 0)] = 0
    # re-add anything above y=110 untouched (reg excluded it), then the dagger
    cv2.fillPoly(m, [np.round(DAG).astype(np.int32)], 1)
    for P in plumes(style): cv2.fillPoly(m, [np.round(P).astype(np.int32)], 1)
    return m

def build(style, mask, S, mm, sil):
    sty = dict(minimalist=0, japanese=1, nouveau=2)[style]; out = []; E = np.array(ANCH['eye'], float); D = dist_in(mask)
    if sty == 2: out.append(curve('eye_ring', circle_bz(E, 15.0, 12), True, 'pale'))
    out.append(curve('eye_iris', circle_bz(E, 10.0, 12), True, 'mid'))
    out.append(curve('eye_pupil', circle_bz(E, 5.4, 10), True, 'eye'))
    # gape line along the closed beak
    g = [(236, 93), (190, 89), (140, 89.5), (95, 99), (66, 106.5)]
    out.append(curve('gape', hermite(np.array(g, float)), False))
    if sty >= 1:  # nostril slit
        out.append(curve('nostril', hermite(ellipse_pts((178, 76.5), 11, 3.2, math.atan2(-9, -30) * -1 * 0 + 0.3, 8), closed=True), True, 'dark'))
        out.append(curve('lore', hermite(np.array([(166, 66), (182, 58), (198, 54)], float)), False))
    # crest line (white crown edge)
    cr = [(164, 67), (192, 50), (222, 42)]
    out.append(curve('crest', hermite(np.array(cr, float)), False))
    if sty == 2:
        out.append(curve('eye_sweep', hermite(np.array([(228, 60), (262, 54), (292, 64), (314, 90), (306, 108)], float)), False))
    res = []
    for cc in out:
        P = samp(cc['bz'], 14)
        if inside_frac(P, mask) < 0.97:
            if cc['closed']: res.append(curve(cc['kind'], closed_fit(pull_inside(P, D, 2.0), 0.3, 1.0), True, cc['fill']))
            else:
                Pt = trim_to_mask(P, D, 2.0)
                if len(Pt) > 6: res.append(curve(cc['kind'], open_fit(Pt, 0.4, 1.0), False))
        else: res.append(cc)
    return res
