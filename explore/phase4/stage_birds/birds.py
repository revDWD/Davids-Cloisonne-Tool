"""Stage 2: one generic programme for birds. Family rules (owl, raptor, wader, songbird); never keyed to an id.
Inputs: scenes/<id>/subject.png (stage 1), testset maker.json + manifest. Outputs: scene.json and subjects/<id>/*."""
import os, sys, json, math, time
os.environ['OMP_NUM_THREADS'] = '2'
sys.path.insert(0, '/tmp/claude-0/s/847422254891/scratchpad/dct/phase3/p2b_face')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *          # fc (hermite, samp, curve, closed_fit, open_fit, pull_inside, trim_to_mask...), dl, structural
from common_ids import *
from PIL import Image
STYLES = ('minimalist', 'japanese', 'nouveau')
SI = dict(minimalist=0, japanese=1, nouveau=2)
FILLS = {'dark': (52, 44, 40), 'mid': (96, 130, 170), 'light': (250, 250, 250), 'eye': (30, 25, 22), 'accent': (60, 170, 230)}

# ------------------------------------------------------------------ geometry helpers
def U(v):
    v = np.asarray(v, float); n = np.linalg.norm(v); return v / n if n > 1e-9 else v
def perp(u): return np.array([-u[1], u[0]])
def run_extent(mask, p, n, maxlen):
    """signed extent (lo, hi) of the inside run through p along direction n"""
    H, W = mask.shape
    def walk(sgn):
        t = 0.0
        while t < maxlen:
            q = p + sgn * n * (t + 1)
            x, y = int(round(q[0])), int(round(q[1]))
            if not (0 <= x < W and 0 <= y < H) or mask[y, x] == 0: break
            t += 1
        return t
    if mask[int(np.clip(round(p[1]), 0, H - 1)), int(np.clip(round(p[0]), 0, W - 1))] == 0: return None
    return -walk(-1), walk(+1)
def raster_bz(bz, shape):
    m = np.zeros(shape, np.uint8); cv2.fillPoly(m, [np.round(samp(bz, 20)).astype(np.int32)], 1); return m
def seg_cross(A, B):
    """True if polyline A properly crosses polyline B"""
    a0, a1 = A[:-1], A[1:]; b0, b1 = B[:-1], B[1:]
    def cr(p, q): return p[..., 0] * q[..., 1] - p[..., 1] * q[..., 0]
    d1 = (a1 - a0)[:, None, :]; d2 = (b1 - b0)[None, :, :]; w = b0[None, :, :] - a0[:, None, :]
    den = cr(d1, d2); den = np.where(np.abs(den) < 1e-9, 1e-9, den)
    t = cr(w, d2) / den; s = cr(w, d1) / den
    eps = 0.02
    return bool(np.any((t > eps) & (t < 1 - eps) & (s > eps) & (s < 1 - eps)))
def clip_run(P, mask, minpts=6):
    """longest run of polyline inside mask (design silhouette)"""
    H, W = mask.shape; x = np.clip(np.round(P[:, 0]).astype(int), 0, W - 1); y = np.clip(np.round(P[:, 1]).astype(int), 0, H - 1)
    ok = mask[y, x] > 0; best = (0, 0, 0); i = 0
    while i < len(ok):
        if ok[i]:
            j = i
            while j < len(ok) and ok[j]: j += 1
            if j - i > best[0]: best = (j - i, i, j)
            i = j
        else: i += 1
    return P[best[1]:best[2]] if best[0] >= minpts else None
def dense(P, step=1.5):
    return dl.resample_open(np.asarray(P, float), step)

# ------------------------------------------------------------------ inputs
def load(i):
    man = {e['id']: e for e in json.load(open(f'{ROOT}/testset/manifest.json'))}[i]
    mk = json.load(open(f'{ROOT}/testset/{i}/maker.json'))
    img = np.array(Image.open(f'{ROOT}/testset/{i}/source.png').convert('RGB'))
    mask = (cv2.imread(f'{ROOT}/scenes/{i}/subject.png', 0) > 127).astype(np.uint8)
    return man, mk, img, mask

def bird_groups(man, mk, mask):
    """group clicks into birds. owls: eye_l+eye_r are one bird. others: every 'eye*' click starts a bird; its parts
    are matched by name suffix, else nearest."""
    cl = {c['name']: np.array(c['xy'], float) for c in mk['clicks'] if not c['name'].startswith(('flower', 'reed'))}
    fam = man['family']; birds = []
    eyes = [n for n in cl if n.startswith('eye')]
    if fam == 'owl':
        e = sorted([cl[n] for n in eyes], key=lambda p: p[0])
        b = dict(eyes=e, eye=0.5 * (e[0] + e[-1]) if len(e) > 1 else e[0])
        for n, p in cl.items():
            if n.startswith('beak'): b['beak'] = p
            if n.startswith('tail'): b['tail'] = p
            if n.startswith('ear'): b.setdefault('ears', []).append(p)
            if n.startswith(('foot', 'talon')): b.setdefault('feet', []).append(p)
        return [b]
    for n in eyes:
        suf = n.split('_', 1)[1] if '_' in n else ''
        b = dict(eye=cl[n], name=n)
        def pick(prefix):
            m = [k for k in cl if k.startswith(prefix) and (k.endswith('_' + suf) if suf else True)]
            if m: return cl[m[0]]
            return None
        b['beak'] = pick('beak'); b['tail'] = pick('tail')
        birds.append(b)
    # leftovers shared by all (single-bird pictures): wing tips, crest, feet, talons
    for b in birds:
        if len(birds) == 1:
            for n, p in cl.items():
                if n.startswith('beak') and b['beak'] is None: b['beak'] = p
                if n.startswith('tail') and b['tail'] is None: b['tail'] = p
                if n.startswith('wing_tip'): b.setdefault('wings', []).append(p)
                if n.startswith('crest'): b['crest'] = p
                if n.startswith(('foot', 'talon')): b.setdefault('feet', []).append(p)
                if n.startswith('ear'): b.setdefault('ears', []).append(p)
    # missing beak: not clicked -> estimated pointing away from the body centre of its component
    return birds

def head_scale(b, S):
    if b.get('beak') is not None: return float(np.linalg.norm(b['beak'] - b['eye']))
    return 0.11 * S    # no beak click: assumed (recorded)

# ------------------------------------------------------------------ mask edits (family rules)
def edit_mask(mask, fam, birds, S, pose, notes):
    m = mask.copy()
    H, W = m.shape
    for b in birds:
        d = head_scale(b, S)
        if fam == 'wader' and b.get('beak') is not None and pose != 'flying':
            # close the open mouth gap into one dagger beak: convex hull of the mask inside a disc round the tip
            yy, xx = np.mgrid[0:H, 0:W]; rel = np.stack([xx - b['beak'][0], yy - b['beak'][1]], -1).astype(float)
            ua = U(b['eye'] - b['beak']); dist_ = np.linalg.norm(rel, axis=-1); cosang = (rel @ ua) / np.maximum(dist_, 1e-6)
            zone = ((dist_ < 0.9 * d) & (cosang > math.cos(math.radians(28)))).astype(np.uint8)
            pp = np.argwhere((zone > 0) & (m > 0))
            if len(pp) > 20:
                hull = cv2.convexHull(pp[:, ::-1].astype(np.int32)); cv2.fillPoly(m, [hull], 1)
        if fam == 'owl' and b.get('ears'):
            for e in b['ears']:
                x, y = int(round(e[0])), int(round(e[1]))
                near = cv2.distanceTransform((1 - m).astype(np.uint8), cv2.DIST_L2, 3)[np.clip(y, 0, H - 1), np.clip(x, 0, W - 1)]
                if near > 0.02 * S:     # tuft missing from the mask: add a flame from the brow to the tip
                    ied = np.linalg.norm(b['eyes'][-1] - b['eyes'][0]) if len(b['eyes']) > 1 else d
                    eye = b['eyes'][0] if e[0] < b['eye'][0] else b['eyes'][-1]
                    base_c = eye + 0.35 * (e - eye); w = 0.32 * np.linalg.norm(e - eye)
                    n_ = perp(U(e - eye)); poly = np.array([base_c - n_ * w, e, base_c + n_ * w, eye])
                    cv2.fillPoly(m, [np.round(poly).astype(np.int32)], 1); notes.append('ear tuft added to mask (missing)')
    return m

def plumes(b, style, pose, S):
    """wader crest: 1/2/3 tapering plumes behind the head, pointing back and up (family rule)"""
    E = b['eye']; T = b['beak']; d = np.linalg.norm(T - E); back = U(E - T)
    up = np.array([0, -1.0]); P = []
    k = SI[style] + 1
    for j in range(k):
        ang = math.radians(-18 + 17 * j) * (1 if back[0] >= 0 else -1)   # rotate toward up
        R = np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]])
        dirv = U(R @ back + 0.12 * up); L = (1.25 - 0.12 * j) * d
        p0 = E + back * (0.16 + 0.05 * j) * d + up * 0.0 * d; p1 = p0 + dirv * L * 0.5 + up * 0.04 * d; p2 = p0 + dirv * L + np.array([0, 0.12 * d])
        t = np.linspace(0, 1, 24)[:, None]; c = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t ** 2 * p2
        dd = np.gradient(c, axis=0); dd /= np.linalg.norm(dd, axis=1, keepdims=True); nr = np.c_[-dd[:, 1], dd[:, 0]]
        w = (0.11 * d * (1 - t[:, 0]) ** 0.8 + 0.02 * d)[:, None]
        P.append(np.vstack([c + nr * w / 2, (c - nr * w / 2)[::-1]]))
    return P

# ------------------------------------------------------------------ line helpers
def open_curve(P, mask_s, tol=0.4, kind='line', overshoot_ok=True):
    """polyline (may overshoot the silhouette on purpose) -> Bezier, clipped to the designed silhouette"""
    P = dense(P)
    Q = clip_run(P, mask_s) if overshoot_ok else P
    if Q is None or len(Q) < 8: return None
    return curve(kind, open_fit(Q, tol, 1.5), False)

def lens(back_pt, n_belly, ax, t0, t1, ext_fn, depth, power=0.75, n=40):
    """leaf shape touching the back edge at both ends, bulging toward the belly by depth*local width"""
    pts = []
    for s in np.linspace(0, 1, n):
        t = t0 + s * (t1 - t0); p = back_pt + ax * t; e = ext_fn(p)
        if e is None: continue
        lo, hi = e; w = hi - lo
        u = lo + w * depth * (math.sin(math.pi * s) ** power)
        pts.append(p + n_belly * (u - 0.8))  # start just inside the edge
    return np.array(pts) if len(pts) > 8 else None

# ------------------------------------------------------------------ face / feature builders
def eye_set(b, style, fam, mask_s, S, mm, frontal):
    out = []; sty = SI[style]
    d = head_scale(b, S)
    if frontal:
        es = b['eyes']; ied = np.linalg.norm(es[-1] - es[0]) if len(es) > 1 else 0.3 * S
        e = ied / 2
        Dm = dist_in(mask_s)
        for E in es:
            dE = float(Dm[int(np.clip(E[1], 0, Dm.shape[0] - 1)), int(np.clip(E[0], 0, Dm.shape[1] - 1))])
            k = min(1.0, 0.9 * dE / (0.84 * e)) if dE > 0 else 0.6     # eye close to the outline (three-quarter view): shrink the rings
            k = max(k, 0.55)
            out.append(curve('eye_ring', circle_bz(E, 0.84 * e * k, 14), True, 'light'))
            if sty == 2: out.append(curve('eye_ring2', circle_bz(E, 0.62 * e * k, 12), True, 'accent'))
            out.append(curve('iris', circle_bz(E, (0.34 if sty == 2 else 0.46) * e * k, 12), True, 'eye'))
        return out
    E = b['eye']; r = float(np.clip(0.15 * d, 2.8 / mm, 0.07 * S))
    fill = 'accent' if fam in ('raptor', 'owl') else 'mid'
    if sty == 0: out.append(curve('iris', circle_bz(E, r, 12), True, 'eye'))
    else:
        out.append(curve('iris', circle_bz(E, r, 12), True, fill))
        out.append(curve('pupil', circle_bz(E, 0.5 * r, 10), True, 'eye'))
    if sty == 2: out.append(curve('eye_ring', circle_bz(E, 1.45 * r, 14), True, 'light'))
    return out

def profile_head(b, style, fam, mask_s, D, S, mm, pose):
    """eye frame: u forward (to beak tip), v up. Lines in units of d = |beak - eye|."""
    out = []; sty = SI[style]; E = b['eye']; T = b['beak']
    if T is None: return out
    d = np.linalg.norm(T - E); u = U(T - E); v = perp(u)
    if v[1] > 0: v = -v
    F = lambda s, t: E + u * s * d + v * t * d
    r = float(np.clip(0.15 * d, 2.8 / mm, 0.07 * S))
    # gape: from the beak tip back under the eye; ends on the throat edge (overshoot, clipped to the silhouette)
    g = [F(1.04, 0.0), F(0.62, -0.03), F(0.28, -0.08), F(0.02, -0.20), F(-0.12, -0.40)]
    if fam == 'raptor': g = [F(1.04, 0.0), F(0.62, -0.02), F(0.30, -0.06), F(0.08, -0.17), F(-0.02, -0.40)]
    c = open_curve(hermite(np.array(g), False) and samp(hermite(np.array(g)), 12), mask_s, 0.4, 'gape')
    if c: out.append(c)
    if fam == 'raptor':
        # cere / beak base: chord across the beak, bowed toward the tip
        a0, a1 = F(0.56, 0.55), F(0.62, -0.03); mid = F(0.64, 0.2)
        P = samp(hermite(np.array([a0, mid, a1])), 12)
        c = open_curve(P, mask_s, 0.4, 'cere')
        if c: out.append(c)
        if sty >= 0:
            br = [F(-0.22, 0.2), F(-0.05, 0.27), F(0.2, 0.27), F(0.42, 0.24), F(0.64, 0.2)]
            c = open_curve(samp(hermite(np.array(br)), 12), mask_s, 0.4, 'brow')
            if c and (sty >= 1 or True): out.append(c)
    if fam == 'wader' and sty >= 1:
        P = samp(hermite(np.array([F(0.5, -0.01), F(0.32, 0.07), F(0.2, 0.1)])), 12)   # lore line
        c = open_curve(P, mask_s, 0.4, 'lore'); 
        if c: out.append(c)
    if fam == 'songbird' and sty >= 1:
        P = samp(hermite(np.array([F(0.62, 0.25), F(0.55, 0.0), F(0.62, -0.25)])), 12)  # beak base
        c = open_curve(P, mask_s, 0.4, 'beak_base')
        if c: out.append(c)
    return out

def owl_face(b, style, mask_s, D, S, mm):
    """frontal owl face: heart-shaped facial disc (Japanese, Nouveau), eyes, kite beak. Frame from the two eyes."""
    out = []; sty = SI[style]; es = b['eyes']
    if len(es) < 2: return out
    E0, E1 = es[0], es[-1]; M = 0.5 * (E0 + E1); ied = np.linalg.norm(E1 - E0); e = ied / 2
    ex = U(E1 - E0); ey = perp(ex)
    if ey[1] < 0: ey = -ey
    G = lambda x, y: M + ex * x * e + ey * y * e
    # beak: kite from between the eyes down to the beak click
    top = G(0, -0.15)
    if b.get('beak') is not None:
        tip = b['beak']; ty = float(np.dot(tip - M, ey) / e); ty = max(ty, 0.9)
    else: ty = 1.2
    kite = np.array([G(0, -0.25), G(0.30, 0.25), G(0.12, ty - 0.05), G(0, ty + 0.05), G(-0.12, ty - 0.05), G(-0.30, 0.25)])
    out.append(curve('beak', hermite(kite, True, corners=[0, 3]), True, 'accent'))
    if sty >= 1:
        disc = [(0, -0.35), (0.6, -1.3), (1.4, -1.4), (1.95, -0.6), (2.0, 0.4), (1.55, 1.4), (0.8, 2.0), (0, 2.2)]
        pts = [G(x, y) for x, y in disc] + [G(-x, y) for x, y in disc[-2:0:-1]]
        P = samp(hermite(np.array(pts), True, corners=[0]), 14)
        marg = 0.05 * S
        P = pull_inside(P, D, marg)
        out.append(curve('face_disc', closed_fit(P, 0.35, 1.5, corners=[]), True, None))
    return out

def wing_cells(b, style, fam, mask_s, D, S, mm, pose, ax, n_belly):
    """profile / perched wing: leaf-shaped cells that touch the back contour at both ends (family rule: raptor,
    songbird, wader perched). back side = side away from where the beak points."""
    out = []; sty = SI[style]
    E = b['eye']; d = head_scale(b, S)
    tail = b.get('tail')
    if tail is not None: L = float(np.dot(tail - E, ax))
    else:
        yy_, xx_ = np.nonzero(mask_s); L = float(np.max((xx_ - E[0]) * ax[0] + (yy_ - E[1]) * ax[1])) * 0.97
        if True: pass
    if L < 2 * d: return out
    ext = lambda p: run_extent(mask_s, p, n_belly, 0.8 * S)
    back0 = E
    def mk(t0, t1, depth, power, off=0.0):
        pts = []
        for s in np.linspace(0, 1, 40):
            t = t0 + s * (t1 - t0); p = E + ax * t; e = ext(p)
            if e is None: continue
            lo, hi = e; w = hi - lo
            if w < 0.05 * S: continue
            pts.append(p + n_belly * (lo + w * (depth * (math.sin(math.pi * s) ** power) + off) - 1.5 + 6 * (1 - math.sin(math.pi * s))))
        return np.array(pts) if len(pts) > 10 else None
    t0 = 1.4 * d; t1 = 0.93 * L
    specs = [(t0, t1, 0.55, 0.8, 0.0)]
    if sty >= 1: specs.append((t0 + 0.18 * (t1 - t0), t0 + 0.62 * (t1 - t0), 0.38, 0.8, 0.02))
    if sty == 2: specs.append((t0 + 0.48 * (t1 - t0), t1 - 0.02 * (t1 - t0), 0.34, 0.8, 0.02))
    for k, (a, bb, dep, pw, off) in enumerate(specs):
        P = mk(a, bb, dep, pw, off)
        if P is None: continue
        P = dl.gauss_closed(np.vstack([P, P[:1]]), 1)[:-1] if False else P
        c = open_curve(P, mask_s, 0.5, 'wing' if k == 0 else 'wing_covert')
        if c: out.append(c)
    return out

def flight_bands(b, style, mask_s, D, S, mm, birds_center):
    """spread wings (flying pose): chords across each wing at set fractions of its length, bowed toward the tip.
    The wing axis runs from the body centre to the clicked wing tip."""
    out = []; sty = SI[style]
    if not b.get('wings'): return out
    fr = [[0.5], [0.38, 0.65], [0.3, 0.5, 0.7]][sty]
    for w in b['wings']:
        ax = w - birds_center; L = np.linalg.norm(ax)
        if L < 0.15 * S: continue
        ax = ax / L; n = perp(ax)
        for f in fr:
            p = birds_center + ax * f * L
            e = run_extent(mask_s, p, n, 0.5 * S)
            if e is None: continue
            lo, hi = e
            if hi - lo < 0.07 * S: continue
            a0 = p + n * (lo - 3); a1 = p + n * (hi + 3); bow = ax * 0.10 * (hi - lo)
            m_ = 0.5 * (a0 + a1) + bow
            P = samp(hermite(np.array([a0, m_, a1])), 14)
            c = open_curve(P, mask_s, 0.5, 'feather_band')
            if c: out.append(c)
    return out

def scallops(b, style, mask_s, D, S, mm, ax, rows):
    """owl chest: scalloped lines running edge to edge (family rule). rows below the face disc"""
    out = []; es = b['eyes']; E0, E1 = es[0], es[-1]; M = 0.5 * (E0 + E1); ied = np.linalg.norm(E1 - E0); e = ied / 2
    ex = U(E1 - E0); ey = perp(ex)
    if ey[1] < 0: ey = -ey
    ph = 0.95 * e; pw = 1.0 * e
    y0 = 2.9 * e
    feet = b.get('feet'); ylim = max(float(np.dot(f - M, ey)) for f in feet) * 0.92 if feet else 1e9
    for k in range(rows):
        y = y0 + k * ph * 1.35
        if y > ylim - 0.5 * ph: break
        c0 = M + ey * y; ext = run_extent(mask_s, c0, ex, 0.8 * S)
        if ext is None: continue
        lo, hi = ext; lo += 2; hi -= 2
        if hi - lo < 3 * pw: continue
        nsc = max(int(round((hi - lo) / pw)), 3); pw_ = (hi - lo) / nsc
        pts = []; cusps = []
        for j in range(nsc):
            for s in np.linspace(0, 1, 7, endpoint=(j == nsc - 1)):
                x = lo + (j + s) * pw_; yy = 0.55 * pw_ * (1 - abs(math.cos(math.pi * s))) ** 0.9 * 0 + 0.5 * pw_ * math.sin(math.pi * s) ** 0.8
                if s == 0: cusps.append(len(pts))
                pts.append(c0 + ex * x + ey * yy)
        cusps.append(len(pts) - 1)
        P = samp(hermite(np.array(pts), False, corners=cusps), 8)
        # push ends outward to the silhouette (overshoot, then clip)
        P = np.vstack([P[0] - ex * 6, P, P[-1] + ex * 6])
        c = open_curve(P, mask_s, 0.4, 'scallop')
        if c: out.append(c)
    return out

# ------------------------------------------------------------------ main per picture
def design(i):
    t0 = time.time(); notes = []
    man, mk, img, mask0 = load(i)
    fam = man['family']; pose = man['attributes']['pose']; H, W = mask0.shape
    birds = bird_groups(man, mk, mask0)
    S0 = math.sqrt(mask0.sum()); ys, xs = np.nonzero(mask0)
    mm = 180.0 / max(xs.max() - xs.min(), ys.max() - ys.min())
    # fill in missing beaks by estimate
    for b in birds:
        if b.get('beak') is None and fam != 'owl':
            c = np.array([xs.mean(), ys.mean()]); b['beak'] = b['eye'] + U(b['eye'] - c) * 0.1 * S0; notes.append('beak not clicked: assumed outward from body centre')
    # eye clicks that sit on or outside the mask edge are pulled inside (generic robustness rule; recorded)
    D0 = dist_in(mask0)
    for b in birds:
        for key in (('eyes',) if fam == 'owl' else ()):
            pass
        E0 = b['eye']; dd = head_scale(b, S0); need = 0.2 * dd
        if fam != 'owl' and D0[int(np.clip(E0[1], 0, H - 1)), int(np.clip(E0[0], 0, W - 1))] < need:
            q = pull_inside(E0[None, :], D0, need, iters=12)[0]
            if np.linalg.norm(q - E0) > 2: notes.append('eye click %s moved %.0f px inside the mask' % (b.get('name', 'eye'), np.linalg.norm(q - E0)))
            b['eye'] = q
    res = {}; stats = {}
    for st in STYLES:
        sty = SI[st]
        mask = edit_mask(mask0, fam, birds, S0, pose, notes if st == 'minimalist' else [])
        if fam == 'wader' and pose != 'flying':
            m2 = mask.copy()
            for b in birds:
                if b.get('beak') is not None:
                    for P in plumes(b, st, pose, S0): cv2.fillPoly(m2, [np.round(P).astype(np.int32)], 1)
            mask = m2
        # silhouettes per component
        n, lab, stt, _ = cv2.connectedComponentsWithStats(mask)
        curves = []; mask_s = np.zeros_like(mask)
        comps = []
        for c in range(1, n):
            if stt[c, 4] < 0.01 * mask.sum(): continue
            mc = (lab == c).astype(np.uint8); Sc = math.sqrt(mc.sum())
            sil = dl.design_silhouette(mc, st, Sc)
            curves.append(curve('silhouette', sil['bz'], True))
            ms = raster_bz(sil['bz'], mask.shape); mask_s |= ms; comps.append((mc, Sc, sil, ms))
        D = dist_in(mask_s); S = S0
        cuts_avoid = []
        feat = []     # (priority-ordered) feature curves
        for bi, b in enumerate(birds):
            # component of this bird
            cm = None
            for (mc, Sc, sil, ms) in comps:
                if ms[int(np.clip(b['eye'][1], 0, H - 1)), int(np.clip(b['eye'][0], 0, W - 1))] > 0 or cm is None: 
                    cm = (mc, Sc, sil, ms)
                    if ms[int(np.clip(b['eye'][1], 0, H - 1)), int(np.clip(b['eye'][0], 0, W - 1))] > 0: break
            mc, Sc, sil, ms = cm
            frontal = fam == 'owl'
            F = []
            F += eye_set(b, st, fam, ms, Sc, mm, frontal)
            if frontal:
                F += owl_face(b, st, ms, D, Sc, mm)
            else:
                F += profile_head(b, st, fam, ms, D, Sc, mm, pose)
            # body axis & belly side
            E = b['eye']
            if frontal:
                ax = np.array([0, 1.0]) if not b.get('feet') else U(np.mean(b['feet'], 0) - b['eye'])
            elif b.get('tail') is not None: ax = U(b['tail'] - E)
            else: ax = U(np.array([xs.mean(), ys.mean()]) - E)
            if not frontal and b.get('beak') is not None:
                nb = perp(ax); fw = b['beak'] - E
                n_belly = nb if np.dot(nb, fw) > 0 else -nb
                if abs(np.dot(U(nb), U(fw))) < 0.25: n_belly = nb if nb[1] > 0 else -nb
            else: n_belly = perp(ax)
            if not frontal and pose in ('perched', 'profile', 'standing', 'n/a') and fam in ('raptor', 'songbird', 'wader'):
                F += wing_cells(b, st, fam, ms, D, Sc, mm, pose, ax, n_belly)
            if pose == 'flying' and fam in ('raptor', 'wader', 'songbird'):
                cen = 0.5 * (E + b['tail']) if b.get('tail') is not None else E
                F += flight_bands(b, st, ms, D, Sc, mm, cen)
            if frontal and sty >= 1:
                F += scallops(b, st, ms, D, Sc, mm, ax, rows=[0, 2, 4][sty])
            elif frontal and sty == 0:
                F += scallops(b, st, ms, D, Sc, mm, ax, rows=1)
            cuts_avoid.append((tuple(E), 2.2 * head_scale(b, Sc) if not frontal else 3.2 * np.linalg.norm(b['eyes'][-1] - b['eyes'][0]) / 2))
            feat += F
        # structural lines (part cuts, echo, band) per component, kept only when they do not cross features
        struct = []
        for (mc, Sc, sil, ms) in comps:
            head_pt = birds[0]['eye']
            bud = {'owl': dict(minimalist=0, japanese=0, nouveau=0), 'raptor': dict(minimalist=1, japanese=2, nouveau=2),
                   'wader': dict(minimalist=1, japanese=2, nouveau=2), 'songbird': dict(minimalist=1, japanese=1, nouveau=2)}[fam]
            try:
                sc_ = structural(st, mc, Sc, sil, head_pt, 0.12 * Sc, mm, bud, avoid=cuts_avoid, use_echo=(fam != 'owl'), use_band=(sty == 2))
            except Exception as ex_:
                sc_ = []; notes.append(f'structural failed: {ex_}')
            struct += sc_
        # assemble with a crossing filter: priority = features in order, then cuts, echo, band
        keep = []; polys = [samp(c['bz'], 12) for c in curves]
        for c in feat + [s for s in struct if s['kind'] != 'band']:
            if c['closed']: keep.append(c); polys.append(samp(c['bz'], 12)); continue
            P = samp(c['bz'], 12)
            if any(seg_cross(P, Q) for Q in polys[len(curves):]):
                notes.append(f'dropped crossing {c["kind"]}') if st == 'nouveau' else None
                continue
            keep.append(c); polys.append(P)
        curves_all = curves + keep
        bands = [s for s in struct if s['kind'] == 'band']
        if bands:
            # lines that reach the silhouette end on the band instead (T junctions); features crossing the band closed-wise are noted
            inner = (D > 0.028 * S + 2).astype(np.uint8)
            newc = []
            for c in curves_all:
                if c['kind'] == 'silhouette' or c['closed']: newc.append(c); continue
                P = dense(samp(c['bz'], 14)); Q = clip_run(P, inner, 6)
                if Q is None: continue
                # walk ends 2 px further so they meet the band
                for end in (0, -1):
                    pass
                newc.append(curve(c['kind'], open_fit(np.vstack([Q]), 0.4, 1.5), False))
            curves_all = newc
            for bd in bands: curves_all.append(bd)
        res[st] = curves_all
    # outputs
    return dict(man=man, mk=mk, img=img, mask0=mask0, birds=birds, res=res, mm=mm, S=S0, notes=notes, t=time.time() - t0)

def png_for(curves, box, width=700, S=1.0):
    x0, y0, x1, y1 = box; sc = width / (x1 - x0); wire = max(S * 0.0035 * sc / 2 * 1.3, 1)
    out = np.full((int((y1 - y0) * sc), int((x1 - x0) * sc), 3), BG_, np.uint8)
    polys = [((samp(c['bz'], 18) - [x0, y0]) * sc).astype(np.int32).reshape(-1, 1, 2) for c in curves]
    for c, P in zip(curves, polys):
        if c.get('fill') and c['closed']: cv2.fillPoly(out, [P], FILLS[c['fill']], cv2.LINE_AA)
    for c, P in zip(curves, polys):
        w = wire * (1.5 if c['kind'] == 'silhouette' else 1.0)
        col = GOLD_ if c.get('fill') not in ('dark', 'eye') else (110, 190, 230)
        cv2.polylines(out, [P], c['closed'], col, max(int(round(w)), 1), cv2.LINE_AA)
    return out
BG_ = (232, 240, 246); GOLD_ = (24, 96, 160)

def write_all(i, r):
    man, mk, img, mask0, mm, S = r['man'], r['mk'], r['img'], r['mask0'], r['mm'], r['S']
    od = f'{ROOT}/subjects/{i}'; os.makedirs(od, exist_ok=True)
    allc = [c for cv_ in r['res'].values() for c in cv_]
    pts = np.vstack([samp(c['bz'], 6) for c in allc if c['kind'] == 'silhouette'])
    pad = 0.05 * max(np.ptp(pts[:, 0]), np.ptp(pts[:, 1]))
    box = (int(max(pts[:, 0].min() - pad, 0)), int(max(pts[:, 1].min() - pad, 0)), int(min(pts[:, 0].max() + pad, img.shape[1])), int(min(pts[:, 1].max() + pad, img.shape[0])))
    stroke = max(S * 0.0035, 1.5); pngs = {}; stats = {}
    for st, cv_ in r['res'].items():
        js = [dict(kind=c['kind'], closed=c['closed'], fill=c.get('fill'), beziers=[np.round(b, 2).tolist() for b in c['bz']]) for c in cv_]
        json.dump(dict(subject=man['label'], style=st, kind=man['kind'], family=man['family'], units='source pixels', mm_per_px=mm, curves=js), open(f'{od}/{st}.json', 'w'))
        write_svg(f'{od}/{st}.svg', cv_, box, stroke)
        pngs[st] = png_for(cv_, box, 700, S); cv2.imwrite(f'{od}/{st}.png', pngs[st])
        k = {}
        for c in cv_: k.setdefault(c['kind'], [0, 0]); k[c['kind']][0] += len(c['bz']); k[c['kind']][1] += 1
        stats[st] = dict(total_beziers=sum(v[0] for v in k.values()), curves=len(cv_), by_kind=k)
    # contact row: source crop | three
    src = cv2.cvtColor(img[box[1]:box[3], box[0]:box[2]], cv2.COLOR_RGB2BGR); s = 700 / src.shape[1]
    src = cv2.resize(src, (700, int(src.shape[0] * s))); hh = max([src.shape[0]] + [p.shape[0] for p in pngs.values()])
    pad_ = lambda im: cv2.copyMakeBorder(im, 0, hh - im.shape[0], 0, 4, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    cv2.putText(src, i, (8, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
    row = np.hstack([pad_(src)] + [pad_(pngs[s_]) for s_ in STYLES]); cv2.imwrite(f'{od}/contact_row.png', row)
    return box, stats

if __name__ == '__main__':
    ids = [a for a in sys.argv[1:]] or IDS
    for i in ids:
        try:
            r = design(i); box, stats = write_all(i, r)
            print(i, round(r['t'], 1), 's', {k: v['curves'] for k, v in stats.items()}, r['notes'][:3], flush=True)
            json.dump(dict(stats=stats, notes=r['notes'], t=r['t'], box=box), open(f'{ROOT}/subjects/{i}/_run.json', 'w'))
        except Exception as ex:
            import traceback; traceback.print_exc(); print(i, 'FAILED', ex, flush=True)
