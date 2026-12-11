"""plants stage part 2: leaves, stems, flowers, branches, trees, assembly and output."""
import sys; sys.path.insert(0, "/tmp/claude-0/s/847422254891/scratchpad/dct/phase4/stage_plants")
from pl import *
from skimage.graph import MCP_Geometric
from skimage.morphology import skeletonize

FILL_RGB = {'dark': (58, 46, 40), 'mid': (118, 160, 104), 'light': (232, 238, 205), 'accent': (222, 96, 52), 'eye': (30, 25, 22)}

# ------------------------------------------------------------------ leaves
def leaf_curves(c, m, style, anchor=None, tip=None, base=None, vein_scale=1.0, kind='leaf', fill='mid'):
    """outline + midrib + vein pairs. veins run from the midrib to where a ray leaves the (clipped) mask."""
    out = []; o = shape_curve(kind, m, style, fill)
    if o is None: return out
    out.append(o); ys, xs = np.nonzero(m); pts = np.c_[xs, ys].astype(float); cen = pts.mean(0)
    ev, evec = np.linalg.eigh(np.cov((pts - cen).T)); ax = evec[:, 1]
    pr = (pts - cen) @ ax; lo, hi = np.percentile(pr, 0.5), np.percentile(pr, 99.5)
    e0 = pts[np.argmin(np.abs(pr - lo))]; e1 = pts[np.argmax(pr)]
    if tip is not None and base is not None: b, t = np.array(base, float), np.array(tip, float)
    else:
        ref = np.array(anchor, float) if anchor is not None else None
        if ref is not None: b, t = (e0, e1) if np.linalg.norm(e0 - ref) < np.linalg.norm(e1 - ref) else (e1, e0)
        else: b, t = (e0, e1) if e0[1] > e1[1] else (e1, e0)
    L = float(np.linalg.norm(t - b)); wid = float(np.sqrt(ev[0]) * 3.4)
    if L < 8: return out
    try: path = geodesic(m, snap_in(m, b), snap_in(m, t))
    except Exception: path = np.array([b, t])
    path = smooth_path(resamp_open(path, 2.0), max(L / 40 / 2, 2))
    # keep the rib inside the designed outline: stop slightly short of the tip, start at the base
    n_end = max(int(len(path) * 0.97), 4); rib = path[:n_end]
    if path_len(rib) < 6: return out
    out.append(poly_curve('midrib', rib, False, None, 0.006 * L + 0.4))
    npair = int(round(VEIN_PAIRS[style] * vein_scale))
    if npair and L / max(wid, 1) < 5.5:
        D = path_len(path); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
        for k in range(npair):
            f = 0.2 + 0.55 * (k + 0.5) / npair
            i = int(np.searchsorted(d, f * D)); i = min(max(i, 1), len(path) - 2)
            p0 = path[i]; tg = path[i + 1] - path[i - 1]; tg /= np.linalg.norm(tg) + 1e-9
            for sgn in (1, -1):
                dirv = rot(tg, sgn * math.radians(52 - 6 * f * 4))
                q = p0.copy(); last = None
                for s in np.arange(2, 3 * L, 1.5):
                    cand = p0 + dirv * s; x, y = int(round(cand[0])), int(round(cand[1]))
                    if not (0 <= y < m.shape[0] and 0 <= x < m.shape[1]) or not m[y, x]: break
                    last = cand
                if last is None or np.linalg.norm(last - p0) < 0.12 * L: continue
                if np.linalg.norm(last - p0) > 0.6 * L: continue
                out.append(line_curve('vein', p0, last, -0.10 * sgn * (1 if style == 'nouveau' else 0.6)))
    return out

def designed_leaf(c, base, ang, L, style, wr=0.36):
    """a lens leaf from base along ang (radians), length L; used when the picture gives no usable leaf"""
    d = np.array([math.cos(ang), math.sin(ang)]); nr = np.array([-d[1], d[0]]); t = np.linspace(0, 1, 20)
    hw = 0.5 * wr * L * np.sin(math.pi * t ** 0.85) ** (0.9 if style != 'minimalist' else 0.7)
    base = np.asarray(base, float)
    left = base + np.outer(t * L, d) + np.outer(hw, nr); right = base + np.outer(t * L, d) - np.outer(hw, nr)
    P = np.vstack([left, right[::-1][1:-1]])
    out = [poly_curve('leaf', P, True, 'mid', 0.012 * L + 0.3, corners=True)]
    if style != 'minimalist': out.append(line_curve('midrib', base + d * 0.02 * L, base + d * 0.93 * L, 0.0))
    if style == 'nouveau':
        for f in (0.35, 0.6):
            for sg in (1, -1):
                p0 = base + d * f * L; hwf = 0.5 * wr * L * math.sin(math.pi * f ** 0.85) ** 0.9
                out.append(line_curve('vein', p0, p0 + d * 0.22 * L + nr * sg * hwf * 0.92, -0.1 * sg))
    return out, poly_mask(c.shape2, P)

# ------------------------------------------------------------------ whole flower family
def select_heads(c, heads, style, rule_note=True):
    K = HEADS_KEEP[style]
    if len(heads) <= K: return list(heads), []
    hs = sorted(heads, key=lambda h: -h['R']); seed = hs[0]; diag = math.hypot(c.box[2] - c.box[0], c.box[3] - c.box[1])
    rest = hs[1:]; sc = lambda h: h['R'] / seed['R'] - 0.6 * np.linalg.norm(h['c'] - seed['c']) / diag
    rest.sort(key=lambda h: -sc(h)); keep = [seed] + rest[:K - 1]
    return keep, [h for h in heads if not any(h is k for k in keep)]

def find_heads(c, max_frac):
    heads = []
    for name, xy in c.click_list:
        if not name.startswith('flower'): continue
        cm = pick_point_mask(c, name, max_frac)
        if cm is None:
            c.rec['notes'].append(f'{name}: no usable SAM point mask; skipped'); continue
        h = measure_head(c, cm['mask'], xy); h['name'] = name; heads.append(h)
    return heads

def fix_small(h, minR):
    if h['R'] < minR:
        k = minR / h['R']; h['R'] = minR; h['r0'] = max(h['r0'] * k, 0.2 * minR); h['enlarged'] = True
        h['prof'] = np.maximum(h['prof'], 0) * k
    return h

def stem_net(c, P, heads, base, style, wmin, wmax):
    """union of stems from each head to base; geodesic when the mask is thin enough, designed S-curve otherwise"""
    net = np.zeros((c.H, c.W), np.uint8); paths = []; fallbacks = 0
    for h in heads:
        a = snap_in(P, h['c']); b = snap_in(P, base)
        try: p = geodesic(P, a, b)
        except Exception: p = None
        straight = np.linalg.norm(np.array(a) - np.array(b))
        if p is None or path_len(p) > 1.7 * straight or path_len(p) < 0.8 * straight:
            d = np.array(b, float) - np.array(a, float); nr = np.array([-d[1], d[0]]) / max(np.linalg.norm(d), 1)
            t = np.linspace(0, 1, 60)[:, None]; mid = (np.array(a) + np.array(b)) / 2 + nr * 0.06 * np.linalg.norm(d) * (1 if h['c'][0] < base[0] else -1)
            p = (1 - t) ** 2 * np.array(a) + 2 * (1 - t) * t * mid + t ** 2 * np.array(b); fallbacks += 1; w = np.full(len(p), wmin * 1.3)
        else:
            p = smooth_path(resamp_open(p, 2.0), 6); w = widths_along(P, p, wmin, wmax, 8)
            w = np.minimum(w, np.linspace(wmax, wmax, len(w)))
        net |= ribbon(net.shape, p, w); paths.append(p)
    return net, paths, fallbacks

def build_flower(c, style):
    shape = (c.H, c.W); c.shape2 = shape; P = c.P; rng = np.random.default_rng(7)
    box = c.box; bw, bh = box[2] - box[0], box[3] - box[1]
    mm0 = 180.0 / max(bw, bh) if False else c.mm0
    minR = 3.5 / mm0; wmin = MIN_W_MM / mm0
    out = []; info = {}
    kept, dropped = select_heads(c, c.heads, style)
    if dropped: c.rec['dropped'].append(dict(style=style, what='flower heads', n=len(dropped), names=[h['name'] for h in dropped], rule=f'keep {HEADS_KEEP[style]}: largest, then nearest to it'))
    occ = np.zeros(shape, np.uint8); heads_all = np.zeros(shape, np.uint8)
    for h in c.heads: heads_all |= dil(h['mask'], 2)
    hc = []
    for h in kept:
        h = dict(h); fix_small(h, minR)
        if h['elong'] > 1.45 and h['R'] > 0:
            cs, hi = bell_curves(h, style, mm0, c); occ |= dil(h['mask'], 1)
        else:
            cs, hi = flower_curves(h, style, mm0, rng); occ |= disc_mask(shape, h['c'], h['R'] * 1.02)
        hc.append(hi); out += cs
    info['heads'] = hc
    base = c.clicks.get('stem_base')
    S = math.sqrt(area(P))
    leaves_mask = np.zeros(shape, np.uint8); net = np.zeros(shape, np.uint8)
    field = len(c.heads) >= 4
    if base is not None:
        wmax = 0.03 * max(bw, bh)
        net, paths, fb = stem_net(c, P, kept, base, style, wmin, wmax)
        if fb: c.rec['notes'].append(f'{style}: {fb} stem(s) drawn as designed S-curves (mask not a thin stem)')
        # leaves
        lv = []
        if not field:
            rest = opn(P & (1 - dil(heads_all, 2)) & (1 - dil(net, 3)), max(int(0.006 * S), 2))
            cs = comps(rest, int(0.004 * area(P)))
            K = LEAVES_KEEP[style]
            if len(cs) > K: c.rec['dropped'].append(dict(style=style, what='leaf blobs', n=len(cs) - K, rule=f'keep {K} largest'))
            for cc in cs[:K]:
                m = cc['mask'] & (1 - dil(occ, 2)); m = largest(opn(m, 1))
                if area(m) < 0.004 * area(P): continue
                # anchor: closest point of the stem network
                ys, xs = np.nonzero(net); anchor = None
                if len(xs):
                    dm = cv2.distanceTransform(1 - net, cv2.DIST_L2, 3); yy, xx = np.nonzero(m); k = np.argmin(dm[yy, xx]); anchor = (xx[k], yy[k])
                lv.append((m, anchor))
        if not lv:
            c.rec['notes'].append(f'{style}: no extracted leaves; two designed leaves on the main stem')
            p = max(paths, key=path_len); D = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
            Lh = 2.2 * np.mean([h['R'] for h in kept])
            for k, f in enumerate((0.42, 0.62)):
                i = int(np.searchsorted(D, f * D[-1])); i = min(max(i, 1), len(p) - 2); tg = p[i + 1] - p[i - 1]; tg = tg / np.linalg.norm(tg)
                side = 1 if k % 2 == 0 else -1; a = math.atan2(*(rot(-tg if tg[1] > 0 else tg, side * math.radians(48))[::-1]))
                ccs, lm = designed_leaf(c, p[i], a, min(Lh, 0.28 * D[-1]), style); out += ccs; leaves_mask |= lm
        else:
            for m, anchor in lv:
                m2 = m & (1 - leaves_mask)
                out += leaf_curves(c, m2, style, anchor=anchor); leaves_mask |= dil(m2, 1)
        netf = opn(net & (1 - dil(occ, 1)) & (1 - leaves_mask), 1)
        sc = shape_curve('stem', netf, style, 'mid')
        if sc: out.append(sc)
        if style == 'nouveau' and paths:   # whiplash tendril
            p = max(paths, key=path_len); i = int(0.55 * len(p)); tg = p[min(i + 3, len(p) - 1)] - p[i - 3]; tg /= np.linalg.norm(tg)
            nr = np.array([-tg[1], tg[0]]) * (1 if kept[0]['c'][0] < base[0] else -1); r = 0.05 * S
            t = np.linspace(0, 1.15 * 2 * math.pi, 40); ctr = p[i] + nr * (r * 1.3); th0 = math.atan2(*(-nr[::-1]))
            sp = np.array([ctr + (r * (1 - 0.6 * u / t[-1])) * np.array([math.cos(th0 + u), math.sin(th0 + u)]) for u in t])
            tm = poly_mask(shape, np.vstack([sp, sp[::-1]]));
            if area(tm & (leaves_mask | occ)) == 0: out.append(poly_curve('tendril', np.vstack([p[i] + nr * 0.5 * wmin, sp]), False, None, 0.01 * S))
    return out, info

# ------------------------------------------------------------------ leaves family
def build_leaf(c, style):
    shape = (c.H, c.W); c.shape2 = shape; P = c.P; out = []
    tipc = c.clicks.get('leaf_tip'); basec = c.clicks.get('leaf_base') or c.clicks.get('stem_base')
    S = math.sqrt(area(P))
    cs = comps(opn(P, max(int(0.022 * S), 3)), int(0.02 * area(P)))
    K = LEAVES_KEEP[style]
    if len(cs) >= 3:                                  # a spray: twig + several leaves
        c.rec['rules'].append('spray: opening splits leaves from twig; keep largest leaves; twig = geodesic stem_base to leaf_tip')
        keep = cs[:K + 1] if style != 'minimalist' else cs[:2]
        if len(cs) > len(keep): c.rec['dropped'].append(dict(style=style, what='leaves', n=len(cs) - len(keep), rule=f'keep {len(keep)} largest'))
        occ = np.zeros(shape, np.uint8); lvm = []
        for cc in keep:
            m = cc['mask'] & (1 - dil(occ, 1)); m = largest(m)
            lvm.append(m); out += leaf_curves(c, m, style, anchor=basec); occ |= dil(m, 1)
        if tipc is not None and basec is not None:
            try:
                p = geodesic(P | dil(P, 2), snap_in(P, basec), snap_in(P, tipc)); p = smooth_path(resamp_open(p, 2.0), 8)
                tw = ribbon(shape, p, np.full(len(p), MIN_W_MM / c.mm0)) & (1 - dil(occ, 2))
                sc = shape_curve('twig', tw, style, 'dark')
                if sc: out.append(sc)
            except Exception as e: c.rec['notes'].append('twig failed: ' + str(e))
    else:
        c.rec['rules'].append('single leaf: outline + midrib (tip/base clicks) + vein pairs')
        m = largest(P)
        out += leaf_curves(c, m, style, tip=tipc, base=basec if basec is not None else None)
    return out, {}

# ------------------------------------------------------------------ branches
def branch_candidate(c, P, heads_all):
    h = hsv(c.img); H_, S_, V_ = h[..., 0] * 2, h[..., 1] / 255.0, h[..., 2] / 255.0
    green = (H_ > 55) & (H_ < 175) & (S_ > 0.2); bright = (S_ > 0.35) & (V_ > 0.5)
    cand = P & (~green) & (~bright) & (1 - dil(heads_all, 1)).astype(bool)
    return U8(cand)

def build_branch(c, style):
    shape = (c.H, c.W); c.shape2 = shape; P = c.P; rng = np.random.default_rng(11); out = []
    mm0 = c.mm0; minR = 3.5 / mm0; wmin = MIN_W_MM / mm0; box = c.box; bw, bh = box[2] - box[0], box[3] - box[1]
    S = math.sqrt(area(P)); diag = math.hypot(bw, bh)
    # heads and fruit
    heads = []
    for h in c.heads: heads.append(h)
    kept, dropped = select_heads(c, heads, style)
    if dropped: c.rec['dropped'].append(dict(style=style, what='blossoms', n=len(dropped), names=[h['name'] for h in dropped], rule=f'keep {HEADS_KEEP[style]}: largest, then nearest'))
    heads_all = np.zeros(shape, np.uint8)
    for h in c.heads + c.fruits: heads_all |= dil(h['mask'], 2)
    Bc = branch_candidate(c, P, heads_all)
    bases = [v for k, v in c.click_list if k.startswith('stem_base')]
    tip = c.clicks.get('branch_tip')
    if not bases: bases = [c.click_list[0][1]]
    # path cost: prefer candidate branch pixels, allow bridging inside P
    D = cv2.distanceTransform(Bc, cv2.DIST_L2, 5)
    cost = np.full(shape, np.inf, np.float64); cost[P > 0] = 12.0; cost[Bc > 0] = 1.0 / (D[Bc > 0] + 1) ** 1.2 + 0.05
    net = np.zeros(shape, np.uint8); mains = []
    wmax = 0.03 * max(bw, bh)
    for bi, b in enumerate(bases):
        bpix = snap_in(Bc if area(Bc) else P, b)
        mcp = MCP_Geometric(np.where(np.isinf(cost), 1e6, cost)); costs, _ = mcp.find_costs([(bpix[1], bpix[0])])
        if tip is not None and len(bases) == 1: e = snap_in(P, tip)
        else:
            # farthest candidate pixel (cost distance), restricted to the base's own region
            cc = np.where((Bc > 0) & np.isfinite(costs) & (costs < 1e5), costs, -1); idx = np.unravel_index(np.argmax(cc), cc.shape); e = (idx[1], idx[0])
        p, _ = route_through_array(np.where(np.isinf(cost), 1e6, cost), (bpix[1], bpix[0]), (e[1], e[0]), fully_connected=True, geometric=True)
        p = np.array([(x, y) for y, x in p], float); p = smooth_path(resamp_open(p, 2.0), 7)
        w = widths_along(np.maximum(Bc, 0) | (P & (D == 0) & 0), p, wmin, wmax, 10) if area(Bc) else np.full(len(p), wmin)
        w = w * np.linspace(1.0, 0.55, len(w)); w = np.maximum(w, wmin * (0.9 if style == 'minimalist' else 0.8))
        net |= ribbon(shape, p, w); mains.append((p, w))
    # shoots: far ends of the candidate skeleton, by cost distance from the main branch
    nsh = SHOOTS[style]; shoots = []
    if area(Bc) > 200:
        sk = skeletonize(Bc > 0).astype(np.uint8); nb = cv2.filter2D(sk, -1, np.ones((3, 3), np.float32), borderType=cv2.BORDER_CONSTANT) * sk
        ends = np.argwhere((nb == 2) & (sk > 0))
        mainmask = net.copy(); starts = list(zip(*np.nonzero(mainmask)))[::25] or [(bases[0][1], bases[0][0])]
        mcp = MCP_Geometric(np.where(np.isinf(cost), 1e6, cost)); costs, _ = mcp.find_costs(starts)
        sc_ = []
        for (y, x) in ends:
            if np.isfinite(costs[y, x]) and costs[y, x] < 1e5:
                dm = cv2.distanceTransform(1 - mainmask, cv2.DIST_L2, 3)[y, x]
                if dm > 0.08 * diag: sc_.append((costs[y, x], (x, y)))
        sc_.sort(reverse=True); chosen = []
        for _, pt in sc_:
            if all(np.hypot(pt[0] - q[0], pt[1] - q[1]) > 0.14 * diag for q in chosen): chosen.append(pt)
            if len(chosen) >= nsh: break
        for pt in chosen:
            pp, _ = route_through_array(np.where(np.isinf(cost), 1e6, cost), (pt[1], pt[0]), None or (int(starts[0][0]), int(starts[0][1])), fully_connected=True, geometric=True) if False else (None, None)
            # trace from pt back to the main branch following the cost field
            cur = (pt[1], pt[0]); pth = [cur]
            for _ in range(4000):
                if mainmask[cur[0], cur[1]]: break
                y, x = cur; best = None
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        yy, xx = y + dy, x + dx
                        if 0 <= yy < c.H and 0 <= xx < c.W and costs[yy, xx] < costs[y, x] and (best is None or costs[yy, xx] < costs[best]): best = (yy, xx)
                if best is None: break
                cur = best; pth.append(cur)
            sp = np.array([(x, y) for y, x in pth], float)
            if len(sp) > 12:
                sp = smooth_path(resamp_open(sp, 2.0), 6); w = np.linspace(wmin * 0.9, wmin * 0.8, len(sp)) * 1.0
                net |= ribbon(shape, sp, w); shoots.append(sp)
    # fruit
    fr_curves = []; occ = np.zeros(shape, np.uint8)
    for f in c.fruits[:HEADS_KEEP[style]]:
        r = max(f['R'] * 0.85, minR); fr_curves.append(curve('fruit', circle_bz(f['c'], r, 12), True, 'accent')); occ |= disc_mask(shape, f['c'], r * 1.02)
        if style != 'minimalist': fr_curves.append(line_curve('fruit_line', f['c'] + np.array([-0.3 * r, -0.5 * r]), f['c'] + np.array([0.15 * r, 0.3 * r]), 0.2))
    out += fr_curves
    for h in kept:
        h = dict(h); fix_small(h, minR)
        if h['elong'] > 1.7: cs, hi = bell_curves(h, style, mm0, c); occ |= dil(h['mask'], 1)
        else: cs, hi = flower_curves(h, style, mm0, rng); occ |= disc_mask(shape, h['c'], h['R'] * 1.02)
        out += cs
        # twig from the flower to the nearest network pixel
        dm = cv2.distanceTransform(1 - net, cv2.DIST_L2, 3); yy, xx = np.nonzero(net)
        if len(xx):
            dd = (xx - h['c'][0]) ** 2 + (yy - h['c'][1]) ** 2; k = np.argmin(dd); q = np.array([xx[k], yy[k]], float)
            if np.linalg.norm(q - h['c']) > 1.2 * h['R']:
                tw = np.linspace(h['c'], q, 30); net |= ribbon(shape, tw, np.full(30, wmin * 0.75))
    for f in c.fruits[:HEADS_KEEP[style]]:
        dm = cv2.distanceTransform(1 - net, cv2.DIST_L2, 3); yy, xx = np.nonzero(net)
        if len(xx):
            k = np.argmin((xx - f['c'][0]) ** 2 + (yy - f['c'][1]) ** 2); q = np.array([xx[k], yy[k]], float)
            tw = np.linspace(f['c'], q, 30); net |= ribbon(shape, tw, np.full(30, wmin * 0.7))
    # leaves: blobs of P that are neither branch nor flower
    lm = np.zeros(shape, np.uint8)
    rest = opn(P & (1 - dil(net, 3)) & (1 - dil(heads_all, 2)), max(int(0.004 * S), 2)); cs = comps(rest, int(0.006 * area(P)))
    K = LEAVES_KEEP[style]
    # prefer big, but skip mask artefacts that are huge and compact (blocks, fields)
    good = []
    for cc in cs:
        hull = cv2.convexHull(cv2.findNonZero(cc['mask'])); sol = cc['area'] / max(cv2.contourArea(hull), 1)
        if cc['area'] > 0.2 * area(P) and sol > 0.85: c.rec['notes'].append('big compact blob skipped as leaf (block/field)'); continue
        good.append(cc)
    if len(good) > K: c.rec['dropped'].append(dict(style=style, what='leaf blobs', n=len(good) - K, rule=f'keep {K} largest'))
    for cc in good[:K]:
        m = largest(cc['mask'] & (1 - dil(occ, 2)) & (1 - lm))
        if area(m) < 0.004 * area(P): continue
        yy, xx = np.nonzero(m); dmn = cv2.distanceTransform(1 - net, cv2.DIST_L2, 3); k = np.argmin(dmn[yy, xx]); anchor = (xx[k], yy[k])
        out += leaf_curves(c, m, style, anchor=anchor); lm |= dil(m, 1)
    netf = opn(net & (1 - dil(occ, 1)) & (1 - lm), 1)
    sc = shape_curve('branch', netf, style, 'dark')
    if sc: out = [sc] + out
    return out, dict(mains=len(mains), shoots=len(shoots))

# ------------------------------------------------------------------ trees
def cloud_poly(ctr, r, nb, amp, ph, n=72):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False); rr = r * (1 + amp * np.cos(nb * t + ph) * 0.5 + amp * 0.5)
    return np.c_[ctr[0] + rr * np.cos(t), ctr[1] + rr * np.sin(t)]

def build_tree(c, style):
    shape = (c.H, c.W); c.shape2 = shape; P = c.P; out = []; rng = np.random.default_rng(5)
    box = c.box; mm0 = c.mm0; wmin = MIN_W_MM / mm0
    ys, xs = np.nonzero(P)
    if len(xs) == 0: return [], {}
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max(); Wd, Ht = x1 - x0, y1 - y0
    tb = c.clicks.get('trunk_base') or c.clicks.get('trunk') or (xs.mean(), y1)
    tt = c.clicks.get('treetop') or c.clicks.get('crown_top') or (xs.mean(), y0)
    rowsw = P.sum(1).astype(float); rowsw = ndi.gaussian_filter1d(rowsw, 0.01 * Ht)
    conifer = Ht / max(Wd, 1) > 1.7
    c.rec['rules'].append('conifer (tiers)' if conifer else 'broadleaf (crown masses + trunk)')
    info = dict(conifer=bool(conifer))
    if conifer:
        T = TIERS[style]; yt = max(y0, tt[1]); yb = min(y1, tb[1])
        # crown bottom: last row with width >= 25% of max
        wmax_ = rowsw.max(); good = np.nonzero(rowsw > 0.22 * wmax_)[0]; ycb = good.max() if len(good) else yb
        yt0 = yt; ys_ = np.linspace(yt0, ycb, T + 1)
        def cx(y):
            r_ = P[int(min(max(y, 0), c.H - 1))]
            return float(np.mean(np.nonzero(r_)[0])) if r_.any() else float(xs.mean())
        occ = np.zeros(shape, np.uint8); tiers = []
        for i in range(T):
            ya, yb2 = ys_[i], ys_[i + 1]
            rows = P[int(ya):int(yb2) + 1]
            hw = np.percentile([(np.nonzero(r)[0].max() - np.nonzero(r)[0].min()) / 2 for r in rows if r.any()] or [5], 85) if len(rows) else 5
            xc = cx((ya + yb2) / 2); h_ = yb2 - ya; sag = 0.18 * h_ if style != 'minimalist' else 0.08 * h_
            ov = 0.55 * h_
            ptsl = [(xc, ya - (ov if i else 0) * 0.0 + (0 if i == 0 else -0.35 * h_)), (xc + hw, yb2), (xc + hw * 0.5, yb2 - sag * 0.2), (xc, yb2 - sag), (xc - hw * 0.5, yb2 - sag * 0.2), (xc - hw, yb2)]
            if style == 'nouveau': ptsl = [(xc, ptsl[0][1]), (xc + hw * 1.0, yb2 + 0.05 * h_), (xc + hw * 0.55, yb2 - sag * 0.5), (xc, yb2 - sag), (xc - hw * 0.55, yb2 - sag * 0.5), (xc - hw * 1.0, yb2 + 0.05 * h_)]
            # sagging bottom edge as dense curve
            top = np.array(ptsl[0], float); R_ = np.array(ptsl[1], float); L_ = np.array(ptsl[5], float)
            tt_ = np.linspace(0, 1, 20)[:, None]; mid = np.array([xc, yb2 - sag])
            bot = (1 - tt_) ** 2 * R_ + 2 * (1 - tt_) * tt_ * (mid + np.array([0, -0.2 * sag])) + tt_ ** 2 * L_
            poly = np.vstack([top[None], R_[None], bot[1:-1], L_[None]])
            tiers.append(poly_mask(shape, poly))
        for i, tm in enumerate(tiers):
            m = tm & (1 - occ); occ |= dil(tm, 0)
            cu = shape_curve('crown', m, style, 'mid' if i % 2 == 0 else 'light')
            if cu: out.append(cu)
        # trunk: stub below the crown and the bottom tier
        path = np.array([[tb[0], tb[1]], [cx(ycb), ycb - 0.04 * Ht]], float); w = np.array([wmin * 1.6, wmin * 1.2])
        pt = np.linspace(path[0], path[1], 30); tr = ribbon(shape, pt, np.linspace(wmin * 1.7, wmin * 1.2, 30)) & (1 - occ)
        cu = shape_curve('trunk', tr, style, 'dark')
        if cu: out.append(cu)
        info.update(tiers=T)
    else:
        # crown/trunk split: crown bottom = last row whose width is >= 45% of the widest row
        wmax_ = rowsw.max(); good = np.nonzero(rowsw > 0.45 * wmax_)[0]; ycb = int(good.max()) if len(good) else int(y1)
        crown = P.copy(); crown[ycb + 1:] = 0
        crown = ndi.binary_fill_holes(cls(crown, max(int(0.03 * Wd), 3))).astype(np.uint8)
        K = CROWN_MASSES[style]; Dm = cv2.distanceTransform(crown, cv2.DIST_L2, 5); rem = crown.copy(); masses = []
        r_first = None
        for k in range(K):
            Dk = cv2.distanceTransform(rem, cv2.DIST_L2, 5); yy, xx = np.unravel_index(np.argmax(Dk), Dk.shape); r = Dk[yy, xx]
            if r_first is None: r_first = r
            if r < 0.22 * r_first: break
            rr = r * 1.18; masses.append((np.array([xx, yy], float), rr)); rem[disc_mask(shape, (xx, yy), rr * 1.05) > 0] = 0
        occ = np.zeros(shape, np.uint8)
        amp = dict(minimalist=0.10, japanese=0.20, nouveau=0.16)[style]; nb = dict(minimalist=5, japanese=6, nouveau=7)[style]
        for j, (ctr, rr) in enumerate(masses):
            pm = poly_mask(shape, cloud_poly(ctr, rr, nb, amp, rng.random() * 6.28)) & crown & (1 - dil(occ, 1)) if False else poly_mask(shape, cloud_poly(ctr, rr, nb, amp, rng.random() * 6.28)) & (1 - dil(occ, 1))
            occ |= poly_mask(shape, cloud_poly(ctr, rr, nb, amp, 0)) * 0 | pm
            cu = shape_curve('crown', pm, style, ['mid', 'light', 'mid', 'accent'][j % 4] if style != 'minimalist' else ['mid', 'light'][j % 2])
            if cu: out.append(cu)
            if style == 'nouveau' and j < 3:   # leaf-spray line inside the mass
                a0 = ctr + np.array([-0.4 * rr, 0.1 * rr]); a1 = ctr + np.array([0.45 * rr, -0.1 * rr])
        cov = area(crown & occ) / max(area(crown), 1); info.update(masses=len(masses), crown_cover=float(cov))
        c.rec['notes'].append(f'{style}: {len(masses)} crown masses cover {cov:.0%} of the crown mask')
        # trunk + two forks
        tbp = snap_in(P, tb); cpt = np.array(masses[0][0] if masses else (xs.mean(), y0), float)
        top_pt = (cpt[0], min(ycb, cpt[1] + masses[0][1] * 0.6)) if masses else (xs.mean(), ycb)
        try:
            p = geodesic(P, tbp, snap_in(P, top_pt)); p = smooth_path(resamp_open(p, 2.0), 8)
            w = widths_along(P, p, wmin * 1.3, 0.12 * Wd, 10)
        except Exception:
            p = np.linspace(tbp, top_pt, 40); w = np.full(40, wmin * 2)
        trunk = ribbon(shape, p, w)
        for (ctr, rr) in sorted(masses[1:], key=lambda t: -t[1])[:2 if style != 'nouveau' else 3]:
            q0 = p[int(0.7 * len(p))]; mid = (q0 + ctr) / 2 + np.array([0, 0.1 * rr]); tt_ = np.linspace(0, 1, 30)[:, None]
            br = (1 - tt_) ** 2 * q0 + 2 * (1 - tt_) * tt_ * mid + tt_ ** 2 * ctr
            trunk |= ribbon(shape, br, np.linspace(wmin * 1.4, wmin * 0.9, 30))
        trunk = opn(trunk & (1 - dil(occ, 1)), 1)
        cu = shape_curve('trunk', trunk, style, 'dark')
        if cu: out.append(cu)
    return out, info
