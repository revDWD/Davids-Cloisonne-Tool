"""ls.py - generic landscape subject stage (phase 4). One programme, rules per label/kind, never per id.
Layers = nested 'painter stack' from depth + position; accents (disc, ribbon, trunks, crest) from maker clicks or by rule."""
import sys, os, json, time, math
sys.path.insert(0, '/tmp/claude-0/s/847422254891/scratchpad/dct/phase3/p2b_face')
sys.path.insert(0, '/tmp/claude-0/s/847422254891/scratchpad/dct/phase3/p2_line')
import numpy as np, cv2
from scipy import ndimage as ndi
import designline as dl
R = '/tmp/claude-0/s/847422254891/scratchpad/dct/phase4'
IDS = "forest_photo river_photo mountain_photo waterfall_photo prairie_photo forest_painting river_painting mountain_painting waterfall_painting prairie_painting ink_landscape woodcut_wave".split()
WORK = 640
# style character: max layers (incl. sky), edge smoothing (rel. width), bezier tolerance (rel. width), accent budget
STY = {'minimalist': dict(maxL=4, sig=0.030, tol=0.016, trunks=2, acc=1),
       'japanese':   dict(maxL=5, sig=0.016, tol=0.009, trunks=4, acc=3),
       'nouveau':    dict(maxL=6, sig=0.010, tol=0.006, trunks=6, acc=9)}

def hexc(bgr): return '#%02x%02x%02x' % (int(bgr[2]), int(bgr[1]), int(bgr[0]))
def line_bz(a, b): a = np.array(a, float); b = np.array(b, float); return [a, a + (b - a) / 3, a + 2 * (b - a) / 3, b]

# ------------------------------------------------------------------ inputs
def load(i):
    src = cv2.imread(f'{R}/testset/{i}/source.png'); H, W = src.shape[:2]
    mk = json.load(open(f'{R}/testset/{i}/maker.json'))
    dep = cv2.imread(f'{R}/scenes/{i}/depth.png', 0).astype(np.float32) / 255
    return src, mk, dep

def edge_fn(S, t, W, H, kern):
    m = (S > t).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kern, kern)))
    any_ = m.any(0); y = np.where(any_, m.argmax(0), H).astype(float)
    return y

def smooth_edge(y, sig_px, H):
    y = ndi.median_filter(y, size=max(3, int(sig_px * 2) | 1), mode='nearest')
    return np.clip(ndi.gaussian_filter1d(y, sig_px, mode='nearest'), 0, H)

# ------------------------------------------------------------------ rule: bands
def kmeans1d(v, K, it=25):
    c = np.quantile(v, (np.arange(K) + 0.5) / K)
    for _ in range(it):
        a = np.abs(v[:, None] - c[None]).argmin(1)
        c = np.array([v[a == k].mean() if (a == k).any() else c[k] for k in range(K)])
    c = np.sort(c); a = np.abs(v[:, None] - c[None]).argmin(1)
    return c, ((v - c[a]) ** 2).sum()

def natural_K(S):
    """smallest K (2..6) whose 1-D clusters of the score explain >= 90 % of its variance"""
    v = S[::3, ::3].ravel(); tot = ((v - v.mean()) ** 2).sum()
    for K in range(2, 7):
        c, sse = kmeans1d(v, K)
        if 1 - sse / tot >= 0.97: return K
    return 6

def thresholds(S, K):
    v = S[::3, ::3].ravel(); c, _ = kmeans1d(v, K); return (c[1:] + c[:-1]) / 2

# ------------------------------------------------------------------ accents
def disc_radius(L, c, lo, hi):
    """radius where the ring-mean luminance changes most steeply"""
    yy, xx = np.indices(L.shape); d = np.hypot(xx - c[0], yy - c[1]); rs = np.arange(max(lo, 2), hi)
    ring = np.array([L[(d >= r) & (d < r + 2)].mean() if ((d >= r) & (d < r + 2)).any() else np.nan for r in rs])
    g = np.gradient(ndi.gaussian_filter1d(np.nan_to_num(ring), 1.5))
    return float(rs[int(np.argmin(g))])

def disc_accent(src, c, kind):
    H, W = src.shape[:2]; m = min(W, H)
    L = cv2.cvtColor(src, cv2.COLOR_BGR2GRAY).astype(np.float32)
    r = disc_radius(L, c, int(0.04 * m), int(0.14 * m))
    bz = dl.fit_closed(np.array([[c[0] + r * math.cos(a), c[1] + r * math.sin(a)] for a in np.linspace(0, 2 * np.pi, 64, endpoint=False)]), np.full(64, 1.0), [])
    return dict(kind=kind, closed=True, fill='accent', bz=bz, why=f'disc at maker click, radius {r:.0f}px from steepest ring-luminance change', centre=list(map(float, c)), r=r)

def ribbon_accent(src, dep, top, base, sty):
    """waterfall: bright, low-saturation corridor pixels between the two clicks -> centre line + width profile -> tapered ribbon"""
    H, W = src.shape[:2]; top = np.array(top, float); base = np.array(base, float)
    L = cv2.cvtColor(src, cv2.COLOR_BGR2GRAY).astype(np.float32); hsv = cv2.cvtColor(src, cv2.COLOR_BGR2HSV)
    ax = base - top; ln = np.linalg.norm(ax); u = ax / ln; nrm = np.array([-u[1], u[0]])
    yy, xx = np.indices((H, W)); P = np.stack([xx, yy], -1).astype(np.float32) - top
    s = P @ u; q = P @ nrm; cor = (s > -0.05 * ln) & (s < 1.08 * ln) & (np.abs(q) < 0.18 * ln)
    Ls = cv2.GaussianBlur(L, (0, 0), 3); thr = np.percentile(Ls[cor], 65)
    m = (Ls > thr) & cor
    m = ndi.binary_opening(m, iterations=2); lab, n = ndi.label(m)
    if n == 0: return None
    # component with most mass near the axis
    best = max(range(1, n + 1), key=lambda k: ((lab == k) & (np.abs(q) < 0.06 * ln)).sum()); m = lab == best
    # stations along the axis
    ss = np.linspace(0.0, 1.0, 9) * ln; cs = []; ws = []
    for sv in ss:
        sel = m & (np.abs(s - sv) < 0.03 * ln)
        if sel.sum() < 5: cs.append(np.nan); ws.append(np.nan); continue
        qq = q[sel]; cs.append(np.median(qq)); ws.append(np.percentile(qq, 92) - np.percentile(qq, 8))
    cs = np.array(cs); ws = np.array(ws); ok = ~np.isnan(cs)
    if ok.sum() < 4: return None
    cs = np.interp(ss, ss[ok], cs[ok]); ws = np.interp(ss, ss[ok], ws[ok])
    cs = ndi.gaussian_filter1d(cs, 1.0, mode='nearest'); ws = ndi.gaussian_filter1d(ws, 1.2, mode='nearest')
    ws = np.clip(ws, 0.015 * ln, 0.22 * ln); ws[0] = min(ws[0], ws[1] * 0.7)
    cen = top + np.outer(ss / ln, ax) + np.outer(cs, nrm)
    Lp = cen - nrm * ws[:, None] / 2; Rp = cen + nrm * ws[:, None] / 2
    pts = np.vstack([Lp, Rp[::-1]])
    dense = []
    ring = np.vstack([Lp, Rp[::-1]])
    bz = dl.fit_closed(_dense_closed(ring, 1.5), np.full(len(_dense_closed(ring, 1.5)), 1.2), [])
    return dict(kind='waterfall', closed=True, fill='light', bz=bz, why='bright corridor between top and base clicks, reduced to a centre line and 9 width stations', width_profile=[float(w) for w in ws])

def _dense_closed(P, step):
    """smooth closed Catmull-Rom through P, resampled"""
    n = len(P); out = []
    for i in range(n):
        p0, p1, p2, p3 = P[(i - 1) % n], P[i], P[(i + 1) % n], P[(i + 2) % n]
        for t in np.linspace(0, 1, 12, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out = np.array(out); q, _ = dl.resample_closed(out, step); return q

def find_trunks(src, dep, N, W, H):
    """long vertical high-depth components -> tapered smooth trunk shapes (nearest = widest first)"""
    D = dep; bg = ndi.gaussian_filter(D, (0, 0.06 * W)); diff = D - bg
    m = ((diff > 0.05) & (D > 0.2)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (3, max(3, int(0.08 * H)))))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (max(3, int(0.012 * W)), 3)))
    lab, n = ndi.label(m); cands = []
    for k in range(1, n + 1):
        ys, xs = np.nonzero(lab == k)
        h = ys.max() - ys.min()
        if h < 0.38 * H: continue
        rows = np.arange(ys.min(), ys.max() + 1); cx = []; wd = []; rr = []
        for r in rows:
            xr = xs[ys == r]
            if len(xr) < 2: continue
            cx.append(xr.mean()); wd.append(xr.max() - xr.min() + 1); rr.append(r)
        rr = np.array(rr); cx = np.array(cx); wd = np.array(wd)
        if len(rr) < 20 or np.median(wd) > 0.3 * W or np.median(wd) < 0.01 * W: continue
        cands.append(dict(rr=rr, cx=cx, wd=wd, score=float(np.median(wd) * h), top=ys.min(), bot=ys.max()))
    cands.sort(key=lambda c: -c['score']); out = []
    for c in cands[:N]:
        rr, cx, wd = c['rr'], c['cx'], c['wd']
        pc = np.polyfit(rr, cx, 2 if len(rr) > 0.45 * H else 1); pw = np.polyfit(rr, wd, 1)
        y0 = 0 if c['top'] < 0.08 * H else c['top']; y1 = H if c['bot'] > 0.8 * H else c['bot']
        ys_ = np.linspace(y0, y1, 24); cxs = np.polyval(pc, ys_); w = np.clip(np.polyval(pw, ys_), 0.008 * W, 0.3 * W)
        Lp = np.stack([cxs - w / 2, ys_], 1); Rp = np.stack([cxs + w / 2, ys_], 1)
        ring = np.vstack([Lp, Rp[::-1]])
        # polygon with corners at the four ends
        poly = np.vstack([Lp, Rp[::-1]]); dense = _poly_dense(poly, 2.0)
        n_ = len(dense); cidx = [int(np.argmin(np.linalg.norm(dense - p, axis=1))) for p in (Lp[0], Lp[-1], Rp[-1], Rp[0])]
        bz = dl.fit_closed(dense, np.full(n_, 1.5), sorted(set(cidx)))
        out.append(dict(kind='trunk', closed=True, fill=None, bz=bz, width=float(np.median(w)), height=float(y1 - y0), xmid=float(cxs.mean()), why='long vertical high-depth component, reduced to centre curve and linear taper'))
    return out

def _poly_dense(P, step):
    out = []
    for a, b in zip(P, np.vstack([P[1:], P[:1]])):
        n = max(int(np.linalg.norm(b - a) / step), 1)
        for t in np.linspace(0, 1, n, endpoint=False): out.append(a + (b - a) * t)
    return np.array(out)

def blob_accent(mask, kind, fill, sig_rel, tol, why):
    """closed, heavily smoothed shape of one mask component"""
    H, W = mask.shape; cs, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cs: return None
    c = max(cs, key=cv2.contourArea)[:, 0].astype(float)
    if cv2.contourArea(c.astype(np.float32)) < 0.0005 * W * H: return None
    q, ds = dl.resample_closed(dl.orient_ccw(c), 2.0); q = dl.gauss_closed(q, sig_rel * W / ds)
    return dict(kind=kind, closed=True, fill=fill, bz=dl.fit_closed(q, np.full(len(q), tol), []), why=why)

# ------------------------------------------------------------------ water (river rule)
def water_region(sw, click, w_, h_):
    """flood from the maker's click: Lab-close, connected, below the click row minus a margin"""
    lab = cv2.cvtColor(cv2.GaussianBlur(sw, (0, 0), 2), cv2.COLOR_BGR2LAB).astype(np.float32)
    cx, cy = int(click[0]), int(click[1]); p = lab[max(cy - 4, 0):cy + 5, max(cx - 4, 0):cx + 5].reshape(-1, 3).mean(0)
    d = np.linalg.norm(lab - p, axis=2)
    loc = np.linalg.norm(lab[max(cy - 12, 0):cy + 13, max(cx - 12, 0):cx + 13].reshape(-1, 3) - p, axis=1)
    tol = 10 + 2.0 * np.median(loc)
    m = (d < tol); m[: max(cy - int(0.22 * h_), 0)] = False
    m = ndi.binary_opening(m, iterations=2); m = ndi.binary_closing(m, iterations=3)
    lb, n = ndi.label(m)
    if n == 0 or lb[cy, cx] == 0:
        return None, tol
    m = ndi.binary_fill_holes(lb == lb[cy, cx]); return m, tol

# ------------------------------------------------------------------ build one picture
def edge_polys(edge, w_, h_, s, tol_px, minrun):
    """edge function (work px) -> list of closed polygons (as beziers, source px): top edge fitted, rest straight"""
    sc = 1 / s; W = w_ * sc; H = h_ * sc; present = edge < h_ - 2
    runs = []; x = 0
    while x < w_:
        if present[x]:
            x0 = x
            while x < w_ and present[x]: x += 1
            if x - x0 >= minrun * w_: runs.append((x0, x))
        else: x += 1
    polys = []
    for x0, x1 in runs:
        xs = np.arange(x0, x1, 1.0); pts = np.stack([xs * sc, edge[x0:x1] * sc], 1)
        pts[0, 0] = x0 * sc if x0 > 0 else 0.0
        if x1 >= w_: pts[-1, 0] = W
        if x0 == 0: pts[0, 0] = 0.0
        d = dl.resample_open(pts, 2.0 * sc); top = dl.fit_open(d, tol_px)
        a = top[0][0]; b = top[-1][3]
        bot_r = np.array([b[0], H]); bot_l = np.array([a[0], H])
        bz = list(top) + [line_bz(b, bot_r), line_bz(bot_r, bot_l), line_bz(bot_l, a)]
        polys.append(bz)
    return polys

def build(i):
    t0 = time.time()
    src, mk, dep = load(i); H, W = src.shape[:2]; label = mk['label']; clicks = {c['name']: c['xy'] for c in mk['clicks']}
    s = WORK / max(W, H); w_, h_ = int(round(W * s)), int(round(H * s))
    sw = cv2.resize(src, (w_, h_), interpolation=cv2.INTER_AREA); D = cv2.resize(dep, (w_, h_))
    rules = []; notes = []
    forest = label == 'forest'
    trunks = find_trunks(sw, D, 6, w_, h_) if forest else []
    for t in trunks:   # back to source px
        t['bz'] = [np.array(b) / s for b in t['bz']]
    Dm = D.copy()
    if forest:
        rules.append(f'forest rule: {len(trunks)} trunks found by the vertical high-depth rule')
        if trunks:
            tm = np.zeros((h_, w_), np.uint8)
            for t in trunks:
                poly = np.vstack([dl.sample_beziers([np.asarray(b) * s for b in t['bz']], 12)])
                cv2.fillPoly(tm, [np.round(poly).astype(np.int32)], 255)
            tm = cv2.dilate(tm, np.ones((int(0.02 * w_) | 1,) * 2, np.uint8))
            Dm = cv2.inpaint((D * 255).astype(np.uint8), tm, 5, cv2.INPAINT_TELEA).astype(np.float32) / 255
        Dm = ndi.gaussian_filter(Dm, (0.01 * h_, 0.08 * w_))
    yn = np.linspace(0, 1, h_)[:, None]
    Lg = cv2.GaussianBlur(cv2.cvtColor(sw, cv2.COLOR_BGR2GRAY), (0, 0), 0.01 * w_).astype(np.float32) / 255
    dark = 0.0 if forest else 0.25 * (1 - (Lg - Lg.min()) / (np.ptp(Lg) + 1e-6))
    S = cv2.GaussianBlur(Dm, (0, 0), 0.006 * w_) + 0.12 * yn + dark
    Knat = natural_K(S); rules.append(f'natural band count {Knat} (smallest K whose 1-D clusters of the depth+position score explain >=97 % of variance, range 2..6)')
    ker = max(3, int(0.03 * min(w_, h_)))
    # ---- accents (once, shared by styles)
    acc = []          # (priority, curve)
    for nm in ('sun', 'moon'):
        if nm in clicks:
            a = disc_accent(src, clicks[nm], 'sun' if nm == 'sun' else 'moon'); acc.append((2, a))
    if 'fall_top' in clicks and 'fall_base' in clicks:
        a = ribbon_accent(src, dep, clicks['fall_top'], clicks['fall_base'], None)
        if a: acc.append((1, a))
        else: notes.append('waterfall ribbon rule found no bright corridor')
    if label == 'wave' and 'crest' in clicks:
        L = cv2.cvtColor(sw, cv2.COLOR_BGR2GRAY).astype(np.float32); cx, cy = clicks['crest'][0] * s, clicks['crest'][1] * s
        near = D > 0.30
        thr = np.percentile(L[near], 70) if near.any() else 200
        m = ((L > thr) & near).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        lb, n = ndi.label(m)
        # component with most pixels within 25 % of width of the crest click
        yy, xx = np.indices(L.shape); nearc = np.hypot(xx - cx, yy - cy) < 0.25 * w_
        best = max(range(1, n + 1), key=lambda k: ((lb == k) & nearc).sum()) if n else 0
        if best:
            mk_ = ndi.binary_fill_holes(lb == best)
            a = blob_accent(mk_, 'crest', 'light', 0.012, 0.006 * w_, 'bright near-field component around the crest click, smoothed hard')
            if a:
                a['bz'] = [b / s for b in a['bz']]; acc.append((1, a))
    if 'tree_top' in clicks or 'pine_top' in clicks:
        c = clicks.get('tree_top', clicks.get('pine_top')); cx, cy = c[0] * s, c[1] * s
        L = cv2.GaussianBlur(cv2.cvtColor(sw, cv2.COLOR_BGR2GRAY), (0, 0), 1.5).astype(np.float32)
        win = np.zeros_like(L, bool); win[int(cy - 0.02 * h_):int(cy + 0.20 * h_), int(max(cx - 0.45 * w_, 0)):int(cx + 0.45 * w_)] = True
        loc = cv2.GaussianBlur(L, (0, 0), 0.06 * w_)
        m = ((L < loc - 12) & win).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)); m = ndi.binary_opening(m, iterations=1)
        lb, n = ndi.label(m)
        if n:
            best = max(range(1, n + 1), key=lambda k: (lb == k).sum()); mk_ = ndi.binary_fill_holes(lb == best)
            a = blob_accent(mk_, 'crown', 'near', 0.014, 0.007 * w_, 'dark mass under the tree-top click, smoothed hard')
            if a:
                a['bz'] = [b / s for b in a['bz']]; acc.append((3, a))
    water = None
    if label == 'river' and 'horizon' in clicks:
        wm, tol = water_region(sw, (clicks['horizon'][0] * s, min(clicks['horizon'][1] + 0.15 * H, 0.95 * H) * s), w_, h_)
        if wm is not None and wm.mean() > 0.04:
            water = wm; rules.append(f'river rule: water = Lab-close region flooded from the maker click (tol {tol:.0f}), {100 * wm.mean():.0f}% of frame')
        else: notes.append('river rule: water flood failed or too small')
    # focal element, by rule
    if any(k for k, a in acc if a['kind'] == 'waterfall'): focal = 'waterfall'
    elif any(a['kind'] == 'crest' for _, a in acc): focal = 'crest'
    elif any(a['kind'] in ('moon', 'sun') for _, a in acc): focal = [a['kind'] for _, a in acc if a['kind'] in ('moon', 'sun')][0]
    elif forest and trunks: focal = 'nearest trunk'
    elif water is not None: focal = 'water band'
    elif 'peak' in clicks: focal = 'peak'
    else: focal = 'horizon band (no accent found)'
    rules.append('focal rule: waterfall > wave crest > sun/moon > nearest trunk > water band > peak > horizon')
    # ---- per style
    res = {}
    for st, P in STY.items():
        K = max(3, min(Knat, P['maxL'])); th = thresholds(S, K)
        edges = []; ys = [smooth_edge(edge_fn(S, t, w_, h_, ker), P['sig'] * w_, h_) for t in th]
        nosky = np.median(ys[0]) < 0.05 * h_
        for y in ys:
            if edges and np.mean(y - edges[-1]) < 0.025 * h_: continue
            if np.mean(h_ - y) / h_ < 0.03 or np.mean(y < h_ - 2) < 0.15: continue
            edges.append(np.maximum(y, edges[-1]) if edges else y)
        if nosky and edges: edges = edges[1:]
        if not edges: edges = [np.full(w_, 0.6 * h_)]; notes.append('no usable band edges, one flat horizon used')
        n = len(edges); names = ['near' if (j == n - 1 and n > 1) else ('far' if j == 0 else 'middle') for j in range(n)]
        if nosky and n == 1: names = ['near']
        curves = []
        # sky = frame rectangle
        if not nosky:
            curves.append(dict(kind='layer', closed=True, fill='sky', bz=[line_bz((0, 0), (W, 0)), line_bz((W, 0), (W, H)), line_bz((W, H), (0, H)), line_bz((0, H), (0, 0))], role='sky'))
        elif True:
            curves.append(dict(kind='layer', closed=True, fill='sky', bz=[line_bz((0, 0), (W, 0)), line_bz((W, 0), (W, H)), line_bz((W, H), (0, H)), line_bz((0, H), (0, 0))], role='backdrop (no sky found: lit back wall)'))
        for j, (e, nm) in enumerate(zip(edges, names)):
            for bz in edge_polys(e, w_, h_, s, P['tol'] * W, 0.03):
                curves.append(dict(kind='layer', closed=True, fill=nm, bz=bz, role=nm))
            if water is not None and j == max(0, n - 2) and nm != 'sky':
                pass
        # water polygon sits between middle and near
        if water is not None:
            wm8 = (cv2.GaussianBlur(water.astype(np.uint8) * 255, (0, 0), P['sig'] * w_ * 0.8) > 127).astype(np.uint8)
            cs_, _ = cv2.findContours(wm8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            if cs_:
                c = max(cs_, key=cv2.contourArea)[:, 0].astype(float) / s
                q, ds = dl.resample_closed(dl.orient_ccw(c), 2.0 / s * 1.0); q = dl.gauss_closed(q, P['sig'] * W * 0.5 / ds)
                wcv = dict(kind='layer', closed=True, fill='water', bz=dl.fit_closed(q, np.full(len(q), P['tol'] * W), []), role='water')
                # insert before the last 'near' layer(s)
                idx = max([k for k, c_ in enumerate(curves) if c_['fill'] == 'near'] or [len(curves)])
                first_near = min([k for k, c_ in enumerate(curves) if c_['fill'] == 'near'] or [len(curves)])
                curves.insert(first_near, wcv)
        # accents by style budget
        accs = sorted(acc, key=lambda t: t[0]); chosen = []
        for pr, a in accs:
            if len(chosen) >= P['acc']: break
            if st == 'minimalist' and a['kind'] != focal: continue
            chosen.append(a)
        for a in chosen:
            curves.append(dict(kind=a['kind'], closed=True, fill=a['fill'], bz=a['bz'], role=a['why']))
        nt = 0
        for t in trunks:
            if st == 'minimalist' and (focal != 'nearest trunk' or nt >= 1): continue
            if nt >= P['trunks']: break
            curves.append(dict(kind='trunk', closed=True, fill='near' if nt < 2 else 'middle', bz=t['bz'], role=t['why'])); nt += 1
        res[st] = dict(curves=curves, nosky=nosky, K=K, nlayers=n + (0 if nosky else 1) + (1 if water is not None else 0))
    return dict(id=i, src=src, sw=sw, S=S, D=D, s=s, res=res, rules=rules, notes=notes, focal=focal, clicks=clicks, mk=mk, water=water, trunks=trunks, acc=[a for _, a in acc], Knat=Knat, secs=time.time() - t0)
