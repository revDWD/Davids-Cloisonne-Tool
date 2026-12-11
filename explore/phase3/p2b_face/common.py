"""common.py - silhouette + budgeted structural lines + output, shared by all subjects."""
from fc import *
import cv2

def snap(p, poly):
    d = np.linalg.norm(poly - np.asarray(p, float), axis=1); return poly[int(np.argmin(d))]

def silhouette_curves(mask, style, S, extra_mask=None):
    sil = dl.design_silhouette(mask, style, S)
    return sil

def structural(style, mask, S, sil, head, head_r, mm, budgets, avoid=(), use_echo=True, use_band=True):
    """part cuts (budget), echo (Japanese), band (Nouveau); drops lines near 'avoid' points (face keep-out centres, radius)"""
    curves = []; ch = dl.CHAR[style]; mk = dl.close_mask(mask, ch, S); q = sil['q']
    lines = dl.part_cuts(mk, q, sil['ds'], S, budgets[style], head, head_r)
    for ln in lines:
        pts = dl.resample_open(ln['pts'], 0.003 * S)
        if any(np.min(np.linalg.norm(pts - np.asarray(c), axis=1)) < r for c, r in avoid): continue
        curves.append(curve('cut', dl.fit_open(pts, 0.004 * S), False))
    if style == 'japanese' and use_echo:
        e = dl.echo_line(mk, S)
        if e is not None:
            curves.append(curve('echo', dl.fit_open(dl.resample_open(e, 0.004 * S), 0.005 * S), False))
    if style == 'nouveau' and use_band:
        for c in dl.offset_contour(mk, 0.028 * S, S):
            p, ds = dl.resample_closed(dl.orient_ccw(c), 0.003 * S); p = dl.gauss_closed(p, 0.03 * S / ds)
            curves.append(curve('band', dl.fit_closed(p, np.full(len(p), 0.007 * S), []), True))
    return curves

def finish(name, results, mask, img, S, mm, outdir, prev_dir, pad=0.05, wire_rel=0.0035, extra_box=None, head_box=None):
    """results: {style: curves}. writes svg/json/png per style and the contact sheets"""
    os.makedirs(outdir, exist_ok=True)
    ys, xs = np.nonzero(mask); p = int(pad * max(xs.max() - xs.min(), ys.max() - ys.min()))
    box = (max(xs.min() - p, 0), max(ys.min() - p, 0), min(xs.max() + p, mask.shape[1]), min(ys.max() + p, mask.shape[0]))
    if extra_box:
        box = (min(box[0], extra_box[0]), min(box[1], extra_box[1]), max(box[2], extra_box[2]), max(box[3], extra_box[3]))
    x0, y0, x1, y1 = box; sc = 700 / (x1 - x0); stroke = max(S * wire_rel, 1.5)
    pngs = {}; hpngs = {}; stats = {}
    for st, cv_ in results.items():
        write_svg(f'{outdir}/{name}_{st}.svg', cv_, box, stroke); write_json(f'{outdir}/{name}_{st}.json', name, st, cv_, mm)
        im = render(cv_, box, 700, stroke * sc / 2 * 1.3)
        cv2.imwrite(f'{outdir}/{name}_{st}.png', im); pngs[st] = im
        if head_box:
            hx0, hy0, hx1, hy1 = head_box
            hpngs[st] = render(cv_, head_box, 700, stroke * (700 / (hx1 - hx0)) / 2 * 1.3)
        k = {}
        for c in cv_: k.setdefault(c['kind'], [0, 0]); k[c['kind']][0] += len(c['bz']); k[c['kind']][1] += 1
        stats[st] = dict(total_beziers=sum(v[0] for v in k.values()), by_kind=k)
    # contact sheet: previous | new, rows
    def lab(im, t):
        im = im.copy(); cv2.putText(im, t, (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (50, 50, 50), 2, cv2.LINE_AA); return im
    prev = {}
    for st in results:
        f = f'{prev_dir}/{name}_{st}.png'
        pim = cv2.imread(f)
        if pim is not None:
            # previous png was rendered on box without extras at width 900; re-render-crop to the same box is not possible, just fit
            pim = cv2.resize(pim, (700, int(pim.shape[0] * 700 / pim.shape[1]))); prev[st] = pim
    names = {'minimalist': 'Minimalist', 'japanese': 'Japanese-inspired', 'nouveau': 'Art Nouveau'}
    rows = []
    h = max([i.shape[0] for i in pngs.values()] + [i.shape[0] for i in prev.values()])
    pad_ = lambda i: cv2.copyMakeBorder(i, 0, h - i.shape[0], 0, 4, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    rows.append(np.hstack([pad_(lab(prev[s], 'before: ' + names[s])) for s in results if s in prev]))
    rows.append(np.hstack([pad_(lab(pngs[s], 'new: ' + names[s])) for s in results]))
    cv2.imwrite(f'{outdir}/{name}_contact.png', np.vstack(rows))
    if head_box:
        hh = max(i.shape[0] for i in hpngs.values()); 
        pic = cv2.cvtColor(img[head_box[1]:head_box[3], head_box[0]:head_box[2]], cv2.COLOR_RGB2BGR); pic = cv2.resize(pic, (700, int(pic.shape[0] * 700 / pic.shape[1])))
        hh = max(hh, pic.shape[0])
        pp = lambda i: cv2.copyMakeBorder(i, 0, hh - i.shape[0], 0, 4, cv2.BORDER_CONSTANT, value=(255, 255, 255))
        cv2.imwrite(f'{outdir}/{name}_head.png', np.hstack([pp(lab(pic, 'picture'))] + [pp(lab(hpngs[s], names[s])) for s in results]))
    return stats, box
