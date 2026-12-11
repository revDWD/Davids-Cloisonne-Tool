"""fox: canid face template: almond eye, nose, mouth, white ruff cell (from picture colour), dark-backed ear cells, far ear."""
from common import *
ANCH = dict(eye=(266, 287), nose=(306, 291), ear_l=(217, 247), ear_r=(269, 239), far_ear=(303, 266))
FAR = np.array([(281, 266), (300, 263), (306, 266), (298, 278), (285, 284)])

def edit_mask(mask):
    m = mask.copy().astype(np.uint8); cv2.fillPoly(m, [FAR.astype(np.int32)], 1); return m

def region_curve(binm, sigma, tol=0.6, step=1.5):
    b = cv2.GaussianBlur(binm.astype(np.float32), (0, 0), sigma); b = (b > 0.5).astype(np.uint8)
    cs, _ = cv2.findContours(b, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cs: return None
    c = max(cs, key=len)[:, 0, :].astype(float)
    if len(c) < 12: return None
    return closed_fit(dl.gauss_closed(dl.resample_closed(c, 1.0)[0], 2.0), tol, step)

def build(style, mask, img, S, mm, sil):
    sty = dict(minimalist=0, japanese=1, nouveau=2)[style]; out = []
    E = np.array(ANCH['eye'], float); N = np.array(ANCH['nose'], float); a = N - E
    F = Frame(E, a, np.array([a[1], -a[0]])); L = np.linalg.norm(a)
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV).astype(float); sat = hsv[..., 1] / 255; val = hsv[..., 2] / 255
    # white ruff / chest cell
    pale = ((sat < 0.30) & (val > 0.70) & (mask > 0)).astype(np.uint8)
    n, l, st, _ = cv2.connectedComponentsWithStats(pale); k = 1 + np.argmax(st[1:, 4]); pale = (l == k).astype(np.uint8)
    pale[:, :190] = 0
    c = region_curve(pale, [3.2, 2.0, 2.6][sty])
    if c: out.append(curve('ruff', c, True, 'pale'))
    # dark ears (cells): dark pixels in the top region
    dark = ((val < 0.30) & (mask > 0)).astype(np.uint8); dark[285:, :] = 0
    n, l, st, _ = cv2.connectedComponentsWithStats(dark)
    for i in range(1, n):
        if st[i, 4] > 90:
            c = region_curve((l == i).astype(np.uint8), [2.2, 1.4, 1.8][sty], tol=0.5, step=1.0)
            if c: out.append(curve('ear_dark', c, True, 'dark'))
    out.append(curve('ear_far', closed_fit(FAR.astype(float), 0.4), True, 'mid'))
    # eye
    pts = F.pts([(-0.27, -0.05), (0.0, 0.11), (0.28, 0.08 + 0.03 * sty), (0.02, -0.11)])
    out.append(curve('eye', hermite(pts, closed=True, corners=[0, 2]), True, 'mid'))
    out.append(curve('pupil', circle_bz(F(0.02, 0.0), 0.075 * L, 10), True, 'eye'))
    if sty >= 1:
        out.append(curve('eyeliner', hermite(F.pts([(-0.3, -0.03), (-0.6, 0.04), (-0.95, 0.18)])), False))
    if sty == 2:
        out.append(curve('eyeliner2', hermite(F.pts([(0.3, 0.1), (0.5, 0.26), (0.45, 0.48)])), False))
    # nose
    nc = N - unit(a) * 0.1 * L
    out.append(curve('nose', hermite(ellipse_pts(nc, 0.15 * L, 0.12 * L, math.atan2(a[1], a[0]), 10), closed=True), True, 'dark'))
    # mouth line
    m = [(0.88, -0.22), (0.62, -0.30), (0.3, -0.30), (0.0, -0.18)] + ([(-0.15, -0.06)] if sty else [])
    out.append(curve('mouth', hermite(F.pts(m)), False))
    D = dist_in(mask); res = []
    for cc in out:
        P = samp(cc['bz'], 14)
        if inside_frac(P, mask) < 0.97 and cc['kind'] in ('eye', 'pupil', 'nose', 'mouth', 'eyeliner', 'eyeliner2'):
            if cc['closed']: res.append(curve(cc['kind'], closed_fit(pull_inside(P, D, 2.0), 0.3, 1.0), True, cc['fill']))
            else:
                Pt = trim_to_mask(P, D, 2.0)
                if len(Pt) > 6: res.append(curve(cc['kind'], open_fit(Pt, 0.4, 1.0), False))
        else: res.append(cc)
    return res
