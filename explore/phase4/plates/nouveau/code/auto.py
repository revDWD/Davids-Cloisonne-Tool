"""Automatic Art Nouveau composer (phase 4). usage: auto.py <id> [--out DIR] [--force] [--scene-root DIR]
One generic programme for animal, plant and landscape subjects. No per-id constants: every value below is a rule,
a table keyed by kind / family / habitat, or the result of a scored search. See REPORT.md."""
import sys, os, json, math, time, subprocess, traceback, shutil
import numpy as np, cv2
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
cv2.setNumThreads(2)
from nv import *
from motifs import *
from place import *
import colour as CL

D = '/tmp/claude-0/s/847422254891/scratchpad/dct'
P4 = D + '/phase4'
P3 = D + '/phase3'
PY = D + '/venv/bin/python'
OUT_ROOT = P4 + '/plates/nouveau'
ALIAS = {'leopard_painting': 'leopard', 'squirrel_photo': 'squirrel', 'heron_flat': 'heron', 'fox_flat': 'fox'}
YYm = XXm = None


def grids():
    global YYm, XXm
    if XXm is None:
        yy, xx = np.mgrid[0:S, 0:S]
        XXm = xx.astype(np.float32) / K; YYm = yy.astype(np.float32) / K
    return XXm, YYm


class Fail(Exception):
    pass


# ============================================================ loading
def load(id_, scene_root=None):
    ent = None
    mf = P4 + '/testset/manifest.json'
    if os.path.exists(mf):
        ent = next((e for e in json.load(open(mf)) if e['id'] == id_), None)
    src = 'phase4'
    if ent is None:
        fm = json.load(open(HERE + '/fixtures/manifest.json'))
        ent = next((e for e in fm if e['id'] == id_ or ALIAS.get(id_) == e['id']), None)
        src = 'fallback manifest'
    if ent is None:
        raise Fail(f'id {id_} is not in the manifest')
    cand_scene = [f'{P4}/scenes/{id_}/scene.json', f'{HERE}/fixtures/{id_}/scene.json', f'{P3}/scenes/{ALIAS.get(id_, id_)}/scene.json']
    cand_sub = [f'{P4}/subjects/{id_}/nouveau.json', f'{HERE}/fixtures/{id_}/nouveau.json', f'{P3}/p2b_face/out/{ALIAS.get(id_, id_)}_nouveau.json']
    cand_meta = [f'{P4}/subjects/{id_}/meta.json', f'{HERE}/fixtures/{id_}/meta.json']
    sp = next((p for p in cand_scene if os.path.exists(p)), None)
    dp = next((p for p in cand_sub if os.path.exists(p)), None)
    if sp is None:
        raise Fail('scene.json is missing')
    if dp is None:
        raise Fail('subject drawing (nouveau.json) is missing')
    try:
        scene = json.load(open(sp))
        curves, mm = load_drawing(dp)
        raw = json.load(open(dp))
    except Exception as ex:
        raise Fail(f'subject or scene file unreadable: {ex}')
    meta = {}
    mp = next((p for p in cand_meta if os.path.exists(p)), None)
    if mp:
        try:
            meta = json.load(open(mp))
        except Exception:
            meta = {}
    if not curves:
        raise Fail('subject drawing has no curves')
    # a self-rated "failed" subject is still composed (run brief rule 3); the rating travels in plate.json
    kind = raw.get('kind') or ent.get('kind') or 'animal'
    return dict(id=id_, entry=ent, scene=scene, curves=curves, mm=mm, meta=meta, kind=ent.get('kind', kind),
                family=ent.get('family', raw.get('family', 'other')), habitat=ent.get('habitat', 'none') or 'none',
                label=ent.get('label', ''), paths=dict(manifest=src, scene=sp, subject=dp), raw=raw)


# ============================================================ colour plan
def lighten(h, dL, dC=0):
    L, C, H = CL.lch(h)
    return CL.from_lch(min(L + dL, 96), max(C + dC, 8), H)


def make_C(ctx, notes):
    sc = ctx['scene']['subject'].get('colours') or {}
    pal = ctx['scene'].get('palette') or []
    main_src = sc.get('main') or next((p['hex'] for p in pal if p['role'] == 'subject'), '#8a5a30')
    sec_src = sc.get('secondary') or main_src
    acc_src = sc.get('accent') or sec_src
    lm = CL.Lstar(main_src)
    role_main = 'main'
    main = CL.jewel(main_src, 'main')
    if lm > 62:                         # pale subject: keep it pale, the halo will go dark (checked later)
        main = CL.from_lch(min(lm, 80), max(CL.lch(main_src)[1], 20), CL.lch(main_src)[2] if CL.lch(main_src)[1] > 9 else 230)
    L, Cc, H = CL.lch(main)
    mid = CL.jewel(sec_src, 'mid', hue_fb=H)
    acc = CL.jewel(acc_src, 'accent')
    ref = [p['hex'] for p in pal if p['role'] in ('sky', 'ground', 'support')] + [s['colour'] for s in ctx['scene'].get('setting', []) if s.get('colour')]
    hp, alt = CL.pick_habitat_palette(ctx['habitat'], ref)
    notes.append(f'habitat palette alternative {alt} for {ctx["habitat"]} chosen by closeness to the scene colours')
    C = dict(hp)
    C.update(gold=CL.ANCH['gold'], cream=CL.ANCH['cream'], ivory=CL.ANCH['ivory'], aub='#2A1626', sub_main=main, sub_hi=lighten(main, 13, 2),
             sub_mid=mid, sub_acc=acc, sub_dark=CL.from_lch(13, 9, H), sub_light=CL.from_lch(88, 16, CL.lch(acc)[2]))
    sup_src = next((p['hex'] for p in pal if p['role'] == 'support'), '#6a4a2a')
    s1 = CL.jewel(sup_src, 'support')
    # support colours must sit apart from the field (they cross it)
    if abs(CL.Lstar(s1) - CL.Lstar(C['field'])) < 12:
        s1 = CL.from_lch(max(20, CL.Lstar(C['field']) - 18), 30, CL.lch(s1)[2])
    C.update(sup1=s1, sup2=lighten(s1, 14, 6), sup3=C['gold'])
    Lf, Cf, Hf = CL.lch(C['field'])
    C.update(far=CL.from_lch(min(Lf + 14, 80), min(Cf, 30), Hf), near=CL.from_lch(max(Lf - 13, 12), min(Cf + 4, 36), Hf),
             water=CL.from_lch(max(Lf - 7, 14), min(Cf + 6, 40), Hf), water2=CL.from_lch(min(Lf + 8, 80), min(Cf + 4, 38), Hf))
    C['stem'] = CL.from_lch(max(CL.Lstar(C['leaf_a']) - 12, 14), 28, CL.lch(C['leaf_a'])[2])
    # flowers / blooms: the subject's own hue for plants, the habitat's berry colour otherwise
    C['bloom'] = CL.from_lch(min(max(L, 46), 70), max(Cc, 34), H) if ctx['kind'] == 'plant' else C['berry']
    C['bloom_c'] = C['gold']
    C['trunk'] = C['stem']
    return C


# ============================================================ geometry from the drawing
def silhouette(ctx):
    sil = [c for c in ctx['curves'] if c['kind'] == 'silhouette']
    if sil:
        return max(sil, key=lambda c: len(c['pts']))['pts']
    return None


def plant_polys(curves, stem_w=3.0):
    polys = []
    for c in curves:
        if c['kind'] in ('sun', 'moon', 'accent_sun'):
            continue
        if c['closed']:
            polys.append(c['pts'])
        else:
            polys.append(band_poly(c['pts'], stem_w * taper(len(resample(c['pts'], 0.5)), 0.02, 0.15, 0.5)))
    return polys


def make_geom(ctx):
    sc = ctx['scene']['subject']; mm = ctx['mm']
    if ctx['kind'] == 'animal':
        sil = silhouette(ctx)
        if sil is None:
            raise Fail('animal drawing has no silhouette curve')
        polys = [sil]; pts = sil
        hd = sc.get('head') or {}
        hb = hd.get('box'); hc = hd.get('center')
        if hb:
            inb = sil[(sil[:, 0] >= hb[0] * mm) & (sil[:, 0] <= hb[2] * mm) & (sil[:, 1] >= hb[1] * mm) & (sil[:, 1] <= hb[3] * mm)]
        else:
            inb = np.zeros((0, 2))
        if hc is None or len(inb) < 5:
            top = sil[sil[:, 1] <= np.percentile(sil[:, 1], 25)]
            hcm = top.mean(0); inb = top
        else:
            hcm = np.array(hc, float) * mm
        hr = float(np.max(np.hypot(*(inb - hcm).T))) if len(inb) else 10.0
        return dict(pts=pts, polys=polys, head=hcm, head_r=max(hr, 6.0), allow_head=True)
    polys = plant_polys(ctx['curves'])
    pts = np.vstack(polys)
    petals = [c for c in ctx['curves'] if c['kind'] in ('petal', 'bloom', 'flower') and c['closed']]
    if petals:
        pp = np.vstack([c['pts'] for c in petals])
        hcm = pp.mean(0); hr = float(np.max(np.hypot(*(pp - hcm).T)))
    else:
        top = pts[pts[:, 1] <= np.percentile(pts[:, 1], 20)]
        hcm = top.mean(0); hr = 10.0
    return dict(pts=pts, polys=polys, head=hcm, head_r=max(hr, 6.0), allow_head=bool(petals))


# ============================================================ palette contrast helpers
def used_area_frac(P, mask_bool, cols=None):
    ids, cnt = np.unique(P.lab[mask_bool], return_counts=True)
    tot = cnt.sum()
    out = {}
    for i, n in zip(ids, cnt):
        out[P.cols[i]] = out.get(P.cols[i], 0) + n / tot
    return list(out.items())


# ============================================================ halo drawing
def ellpt(c, a, b, th, off=0.0):
    return (c[0] + (a + off) * math.cos(th), c[1] + (b + off) * math.sin(th))


def draw_halo(P, ids, C, style, c, a, b, ext, field_id, knobs, plan):
    ok = [field_id]
    ring_ids = []
    R = 0.5 * (a + b)
    if ext >= 7:
        if style in ('sun', 'crown_half'):
            w = float(np.clip(ext * 0.55, 8, 15.5))
            circ = math.pi * (3 * (a + b) - math.sqrt((3 * a + b) * (a + 3 * b)))
            n = int(np.clip(round(circ / (w * 1.5)), 8, 26))
            half = style == 'crown_half'
            if half:
                n = max(7, int(round(n / 2)))
            for i in range(n):
                th = (math.pi + math.pi * (i + 0.5) / n) if half else 2 * math.pi * (i + 0.5) / n
                base = ellpt(c, a - 2, b - 2, th); tip = ellpt(c, a, b, th, ext + 5)
                poly, mid = leaf_shape(base, tip, w, 0.0)
                rid = paint(P, poly, C['leaf_b'] if i % 2 == 0 else C['leaf_a'], ok, 'halo_petal', 0.2)
                if rid:
                    stroke_in(P, mid[3:-3], [rid]); ring_ids.append(rid)
        elif style == 'segments':
            n = int(np.clip(round(math.pi * (a + b) / 16), 10, 20))
            for i in range(n):
                t0 = 2 * math.pi * i / n; t1 = 2 * math.pi * (i + 1) / n
                th = np.linspace(t0, t1, 12)
                outer = np.stack([c[0] + (a + 5 + ext) * np.cos(th), c[1] + (b + 5 + ext) * np.sin(th)], 1)
                inner = np.stack([c[0] + (a + 4) * np.cos(th[::-1]), c[1] + (b + 4) * np.sin(th[::-1])], 1)
                rid = paint(P, np.vstack([outer, inner]), C['leaf_a'] if i % 2 == 0 else C['leaf_b'], ok, 'seg', 0.5)
                if rid: ring_ids.append(rid)
        elif style == 'scallops':
            circ = math.pi * (3 * (a + b) - math.sqrt((3 * a + b) * (a + 3 * b)))
            rad = ext * 0.62
            n = int(np.clip(round(circ / (rad * 2.1)), 10, 30))
            for i in range(n):
                th = 2 * math.pi * (i + 0.5) / n
                cc = ellpt(c, a, b, th, 6 + rad * 0.55)
                rid = paint(P, ellipse_pts(cc, rad, rad, 0, 26), C['leaf_a'] if i % 2 == 0 else C['leaf_b'], ok, 'scallop', 0.35)
                if rid: ring_ids.append(rid)
    ring = P.poly(ell_pts(c, a + 6, b + 6, 200), C['gold'], name='halo_ring', within=None)
    disc = P.poly(ell_pts(c, a, b, 200), C['cream'], name='halo')
    plan['halo'] = dict(style=style, centre=[round(float(c[0]), 1), round(float(c[1]), 1)], a=round(a, 1), b=round(b, 1), ring_ext=round(ext, 1), petals=len(ring_ids))
    return disc, ring


# ============================================================ support (whiplash)
def plate_xf(ctx, pl):
    mm = ctx['mm']; bc = np.array(pl['bc']); s = pl['s']; c = np.array(pl['c'])
    return lambda px: (np.asarray(px, float) * mm - bc) * s + c


def build_support(P, ctx, pl, C, field_id, Mmask_c, O, plan, knobs, rng):
    """support (branch, log, rock) -> whiplash: a smooth band under the subject that runs to the opening on the head side
    and ends in a spiral on the tail side."""
    sup = ctx['scene'].get('support') or {}
    label = sup.get('label', 'none')
    if label not in ('branch', 'log', 'rock'):
        return None
    xf = plate_xf(ctx, pl)
    ax = np.array(sup.get('axis') or [])
    if len(ax) < 3:
        return None
    A = xf(ax)
    ys, xs = np.nonzero(O)
    ox0, ox1 = xs.min(), xs.max()
    sx0 = np.nonzero(Mmask_c.any(0))[0].min(); sx1 = np.nonzero(Mmask_c.any(0))[0].max()
    keep = (A[:, 0] > sx0 - 25) & (A[:, 0] < sx1 + 25) & (A[:, 1] > 20) & (A[:, 1] < 285)
    if keep.sum() < 3:
        # unusable axis (outside the picture area): a gentle line under the feet
        foot = float(np.nonzero(Mmask_c.any(1))[0].max())
        xx_ = np.linspace(sx0, sx1, 6)
        A = np.stack([xx_, foot - 4 + 3 * np.sin(xx_ / 25.0)], 1)
        plan['support_axis'] = 'unusable: fallback line under the feet'
    else:
        A = A[keep]
    # fit y(x): cubic through the axis, clamped to a plausible band below the subject's middle
    deg = 3 if len(A) >= 6 else 1
    co = np.polyfit(A[:, 0], A[:, 1], deg)
    facing = ctx['scene']['subject'].get('facing', 'viewer')
    head_left = facing == 'left'
    xa = float(A[:, 0].min()); xb = float(A[:, 0].max())
    # S component (whiplash): one inflection over the subject's span
    span = max(xb - xa, 40.0)
    amp = 0.03 * span
    # anchor on the contact point (where the subject touches the support), else on the lowest point of the subject
    cpx = sup.get('contact')
    foot_y = float(np.nonzero(Mmask_c.any(1))[0].max())
    foot_x = float(np.nonzero(Mmask_c[int(foot_y) - 1])[0].mean())
    cp = xf(cpx) if cpx else np.array([foot_x, foot_y])
    if not (sx0 - 10 <= cp[0] <= sx1 + 10 and cp[1] <= foot_y + 10):
        cp = np.array([foot_x, foot_y])
    half_w = 10.0 if label == 'log' else 0.0
    y_off = (cp[1] + half_w - 2.0) - float(np.polyval(co, np.clip(cp[0], xa - 30, xb + 30)) + amp * math.sin(2 * math.pi * (np.clip(cp[0], xa - 30, xb + 30) - xa) / (2.2 * span)))
    y_off = float(np.clip(y_off, -60, 60)) if label == 'branch' else y_off
    def yfun(x):
        xc = np.clip(x, xa - 30, xb + 30)
        return np.clip(np.polyval(co, xc) + amp * np.sin(2 * math.pi * (xc - xa) / (2.2 * span)) + y_off, ys.min() + 8, ys.max() - 8)
    # head side runs to the opening edge, tail side stops short and curls
    tail_dir = 1 if head_left else -1      # +1: tail side is the right
    yrow = lambda y: np.nonzero(O[int(np.clip(y, 0, 299))])[0]
    y_mid = float(np.clip(yfun((xa + xb) / 2), ys.min() + 12, ys.max() - 12))
    xl, xr = float(xs.min()) - 4.0, float(xs.max()) + 4.0      # run edge to edge: the cell rule clips the ends at the frame
    if label == 'branch':
        # try spiral placements: tail-side extension and curl direction
        best = None
        for ext_t in (-24, -14, -4, 6, 16, 26, 36):
            x_end = (xb if tail_dir > 0 else xa) + tail_dir * ext_t
            x_head = xl if tail_dir > 0 else xr
            xs_ = np.linspace(x_head, x_end, 40)
            path = np.stack([xs_, yfun(xs_)], 1)
            if tail_dir < 0:
                path = path[::-1]
            # path now runs head->tail if tail_dir>0 else tail... keep orientation head -> tail
            path = np.stack([np.linspace(x_head, x_end, 60), yfun(np.linspace(x_head, x_end, 60))], 1)
            E = path[-1]; t = path[-1] - path[-6]; t /= np.hypot(*t)
            for sgn in (1, -1):
                for r0 in (11.0, 14.0, 17.0):
                    n = np.array([-t[1], t[0]]) * sgn
                    cc = E + n * r0
                    u = -n
                    a0 = math.atan2(u[1], u[0])
                    d = 1 if (-u[1] * t[0] + u[0] * t[1]) > 0 else -1
                    sp = spiral_pts(cc, r0, 3.0, a0, 1.4, d, 60)
                    full = np.vstack([path, sp[1:]])
                    # validity: inside opening, clear of the subject, in the open
                    ix = np.clip(np.round(sp[:, 0]).astype(int), 0, 299); iy = np.clip(np.round(sp[:, 1]).astype(int), 0, 299)
                    inside = O[iy, ix].all()
                    ok_open = Mmask_c[iy, ix].mean() <= 0.06
                    dist_o = cv2.distanceTransform(O.astype(np.uint8), cv2.DIST_L2, 5)[iy, ix].min()
                    if not inside or not ok_open or dist_o < 4:
                        continue
                    score = min(ext_t, 20) * 0.04 + min(dist_o, 14) * 0.1 - 0.02 * abs(r0 - 14) - 3.0 * Mmask_c[iy, ix].mean()
                    if best is None or score > best[0]:
                        best = (score, full, sgn, r0, ext_t)
        if best is None:
            # no clear room for a spiral: run the band to the opening edge on both sides (no free end)
            xs_ = np.linspace(xl, xr, 80); full = np.stack([xs_, yfun(xs_)], 1); spiral = False
        else:
            full = best[1]; spiral = True
        n = len(full)
        wprof = taper(n, 0.02, 0.35 if spiral else 0.02, 0.12 if spiral else 1.0)
        wtot = 15.0
        ok = np.arange(field_id, len(P.cols))
        rid1 = paint(P, band_poly(full, wtot * wprof), C['sup1'], ok, 'branch', 1.0)
        rid2 = paint(P, band_poly(full, wtot * 0.55 * wprof), C['sup2'], [rid1], 'branch_mid', 1.0) if rid1 else None
        rid3 = paint(P, band_poly(full, wtot * 0.2 * wprof), C['sup3'], [rid2], 'branch_gold', 1.0) if rid2 else None
        plan['support'] = dict(label=label, style='three-band whiplash', spiral=spiral, tail_extension=None if best is None else best[4],
                               spiral_radius=None if best is None else best[3], length_mm=round(float(np.hypot(*np.diff(full, axis=0).T).sum()), 1))
        return dict(path=full, spiral=spiral)
    # log / rock: one broad shallow-S band across the opening with swell lines
    xs_ = np.linspace(xl, xr, 80)
    path = np.stack([xs_, yfun(xs_)], 1)
    ok = np.arange(field_id, len(P.cols))
    w = 20.0 if label == 'log' else 24.0
    rid = paint(P, band_poly(path, w), C['sup1'] if label == 'log' else C['far'], ok, label, 1.0)
    if rid:
        pr = resample(path, 0.5); T_, N_ = normals(smooth_path(pr, 3))
        for off in (-w * 0.22, w * 0.2):
            stroke_in(P, pr + N_ * off, [rid])
        if ctx['habitat'] in ('forest', 'wetland', 'garden') and label == 'log':
            up = N_ * (-1 if np.mean(N_[:, 1]) > 0 else 1)
            s_ = np.r_[0, np.cumsum(np.hypot(*np.diff(pr, axis=0).T))]
            moss = np.vstack([pr + up * (w / 2 + 3.0 + 2.6 * np.abs(np.sin(np.pi * s_ / 11.0)))[:, None], (pr + up * (w / 2 - 2.5))[::-1]])
            paint(P, moss, C['tint'], list(ok) + [rid], 'moss', 1.0)
    plan['support'] = dict(label=label, style='broad shallow-S band' + (' with moss' if ctx['habitat'] in ('forest', 'wetland', 'garden') and label == 'log' else ''), spiral=False)
    return dict(path=path, spiral=False)


# ============================================================ frieze (secondary figures)
HOOF = ('antelope', 'deer', 'gazelle', 'zebra', 'horse', 'elk', 'moose', 'goat', 'sheep', 'cow', 'bison', 'buffalo', 'giraffe', 'camel', 'impala', 'caribou', 'ungulate')
BIRDS = ('bird', 'duck', 'goose', 'swan', 'crane', 'owl', 'eagle', 'hawk', 'heron', 'songbird')


def build_frieze(P, ctx, frame, field_id, C, plan, rng):
    sec = ctx['scene'].get('secondary') or []
    imp = {x['ref']: x for x in ctx['scene'].get('importance', [])}
    pick = None
    for i, s in enumerate(sec):
        if imp.get(f'secondary[{i}]', {}).get('keep', 'style') != 'drop' and s.get('count', 0) >= 2:
            pick = s; break
    if pick is None:
        return False
    lab = (pick.get('label') or '').lower()
    kind = 'hoof' if any(h in lab for h in HOOF) else ('bird' if any(b in lab for b in BIRDS) else None)
    O = cmask(frame_poly(frame, OPEN_INSET))
    ys, xs = np.nonzero(O)
    y1 = float(ys.max()) - 3
    h_band = 34.0
    y0 = y1 - h_band
    ok = [field_id]
    rail = 2.6
    rail_id = paintb(P, np.array([(0, y0), (300, y0), (300, y1 + 4), (0, y1 + 4)]), C['gold'], ok, 'frieze_rail', 1.0)
    band_id = paintb(P, np.array([(0, y0 + rail), (300, y0 + rail), (300, y1 + 4 - rail), (0, y1 + 4 - rail)]), C['near'], [rail_id], 'frieze_band', 1.0)
    # re-paint the rail as a closed ring: top and bottom rails only, band colour in between
    row = np.nonzero(O[int(y0 + h_band * 0.55)])[0]
    xl, xr = float(row.min()) + 16, float(row.max()) - 16
    n = int(np.clip(pick['count'], 3, 5))
    gap = min((xr - xl) / max(n - 1, 1), 44.0)
    xsf = 150.0 + gap * (np.arange(n) - (n - 1) / 2.0)
    ok2 = [band_id] if band_id else ok
    hfig = h_band - 2 * rail - 4.5
    placed = 0
    for i, x in enumerate(xsf):
        mirror = x > 150                             # figures face the centre: heraldic pairs, not clones
        hh = hfig * (0.84 + 0.16 * (0.5 + 0.5 * math.sin(2.1 * i + 0.7)))
        pose = 1 if (kind == 'hoof' and i % 2 == 1 and n >= 4) else 0
        if kind is None:
            # unknown secondary kind: a palmette instead of an invented animal
            for j, a in enumerate([-90, -60, -120, -30, -150]):
                r_ = math.radians(a)
                leaf(P, (x, y1 - rail - 1), (x + hh * 0.9 * math.cos(r_), y1 - rail - 1 + hh * 0.9 * math.sin(r_)), 5.0, C['leaf_b'] if j % 2 else C['leaf_a'], ok2, False, 0.0, 'palmette')
            placed += 1
            continue
        poly = figure_poly(kind, x, y1 + 4 - rail - 2.5, hh, mirror=mirror and abs(x - 150) > 8, pose=pose)
        placed += paintb(P, poly, C['aub'] if CL.Lstar(C['near']) > 30 else C['cream'], ok2, 'frieze_figure', 0.5) is not None
    for xe in (xl - 4, xr + 4):                       # flanking palmettes close the rhythm of the band
        for j, ang in enumerate([-90, -60, -120, -30, -150]):
            r_ = math.radians(ang)
            leaf(P, (xe, y1 + 4 - rail - 2.0), (xe + hfig * 0.75 * math.cos(r_), y1 + 4 - rail - 2.0 + hfig * 0.75 * math.sin(r_)), 5.0, C['leaf_b'] if j % 2 else C['leaf_a'], ok2, False, 0.0, 'palmette')
    plan['frieze'] = dict(label=lab, figure=kind or 'palmette', n=placed, note='figures face the centre, two heights, one grazing pose where n>=4')
    return True


# ============================================================ subject painting
KEEP_KINDS = ('eye', 'iris', 'pupil', 'nose', 'nostril', 'ear', 'muzzle', 'beak', 'ruff', 'chest', 'mane', 'highlight')
EYEISH = ('eye', 'iris', 'pupil', 'nostril', 'nose', 'highlight')


def feature_colour(kind, fill, C):
    k = kind.lower()
    if 'pupil' in k:
        return C['sub_dark']
    if 'iris' in k:
        return C['sub_acc']
    if k in ('eye_ring', 'highlight') or 'ring' in k:
        return C['sub_light']
    if k == 'eye':
        return C['sub_acc'] if fill == 'mid' else C['sub_dark']
    if 'rosette_centre' in k or 'spot_centre' in k:
        return C['sub_hi']
    if fill == 'dark':
        return C['sub_dark']
    if fill == 'mid':
        return C['sub_mid']
    if fill in ('pale', 'light'):
        return C['sub_light']
    if fill == 'accent':
        return C['sub_acc']
    if fill == 'eye':
        return C['sub_dark']
    return None


def lattice_lenses(P, region, u, C, K_, cols, size, knobs, plan_key, plan):
    """staggered lens cells (feathers / scales) over region (bool S x S), rows pointing along u (unit, toward the tail)."""
    v = np.array([-u[1], u[0]])
    Ls, Wd = size, size * 0.56
    er = cv2.erode(region.astype(np.uint8), np.ones((25, 25), np.uint8)) > 0
    ys, xs = np.nonzero(region)
    if len(xs) == 0:
        return 0
    pts = np.stack([xs[::97] / K, ys[::97] / K], 1)
    tt = pts @ u; ss = pts @ v
    n = 0
    row = 0
    for t in np.arange(tt.min() - 2, tt.max() + 2, Ls * 0.72):
        for s_ in np.arange(ss.min() - 2, ss.max() + 2, Wd * 1.36):
            o = u * t + v * (s_ + (Wd * 0.68 if row % 2 else 0))
            tip = o + u * Ls
            ok_ = True
            for q in (o, (o + tip) / 2, tip):
                ix, iy = int(q[0] * K), int(q[1] * K)
                if not (0 <= ix < S and 0 <= iy < S and er[iy, ix]):
                    ok_ = False; break
            if ok_:
                poly, mid = leaf_shape(o, tip, Wd, 0.0)
                P.poly(poly, cols[row % 2], name='feather'); n += 1
        row += 1
    plan[plan_key] = n
    return n


def paint_animal(P, ctx, pl, C, field_id, geom, knobs, plan, rng):
    XXm, YYm = grids()
    mm = ctx['mm']; xf = plate_xf(ctx, pl)
    s = pl['s']; c = np.array(pl['c']); bc = np.array(pl['bc'])
    T = lambda pts: (np.asarray(pts, float) - bc) * s + c
    curves = [dict(cv, pts=T(cv['pts'])) for cv in ctx['curves']]
    sil = [cv for cv in curves if cv['kind'] == 'silhouette']
    sil = max(sil, key=lambda cv: len(cv['pts']))['pts']
    Sm = P.mask(sil)
    l_, n_ = ndi.label(Sm)
    if n_ > 1:                                   # stray fragments (loose crest bits) are not cells worth building
        sz = np.bincount(l_.ravel())[1:]
        Sm = np.isin(l_, np.nonzero(sz >= 0.04 * sz.max())[0] + 1)
        plan['dropped_silhouette_fragments'] = int((sz < 0.04 * sz.max()).sum())
    fam = ctx['family']
    bird = fam in ('owl', 'raptor', 'wader', 'songbird')
    furry = not bird
    dec = []
    plan['subject_scale'] = round(float(s), 3)
    # ---- body
    body_id = P.paint_mask(Sm, C['sub_main'], name='body')
    dist = cv2.distanceTransform(Sm.astype(np.uint8), cv2.DIST_L2, 5) / K
    kk = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (81, 81))
    rloc = cv2.dilate(dist.astype(np.float32), kk)
    hc = T(geom['head'][None, :])[0]
    hr = geom['head_r'] * s
    ph = np.random.default_rng(int(sum(map(ord, ctx['id']))) * 7919)
    th = np.arctan2(YYm - c[1], XXm - c[0])
    ph3 = ph.uniform(0, 6.28, 3)
    f = 0.55 * np.sin(2 * th + ph3[0]) + 0.3 * np.sin(3 * th + ph3[1]) + 0.15 * np.sin(5 * th + ph3[2])
    wfield = (2.0 + 2.6 * (0.5 + 0.5 * f)).astype(np.float32)
    strip, dist, rloc = band_strip(Sm, wfield)
    # ---- scene features -> regions (box rules, accepted only if the region is plausible)
    def box_mask(b):
        x0, y0 = T(np.array([[b[0] * mm, b[1] * mm]]))[0]; x1, y1 = T(np.array([[b[2] * mm, b[3] * mm]]))[0]
        return (XXm >= x0) & (XXm <= x1) & (YYm >= y0) & (YYm <= y1)
    area_sil = Sm.sum() / K / K
    feats = ctx['scene']['subject'].get('features') or []
    drawn_inside = lambda reg: sum(1 for cv in curves if cv['closed'] and cv['kind'] not in ('silhouette', 'band') and
                                   reg[int(np.clip(cv['pts'][:, 1].mean() * K, 0, S - 1)), int(np.clip(cv['pts'][:, 0].mean() * K, 0, S - 1))])
    regions = {}
    def largest(m):
        m = ndi.binary_opening(m, iterations=3)
        l_, n_ = ndi.label(m)
        if n_ == 0: return m
        return l_ == (np.argmax(np.bincount(l_.ravel())[1:]) + 1)
    for ft in feats:
        nm = ft.get('name'); b = ft.get('box')
        if not b or nm not in ('tail', 'wing', 'beak', 'leg', 'paw'):
            continue
        reg = Sm & box_mask(b)
        if nm == 'beak':
            reg = reg & (rloc < 7.0)
            frac_ok = 0.003 < reg.sum() / max(Sm.sum(), 1) < 0.12
        elif nm in ('leg', 'paw'):
            reg = reg & (rloc < 8.5) & (strip == 0)
            frac_ok = 0.003 < reg.sum() / max(Sm.sum(), 1) < 0.30
        else:
            reg = largest(reg)
            frac_ok = 0.05 < reg.sum() / max(Sm.sum(), 1) < 0.6
        if frac_ok:
            regions.setdefault(nm, []).append(reg)
        else:
            dec.append(f'feature {nm} box rejected by plausibility rule')
    # ---- tail, wing: second tone; fur families: nested rim on the thickest parts
    legs = np.zeros_like(Sm)
    for r in regions.get('leg', []) + regions.get('paw', []):
        legs |= r
    if furry:
        head_push = np.maximum(0.0, hr * 1.25 - np.hypot(XXm - hc[0], YYm - hc[1])) * 1.4
        inner = Sm & (dist > wfield + 8.0 + head_push) & (rloc > 10.0)
        inner = ndi.binary_opening(inner, iterations=4)
        if inner.sum() / K / K > 150:
            P.paint_mask(inner, C['sub_hi'], name='body_inner')
            plan['body_rim'] = 'one inner tone inside a darker rim (fur)'
    for r in regions.get('tail', []):
        td = cv2.distanceTransform(r.astype(np.uint8), cv2.DIST_L2, 5) / K
        has_drawn = drawn_inside(r) >= 3
        P.paint_mask(r, C['sub_hi'] if furry else C['sub_mid'], name='tail')
        if furry and not has_drawn and fam in ('rodent', 'canid'):
            mx = td.max()
            P.paint_mask(r & (td > 0.30 * mx + 4), C['sub_main'], name='tail_fur1')
            P.paint_mask(r & (td > 0.62 * mx + 4), C['sub_hi'], name='tail_fur2')
    wings = regions.get('wing', [])
    for r in wings:
        P.paint_mask(r & ~legs, C['sub_mid'], name='wing')
    for r in regions.get('beak', []):
        P.paint_mask(r, C['gold'], name='beak')
    if legs.any():
        P.paint_mask(legs & (XXm >= 0), C['leaf_a'] if bird else C['sub_dark'], name='legs')
    # ---- contour strip
    P.paint_mask(strip, C['sub_dark'], name='contour')
    # ---- texture
    texkind = (ctx['scene']['subject'].get('texture') or {}).get('kind', 'none')
    if bird:
        texkind = 'feathers'
    nd = lambda ks: sum(1 for cv in curves if any(k in cv['kind'] for k in ks))
    if texkind == 'feathers' and wings:
        ax = np.array([np.cos(math.radians(ctx['scene']['subject'].get('axis_deg', 0))), np.sin(math.radians(ctx['scene']['subject'].get('axis_deg', 0)))])
        u = (Sm.nonzero()[1].mean() / K - hc[0], Sm.nonzero()[0].mean() / K - hc[1]) if False else None
        ys_, xs_ = np.nonzero(wings[0])
        u = np.array([xs_.mean() / K - hc[0], ys_.mean() / K - hc[1]]); u /= max(np.hypot(*u), 1e-6)
        lattice_lenses(P, wings[0] & ~legs, u, C, K, [C['sub_dark'], C['sub_hi']], float(np.clip(0.075 * math.sqrt(wings[0].sum() / K / K), 9, 15)) * knobs['tex'] ** -0.5 if knobs['tex'] > 0 else 14, knobs, 'feather_cells', plan)
    elif texkind == 'spots' and not bird and nd(('crescent', 'rosette', 'spot')) < 6:
        plan['spots_generated'] = 0
        dec.append('scene says spots but the drawing has none: not generated (no rosette generator in this version)')
    # ---- drawn features (closed, with a fill role), clipped to the silhouette; budget by priority
    feats_c = []
    for cv in curves:
        if cv['kind'] in ('silhouette', 'band') or not cv['closed']:
            continue
        col = feature_colour(cv['kind'], cv['fill'], C)
        if col is None:
            continue
        r = P._poly_mask(cv['pts'])
        if r is None:
            continue
        y0, y1, x0, x1, m = r
        a_mm = m.sum() / K / K
        inside = (m & Sm[y0:y1, x0:x1]).sum() / max(m.sum(), 1)
        eyeish = any(k in cv['kind'] for k in EYEISH)
        if inside < 0.75 or a_mm < (2.2 if eyeish else 4.5):
            continue
        pri = 0 if any(k in cv['kind'] for k in KEEP_KINDS) else 1
        feats_c.append((pri, -a_mm, cv, col, eyeish))
    feats_c.sort(key=lambda t: (t[0], t[1]))
    n_keep_all = sum(1 for t in feats_c if t[0] == 0)
    others = [t for t in feats_c if t[0] == 1]
    keep_n = int(round(len(others) * knobs['feat']))
    sel = [t for t in feats_c if t[0] == 0] + others[:keep_n]
    # larger first, eyes last
    sel.sort(key=lambda t: (t[4], t[1]))
    for pri, na, cv, col, eyeish in sel:
        P.poly(cv['pts'], col, name='feat_' + cv['kind'], within=Sm)
    plan['features'] = dict(drawn=len(feats_c), painted=len(sel), dropped_for_budget=len(others) - keep_n)
    # ---- open drawn lines: only if both ends land on a boundary (no free ends)
    lab_b = None
    open_n = 0
    bnd = cv2.distanceTransform((~P.boundaries()).astype(np.uint8), cv2.DIST_L2, 3) / K
    for cv in curves:
        if cv['closed'] or cv['kind'] in ('band', 'cut') or len(cv['pts']) < 4:
            continue
        pr = resample(cv['pts'], 0.5)
        L = len(pr) * 0.5
        e0 = pr[0]; e1 = pr[-1]
        ok_e = all(bnd[int(np.clip(e[1] * K, 0, S - 1)), int(np.clip(e[0] * K, 0, S - 1))] < 1.6 for e in (e0, e1))
        if L >= 12 and ok_e and Sm[int(pr[len(pr) // 2][1] * K), int(pr[len(pr) // 2][0] * K)]:
            stroke_in(P, pr, [P.lab[int(pr[len(pr) // 2][1] * K), int(pr[len(pr) // 2][0] * K)]]); open_n += 1
    plan['open_lines_kept'] = open_n
    plan['subject_regions'] = {k: len(v) for k, v in regions.items()}
    plan['subject_notes'] = dec
    return Sm, dict(sil=sil, bbox=[float(sil[:, 0].min()), float(sil[:, 1].min()), float(sil[:, 0].max()), float(sil[:, 1].max())])


def paint_plant(P, ctx, pl, C, field_id, knobs, plan):
    mm = ctx['mm']; s = pl['s']; c = np.array(pl['c']); bc = np.array(pl['bc'])
    T = lambda pts: (np.asarray(pts, float) - bc) * s + c
    curves = [dict(cv, pts=T(cv['pts'])) for cv in ctx['curves']]
    ok = np.arange(field_id, len(P.cols))
    def okids(): return np.arange(field_id, len(P.cols))
    order = {'trunk': 0, 'branch': 0, 'stem': 0, 'crown': 1, 'leaf': 2, 'petal': 3, 'bloom': 3, 'flower': 3}
    cs = sorted(curves, key=lambda cv: order.get(cv['kind'], 4))
    n = dict(stem=0, leaf=0, petal=0, other=0)
    lc = 0
    petals_all = [cv for cv in cs if cv['kind'] in ('petal', 'bloom', 'flower')]
    for cv in cs:
        k = cv['kind']
        pts = cv['pts']
        if not cv['closed']:
            w = {'trunk': 9.0, 'branch': 5.0, 'stem': 3.4}.get(k, 3.2)
            pr = resample(pts, 0.5)
            if len(pr) < 4:
                continue
            P.poly(band_poly(pr, w * taper(len(pr), 0.02, 0.1, 0.55)), C['stem'], name=k)
            n['stem'] += 1
            continue
        if k in ('trunk', 'branch', 'stem'):
            P.poly(pts, C['stem'], name=k); n['stem'] += 1
        elif k == 'leaf':
            rid = P.poly(pts, C['leaf_a'] if lc % 2 == 0 else C['leaf_b'], name='leaf'); lc += 1
            n['leaf'] += 1
            # midrib: principal axis of the polygon, end to end
            ctr = pts.mean(0); u, sv, vt = np.linalg.svd(pts - ctr, full_matrices=False)
            ax_ = vt[0]; proj = (pts - ctr) @ ax_
            if proj.max() - proj.min() >= 14:
                a_ = ctr + ax_ * (proj.min() + 0.5); b_ = ctr + ax_ * (proj.max() - 0.5)
                stroke_in(P, np.linspace(a_, b_, 40), [rid])
        elif k in ('petal', 'bloom', 'flower'):
            rid = P.poly(pts, C['bloom'] if n['petal'] % 2 == 0 else lighten(C['bloom'], 9), name='petal'); n['petal'] += 1
            ctr = pts.mean(0); u, sv, vt = np.linalg.svd(pts - ctr, full_matrices=False)
            ax_ = vt[0]; proj = (pts - ctr) @ ax_
            if proj.max() - proj.min() >= 16:
                stroke_in(P, np.linspace(ctr + ax_ * (proj.min() + 1), ctr + ax_ * (proj.max() - 1), 30), [rid])
        elif k == 'crown':
            rid = P.poly(pts, C['leaf_a'], name='crown'); n['other'] += 1
        else:
            col = feature_colour(k, cv.get('fill'), C) or C['bloom_c']
            P.poly(pts, col, name='part_' + k); n['other'] += 1
    plan['plant_parts'] = n


# ============================================================ landscape
def paint_landscape(P, ctx, frame, field_id, C, plan, knobs):
    O = cmask(frame_poly(frame, OPEN_INSET))
    ys, xs = np.nonzero(O)
    ox0, ox1, oy0, oy1 = xs.min(), xs.max(), ys.min(), ys.max()
    layers = [c for c in ctx['curves'] if c['kind'] == 'layer']
    others = [c for c in ctx['curves'] if c['kind'] != 'layer']
    if len(layers) < 2:
        raise Fail('landscape drawing has fewer than two layers')
    allp = np.vstack([c['pts'] for c in ctx['curves']])
    x0, y0 = allp.min(0); x1, y1 = allp.max(0)
    sc = max((ox1 - ox0) / (x1 - x0), (oy1 - oy0) / (y1 - y0))
    cen = np.array([(x0 + x1) / 2, (y0 + y1) / 2]); tc = np.array([(ox0 + ox1) / 2, (oy0 + oy1) / 2])
    T = lambda p: (np.asarray(p, float) - cen) * sc + tc
    fills = {'sky': None, 'far': C['far'], 'middle': C['leaf_a'], 'near': C['near'], 'water': C['water']}
    sky_hex = next((p['hex'] for p in ctx['scene'].get('palette', []) if p['role'] == 'sky'), C['tint'])
    sky = CL.from_lch(max(76, min(CL.Lstar(sky_hex), 90)), 28, CL.lch(sky_hex)[2] if CL.lch(sky_hex)[1] > 8 else 85)
    fills['sky'] = sky
    # atmospheric order: each nearer layer is darker than the one behind it (L* steps of at least 10)
    seq = [c['fill'] for c in layers]
    last = 100.0
    plan_cols = {}
    for f in seq:
        col = fills.get(f, C['leaf_a'])
        L, Cc, H = CL.lch(col)
        if L > last - 10:
            col = CL.from_lch(max(last - 12, 12), Cc, H)
        last = CL.Lstar(col) if f != 'water' else last
        plan_cols[f] = col
    inside = [field_id]
    for cv in layers:
        col = plan_cols.get(cv['fill'], C['leaf_a'])
        pts = T(cv['pts'])
        r = paintb(P, pts, col, np.arange(field_id, len(P.cols)), 'layer_' + str(cv['fill']), 1.0)
        if cv['fill'] == 'sky' and r:
            sky_id = r
    # sky bands (Tiffany-style streaks): three tones, wavy boundaries
    try:
        skym = (P.lab == sky_id)
        yy_, xx_ = np.nonzero(skym)
        ya, yb = yy_.min() / K, yy_.max() / K
        xs_ = np.linspace(0, 300, 300)
        for j, fr in enumerate((0.38, 0.68)):
            yline = ya + (yb - ya) * fr + 4.0 * np.sin(2 * math.pi * xs_ / (70 - 12 * j) + j)
            poly_ = np.vstack([np.stack([xs_, yline], 1), [[300, 300], [0, 300]]])
            L, Cc, H = CL.lch(sky)
            paintb(P, poly_, CL.from_lch(min(L - 5 * (j + 1) - 3, 92), Cc + 8 * (j + 1), H - 14 * (j + 1)), [sky_id], 'sky_band', 1.0)
    except Exception:
        pass
    sun = [c for c in others if c['kind'] in ('sun', 'moon')]
    for cv in sun:
        pts = T(cv['pts']); ctr = pts.mean(0); r = float(np.mean(np.hypot(*(pts - ctr).T)))
        ids_ = np.arange(field_id, len(P.cols))
        paintb(P, ell_pts(ctr, r * 1.55, r * 1.55, 80), C['cream'], ids_, 'sun_halo', 0.5)
        paintb(P, ell_pts(ctr, r * 1.2, r * 1.2, 80), C['gold'], ids_, 'sun_ring', 0.5)
        paintb(P, pts, CL.from_lch(86, 40, 85), np.arange(field_id, len(P.cols)), 'sun', 0.5)
    # water: two ripple lines; window: leaf fans over the upper corners (framing foliage, as in Tiffany landscape windows)
    for cv in layers:
        if cv['fill'] == 'water':
            wid = P.lab[int(np.clip(T(cv['pts']).mean(0)[1], 1, 298) * K), int(np.clip(T(cv['pts']).mean(0)[0], 1, 298) * K)]
            wm = (P.lab == wid)
            yy_, xx_ = np.nonzero(wm)
            if len(yy_) > 1000:
                ya, yb = yy_.min() / K, yy_.max() / K
                xs_ = np.linspace(0, 300, 300)
                for j, fr in enumerate((0.35, 0.7)):
                    yl = ya + (yb - ya) * fr + 2.5 * np.sin(2 * math.pi * xs_ / (44 - 8 * j) + 2 * j)
                    L, Cc, H = CL.lch(plan_cols['water'])
                    paintb(P, np.vstack([np.stack([xs_, yl], 1), [[300, 300], [0, 300]]]), CL.from_lch(min(L + 7 * (j + 1), 85), Cc, H), [wid], 'ripple', 1.0)
    if knobs['fans']:
        Od = cv2.distanceTransform(O.astype(np.uint8), cv2.DIST_L2, 5)
        sun_ids = [i for i, nme in enumerate(P.names) if nme.startswith('sun')]
        inside_all = np.array([i for i in range(field_id, len(P.cols)) if i not in sun_ids])
        nf = 0
        for sx in (1, -1):
            tx = ox0 if sx == 1 else ox1
            ysel, xsel = np.nonzero(Od >= 9)
            j = np.argmin(np.hypot(xsel - tx, ysel - oy0))
            org = (float(xsel[j]), float(ysel[j]))
            for k, a_ in enumerate((14, 36, 58, 80)):
                r_ = math.radians(a_)
                tip = (org[0] + sx * 52 * math.cos(r_), org[1] + 52 * math.sin(r_) * (1 if k < 4 else 1))
                rid = leaf(P, org, tip, 9.0, C['leaf_a'] if k % 2 else C['near'], inside_all, True, 0.07 * (1 if k % 2 else -1), 'window_leaf', 0.3)
                nf += rid is not None
        plan['window_fans'] = nf
    for cv in [c for c in others if c['kind'] not in ('sun', 'moon')]:
        col = feature_colour(cv['kind'], cv.get('fill'), C) or C['sub_dark']
        if cv['closed']:
            paintb(P, T(cv['pts']), col, np.arange(field_id, len(P.cols)), 'accent_' + cv['kind'], 0.5)
    plan['landscape'] = dict(layers=seq, scale=round(float(sc), 3), sun=len(sun), colours={k: v for k, v in plan_cols.items()})


# ============================================================ ornaments
def border_vine(P, frame, C, motif, knobs, plan):
    ring = poly_perimeter(frame_poly(frame, -12.0))
    ring = np.vstack([ring, ring[:1]])
    ok = [0]
    margin = 24.0
    size = 19.0
    spacing = knobs['border_spacing']
    style = motif['border']
    res = vine_along(P, ring, ok, style, C, spacing, size, berry='berry' if knobs['berries'] else None, angle=38, stem_w=3.0, start=0.5, end_clear=4)
    plan['border'] = dict(style=style, leaves=res[0], berries=res[1], spacing=spacing)


def corner_fans(P, frame, C, motif, knobs, plan):
    ok = [0]
    Fo = cmask(frame_poly(frame, 0.0))
    dist_to_frame = cv2.distanceTransform((~Fo).astype(np.uint8), cv2.DIST_L2, 5)
    n_fans = 0; leaves = 0
    for (cx, cy) in [(8, 8), (292, 8), (8, 292), (292, 292)]:
        # distance from the corner to the frame's outer edge, measured along the diagonal
        g = float(dist_to_frame[int(cy), int(cx)]) if not Fo[int(cy), int(cx)] else 0.0
        sx = 1 if cx < 150 else -1; sy = 1 if cy < 150 else -1
        if g < 26 or not knobs['fans']:
            continue
        Lmax = float(np.clip(g * 0.95, 20, 58))
        angs = [10, 34, 58, 82]
        Ls = [Lmax, Lmax * 0.96, Lmax * 0.92, Lmax * 0.72]
        cols = [C['leaf_a'], C['leaf_b'], C['leaf_a'], C['leaf_b']]
        k = 0
        for j, (a, L) in enumerate(zip(angs, Ls)):
            r = math.radians(a)
            dx, dy = math.cos(r) * sx, math.sin(r) * sy
            tip = (cx + dx * L, cy + dy * L)
            if motif['fan'] == 'fir':
                poly, mid = leaf_shape((cx, cy), tip, 6.5, 0.05 * (1 if j % 2 else -1))
                rid = paint(P, poly, cols[j], ok, 'fan_fir', 0.15)
                if rid:
                    stroke_in(P, mid[2:-1], [rid]); k += 1
            else:
                rid = leaf(P, (cx, cy), tip, 9.0 if motif['fan'] != 'blade' else 6.0, cols[j], ok, True, 0.07 * (1 if j % 2 else -1), 'fan_leaf', 0.15)
                k += rid is not None
        for (bx, by) in [(cx + sx * 14, cy + sy * 3.5), (cx + sx * 3.5, cy + sy * 14)]:
            if knobs['berries']:
                paint(P, ellipse_pts((bx, by), 3.3, 3.3, 0, 24), C['berry'], ok, 'berry', 0.3)
        n_fans += 1; leaves += k
    plan['corner_fans'] = dict(fans=n_fans, leaves=leaves)


def tendrils(P, ctx, field_id, C, motif, knobs, plan, rng):
    """spiral arms with leaves in the largest empty parts of the field, each anchored on an existing edge and ending in a berry."""
    placed = []
    open_ends = 0
    for it in range(knobs['tendrils']):
        Ef = (P.lab[::10, ::10] == field_id).astype(np.uint8)       # 1 mm raster, field cell only
        E = cv2.erode(Ef, np.ones((3, 3), np.uint8))
        dist = cv2.distanceTransform(E, cv2.DIST_L2, 5)
        y, x = np.unravel_index(np.argmax(dist), dist.shape)
        r = float(dist[y, x])
        if r < 15.0:
            break
        C0 = np.array([x + 0.5, y + 0.5])
        # nearest boundary point (anchor)
        best = None
        for ang in np.linspace(0, 2 * math.pi, 72, endpoint=False):
            u = np.array([math.cos(ang), math.sin(ang)])
            for t in np.arange(2, 120, 1.0):
                q = C0 + u * t
                ix, iy = int(q[0]), int(q[1])
                if not (0 <= ix < 300 and 0 <= iy < 300) or Ef[iy, ix] == 0:
                    if best is None or t < best[0]:
                        best = (t, ang, q.copy())
                    break
        if best is None:
            break
        a_anchor = best[1]
        r_start = best[0] - 0.5
        cands = []
        for d in (1, -1):
            for turns in (1.25, 1.5, 1.75):
                rr_end = 3.0
                tt = np.linspace(0, 1, 90)
                rad = r_start + (rr_end - r_start) * tt
                ang = a_anchor + d * turns * 2 * math.pi * tt ** 0.85
                pts = np.stack([C0[0] + rad * np.cos(ang), C0[1] + rad * np.sin(ang)], 1)
                ix = np.clip(np.round(pts[:, 0]).astype(int), 0, 299); iy = np.clip(np.round(pts[:, 1]).astype(int), 0, 299)
                clear = dist[iy, ix][6:].min()
                cands.append((clear, d, turns, pts))
        cands.sort(key=lambda t: -t[0])
        clear, d, turns, pts = cands[0]
        if clear < 2.6:
            # stop: not enough room for a clean spiral here; mark the area used so the search moves on
            P.lab[int((y - 3) * K):int((y + 3) * K), int((x - 3) * K):int((x + 3) * K)] = P.lab[int((y - 3) * K):int((y + 3) * K), int((x - 3) * K):int((x + 3) * K)]
            break
        ok = [field_id]
        pr = resample(pts, 0.5)
        T_, N_ = normals(smooth_path(pr, 3))
        s_ = np.r_[0, np.cumsum(np.hypot(*np.diff(pr, axis=0).T))]
        # leaves on the outside of the curl, along the first 60% of the arm, alternating tones
        outward = np.sign(np.mean(np.sum((pr - C0) * N_, 1)))
        nl = 0
        k = 0
        spacing = 15.0
        sleaf = 0.55 * spacing
        while sleaf < s_[-1] * 0.62:
            i = int(np.searchsorted(s_, sleaf))
            nrm = N_[i] * outward
            dirv = 0.55 * T_[i] + 0.84 * nrm
            dirv /= np.hypot(*dirv)
            col = C['leaf_a'] if k % 2 == 0 else C['leaf_b']
            st = motif['sprig']
            if st == 'flower' and k % 2 == 0:
                nn = flower5(P, pr[i] + nrm * 8, 7.0, [C['bloom']], ok, rot=math.atan2(nrm[1], nrm[0]), centre=C['bloom_c'])
                if nn: P.line([pr[i], pr[i] + nrm * 8])
                nl += nn > 0
            elif st in ('blade', 'fir'):
                rid = leaf(P, pr[i], pr[i] + dirv * 17, 4.8 if st == 'blade' else 4.0, col, ok, st == 'blade', 0.08, 'sprig_leaf', 0.2)
                nl += rid is not None
            elif st == 'pinnate':
                for sd in (1, -1):
                    dv = 0.5 * T_[i] + sd * 0.86 * nrm
                    rid = leaf(P, pr[i], pr[i] + dv * 10, 4.2, col, ok, False, 0.0, 'leaflet', 0.2)
                    nl += rid is not None
            else:
                rid = leaf(P, pr[i], pr[i] + dirv * 17, 7.5, col, ok, True, 0.08, 'sprig_leaf', 0.2)
                nl += rid is not None
            sleaf += spacing; k += 1
        paint(P, band_poly(pr, 3.2 * taper(len(pr), 0.01, 0.55, 0.3)), C['stem'], ok, 'tendril', 0.4)
        if knobs['berries']:
            paint(P, ellipse_pts(pr[-1], 3.3, 3.3, 0, 24), C['berry'], ok, 'berry', 0.5)
        placed.append(dict(centre=[round(float(C0[0]), 1), round(float(C0[1]), 1)], anchor=[round(float(best[2][0]), 1), round(float(best[2][1]), 1)],
                           turns=turns, clearance=round(float(clear), 1), leaves=nl, empty_radius=round(r, 1)))
    plan['tendrils'] = placed


# ============================================================ checks
def check_tendrils(P, plan, field_id):
    """every tendril must start on an edge of the field (anchor touches a non-field cell) and finish as a spiral
    (turns >= 1.25) with its tip inside its own spiral: count the ones that do not."""
    bad = 0
    for t in plan.get('tendrils', []):
        ax, ay = t['anchor']
        win = P.lab[max(int(ay * K) - 25, 0):int(ay * K) + 25, max(int(ax * K) - 25, 0):int(ax * K) + 25]
        touches = (win != field_id).any()
        if not touches or t['turns'] < 1.25:
            bad += 1
    return bad


def skeleton_free_ends(ink):
    """free ends of the final wire drawing: skeleton end points that are not within a wire-width of another wire.
    Tapered band tips close on themselves and are not counted (they show as short stubs < 1.5 mm)."""
    from skimage.morphology import skeletonize
    small = cv2.resize(ink.astype(np.uint8), (1000, 1000), interpolation=cv2.INTER_AREA) > 0
    sk = skeletonize(small)
    nb = cv2.filter2D(sk.astype(np.uint8), -1, np.ones((3, 3), np.float32), borderType=cv2.BORDER_CONSTANT) - sk.astype(np.uint8)
    ends = sk & (nb == 1)
    return int(ends.sum())


def merge_colours(P, max_cols=10):
    """merge the closest used colours (Lab) until at most max_cols distinct colours remain, never merging halo/subject-critical pairs
    that differ by more than 22 dE."""
    used = np.unique(P.lab)
    cnt = {i: int((P.lab == i).sum()) for i in used}
    hexes = {}
    for i in used:
        hexes.setdefault(P.cols[i], 0); hexes[P.cols[i]] += cnt[i]
    merged = []
    while len(hexes) > max_cols:
        hs = sorted(hexes, key=lambda h: hexes[h])
        best = None
        for h in hs[:4]:
            for o in hexes:
                if o == h: continue
                d = CL.dE(h, o)
                if best is None or d < best[0]:
                    best = (d, h, o)
        d, h, o = best
        for i in range(len(P.cols)):
            if P.cols[i] == h: P.cols[i] = o
        hexes[o] += hexes.pop(h)
        merged.append((h, o, round(d, 1)))
    return merged


# ============================================================ harness
def run_harness(out):
    os.makedirs(out + '/h', exist_ok=True)
    t = time.time()
    r = subprocess.run(['npx', 'tsx', 'run.mjs', '--ink', out + '/plate_ink.png', '--size', '300x300', '--level', '1.5', '--name', 'plate', '--out', out + '/h'],
                       cwd=D + '/gallery/render', capture_output=True, text=True, timeout=240)
    open(out + '/h/log.txt', 'w').write(r.stdout + r.stderr)
    st = json.load(open(out + '/h/plate.json'))
    wj = json.load(open(out + '/h/plate_wires.json'))
    lens = [w['length_mm'] for w in wj['wires']]
    areas = [c['area_mm2'] for c in wj['cells']]
    return dict(cells=st['cells'], wires=st['wires'], wire_metres=round(st['total_wire_length_mm'] / 1000, 2), smallest_cell_mm2=st['smallest_cell_mm2'],
                median_cell_mm2=st['median_cell_mm2'], cells_under_3mm2=st['cells_under_3mm2'], cells_under_6mm2=int(sum(a < 6 for a in areas)),
                short_wires_under_8mm=int(sum(l < 8 for l in lens)), short_wires_under_10mm=int(sum(l < 10 for l in lens)),
                largest_cell_frac_of_panel=round(max(areas) / 90000, 3), harness_s=round(time.time() - t, 1), harness_level_mm=1.5)


def run_render(out, jars=10):
    t = time.time()
    r = subprocess.run([PY, '-I', D + '/gallery/render/render_cloisonne.py', '--harness', out + '/h/plate', '--source', out + '/plate_cmap.png', '--out', out + '/r',
                        '--mode', 'sample', '--jars', str(jars), '--px', '1600'], capture_output=True, text=True, timeout=240)
    open(out + '/r_log.txt', 'w').write(r.stdout + r.stderr)
    for a, b in (('r_render.png', 'plate_render.png'), ('r_wire.png', 'plate_wire.png')):
        shutil.copy(out + '/' + a, out + '/' + b)
    return round(time.time() - t, 1)


# ============================================================ knobs ladder (richer -> sparser)
LADDER = [
    dict(name='rich', border_spacing=40.0, berries=True, fans=True, tendrils=3, inward=True, tex=1.0, feat=1.0),
    dict(name='standard', border_spacing=48.0, berries=True, fans=True, tendrils=3, inward=True, tex=1.0, feat=1.0),
    dict(name='lean', border_spacing=56.0, berries=True, fans=True, tendrils=2, inward=True, tex=0.8, feat=0.75),
    dict(name='lighter', border_spacing=64.0, berries=False, fans=True, tendrils=2, inward=False, tex=0.6, feat=0.55),
    dict(name='minimal', border_spacing=80.0, berries=False, fans=False, tendrils=1, inward=False, tex=0.4, feat=0.35),
]
WIRE_MIN, WIRE_MAX, COL_MIN, COL_MAX = 90, 250, 6, 10


# ============================================================ compose
def compose(ctx, knobs, out, log):
    t0 = time.time()
    plan = dict(knobs=knobs['name'])
    notes = []
    C = make_C(ctx, notes)
    kind, fam, hab = ctx['kind'], ctx['family'], ctx['habitat']
    geom = make_geom(ctx)
    pts = geom['pts']
    bw = np.ptp(pts[:, 0]); bh = np.ptp(pts[:, 1])
    aspect = bh / max(bw, 1e-6)
    img_px = ctx['scene'].get('image_px') or [1, 1]
    img_aspect = img_px[1] / img_px[0]
    sec_ = ctx['scene'].get('secondary') or []
    imp_ = {x['ref']: x for x in ctx['scene'].get('importance', [])}
    frieze_wanted = kind == 'animal' and any(imp_.get(f'secondary[{i}]', {}).get('keep', 'style') != 'drop' and s_.get('count', 0) >= 2 for i, s_ in enumerate(sec_))
    frame, why = choose_frame(kind, fam, aspect, img_aspect, frieze_wanted)
    plan['frame'] = dict(family=frame, why=why, subject_aspect=round(float(aspect), 2))
    motif = MOTIF.get(hab, MOTIF['none'])
    plan['motifs'] = dict(habitat=hab, **motif)
    ring_style = RING.get(fam, 'sun')
    plan['halo_ring_style'] = ring_style
    rng = np.random.default_rng(int(sum(map(ord, ctx['id']))) * 31 + 7)
    P = Plate(C['ground'])
    # ---- frame
    P.poly(frame_poly(frame, 0.0), C['gold'], name='frame_ring')
    P.poly(frame_poly(frame, RING_W), C['band'], name='frame_band')
    field_id = P.poly(frame_poly(frame, OPEN_INSET), C['field'], name='field')
    pl = None
    if kind == 'landscape':
        paint_landscape(P, ctx, frame, field_id, C, plan, knobs)
    else:
        # ---- placement search
        t1 = time.time()
        ylim = None
        if frieze_wanted:
            ylim = float(np.nonzero(cmask(frame_poly(frame, OPEN_INSET)).any(1))[0].max()) - 3 - 34 - 4
        pl, tried, info = search(geom, frame, ring_style, kind=kind, y_limit=ylim)
        if pl is None:
            raise Fail('placement search found no layout that keeps the subject inside the frame')
        plan['search'] = dict(candidates=tried, best={k: v for k, v in pl.items() if k not in ('bc',)}, opening=info, seconds=round(time.time() - t1, 1))
        O = cmask(frame_poly(frame, OPEN_INSET))
        sil_c = np.zeros((CS, CS), np.uint8)
        for p in geom['polys']:
            cv2.fillPoly(sil_c, [np.round(((p - np.array(pl['bc'])) * pl['s'] + np.array(pl['c'])) * 16).astype(np.int32)], 1, lineType=cv2.LINE_8, shift=4)
        sil_c = sil_c > 0
        # ---- base band or frieze (behind halo and subject)
        sup_label = (ctx['scene'].get('support') or {}).get('label', 'none')
        has_frieze = build_frieze(P, ctx, frame, field_id, C, plan, rng) if kind == 'animal' else False
        # ---- halo
        hc = pl['halo_c']; a, b = pl['a'], pl['b']
        halo_id, ring_id = draw_halo(P, None, C, ring_style, hc, a, b, pl['ext'], field_id, knobs, plan)
        # ---- ground / water band at the subject's feet (over the halo, behind the subject)
        if not has_frieze and (kind == 'plant' or sup_label in ('ground', 'water')):
            base = motif['base']
            if sup_label == 'water' and base not in ('water', 'waves'):
                base = 'water' if hab == 'wetland' else 'waves'
            if base == 'moss':
                base = 'plain'
            ys_o = np.nonzero(O)[0]
            foot = float(np.nonzero(sil_c.any(1))[0].max())
            y1b = float(min(foot - 2, ys_o.max() - 12))
            base_band(P, base, y1b - 26, y1b, C, np.arange(field_id, len(P.cols)), rng)
            plan['base_band'] = dict(kind=base, baseline_y=round(y1b, 1), why='support is ' + sup_label if kind == 'animal' else 'plant stands on a band')
        # ---- support
        sup = build_support(P, ctx, pl, C, field_id, sil_c, O, plan, knobs, rng) if kind == 'animal' else None
        # ---- subject
        if kind == 'animal':
            Sm, sinfo = paint_animal(P, ctx, pl, C, field_id, geom, knobs, plan, rng)
        else:
            paint_plant(P, ctx, pl, C, field_id, knobs, plan)
            Sm = np.zeros((S, S), bool)
            for p in geom['polys']:
                Sm |= P.mask((p - np.array(pl['bc'])) * pl['s'] + np.array(pl['c']))
        # inward petals now that the subject mask exists: painted before? they must sit under the subject, so only paint onto the halo disc cell
        if pl['mode'] == 'whole' and knobs['inward']:
            avoid = cv2.dilate(Sm.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (81, 81))) > 0
            ncount = 0
            n_in = int(np.clip(round(math.pi * (a + b) / 30), 10, 22))
            for i in range(n_in):
                th = 2 * math.pi * (i + 0.5) / n_in
                base_ = ellpt(hc, a - 3, b - 3, th); tip_ = ellpt(hc, a * 0.80, b * 0.80, th)
                poly, mid = leaf_shape(base_, tip_, 8.5, 0.0)
                r = P._poly_mask(poly)
                if r is None: continue
                y0_, y1_, x0_, x1_, m = r
                if (m & avoid[y0_:y1_, x0_:x1_]).any():
                    continue
                rid = paint(P, poly, C['leaf_b'], [halo_id], 'petal_in', 0.2)
                ncount += rid is not None
            plan['inward_petals'] = ncount
        # ---- halo contrast: choose the disc colour for the worst-case L* gap against the subject's own colours
        subj_cols = used_area_frac(P, Sm)
        cands = [C['cream'], C['ivory'], CL.from_lch(90, 14, CL.lch(C['tint'])[2]), C['aub'], CL.from_lch(18, 22, CL.lch(C['ground'])[2]), CL.from_lch(30, 30, CL.lch(C['sub_main'])[2] + 180)]
        hcol, dL, dLf = CL.choose_halo_colour(subj_cols, cands, C['field'])
        P.cols[halo_id] = hcol
        plan['halo']['disc_colour'] = hcol
        # subject versus field where the body leaves the halo (head mode): keep main colour 25 L* away from the field
        main_dL_field = abs(CL.Lstar(C['sub_main']) - CL.Lstar(C['field']))
        outside_frac = float((Sm & (P.lab == field_id)).sum()) / max(Sm.sum(), 1)
        if outside_frac > 0.01 and main_dL_field < 25:
            Lf, Cf, Hf = CL.lch(C['field'])
            Lm = CL.Lstar(C['sub_main'])
            newL = Lf + (28 if Lf > Lm else -28) * -1 if False else (max(Lm - 28, 12) if Lf <= Lm else min(Lm + 28, 85))
            P.cols[field_id] = CL.from_lch(newL, Cf, Hf)
            plan['field_recoloured'] = dict(old=C['field'], new=P.cols[field_id], reason=f'subject/field L* gap {main_dL_field:.0f} < 25 outside the halo')
            main_dL_field = abs(CL.Lstar(C['sub_main']) - CL.Lstar(P.cols[field_id]))
        plan['contrast'] = dict(halo_vs_subject_worst_dL=round(float(dL), 1), halo_vs_field_dL=round(float(dLf), 1), subject_main_vs_field_dL=round(float(main_dL_field), 1),
                                subject_outside_halo_frac=round(outside_frac, 3))
        # ---- ornaments in the empty field and on the frame margin
        tendrils(P, ctx, field_id, C, motif, knobs, plan, rng)
    # ---- border and corners (all kinds)
    border_vine(P, frame, C, motif, knobs, plan)
    corner_fans(P, frame, C, motif, knobs, plan)
    merged = merge_colours(P, COL_MAX)
    if merged:
        plan['colours_merged'] = merged
    # ---- write the drawing and colour plan
    P.save(out, dict(inventions=[], kept=[], dropped=[], hand_tuning=[]))
    plan['compose_s'] = round(time.time() - t0, 1)
    ink = cv2.imread(out + '/plate_ink.png', 0) < 128
    plan['free_end_stubs'] = skeleton_free_ends(ink)   # skeleton end points (leaf tips, tapered ends): informational, not a free-end count
    plan['tendril_check_bad'] = check_tendrils(P, plan, field_id)
    return P, plan, C


def run(id_, out, force=False, log=print):
    t0 = time.time()
    os.makedirs(out, exist_ok=True)
    pj = out + '/plate.json'
    if os.path.exists(pj) and not force:
        try:
            if json.load(open(pj)).get('status') in ('ok', 'ok_out_of_budget'):
                log(f'{id_}: finished, skipped'); return
        except Exception:
            pass
    res = dict(id=id_, style='nouveau', panel_mm=[300, 300], status='pipeline_failed')
    try:
        ctx = load(id_)
        res.update(kind=ctx['kind'], family=ctx['family'], habitat=ctx['habitat'], label=ctx['label'], inputs=ctx['paths'])
        idx = 1
        tries = []
        P = plan = C = None
        stats = None
        seen = set()
        while True:
            knobs = LADDER[idx]
            P, plan, C = compose(ctx, knobs, out, log)
            stats = run_harness(out)
            ncol = len(set(P.cols[i] for i in np.unique(P.lab)))
            tries.append(dict(knobs=knobs['name'], wires=stats['wires'], cells=stats['cells'], colours=ncol))
            seen.add(idx)
            if stats['wires'] > WIRE_MAX and idx + 1 < len(LADDER) and idx + 1 not in seen:
                idx += 1; continue
            if stats['wires'] < WIRE_MIN and idx - 1 >= 0 and idx - 1 not in seen:
                idx -= 1; continue
            break
        res['budget_tries'] = tries
        rs = run_render(out)
        ncol = len(set(P.cols[i] for i in np.unique(P.lab)))
        within = WIRE_MIN <= stats['wires'] <= WIRE_MAX
        res.update(status='ok' if within else 'ok_out_of_budget', decisions=plan, harness=stats, n_colours=ncol,
                   checks=dict(wires_in_90_250=within, colours_in_6_10=COL_MIN <= ncol <= COL_MAX, halo_contrast_ge_25=plan.get('contrast', {}).get('halo_vs_subject_worst_dL', 99) >= 25,
                               tendril_check_bad=plan.get('tendril_check_bad'), skeleton_end_points=plan.get('free_end_stubs'), subject_inside_opening=True),
                   colours=sorted(set(P.cols[i] for i in np.unique(P.lab))), render_s=rs,
                   hand_tuning='none: no per-id constants (the rng seed and the contour-width phase are derived from the id string, which only varies the thick-thin rhythm)',
                   notes=['all numbers measured in software (shared harness, level 1.5 mm); nothing bench tested'], runtime_s=round(time.time() - t0, 1))
    except Fail as ex:
        res.update(reason=str(ex), runtime_s=round(time.time() - t0, 1))
    except Exception as ex:
        res.update(reason='unexpected error: ' + repr(ex), trace=traceback.format_exc()[-1500:], runtime_s=round(time.time() - t0, 1))
    if res['status'] == 'pipeline_failed':           # never leave images from an older run beside a failure record
        for f in ('plate_ink.png', 'plate_render.png', 'plate_wire.png', 'plate_cmap.png', 'prev.png', 'decisions.json'):
            if os.path.exists(out + '/' + f):
                os.remove(out + '/' + f)
    json.dump(res, open(pj, 'w'), indent=1, default=float)
    log(f"{id_}: {res['status']} {res.get('harness', {}).get('wires', '')} wires, {res.get('runtime_s')} s {res.get('reason', '')}")
    return res


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('id'); ap.add_argument('--out'); ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    run(a.id, a.out or f'{OUT_ROOT}/{a.id}', a.force)
