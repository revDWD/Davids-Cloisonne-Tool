"""Subject kits: a subject drawing -> polygons in a local mm frame (silhouette bbox top-left = 0,0), by kind.
Everything is a rule on kinds and families; nothing keyed to a picture."""
import numpy as np, cv2
from core import *


class Unusable(Exception): pass


EYE_KINDS = {'eye', 'eye_iris', 'iris', 'pupil', 'eye_pupil', 'highlight', 'eye_ring'}
DROP_KINDS = {'nose', 'mouth', 'jaw', 'tear', 'chest', 'gape', 'ear_inner', 'ear_far', 'tail_ring', 'whisker', 'vein', 'midrib',
              'line', 'texture', 'hatch', 'muzzle', 'brow'}
PATTERN_KINDS = {'crescent', 'spot', 'rosette', 'stripe', 'patch'}
APPEND_KINDS = {'antler', 'horn', 'tusk', 'tail', 'wing', 'crest', 'plume', 'mane', 'beak', 'leg', 'ear', 'fin'}   # parts that may stand outside the silhouette


def curves_of(d, kinds): return [c for c in d['curves'] if c['kind'] in kinds]


def longest_closed(d, kinds=('silhouette',)):
    cs = [c for c in d['curves'] if c['kind'] in kinds and c.get('beziers')]
    if not cs and 'silhouette' in kinds:                       # fallback: the largest closed curve that is not a detail kind
        cs = [c for c in d['curves'] if c.get('closed', True) and c.get('beziers') and c['kind'] not in EYE_KINDS | DROP_KINDS | PATTERN_KINDS]
    if not cs: raise Unusable('no ' + '/'.join(kinds) + ' curve in the subject drawing')
    return max(cs, key=lambda c: poly_area(bez_pts(c)))


def animal_kit(d, scene, f_long):
    """silhouette scaled so its long side is f_long * 300 mm; cleaned by size-relative rules"""
    sil_c = longest_closed(d); pts = bez_pts(sil_c)
    if len(pts) < 8 or poly_area(pts) < 100: raise Unusable('silhouette degenerate')
    src_min = pts.min(0); size = pts.max(0) - src_min; s = f_long * PANEL / float(size.max()); long_mm = f_long * PANEL
    raw = (pts - src_min) * s
    sil = clean_poly(raw, close_mm=float(np.clip(0.02 * long_mm, 2.0, 6.0)), open_mm=1.0, fill_max_mm=0.09 * long_mm)
    if sil is None: raise Unusable('silhouette vanished in cleaning')
    off = sil.min(0); sil = sil - off
    xf = lambda p: (np.asarray(p, float) - src_min) * s - off
    kit = dict(s=s, sil=sil, long=long_mm, w=float(sil[:, 0].max()), h=float(sil[:, 1].max()), xf=xf, notes=[])
    sub = scene.get('subject', {})
    # eye: the scene's eye point, else the first eye curve
    eyec = [c for c in d['curves'] if c['kind'] in EYE_KINDS]
    ep = sub.get('eye')
    if ep is None and eyec: ep = bez_pts(eyec[0]).mean(0)
    kit['r_eye'] = float(np.clip(0.022 * long_mm, 3.0, 5.8))
    kit['eye'] = xf(ep) if ep is not None else None
    kinds_fill = {(c['kind'], c.get('fill')) for c in eyec}
    kit['eye_iris'] = any(f == 'mid' for k, f in kinds_fill)           # a coloured iris exists in the drawing
    kit['eye_hi'] = any(k == 'highlight' for k, f in kinds_fill)
    if ep is None: kit['notes'].append('no eye point: no eye drawn')
    # identity marks: at most two kinds, dark or pale, each clipped to the silhouette
    groups = {}; kit['append'] = []
    for c in d['curves']:
        k = c['kind']
        if k in EYE_KINDS or k in DROP_KINDS or k in PATTERN_KINDS or c is sil_c or not c.get('closed', True) or not c.get('beziers'): continue
        p = smooth_closed(resample_closed(xf(bez_pts(c)), 0.5), 2, 6)
        if k in APPEND_KINDS and poly_area(p) >= 15:
            cp0 = clip_poly(p, sil); inside = poly_area(cp0) / poly_area(p) if cp0 is not None else 0.0
            if inside < 0.7:                                  # mostly outside the silhouette: a part of the animal, drawn behind it
                role = {'dark': 'mark_dark', 'pale': 'mark_pale', 'light': 'mark_pale'}.get(c.get('fill'), 'subject')
                kit['append'].append((role, p, k)); continue
        if c.get('fill') not in ('dark', 'pale', 'light'): continue
        cp = clip_poly(p, sil)
        if cp is None or poly_area(cp) < 15: continue
        groups.setdefault((k, 'mark_dark' if c['fill'] == 'dark' else 'mark_pale'), []).append(cp)
    ranked = sorted(groups.items(), key=lambda kv: -sum(poly_area(p) for p in kv[1]))[:2]
    kit['marks'] = [(role, p, k) for (k, role), ps in ranked for p in ps]
    # species pattern: >= 6 pattern curves in the drawing -> at most 12 identical rings at the drawing's own positions
    pat = [c for c in d['curves'] if c['kind'] in PATTERN_KINDS and c.get('closed', True)]
    sites = []
    if len(pat) >= 6:
        r = float(np.clip(0.028 * long_mm, 5.0, 8.0)); kit['r_ring'] = r
        n_px = 4.0; m = np.zeros((int(np.ceil(kit['h'] * n_px)) + 8, int(np.ceil(kit['w'] * n_px)) + 8), np.uint8)
        cv2.fillPoly(m, [np.round(sil * n_px).astype(np.int32).reshape(-1, 1, 2)], 1)
        dist = cv2.distanceTransform(m, cv2.DIST_L2, 5) / n_px
        cand = sorted(((poly_area(bez_pts(c)), xf(bez_pts(c)).mean(0)) for c in pat), key=lambda t: -t[0])
        for a, p in cand:
            ix, iy = int(p[0] * n_px), int(p[1] * n_px)
            if not (0 <= iy < dist.shape[0] and 0 <= ix < dist.shape[1]) or dist[iy, ix] < 1.25 * r: continue
            if all(np.hypot(*(p - q)) >= 2.7 * r for q in sites): sites.append(p)
            if len(sites) >= 12: break
    kit['pattern'] = sites
    ext = np.vstack([sil] + [p for r, p, kk in kit['append']]); kit['ext'] = (ext.min(0), ext.max(0))
    h = sub.get('head') or {}
    if h.get('box'):
        b = h['box']; kit['head_c'] = xf([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2]); kit['head_r'] = 0.5 * ((b[2] - b[0]) + (b[3] - b[1])) / 2 * s
    elif kit['eye'] is not None:
        kit['head_c'] = kit['eye'].copy(); kit['head_r'] = 0.07 * long_mm
    else:
        kit['head_c'] = None; kit['head_r'] = 0.0
    ct = (scene.get('support') or {}).get('contact')
    if ct is not None:
        c = xf(ct); k = int(np.argmin(np.hypot(*(sil - c).T))); kit['contact'] = sil[k]
        kit['contact_near_bottom'] = bool(sil[k, 1] > kit['h'] * 0.88)
    else: kit['contact'] = None; kit['contact_near_bottom'] = False
    return kit


# ---------------------------------------------------------------- plants
PLANT_ROLE = dict(petal='subject', bud='subject', leaf='leaf', crown='leaf', calyx='leaf', needle='leaf', stem='stem', trunk='stem',
                  branch='stem', twig='stem', centre='accent', center='accent', stamen='accent', pistil='accent', berry='accent', fruit='accent',
                  cone='stem', flower='subject', blossom='subject')


def plant_kit(d, scene, f_long, rot_deg=0.0, mirror=False):
    items = []; allp = []
    for c in d['curves']:
        if c['kind'] in DROP_KINDS or not c.get('beziers'): continue
        p = bez_pts(c, 10)
        if len(p) < 3: continue
        items.append(dict(kind=c['kind'], fill=c.get('fill'), closed=c.get('closed', True), pts=p)); allp.append(p)
    if not items: raise Unusable('no usable curves in the plant drawing')
    A = np.vstack(allp); ctr = (A.min(0) + A.max(0)) / 2
    th = np.radians(rot_deg); R = np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])
    def tf(p):
        q = (p - ctr) @ R.T
        if mirror: q = q * [-1, 1]
        return q
    T = [tf(it['pts']) for it in items]; B = np.vstack(T); lo = B.min(0); size = B.max(0) - lo
    s = f_long * PANEL / float(size.max()); long_mm = f_long * PANEL
    w_stem = float(np.clip(0.014 * long_mm, 2.6, 7.0))
    shapes = []
    for it, q in zip(items, T):
        q = (q - lo) * s
        role = 'accent' if it['fill'] == 'accent' else PLANT_ROLE.get(it['kind'])
        if role is None: role = {'dark': 'dark', 'light': 'light', 'pale': 'light', 'mid': 'subject', 'eye': 'dark'}.get(it['fill'], 'subject')
        if it['closed']:
            if poly_area(q) < 12: continue
            poly = smooth_closed(resample_closed(q, 0.6), 2, 7)
        else:
            if np.hypot(*np.diff(q, axis=0).T).sum() < 6: continue
            poly = stroke_ribbon(q, w_stem if role != 'leaf' else w_stem * 0.8)
        shapes.append(dict(role=role, poly=poly, kind=it['kind'], area=poly_area(poly)))
    if not shapes: raise Unusable('every plant curve was below the size floor')
    if len(shapes) > 26:                                            # budget rule: keep the largest, always keep accents and stems
        keep = sorted(range(len(shapes)), key=lambda i: -(shapes[i]['area'] + (1e5 if shapes[i]['role'] in ('accent', 'stem') else 0)))[:26]
        shapes = [shapes[i] for i in sorted(keep)]
    P = np.vstack([sh['poly'] for sh in shapes]); off = P.min(0)
    for sh in shapes: sh['poly'] = sh['poly'] - off
    P = P - off
    flower = [sh for sh in shapes if sh['role'] in ('subject', 'accent')]
    hc = np.vstack([sh['poly'] for sh in flower]).mean(0) if flower else P.mean(0)
    # the stem base: the lowest point of the stem-like shapes (or of the whole subject)
    stems = [sh['poly'] for sh in shapes if sh['role'] in ('stem',)] or [P]
    S = np.vstack(stems); base = S[np.argmax(S[:, 1])]
    return dict(s=s, shapes=shapes, w=float(P[:, 0].max()), h=float(P[:, 1].max()), long=long_mm, head_c=hc, head_r=0.1 * long_mm,
                base=base, rot=rot_deg, mirror=mirror, outline=P)


# ---------------------------------------------------------------- landscapes
LAYER_ORDER = ['sky', 'far', 'middle', 'near', 'water']


def landscape_items(d, scene):
    layers, accents = [], []
    for c in d['curves']:
        if not c.get('beziers'): continue
        if c['kind'] == 'layer' and c.get('fill') in LAYER_ORDER: layers.append(dict(fill=c['fill'], pts=bez_pts(c, 16), kind='layer'))
        elif c.get('closed', True) and c['kind'] != 'layer': accents.append(dict(fill=c.get('fill'), kind=c['kind'], pts=bez_pts(c, 16)))
    if not layers: raise Unusable('landscape drawing has no layer curves')
    return layers, accents
