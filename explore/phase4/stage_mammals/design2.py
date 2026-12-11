import sys; sys.path.insert(0, "/tmp/claude-0/s/847422254891/scratchpad/dct/phase4/stage_mammals")
from design import *
from common import structural

EYE_W = dict(canid=0.30, felid=0.32, ungulate=0.17, ursid=0.13, rodent=0.28)
NOSE_R = dict(canid=(0.14, 0.11), felid=(0.12, 0.09), ungulate=(0.10, 0.07), ursid=(0.16, 0.12), rodent=(0.09, 0.07))
FAMBUDGET = dict(minimalist=1, japanese=3, nouveau=4)

def inside_ok(P, mask, f=0.97): return inside_frac(P, mask) >= f

def fit_in_mask(cc, mask, D):
    """keep designed lines inside the silhouette: pull closed shapes in, trim open lines (phase 3 rule)"""
    P = samp(cc['bz'], 14)
    if inside_frac(P, mask) >= 0.97: return cc
    if cc['closed']: return curve(cc['kind'], closed_fit(pull_inside(P, D, 2.0), 0.3, 1.0), True, cc['fill'])
    Pt = trim_to_mask(P, D, 2.0)
    return curve(cc['kind'], open_fit(Pt, 0.4, 1.0), False) if len(Pt) > 6 else None

def eye_curves(c, ang_vec, halfw, style, fam, flip=1):
    """eye at centre c, axis ang_vec (unit, along s), halfw in px"""
    a = unit(ang_vec); b = np.array([a[1], -a[0]]); si = SI[style]
    out = []
    iris_r = 0.55 * halfw if fam in ('ursid',) else 0.62 * halfw
    if style == 'minimalist' or fam == 'ursid' and style != 'nouveau':
        out.append(curve('eye', circle_bz(c, halfw * 0.6, 10), True, 'eye'))
    else:
        pts = [c - a * halfw, c + b * 0.55 * halfw, c + a * halfw, c - b * 0.5 * halfw]
        pts = [c + a * x + b * y for x, y in [(-1, -0.0), (-0.2, 0.55), (1.0, 0.1 + 0.1 * si), (0.1, -0.5)]]
        pts = [c + (p - c) * halfw if False else p for p in pts]
        pts = [c + a * halfw * x + b * halfw * y for x, y in [(-1, 0), (-0.25, 0.62), (1.0, 0.08), (0.05, -0.55)]]
        out.append(curve('eye', hermite(pts, closed=True, corners=[0, 2]), True, 'light'))
        out.append(curve('iris', circle_bz(c + a * 0.05 * halfw, iris_r, 10), True, 'eye'))
        if style == 'nouveau':
            out.append(curve('eyeliner', hermite([c + a * halfw * x + b * halfw * y for x, y in [(-1.15, 0.0), (-1.5, 0.25), (-2.1, 0.7)]]), False))
        if style != 'minimalist':
            out.append(curve('brow', hermite([c + a * halfw * x + b * halfw * y for x, y in [(-0.9, 1.15), (0.1, 1.55), (1.2, 1.25)]]), False))
    return out

def face_profile(style, h, fam, mask, D, S, mm, ck):
    F = pframe(h); L = h.L; a = h.N - h.E; out = []
    hw = max(EYE_W[fam] * L, 2.8 / mm); hw = min(hw, 0.5 * L)
    out += eye_curves(h.E, unit(a), hw, style, fam)
    nrx, nry = NOSE_R[fam]; nrx = max(nrx * L, 1.8 / mm); nry = max(nry * L, 1.6 / mm)
    nc = h.N - unit(a) * (0.55 * nrx)
    out.append(curve('nose', hermite(ellipse_pts(nc, nrx, nry, math.atan2(a[1], a[0]), 10), closed=True), True, 'dark'))
    mouth = [(0.88, -0.30), (0.62, -0.38), (0.30, -0.38), (0.0, -0.24)] + ([(-0.2, -0.1)] if style != 'minimalist' else [])
    if fam == 'ursid': mouth = [(0.9, -0.28), (0.6, -0.36), (0.3, -0.34), (0.05, -0.18)]
    out.append(curve('mouth', hermite(F.pts(mouth)), False))
    return out

def face_frontal(style, h, fam, mask, D, S, mm, ck):
    F = fframe(h); out = []; sp = np.linalg.norm(h.E2 - h.E1) * 0.5; L = h.L
    hw = max(0.55 * sp * (0.8 if fam != 'canid' else 1.0), 2.8 / mm)
    ax = unit(h.E2 - h.E1)
    for E in (h.E1, h.E2): out += eye_curves(E, ax, hw, style, fam)
    nrx = max(0.35 * sp * (1.2 if fam == 'ursid' else 1.0), 2.0 / mm); nry = nrx * 0.75
    out.append(curve('nose', hermite(ellipse_pts(h.N, nrx, nry, math.atan2(ax[1], ax[0]), 10), closed=True), True, 'dark'))
    # philtrum and mouth (W)
    pts = F.pts([(1.0, 0), (1.18, 0.0), (1.28, 0.0)]); out.append(curve('philtrum', hermite(pts), False))
    mp = [(1.55, -0.62), (1.38, -0.3), (1.28, 0.0), (1.38, 0.3), (1.55, 0.62)] if style != 'minimalist' else [(1.45, -0.5), (1.28, 0.0), (1.45, 0.5)]
    out.append(curve('mouth', hermite(F.pts(mp)), False))
    if style != 'minimalist':
        # muzzle cell (a designed oval, not traced)
        pts = F.pts([(0.75, 0), (0.95, 0.55), (1.35, 0.7), (1.7, 0.35), (1.75, -0.0), (1.7, -0.35), (1.35, -0.7), (0.95, -0.55)])
        out.append(curve('muzzle', hermite(pts, closed=True), True, 'light'))
    return out

def ear_curves(style, h, fam, mask, S, ck):
    out = []
    tips = [v for k, v in ck.items() if k.startswith('ear_tip')]
    for t in tips:
        d = np.linalg.norm(t - h.E); reach = 0.45 * d
        if fam == 'ursid':
            r_ = min(0.5 * h.L, 0.4 * d); cen = t + unit(h.E - t) * r_ * 1.15
            out.append(curve('ear_inner', circle_bz(cen, 0.55 * r_, 10), True, 'mid')); continue
        seg = inner_ear(mask, t, h.E, 0.16 * reach, reach)
        if seg is None or len(seg) < 8: continue
        if np.ptp(seg[:, 0]) > 1.3 * reach or np.ptp(seg[:, 1]) > 1.3 * reach or min(np.ptp(seg[:, 0]), np.ptp(seg[:, 1])) < 0.12 * reach: continue
        seg = np.vstack([seg, seg[:1]]); 
        try: bz = closed_fit(dl.gauss_closed(dl.resample_closed(seg, 1.0)[0], 3.0), 0.8, 1.5)
        except Exception: continue
        out.append(curve('ear_inner', bz, True, 'mid'))
    return out

def region_curve(binm, sigma, tol=0.8, step=2.0):
    b = cv2.GaussianBlur(binm.astype(np.float32), (0, 0), sigma); b = (b > 0.5).astype(np.uint8)
    cs, _ = cv2.findContours(b, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cs: return None
    c = max(cs, key=len)[:, 0, :].astype(float)
    if len(c) < 14: return None
    return closed_fit(dl.gauss_closed(dl.resample_closed(c, 1.5)[0], 2.0), tol, step)

def tone_cells(style, img, mask, S, mm, avoid):
    """colour cells: lightest and darkest tone classes inside the animal, smoothed into designed shapes."""
    nmax = dict(minimalist=1, japanese=2, nouveau=3)[style]
    lab = cv2.cvtColor(cv2.GaussianBlur(img, (0, 0), 0.012 * S), cv2.COLOR_RGB2LAB).astype(np.float32)
    inner = cv2.erode(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*max(int(0.03*S), 1)+1,)*2))
    ys, xs = np.nonzero(inner)
    if len(xs) < 500: return []
    X = lab[ys, xs, 0:1]
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 0.5)
    _, labels, cen = cv2.kmeans(X.astype(np.float32), 3, None, crit, 3, cv2.KMEANS_PP_CENTERS)
    order = np.argsort(cen[:, 0]); cen = cen[order, 0]
    cls = np.zeros(len(X), int)
    for r, k in enumerate(order): cls[labels[:, 0] == k] = r
    out = []; A = mask.sum()
    for r, name in ((2, 'light'),):
        if abs(cen[r] - cen[1]) < 22: continue
        cm = np.zeros(mask.shape, np.uint8); cm[ys[cls == r], xs[cls == r]] = 1
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*max(int(0.02*S), 1)+1,)*2)
        cm = cv2.morphologyEx(cm, cv2.MORPH_OPEN, k); cm = cv2.morphologyEx(cm, cv2.MORPH_CLOSE, k)
        n, l, st, _ = cv2.connectedComponentsWithStats(cm)
        comps = sorted([(st[i, 4], i) for i in range(1, n) if st[i, 4] > 0.02 * A and st[i, 4] < 0.3 * A], reverse=True)[:nmax]
        for a_, i in comps:
            cc_ = (l == i).astype(np.uint8); hull_ = cv2.convexHull(np.argwhere(cc_ > 0)[:, ::-1].astype(np.int32))
            if cc_.sum() < 0.72 * cv2.contourArea(hull_): continue
            c = region_curve(cc_, [0.03, 0.022, 0.02][SI[style]] * S)
            if c is None: continue
            pc = samp(c, 10)
            if any(np.min(np.linalg.norm(pc - np.asarray(cc), axis=1)) < r_ * 0.8 for cc, r_ in avoid): continue
            out.append(curve('tone_' + name, c, True, name))
    return out[:nmax + 1]

def spot_marks(style, img, mask, S, mm, h, qpoly, seed):
    spots = dl.detect_spots(img, mask, S)
    N = {'minimalist': 14, 'japanese': 34, 'nouveau': 54}[style]
    ys, xs = np.nonzero(mask); bw, bh = xs.max()-xs.min(), ys.max()-ys.min()
    flow = unit(np.array([1.0, 0.0])) if bw >= bh else unit(np.array([0.0, 1.0]))
    rng = np.random.default_rng(seed + SI[style])
    marks = dl.design_marks(img, mask, S, N, h.centre, h.R, mm, qpoly, style, rng, flow, spots)
    rs = [m['r'] for m in marks]; out = []
    if not rs: return []
    for mk in marks:
        if style == 'minimalist': bzs = [dl.mark_blob(mk['c'], mk['r']*0.95, mk['ang'], mk['asp'], rng, 5)]
        elif style == 'japanese':
            bzs = dl.mark_triple(mk['c'], mk['r']*1.15, mk['ang'], mk['asp'], rng) if mk['r'] > 0.8*np.percentile(rs, 40) else [dl.mark_blob(mk['c'], mk['r']*0.8, mk['ang'], mk['asp'], rng, 5)]
        else:
            big = mk['r'] > np.percentile(rs, 55)
            bzs = dl.mark_ring(mk['c'], mk['r']*1.1, mk['ang'], mk['asp'], rng) if big else dl.mark_triple(mk['c'], mk['r']*1.05, mk['ang'], mk['asp'], rng)
            if mk['r'] < 0.6*np.percentile(rs, 60): bzs = [dl.mark_blob(mk['c'], mk['r']*0.8, mk['ang'], mk['asp'], rng, 5)]
        for b in bzs: out.append(curve('mark', b, True, 'dark'))
    return out

def is_spotted(img, mask, S):
    return len(dl.detect_spots(img, mask, S)) >= 15

# ---------------------------------------------------------------- crossing control
def poly(c): return samp(c['bz'], 12)

def seg_cross(A, B):
    """True if polylines A and B properly cross"""
    a0, a1 = A[:-1][:, None, :], A[1:][:, None, :]; b0, b1 = B[:-1][None], B[1:][None]
    def cr(p, q, r): return (q[..., 0]-p[..., 0])*(r[..., 1]-p[..., 1]) - (q[..., 1]-p[..., 1])*(r[..., 0]-p[..., 0])
    d1 = cr(a0, a1, b0); d2 = cr(a0, a1, b1); d3 = cr(b0, b1, a0); d4 = cr(b0, b1, a1)
    return bool(np.any((d1*d2 < 0) & (d3*d4 < 0)))

def trim_band(band_pts, others, S, closed=True):
    """cut the band wherever it comes within 0.012 S of another interior curve; keep runs >= 0.12 S"""
    keep = np.ones(len(band_pts), bool)
    for o in others:
        d = np.min(np.linalg.norm(band_pts[:, None, :] - o[None, ::2, :], axis=2), axis=1); keep &= d > 0.014 * S
    runs = []; n = len(band_pts); i = 0
    idx = np.nonzero(~keep)[0]
    if len(idx) == 0: return [band_pts], True
    st = (idx[0] + 1) % n; bp = np.roll(band_pts, -st, 0); kp = np.roll(keep, -st); i = 0
    while i < n:
        if kp[i]:
            j = i
            while j < n and kp[j]: j += 1
            seg = bp[i:j]
            if np.sum(np.linalg.norm(np.diff(seg, axis=0), axis=1)) > 0.12 * S: runs.append(seg)
            i = j
        else: i += 1
    return runs, False

# ---------------------------------------------------------------- the programme
def design(i, only=None):
    t0 = time.time()
    img, raw, mk, man, ck = load(i)
    fam, label = man['family'], mk['label']; notes = []
    h = Head(ck, fam)
    mask = clean(raw)
    S0 = math.sqrt(mask.sum())
    # ungulate: antlers are designed, so remove what the segmenter caught as thin structure above the head
    # (opening above the eye line; ears protected by capsules from the eye to each ear tip)
    antler_clicks = [k for k in ck if k.startswith('antler_tip')]
    resid = 0
    if fam == 'ungulate':
        ylim = int(h.E[1] + 0.8 * h.L)
        r = int(np.clip(0.1 * h.L, 0.015 * S0, 0.05 * S0))
        top = mask.copy(); top[ylim:] = 0
        near = ((xr0 := np.arange(mask.shape[1])[None, :]) >= h.E[0] - 3.0 * h.L) & (xr0 <= h.E[0] + 3.0 * h.L)
        top = top * near
        ypoll = int(h.E[1] - 1.25 * h.L)
        sp_ = 0.5 * np.linalg.norm(h.E2 - h.E1)
        xr_ = np.arange(mask.shape[1])[None, :]
        top[:max(ypoll, 0)] = 0                         # above the poll: nothing of the animal but antlers
        if h.frontal:                                   # frontal head: nothing wider than the head just above the eyes
            top[(xr_ < h.E[0] - (1.9 * sp_ + 0.3 * h.L)).repeat(mask.shape[0], 0) | (xr_ > h.E[0] + 1.9 * sp_ + 0.3 * h.L).repeat(mask.shape[0], 0)] = 0
        opened = cv2.morphologyEx(top, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*r+1, 2*r+1)))
        prot = np.zeros_like(mask)
        for k_, v_ in ck.items():
            if k_.startswith('ear_tip'): cv2.line(prot, tuple(int(x) for x in h.E), tuple(int(x) for x in v_), 1, max(int(0.5 * np.linalg.norm(v_ - h.E) * 0.35), 3))
        opened = np.maximum(opened, (prot & top).astype(np.uint8))
        res_m = (mask * (np.arange(mask.shape[0])[:, None] < ylim) * near * (1 - opened)).astype(np.uint8)
        resid = int(res_m.sum())
        if resid > 0.003 * mask.sum() or antler_clicks:
            m2 = mask.copy(); reg = (np.arange(mask.shape[0])[:, None] < ylim) & near; m2[reg] = opened[reg]; m2 = clean(m2)
            if m2.sum() > 0.4 * mask.sum(): mask = m2
            else: notes.append('antler removal removed too much; kept raw mask'); res_m[:] = 0
            if not antler_clicks and res_m.sum() > 0.003 * mask.sum():
                n_, l_, st_, _ = cv2.connectedComponentsWithStats(res_m)
                for q_, sgn in enumerate((-1, 1)):
                    sel = np.zeros_like(res_m)
                    for j in range(1, n_):
                        if st_[j, 4] > 0.0006 * mask.sum(): sel |= ((l_ == j) & (np.arange(mask.shape[1])[None, :] * sgn >= h.E[0] * sgn)).astype(np.uint8)
                    yy, xx = np.nonzero(sel)
                    if len(yy) > 0.0015 * mask.sum():
                        k_ = np.argmax(np.hypot(xx - h.E[0], yy - h.E[1])); ck['antler_tip_auto%d' % q_] = np.array([xx[k_], yy[k_]], float)
                antler_clicks = [k for k in ck if k.startswith('antler_tip')]
                if antler_clicks: notes.append('antler tips derived from segmentation residue (extent only), no maker clicks')
    S = math.sqrt(mask.sum()); ys, xs = np.nonzero(mask)
    bw, bh = xs.max()-xs.min(), ys.max()-ys.min(); mm = SPAN_MM / max(bw, bh)
    D = dist_in(mask)
    spotted = fam == 'felid' and is_spotted(img, mask, S)
    res = {}; stats = {}
    for style in (only or STYLES):
        si = SI[style]; ch = dl.CHAR[style]
        sil = dl.design_silhouette(mask, style, S)
        sil_bz = sil['bz']; curves = []
        # antlers merged into the outline (one outline, no crossing wires)
        n_ant = 0
        if antler_clicks:
            cv_ = np.zeros(mask.shape, np.uint8)
            n_ant = design_antlers(cv_, h, ck, S, mm, style, label, mask)
            if n_ant:
                sil_bz, _ = merge_antlers(sil['q'], cv_, S, style)
        curves.append(curve('silhouette', sil_bz, True, None))
        # face
        face = face_frontal(style, h, fam, mask, D, S, mm, ck) if h.frontal else face_profile(style, h, fam, mask, D, S, mm, ck)
        face = [c for c in (fit_in_mask(c, mask, D) for c in face) if c is not None]
        ears = [c for c in ear_curves(style, h, fam, mask, S, ck)]
        avoid = [(h.centre, h.R * 0.9)]
        # structural cuts / echo
        interior = structural(style, mask, S, sil, h.centre, h.R, mm, dict(minimalist=1, japanese=3, nouveau=4), avoid=avoid, use_band=False)
        cells = tone_cells(style, img, mask, S, mm, avoid)
        if fam == 'ursid' and not h.frontal and 'paw_front' in ck:
            pf = ck['paw_front']; xa = int(np.clip(pf[0] - h.face * 0.15 * S, 0, mask.shape[1] - 1))
            col = np.nonzero(mask[:, xa])[0]
            if len(col):
                A = np.array([xa, col.min() + 0.02 * S]); Bp = np.array([pf[0] - h.face * 0.03 * S, pf[1] - 0.28 * S])
                Cc = 0.5 * (A + Bp) + np.array([h.face * 0.10 * S, 0])
                pts_ = np.array([(1-t)**2 * A + 2*(1-t)*t * Cc + t**2 * Bp for t in np.linspace(0, 1, 40)])
                interior.append(curve('shoulder', open_fit(pts_, 0.004 * S, 2.0), False))
        feats = [c for c in face + ears]
        # drop cuts/cells that cross facial features
        fp = [poly(c) for c in feats]
        def crossing(c): 
            pc = poly(c); return any(seg_cross(pc, q) for q in fp)
        interior = [c for c in interior if not crossing(c)]
        cells = [c for c in cells if not crossing(c)]
        # cells must not cross cuts either: keep cells, drop crossing cuts
        cp = [poly(c) for c in cells]
        interior = [c for c in interior if not any(seg_cross(poly(c), q) for q in cp)]
        # cells crossing each other: keep the earlier
        kept = []
        for c in cells:
            if not any(seg_cross(poly(c), poly(k)) for k in kept): kept.append(c)
        cells = kept
        curves += cells + interior + feats
        if spotted:
            marks = spot_marks(style, img, mask, S, mm, h, sil['q'], 3)
            # marks must not touch features, cells or cuts
            others = [poly(c) for c in curves[1:]]
            marks = [m for m in marks if not any(seg_cross(poly(m), q) for q in others) and inside_frac(poly(m), mask) > 0.97]
            curves += marks
        if style == 'nouveau':
            others = [poly(c) for c in curves[1:]]
            for cn in dl.offset_contour(dl.close_mask(mask, ch, S), 0.028 * S, S):
                p, ds = dl.resample_closed(dl.orient_ccw(cn), 0.003 * S); p = dl.gauss_closed(p, 0.03 * S / ds)
                runs, whole = trim_band(p, others, S)
                if whole: curves.append(curve('band', dl.fit_closed(p, np.full(len(p), 0.007 * S), []), True))
                else:
                    for r in runs:
                        try: curves.append(curve('band', dl.fit_open(dl.resample_open(r, 0.004 * S), 0.006 * S), False))
                        except Exception: pass
        res[style] = curves
        stats[style] = dict(n_curves=len(curves), n_beziers=sum(len(c['bz']) for c in curves), antlers=n_ant,
                            kinds={k: sum(1 for c in curves if c['kind'] == k) for k in sorted({c['kind'] for c in curves})})
    return dict(res=res, img=img, mask=mask, S=S, mm=mm, h=h, man=man, mk=mk, stats=stats, notes=notes, secs=time.time()-t0, spotted=spotted, resid=resid)

def write_out(i, d):
    out = f'{ROOT}/subjects/{i}'; os.makedirs(out, exist_ok=True)
    mask = d['mask']; ys, xs = np.nonzero(mask); p = int(0.06 * max(xs.max()-xs.min(), ys.max()-ys.min()))
    H, W = mask.shape
    boxes = []
    for st, cv_ in d['res'].items():
        for c in cv_:
            P_ = samp(c['bz'], 6); boxes.append((P_[:, 0].min(), P_[:, 1].min(), P_[:, 0].max(), P_[:, 1].max()))
    b = np.array(boxes); box = [int(max(b[:, 0].min()-p, 0)), int(max(b[:, 1].min()-p, 0)), int(min(b[:, 2].max()+p, W)), int(min(b[:, 3].max()+p, H))]
    stroke = max(d['S'] * 0.0035, 1.5); sc = 700 / (box[2] - box[0])
    pngs = {}
    fam = d['man']['family']; label = d['mk']['label']
    for st, cv_ in d['res'].items():
        write_svg(f'{out}/{st}.svg', cv_, box, stroke)
        js = [dict(kind=c['kind'], closed=c['closed'], fill=c.get('fill'), beziers=[np.round(bb, 2).tolist() for bb in c['bz']]) for c in cv_]
        json.dump(dict(subject=label, style=st, kind='animal', family=fam, units='source pixels', mm_per_px=d['mm'], curves=js), open(f'{out}/{st}.json', 'w'))
        im = render(cv_, box, 700, stroke * sc / 2 * 1.3); cv2.imwrite(f'{out}/{st}.png', im); pngs[st] = im
    return box, pngs

if __name__ == '__main__':
    for i in (sys.argv[1:] or IDS):
        d = design(i); box, pngs = write_out(i, d); print(i, round(d['secs'], 1), d['stats']['minimalist']['n_curves'], d['stats']['nouveau']['n_curves'], d['notes'], flush=True)
