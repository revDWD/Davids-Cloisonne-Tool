"""plants subject stage: generic rules per family (flower, leaf, tree, branch). No per-id constants.
usage: python -I pl.py [ids...]   (needs scenes/<id>/raw_sam.npz from seg.py)"""
import sys, os, json, math, time
import numpy as np, cv2
from scipy import ndimage as ndi
sys.path.insert(0, '/tmp/claude-0/s/847422254891/scratchpad/dct/phase3/p2b_face')
from fc import *                       # dl, hermite, curve, closed_fit, open_fit, circle_bz ...
from skimage.graph import route_through_array
from PIL import Image

R = '/tmp/claude-0/s/847422254891/scratchpad/dct/phase4/'
IDS = "flowers_photo flowers_botanical flowers_flat leaves_photo leaves_botanical leaves_flat trees_photo trees_botanical trees_flat branches_photo branches_botanical branches_flat ink_plum vintage_sunflower".split()
STY = ['minimalist', 'japanese', 'nouveau']

# ---- family rules (all numbers are design choices, not measurements)
HEADS_KEEP = dict(minimalist=3, japanese=3, nouveau=5)       # how many flower heads a style keeps
LEAVES_KEEP = dict(minimalist=2, japanese=3, nouveau=4)
VEIN_PAIRS = dict(minimalist=0, japanese=3, nouveau=4)
PETAL_CAP = dict(minimalist=7, japanese=10, nouveau=12)
CROWN_MASSES = dict(minimalist=3, japanese=5, nouveau=7)
TIERS = dict(minimalist=4, japanese=5, nouveau=6)
SHOOTS = dict(minimalist=1, japanese=3, nouveau=4)
MIN_W_MM = 3.0

# ------------------------------------------------------------------ small helpers
def U8(m): return (m > 0).astype(np.uint8)
def rot(v, a): c, s = math.cos(a), math.sin(a); return np.array([c * v[0] - s * v[1], s * v[0] + c * v[1]])
def disc_mask(shape, c, r):
    m = np.zeros(shape, np.uint8); cv2.circle(m, (int(round(c[0])), int(round(c[1]))), max(int(round(r)), 1), 1, -1); return m
def poly_mask(shape, P):
    m = np.zeros(shape, np.uint8); cv2.fillPoly(m, [np.round(np.asarray(P)).astype(np.int32)], 1); return m
def dil(m, r):
    if r < 1: return U8(m)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(r) + 1, 2 * int(r) + 1)); return cv2.dilate(U8(m), k)
def ero(m, r):
    if r < 1: return U8(m)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(r) + 1, 2 * int(r) + 1)); return cv2.erode(U8(m), k)
def opn(m, r):
    if r < 1: return U8(m)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(r) + 1, 2 * int(r) + 1)); return cv2.morphologyEx(U8(m), cv2.MORPH_OPEN, k)
def cls(m, r):
    if r < 1: return U8(m)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(r) + 1, 2 * int(r) + 1)); return cv2.morphologyEx(U8(m), cv2.MORPH_CLOSE, k)
def comps(m, min_area=1):
    n, lab, st, cen = cv2.connectedComponentsWithStats(U8(m), connectivity=8)
    out = []
    for i in range(1, n):
        if st[i, 4] >= min_area: out.append(dict(mask=(lab == i).astype(np.uint8), area=int(st[i, 4]), c=cen[i], box=st[i, :4]))
    return sorted(out, key=lambda c: -c['area'])
def largest(m):
    cs = comps(m); return cs[0]['mask'] if cs else U8(m) * 0
def area(m): return int(np.count_nonzero(m))
def smooth_path(p, sig):
    p = np.asarray(p, float)
    if len(p) < 4: return p
    return ndi.gaussian_filter1d(p, max(sig, 0.5), axis=0, mode='nearest')
def resamp_open(p, ds): return dl.resample_open(np.asarray(p, float), ds)
def path_len(p): return float(np.sum(np.linalg.norm(np.diff(p, axis=0), axis=1)))

def snap_in(m, pt):
    """nearest mask pixel to pt"""
    x, y = int(round(pt[0])), int(round(pt[1])); H, W = m.shape
    x = min(max(x, 0), W - 1); y = min(max(y, 0), H - 1)
    if m[y, x]: return (x, y)
    ys, xs = np.nonzero(m)
    if len(xs) == 0: return (x, y)
    i = np.argmin((xs - x) ** 2 + (ys - y) ** 2); return (int(xs[i]), int(ys[i]))

def geodesic(mask, a, b, extra=None, pad=20):
    """centre-favouring path a->b inside mask (cost high outside). returns Nx2 (x,y)"""
    H, W = mask.shape
    xs = [a[0], b[0]]; ys = [a[1], b[1]]
    ys0, xs0 = np.nonzero(mask); xs += [xs0.min(), xs0.max()]; ys += [ys0.min(), ys0.max()]
    x0, x1 = max(int(min(xs)) - pad, 0), min(int(max(xs)) + pad, W); y0, y1 = max(int(min(ys)) - pad, 0), min(int(max(ys)) + pad, H)
    m = U8(mask)[y0:y1, x0:x1]
    D = cv2.distanceTransform(m, cv2.DIST_L2, 5)
    cost = 1.0 / (D + 1.0) ** 1.5 + 0.02
    cost[m == 0] = 60.0
    if extra is not None: cost = cost + extra[y0:y1, x0:x1]
    sa = (int(round(a[1])) - y0, int(round(a[0])) - x0); sb = (int(round(b[1])) - y0, int(round(b[0])) - x0)
    sa = (min(max(sa[0], 0), y1 - y0 - 1), min(max(sa[1], 0), x1 - x0 - 1)); sb = (min(max(sb[0], 0), y1 - y0 - 1), min(max(sb[1], 0), x1 - x0 - 1))
    path, _ = route_through_array(cost, sa, sb, fully_connected=True, geometric=True)
    p = np.array([(c + x0, r + y0) for r, c in path], float)
    return p

def widths_along(mask, path, wmin, wmax, sm):
    D = cv2.distanceTransform(U8(mask), cv2.DIST_L2, 5)
    x = np.clip(np.round(path[:, 0]).astype(int), 0, D.shape[1] - 1); y = np.clip(np.round(path[:, 1]).astype(int), 0, D.shape[0] - 1)
    w = 2 * D[y, x]; w = ndi.gaussian_filter1d(w, sm, mode='nearest')
    return np.clip(w, wmin, wmax)

def ribbon(shape, path, w):
    """raster of a variable-width stroke along path (w per point)"""
    m = np.zeros(shape, np.uint8); p = np.asarray(path, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    if d[-1] < 1: return m
    t = np.arange(0, d[-1], 0.7); x = np.interp(t, d, p[:, 0]); y = np.interp(t, d, p[:, 1]); ww = np.interp(t, d, np.broadcast_to(w, (len(p),)))
    for xi, yi, wi in zip(x, y, ww): cv2.circle(m, (int(round(xi)), int(round(yi))), max(int(round(wi / 2)), 1), 1, -1)
    return m

def corner_idx(P, deg=48, w=2):
    n = len(P); out = []
    for i in range(n):
        a = P[i] - P[(i - w) % n]; b = P[(i + w) % n] - P[i]
        c = (a[0] * b[0] + a[1] * b[1]) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9)
        if math.degrees(math.acos(max(-1, min(1, c)))) > deg: out.append(i)
    # thin to local maxima separation
    res = []
    for i in out:
        if not res or i - res[-1] > 3: res.append(i)
    return res

def poly_curve(kind, P, closed, fill, tol, step=1.5, corners=False):
    P = np.asarray(P, float)
    if closed:
        Q, _ = dl.resample_closed(P, step); cs = corner_idx(Q, 48, max(int(4 / step), 2)) if corners else []
        return curve(kind, dl.fit_closed(Q, np.full(len(Q), float(tol)), cs), True, fill)
    return curve(kind, open_fit(P, tol, step), False, fill)

def shape_curve(kind, mask, style, fill, minarea=40):
    """designed outline of one raster shape (smoothed per style, corners kept)"""
    m = largest(mask)
    if area(m) < minarea: return None
    ys, xs = np.nonzero(m); p = 6
    x0, y0, x1, y1 = max(xs.min() - p, 0), max(ys.min() - p, 0), xs.max() + p + 1, ys.max() + p + 1
    sub = m[y0:y1, x0:x1].copy(); S = math.sqrt(area(m))
    try:
        import copy
        old = dl.CHAR[style]; ch = dict(old)
        if kind in ('leaf', 'crown', 'bell'):   # plants keep their lobes: lighter smoothing, more corners
            ch.update(sig=old['sig'] * 0.45, kt=old['kt'] * 0.4, smax=old['smax'] * 0.5, tol=old['tol'] * 0.6, n_corn=old['n_corn'] * 3)
        dl.CHAR[style] = ch
        try: sil = dl.design_silhouette(sub, style, S)
        finally: dl.CHAR[style] = old
    except Exception as e:
        print('   design_silhouette failed', kind, e); return None
    bz = [b + np.array([x0, y0]) for b in sil['bz']]
    return curve(kind, bz, True, fill)

def bz_pts(c, per=12): return samp(c['bz'], per)
def line_curve(kind, P0, P1, bend=0.0, fill=None):
    """open designed line P0->P1 with perpendicular bend (fraction of length)"""
    P0 = np.asarray(P0, float); P1 = np.asarray(P1, float); d = P1 - P0; L = np.linalg.norm(d); n = np.array([-d[1], d[0]]) / max(L, 1e-9)
    c = (P0 + P1) / 2 + n * bend * L
    c1 = P0 + (c - P0) * 2 / 3; c2 = P1 + (c - P1) * 2 / 3
    return curve(kind, [np.array([P0, c1, c2, P1])], False, fill)

# ------------------------------------------------------------------ segmentation
def bgsub(img, box, medium=''):
    lab = cv2.cvtColor(cv2.GaussianBlur(img, (0, 0), 1.5), cv2.COLOR_RGB2LAB).astype(np.float32)
    x0, y0, x1, y1 = box; H, W = img.shape[:2]
    w = max(int(0.03 * min(x1 - x0, y1 - y0)), 3)
    ring = np.zeros((H, W), bool); ring[y0:y1, x0:x1] = True; ring[y0 + w:y1 - w, x0 + w:x1 - w] = False
    q = (lab[ring] // 30).astype(int); key = q[:, 0] * 10000 + q[:, 1] * 100 + q[:, 2]
    vals, cnt = np.unique(key, return_counts=True); bgs = []
    for k, n_ in zip(vals, cnt):
        if n_ >= 0.12 * len(key): bgs.append(lab[ring][key == k].mean(0))
    if not bgs: bgs = [lab[ring][key == vals[np.argmax(cnt)]].mean(0)]
    d = np.min([np.linalg.norm(lab - b_, axis=2) for b_ in bgs], axis=0); bg = np.array(bgs)
    inbox = np.zeros((H, W), bool); inbox[y0:y1, x0:x1] = True
    v = np.clip(d[inbox], 0, 100).astype(np.uint8)
    t, _ = cv2.threshold(v.reshape(-1, 1), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    thr = float(np.clip(t * 0.8, 9, 32))
    m = (d > thr) & inbox
    if medium == 'ink':   # local paper model: dark relative to the blurred sheet
        L = lab[..., 0]; loc = cv2.GaussianBlur(L, (0, 0), 0.05 * min(x1 - x0, y1 - y0)); dd = loc - L
        m = (dd > 7) & inbox; thr = 7.0
    return U8(m), dict(bg_lab=bg.tolist(), thr=thr, n_bg=len(bgs))

def hsv(img): return cv2.cvtColor(img, cv2.COLOR_RGB2HSV).astype(np.float32)

class Ctx: pass

def load(i):
    c = Ctx(); c.id = i
    c.img = np.array(Image.open(R + f'testset/{i}/source.png').convert('RGB')); c.H, c.W = c.img.shape[:2]
    c.mk = json.load(open(R + f'testset/{i}/maker.json'))
    c.ent = [e for e in json.load(open(R + 'testset/manifest.json')) if e['id'] == i][0]
    c.sam = np.load(R + f'scenes/{i}/raw_sam.npz')
    b = c.mk['box'] or [0, 0, c.W, c.H]; c.box = [int(max(b[0], 0)), int(max(b[1], 0)), int(min(b[2], c.W)), int(min(b[3], c.H))]
    c.fam = c.ent['family']; c.rec = dict(rules=[], dropped=[], notes=[])
    c.clicks = {k['name']: tuple(k['xy']) for k in c.mk['clicks']}
    c.click_list = [(k['name'], tuple(k['xy'])) for k in c.mk['clicks']]
    return c

def pick_point_mask(c, name, max_frac):
    """SAM point-mask candidate for a click: largest that contains the click, is not bigger than max_frac of the box and is compact"""
    z = c.sam['pt_' + name]; x, y = c.clicks[name]; bx = c.box; barea = (bx[2] - bx[0]) * (bx[3] - bx[1])
    best = None
    for j in range(3):
        m = U8(z[j]); a = area(m)
        if a < 30 or a > max_frac * barea: continue
        m = opn(m, max(int(0.04 * math.sqrt(a)), 1)); cs = comps(m)
        if not cs: continue
        # component holding / nearest to the click
        cm = None
        for cc in cs:
            if cc['mask'][min(max(y, 0), c.H - 1), min(max(x, 0), c.W - 1)]: cm = cc; break
        if cm is None: cm = cs[0]
        hull = cv2.convexHull(cv2.findNonZero(cm['mask'])); sol = cm['area'] / max(cv2.contourArea(hull), 1)
        if sol < 0.55: continue
        if best is None or cm['area'] > best['area']: best = cm
    return best

def plant_mask(c):
    box = c.box; inbox = np.zeros((c.H, c.W), np.uint8); inbox[box[1]:box[3], box[0]:box[2]] = 1
    sam = U8(c.sam['whole'][0]) & inbox
    plain = c.ent['attributes']['background'] in ('plain', 'simple')
    if plain:
        bs, info = bgsub(c.img, box, c.ent['medium']); c.rec['bgsub'] = info
        P = sam & bs
        if area(P) < 0.25 * area(sam) and c.ent['medium'] != 'ink': P = sam; c.rec['notes'].append('bgsub removed most of the SAM mask: used SAM alone')
        else: c.rec['rules'].append('mask = SAM(box+all clicks) AND background-colour distance')
    else:
        P = sam; c.rec['rules'].append('mask = SAM(box+all clicks) only (busy background)')
    P = ndi.binary_fill_holes(cls(P, 2)).astype(np.uint8)
    P = opn(P, 2)
    # ground band: rows (lower part of box) covered across most of the box width
    bw = box[2] - box[0]; cov = P[:, box[0]:box[2]].sum(1) / max(bw, 1)
    rows = np.nonzero(cov > 0.92)[0]; rows = rows[rows > box[1] + 0.55 * (box[3] - box[1])]
    if len(rows) and c.fam == 'tree':
        y = rows.min(); P[max(y - 3, 0):, :] = 0; c.rec['notes'].append(f'ground band removed below y={int(y)}')
    # remove debris: components smaller than 0.4% of the biggest, and those far from every click
    cs = comps(P)
    if cs:
        keep = np.zeros_like(P); S0 = math.sqrt(cs[0]['area'])
        pts = [v for k, v in c.click_list]
        for cc in cs:
            bb = cc['box']
            if max(bb[2], bb[3]) / max(min(bb[2], bb[3]), 1) > 12 and cc['area'] < 0.3 * cs[0]['area']: continue   # frame lines
            near = any(cv2.distanceTransform(1 - cc['mask'], cv2.DIST_L2, 3)[min(int(p[1]), c.H - 1), min(int(p[0]), c.W - 1)] < 0.05 * S0 for p in pts) if cc['area'] > 0.002 * cs[0]['area'] else False
            if near or cc['area'] > 0.15 * cs[0]['area']: keep |= cc['mask']
        if c.id != 'x': P = keep
    return P

# ------------------------------------------------------------------ flower heads
def radial_profile(mask, ctr, nb=72):
    ys, xs = np.nonzero(mask); ang = np.arctan2(ys - ctr[1], xs - ctr[0]); r = np.hypot(xs - ctr[0], ys - ctr[1])
    b = ((ang + math.pi) / (2 * math.pi) * nb).astype(int) % nb; prof = np.zeros(nb)
    for k in range(nb):
        s = r[b == k]; prof[k] = np.percentile(s, 92) if len(s) else 0
    return ndi.gaussian_filter1d(prof, 1.5, mode='wrap')

def measure_head(c, m, ctr):
    """-> dict(c, R, r0, n, rot, elong, axis, mask)"""
    a = area(m); ys, xs = np.nonzero(m)
    ctr = np.array(ctr, float)
    pts = np.c_[xs, ys].astype(float); cen = pts.mean(0)
    cov = np.cov((pts - cen).T); ev, evec = np.linalg.eigh(cov); elong = math.sqrt(ev[1] / max(ev[0], 1e-6)); major = evec[:, 1]
    prof = radial_profile(m, ctr); Rr = float(np.percentile(np.hypot(xs - ctr[0], ys - ctr[1]), 95))
    # peaks
    nb = len(prof); pk = [k for k in range(nb) if prof[k] >= prof[(k - 1) % nb] and prof[k] > prof[(k + 1) % nb] and prof[k] > 0.55 * Rr]
    # merge peaks closer than 3 bins
    mp = []
    for k in pk:
        if mp and k - mp[-1] < 3: continue
        mp.append(k)
    # centre disc: darkest/most distinct colour cluster around the click (2-means in Lab inside the head)
    lab = cv2.cvtColor(c.img, cv2.COLOR_RGB2LAB).astype(np.float32)[m > 0]
    r0 = 0.24 * Rr
    if len(lab) > 200:
        crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 15, 1.0)
        _, lb, ce = cv2.kmeans(lab[::max(len(lab) // 4000, 1)], 2, None, crit, 3, cv2.KMEANS_PP_CENTERS)
        sub = lab[::max(len(lab) // 4000, 1)]; xs_s = xs[::max(len(lab) // 4000, 1)]; ys_s = ys[::max(len(lab) // 4000, 1)]
        dd = np.hypot(xs_s - ctr[0], ys_s - ctr[1]); inner = dd < 0.3 * Rr
        if inner.sum() > 10:
            ci = np.bincount(lb[inner, 0], minlength=2).argmax(); sel = lb[:, 0] == ci
            fr = sel.mean(); eq = Rr * math.sqrt(fr) * 0.95
            if 0.07 < fr < 0.5: r0 = float(np.clip(eq, 0.12 * Rr, 0.28 * Rr))
    return dict(c=ctr, R=Rr, r0=r0, peaks=len(mp), prof=prof, elong=elong, major=major, mask=m, area=a, peak_bins=mp)

def petal_poly(c, ang, r_in, r_out, half_w, a=1.1, q=0.5, pointed=False, n=18):
    t = np.linspace(0, 1, n); d = np.array([math.cos(ang), math.sin(ang)]); nr = np.array([-d[1], d[0]])
    qq = 0.95 if pointed else q
    hw = half_w * np.abs(np.sin(math.pi * t ** a)) ** qq
    rad = r_in + (r_out - r_in) * t
    left = np.array(c) + np.outer(rad, d) + np.outer(hw, nr); right = np.array(c) + np.outer(rad, d) - np.outer(hw, nr)
    return np.vstack([left, right[::-1][1:-1]])

def flower_curves(h, style, mm, rng, fills_alt=True):
    """radial designed flower: petals + centre (+ ring / veins by style). returns curves and the raster-free outline radius"""
    ctr = h['c']; Rr = h['R']; r0 = h['r0']; prof = h['prof']; nb = len(prof)
    cap = PETAL_CAP[style]
    n = h['peaks'] if h['peaks'] >= 4 else 5
    n = int(min(max(n, 5), cap))
    # rotation: align petal axes with the measured lobes
    best = (-1, 0)
    for k in range(24):
        rt = k / 24 * (2 * math.pi / n)
        s = sum(prof[int(((rt + j * 2 * math.pi / n) % (2 * math.pi)) / (2 * math.pi) * nb + nb / 2) % nb] for j in range(n))
        if s > best[0]: best = (s, rt)
    rt = best[1]
    r_in = r0 * 1.15 if style != 'nouveau' else r0 * 1.55
    out = []
    for j in range(n):
        ang = rt + j * 2 * math.pi / n
        # petal length from the measured profile in its direction (so a lopsided flower stays lopsided)
        k = int(((ang % (2 * math.pi)) / (2 * math.pi)) * nb + nb / 2) % nb
        Lm = float(np.mean([prof[(k + dk) % nb] for dk in (-2, -1, 0, 1, 2)]))
        Ro = np.clip(Lm, 0.6 * Rr, 1.05 * Rr)
        if style == 'japanese': Ro *= 1 + 0.12 * (rng.random() - 0.5); ang += 0.08 * (rng.random() - 0.5)
        rp = r_in + 0.62 * (Ro - r_in); half_w = 0.5 * (2 * math.pi * rp / n) * 0.95
        P = petal_poly(ctr, ang, r_in, Ro, half_w, pointed=(style == 'nouveau'))
        fill = 'accent' if (style != 'nouveau' or j % 2 == 0) else 'light'
        out.append(poly_curve('petal', P, True, fill, 0.012 * Rr + 0.3, corners=(style == 'nouveau')))
        if style != 'minimalist':
            L = Ro - r_in; d = np.array([math.cos(ang), math.sin(ang)])
            vein = np.array([ctr + d * (r_in + 0.03 * L), ctr + d * (r_in + 0.55 * L)])
            out.append(line_curve('petal_line', vein[0], vein[1], 0.0))
    out.append(curve('centre', circle_bz(ctr, r0, 10), True, 'dark'))
    if style == 'nouveau': out.append(curve('centre_ring', circle_bz(ctr, r0 * 1.3, 12), True, None))
    return out, dict(n=n, R=float(Rr), r0=float(r0))

def bell_curves(h, style, mm, c):
    """elongated head (bell, cone, pompom string): designed outline of its mask, tepal lines fanning from the attachment end"""
    m = h['mask']; sil = shape_curve('bell', m, style, 'accent')
    out = [sil] if sil else []
    ys, xs = np.nonzero(m); pts = np.c_[xs, ys].astype(float); cen = pts.mean(0); ax = h['major']
    pr = (pts - cen) @ ax; lo, hi = np.percentile(pr, 1), np.percentile(pr, 99)
    ends = [cen + ax * lo, cen + ax * hi]; top = ends[0] if ends[0][1] < ends[1][1] else ends[1]; bot = ends[1] if top is ends[0] else ends[0]
    axd = (bot - top) / np.linalg.norm(bot - top); nrm = np.array([-axd[1], axd[0]])
    nl = dict(minimalist=2, japanese=3, nouveau=4)[style]
    wid = np.percentile(((pts - cen) @ nrm), 98) - np.percentile(((pts - cen) @ nrm), 2)
    for k in range(nl):
        u = (k + 1) / (nl + 1) - 0.5; p0 = top + axd * 0.1 * (hi - lo) + nrm * u * 0.2 * wid
        q = p0.copy(); last = p0
        for s in np.arange(2, (hi - lo) * 1.1, 2.0):
            cand = p0 + axd * s + nrm * u * wid * min(s / (hi - lo), 1.0) * 1.1
            x, y = int(round(cand[0])), int(round(cand[1]))
            if not (0 <= y < m.shape[0] and 0 <= x < m.shape[1]) or not m[y, x]: break
            last = cand
        if np.linalg.norm(last - p0) > 0.3 * (hi - lo): out.append(line_curve('tepal_line', p0, last, 0.03 * (1 if u > 0 else -1)))
    return out, dict(n=nl, R=float(max(hi - lo, wid) / 2), r0=0.0)
