"""Composition search for the automatic Minimalist composer.
A candidate = a set of layout parameters sampled inside the style's ranges. It is painted at low resolution, checked
automatically and scored; the best few are refined by jitter and the final one is rendered at full resolution.
Nothing here is keyed to a picture: it reads kinds, families, habitats and scene fields."""
import numpy as np, cv2
from core import *
from colour import *
from kits import *
import motifs as M

LOW_PPM = 2.5
F_ANIMAL = [0.50, 0.58, 0.66, 0.74, 0.82]
F_PLANT = [0.60, 0.70, 0.80, 0.90]
BUDGET = dict(animal=(8, 30), plant=(8, 30), landscape=(3, 30))      # wires; landscape = few broad bands (assumed lower bound 3)
W_PART = dict(contrast=3.0, budget=1.0, share=1.0, field=0.8, lead=0.6, disc=1.0, motif=0.5, frame=1.0, colours=1.0, contact=1.0, palette=0.4)


# ------------------------------------------------------------------ shared context
def make_ctx(entry, scene, kit_fn, rng, ctx_support='none'):
    kind = entry['kind']; habitat = entry.get('habitat', 'none') or 'none'
    c = dict(entry=entry, scene=scene, kind=kind, family=entry.get('family'), habitat=habitat, kit_fn=kit_fn, rng=rng, kits={})
    light = (scene.get('light') or {}).get('kind', 'none')
    if light in ('sun', 'glow', 'moon'): c['disc_reason'] = 'scene light'
    elif habitat in M.DISC_HABITATS: c['disc_reason'] = 'habitat ' + habitat
    else: c['disc_reason'] = None
    c['disc_allowed'] = c['disc_reason'] is not None
    c['motif'] = M.HABITAT_MOTIF.get(habitat)
    base, info = derive_slots(scene, kind, habitat, ctx_support); c['slots0'] = base; c['slot_info'] = info
    return c


def support_kind(entry, scene):
    lab = (scene.get('support') or {}).get('label') or 'none'
    pose = (scene.get('subject') or {}).get('pose'); apose = (entry.get('attributes') or {}).get('pose')
    fam = entry.get('family')
    if lab in ('branch', 'log', 'rock'): return 'bar'
    if lab in ('none', None) and (pose == 'flying' or apose == 'flying'): return 'none'   # a flying wader with no stated support wades nowhere
    if lab == 'water' or (fam == 'wader' and lab in ('ground', 'none')): return 'water'
    if lab == 'ground': return 'ground'
    if pose == 'flying' or apose == 'flying' or entry.get('habitat') == 'sky': return 'none'
    if pose == 'perched' or apose == 'perched': return 'bar'
    return 'ground'


def facing_sign(scene):
    f = (scene.get('subject') or {}).get('facing')
    return {'left': -1, 'right': 1}.get(f, 0)


def adj_slot_pairs(cv, roles_present):
    pairs = {}
    for (a, b), v in cv.adjacency(5.0).items():
        sa, sb = slot_of(a), slot_of(b)
        if sa != sb: pairs[tuple(sorted((sa, sb)))] = pairs.get(tuple(sorted((sa, sb))), 0) + v
    return pairs


def colour_check(ctx, cv, amb=12.0):
    pairs = adj_slot_pairs(cv, cv.roles)
    used = {slot_of(r) for r in cv.roles if r == 'field' or cv.mask(r).any()}
    slots, rep, ok = fix_contrast(ctx['slots0'], pairs.keys(), amb)
    pal_shift = float(np.mean([dE(slots[k], ctx['slots0'][k]) for k in used if k in slots])) if used else 0
    return slots, rep, ok, used, pal_shift


def min_ratio(rep, amb=12.0):
    return min([1.0 if (r['need'] <= 18 and r.get('dE', 0) >= 22.0) else r['dL'] / r['need'] for r in rep] or [1.0])


def cells_and_field(cv):
    a = cv.cells(); return len(a), (float(a.max()) / PANEL ** 2 if len(a) else 0.0), float(a.min()) if len(a) else 0.0


def band_score(v, lo, hi, slope):
    return 0.0 if lo <= v <= hi else -slope * (lo - v if v < lo else v - hi)


# ------------------------------------------------------------------ ANIMAL
def animal_kit_cached(ctx, f):
    if f not in ctx['kits']:
        k = ctx['kit_fn'](f)
        n = LOW_PPM; m = np.zeros((int(np.ceil(k['h'] * n)) + 4, int(np.ceil(k['w'] * n)) + 4), np.uint8)
        cv2.fillPoly(m, [np.round(k['sil'] * n).astype(np.int32).reshape(-1, 1, 2)], 1)
        k['mask'] = m; k['area'] = float(m.sum()) / n ** 2
        strip = m.copy(); strip[: int(max(0, (k['h'] - 0.06 * k['h']) * n))] = 0
        nn, lab, st, _ = cv2.connectedComponentsWithStats(strip, connectivity=8); comps = []
        for i in range(1, nn):
            if st[i, cv2.CC_STAT_AREA] / n ** 2 < 2.0: continue
            ys, xs = np.nonzero(lab == i); sel = np.arange(0, len(xs), max(1, len(xs) // 300))
            comps.append(np.c_[xs[sel], ys[sel]] / n)
        k['feet'] = comps; k['feet_bottom'] = [float(c[:, 1].max()) for c in comps]; ctx['kits'][f] = k
    return ctx['kits'][f]


def sample_animal(rng, ctx):
    sk = ctx['support']; sign = ctx['sign']
    f = float(rng.choice(F_ANIMAL)); kit = animal_kit_cached(ctx, f); w, h = kit['w'], kit['h']
    p = dict(f=f)
    if sign == 0: p['cx'] = float(rng.uniform(135, 165))
    else:
        frac = rng.uniform(0.46, 0.70); p['cx'] = float(PANEL * (frac if sign < 0 else 1 - frac))
    if sk == 'none': p['yb'] = float(rng.uniform(0.38, 0.6) * PANEL + h / 2)
    else: p['yb'] = float(rng.uniform(max(h + 6, 175), max(h + 8, 262)))
    p['sink'] = float(rng.uniform(0.005, 0.05) * h)
    p['theta'] = float(rng.uniform(-28, 28)) if sk == 'bar' else 0.0
    p['thick'] = float(np.clip(0.1 * kit['long'] * rng.uniform(0.8, 1.25), 12, 34))
    p['contact_mode'] = str(rng.choice(['tangent', 'photo']))
    p['phase'] = float(rng.uniform(0, 6.28))
    p['disc'] = bool(ctx['disc_allowed'] and rng.random() < 0.5)
    p['disc_r'] = float(rng.uniform(26, 42)); p['disc_c'] = [float(rng.uniform(40, 260)), float(rng.uniform(35, 170))]
    p['motif'] = bool(ctx['motif'] and ctx['support'] != 'bar' and rng.random() < 0.55)
    p['m_x'] = float(rng.uniform(25, 275)); p['m_h'] = float(rng.uniform(0.09, 0.17) * PANEL); p['m_n'] = int(rng.choice([2, 3]))
    p['m_y'] = float(rng.uniform(35, 110)); p['floor_y'] = float(rng.uniform(0.80, 0.90) * PANEL)
    p['n_pat'] = pat_choice(rng, kit)
    return p


def pat_choice(rng, kit):
    """species pattern is an identifier: when the drawing carries one, keep 6 to 12 identical rings (never none)"""
    n = len(kit['pattern']); opts = [v for v in (6, 8, 10, 12) if v <= n] or ([n] if n else [0])
    return int(rng.choice(opts))


def mutate_animal(rng, ctx, p):
    q = dict(p); kit = animal_kit_cached(ctx, p['f']); h = kit['h']
    q['cx'] += float(rng.normal(0, 8)); q['yb'] = float(np.clip(q['yb'] + rng.normal(0, 6), h + 4, 288))
    q['theta'] = float(np.clip(q['theta'] + rng.normal(0, 3), -30, 30)) if ctx['support'] == 'bar' else 0.0
    q['sink'] = float(np.clip(q['sink'] + rng.normal(0, 1.0), 0.003 * h, 0.07 * h))
    q['disc_c'] = [q['disc_c'][0] + float(rng.normal(0, 8)), q['disc_c'][1] + float(rng.normal(0, 8))]
    q['m_x'] += float(rng.normal(0, 10))
    if rng.random() < 0.15: q['n_pat'] = pat_choice(rng, kit)
    return q


def animal_geometry(ctx, p):
    kit = animal_kit_cached(ctx, p['f']); t = np.array([p['cx'] - kit['w'] / 2, p['yb'] - kit['h']])
    sk = ctx['support']; g = dict(t=t, kit=kit, sil=kit['sil'] + t)
    g['floor'] = bool(p['motif'] and ctx['motif'] in M.GROUND_BASED and sk in ('bar', 'none'))
    if sk in ('ground', 'water'):
        fb = kit['feet_bottom'] or [kit['h']]                         # horizon set by the highest foot, lower feet sink into the band
        g['y_h'] = t[1] + min(fb) - p['sink']; g['H'] = wave(g['y_h'], 1.5, p['phase'])
    if g['floor']: g['F'] = wave(p['floor_y'], 1.5, p['phase'] + 1.0)
    if sk == 'bar':
        sil = g['sil']; m = np.tan(np.radians(p['theta']))
        k = int(np.argmax(sil[:, 1] - m * sil[:, 0])); ref = sil[k]; mode = p['contact_mode']
        if mode == 'photo' and kit['contact'] is not None and kit['contact_near_bottom']: ref = kit['contact'] + t
        else: mode = 'tangent'
        # photo contact can leave the tangent point below the bar: take the lower (larger y) of the two references
        line_y = lambda x, ref=ref: ref[1] + m * (x - ref[0])
        low = sil[k]
        if line_y(low[0]) < low[1] - 0.001: ref = low
        ov = 2.5
        poly, top, m = bar_polygon(ref[0], ref[1] - ov, p['theta'], p['thick'])
        g['bar'] = poly; g['bar_top'] = top; g['bar_mode'] = mode; g['surf'] = lambda x: np.interp(x, top[:, 0], top[:, 1])
    elif sk in ('ground', 'water'): g['surf'] = lambda x: np.interp(x, g['H'][:, 0], g['H'][:, 1])
    else: g['surf'] = None
    # motif shapes
    g['motif'] = []
    if p['motif'] and ctx['motif']:
        name = ctx['motif']
        if name in M.GROUND_BASED:
            if sk in ('ground', 'water'): by = float(np.interp(p['m_x'], g['H'][:, 0], g['H'][:, 1])) + (8.0 if sk == 'water' else 1.0)
            else: by = float(np.interp(p['m_x'], g['F'][:, 0], g['F'][:, 1])) + 1.0
        else: by = p['m_y']
        g['motif'] = M.place(name, p['m_x'], by, p['m_h'], p['m_n'] if name in ('conifer', 'reeds', 'acacia', 'tuft') else 1)
    return g


def paint_animal(cv, ctx, p, g):
    kit = g['kit']; t = g['t']; sk = ctx['support']
    if p['disc']: cv.shape(ellipse(p['disc_c'][0], p['disc_c'][1], p['disc_r'], p['disc_r'], n=100), 'disc')
    if sk == 'ground': cv.band_below(g['H'], 'band')
    if g['floor']: cv.band_below(g['F'], 'band')
    for poly, role in g['motif']: cv.shape(poly, role)
    if sk == 'bar': cv.shape(g['bar'], 'support')
    for role, poly, k in kit['append']: cv.shape(poly + t, role)
    cv.shape(g['sil'], 'subject')
    for role, poly, k in kit['marks']: cv.shape(poly + t, role)
    for c in kit['pattern'][: p['n_pat']]:
        r = kit['r_ring']; cv.shape(ellipse(c[0] + t[0], c[1] + t[1], r, r * .92, 0.25), 'ring'); cv.shape(ellipse(c[0] + t[0], c[1] + t[1], r * .5, r * .46, 0.25), 'ring_core')
    if kit['eye'] is not None:
        e = kit['eye'] + t; r = kit['r_eye']
        if kit['eye_iris']:
            cv.shape(ellipse(e[0], e[1], r, r, n=40), 'iris'); cv.shape(ellipse(e[0], e[1], max(1.6, 0.45 * r), max(1.6, 0.45 * r), n=24), 'pupil')
        else: cv.shape(ellipse(e[0], e[1], r, r, n=40), 'pupil')
        if kit['eye_hi'] and r >= 4.5: cv.shape(ellipse(e[0] + 0.3 * r, e[1] - 0.3 * r, 0.3 * r, 0.3 * r, n=20), 'hi')
    if sk == 'water':
        top = g['H']; stripe = float(np.clip(0.13 * kit['h'], 18, 32)); bot = wave(g['y_h'] + stripe, 1.5, p['phase'] + 0.5)
        cv.band_below(bot, 'band', line=False)
        cv.fill(np.vstack([top, bot[::-1]]), 'water'); cv.stroke(top); cv.stroke(bot)


def circle_overlap(c1, r1, c2, r2):
    """fraction of circle 2 covered by circle 1 (linear approximation between touching and containing)"""
    d = float(np.hypot(*(np.asarray(c1) - np.asarray(c2))))
    if d >= r1 + r2: return 0.0
    if d <= max(r1 - r2, 0): return 1.0
    return float((r1 + r2 - d) / (2 * r2)) if r2 > 0 else 0.0


def eval_animal(ctx, p):
    kit = animal_kit_cached(ctx, p['f']); g = animal_geometry(ctx, p)
    cv = Canvas(LOW_PPM); paint_animal(cv, ctx, p, g)
    sk = ctx['support']; parts = {}; flags = []
    t = g['t']
    # --- frame: share of the silhouette outside the panel, head circle and eye inside
    m = kit['mask']; ox, oy = int(round(t[0] * LOW_PPM)), int(round(t[1] * LOW_PPM)); n = cv.n
    x0, y0 = max(ox, 0), max(oy, 0); x1, y1 = min(ox + m.shape[1], n), min(oy + m.shape[0], n)
    inside = float(m[y0 - oy:y1 - oy, x0 - ox:x1 - ox].sum()) if x1 > x0 and y1 > y0 else 0.0
    out_frac = 1.0 - inside / max(1.0, float(m.sum()))
    head_ok = True
    if kit['head_c'] is not None:
        hc = kit['head_c'] + t; r = kit['head_r']; head_ok = (hc.min() - r > 3.0) and (hc.max() + r < PANEL - 3.0)
        if kit['eye'] is not None:
            e = kit['eye'] + t; head_ok = head_ok and (e > 10).all() and (e < PANEL - 10).all()
    lo_e, hi_e = kit['ext'][0] + t, kit['ext'][1] + t
    over = max(-lo_e[0], hi_e[0] - PANEL, -lo_e[1], hi_e[1] - PANEL, 0.0)
    near = min(lo_e[0], PANEL - hi_e[0], lo_e[1])
    if kit['append'] and over > 6.0: flags.append('subject_cut')
    parts['frame'] = -10 * out_frac + (-3.0 if not head_ok else 0.0) + (-0.5 if near < 4.0 else 0.0)
    if not head_ok: flags.append('head_cut')
    if out_frac > 0.015: flags.append('subject_cut')
    # --- contact: no foot above its support
    contact_ok = True; touch = 0.0
    if g['surf'] is not None:
        for comp in kit['feet']:
            gap = float(np.min(g['surf'](comp[:, 0] + t[0]) - (comp[:, 1] + t[1])))
            if gap > 2.5: contact_ok = False
        sup = cv.mask('support') if sk == 'bar' else cv.mask('band') | cv.mask('water')
        sm = np.zeros((n, n), np.uint8); cv2.fillPoly(sm, [np.round(g['sil'] * LOW_PPM).astype(np.int32).reshape(-1, 1, 2)], 1)
        touch = float((cv2.dilate(sm, np.ones((5, 5), np.uint8)).astype(bool) & sup).sum()) / LOW_PPM ** 2
        if touch < 8.0: contact_ok = False
    bearing_ok = True
    if g['surf'] is not None:                     # the subject must rest on its support at two places or along a stretch, not hang on one point
        sil = g['sil']; gap = g['surf'](sil[:, 0]) - sil[:, 1]
        on = np.sort(sil[(gap <= 3.0) & (gap >= -p['thick'] - 40)][:, 0]) if sk != 'bar' else np.sort(sil[(gap <= 3.0) & (gap >= -p['thick'])][:, 0])
        if len(on) == 0: bearing_ok = False
        else:
            groups = 1 + int((np.diff(on) > 6.0).sum()); extent = float(on[-1] - on[0])
            bearing_ok = groups >= 2 or extent >= 0.15 * kit['w']
    parts['contact'] = (0.0 if contact_ok else -3.0) + (0.0 if bearing_ok else -1.5)
    if not bearing_ok: flags.append('single_point_support')
    if not contact_ok: flags.append('floating')
    # --- disc: not over the head, a depth cue (partly hidden), prior against it
    disc_pen = 0.0
    if p['disc']:
        ov = circle_overlap(p['disc_c'], p['disc_r'], kit['head_c'] + t, kit['head_r']) if kit['head_c'] is not None else 0.0
        vis = float(cv.mask('disc').sum()) / LOW_PPM ** 2 / (np.pi * p['disc_r'] ** 2); hid = 1 - vis
        disc_pen = -(0.15 if ctx['disc_reason'] == 'scene light' else 0.35) - (3.0 if ov > 0.08 else 0.0) + (0.3 if 0.05 <= hid <= 0.6 else -0.2)
        if ov > 0.08: flags.append('disc_on_head')
        if hid > 0.75: disc_pen -= 0.6
        if 0.05 < hid < 0.2: disc_pen -= 0.3                       # a disc barely nicked by the subject looks accidental
    parts['disc'] = disc_pen
    # --- motif visibility and prior
    mp = 0.0
    if g['motif']:
        tot = sum(poly_area(po) for po, r in g['motif']); vis = float(cv.mask('motif').sum() + cv.mask('motif_band').sum()) / LOW_PPM ** 2
        mp = 0.2 if vis / max(tot, 1) >= 0.8 else -0.8
    parts['motif'] = mp
    # --- colours and contrast
    slots, rep, cok, used, shift = colour_check(ctx, cv)
    mn = min_ratio(rep)
    parts['contrast'] = float(np.clip(mn, 0, 1)) - (0 if cok else 1.0)
    parts['colours'] = 0.0 if 3 <= len(used) <= 6 else -1.0
    parts['palette'] = -min(shift, 60) / 60.0
    # --- budget (cells as the cheap stand-in for wires), subject share, field share, lead room
    nc, big, small = cells_and_field(cv); lo, hi = BUDGET['animal']
    parts['budget'] = band_score(nc, lo, hi, 0.15) + (0.0 if small >= 6 else -0.3)
    share = kit['area'] / PANEL ** 2; parts['share'] = band_score(share, 0.10, 0.40, 8.0)
    parts['field'] = band_score(big, 0.30, 0.82, 4.0)
    lead = 0.0
    if ctx['sign'] != 0:
        sx0, sx1 = t[0], t[0] + kit['w']
        front, behind = (sx0, PANEL - sx1) if ctx['sign'] < 0 else (PANEL - sx1, sx0)
        lead = min(front / max(behind, 12.0) / 1.5, 1.0)
    parts['lead'] = lead
    score = sum(W_PART.get(k, 1.0) * v for k, v in parts.items())
    info = dict(parts={k: round(float(v), 3) for k, v in parts.items()}, cells=nc, largest_cell=round(big, 3), smallest_cell=round(small, 1),
                share=round(share, 3), out_frac=round(out_frac, 3), flags=flags, touch_mm2=round(touch, 1), colours=sorted(used),
                min_dL_ratio=round(mn, 2), bar_mode=g.get('bar_mode'))
    return score, info, slots, rep, cok


# ------------------------------------------------------------------ PLANT
def plant_kit_cached(ctx, f, rot, mir):
    key = (f, rot, mir)
    if key not in ctx['kits']: ctx['kits'][key] = ctx['kit_fn'](f, rot, mir)
    return ctx['kits'][key]


def sample_plant(rng, ctx):
    f = float(rng.choice(F_PLANT)); fam = ctx['family']
    rot = float(rng.choice([0, 0, 15, -15, 30, -30])) if fam in ('branch',) else 0.0
    mir = bool(rng.random() < 0.5)
    kit = plant_kit_cached(ctx, f, rot, mir); w, h = kit['w'], kit['h']
    p = dict(f=f, rot=rot, mir=mir, cx=float(rng.choice([rng.uniform(135, 165), rng.uniform(95, 115), rng.uniform(185, 205)])))
    p['bottom'] = float(rng.uniform(max(h + 8, 262), max(h + 8, 262) + 30)); p['bottom'] = min(p['bottom'], 318.0)
    p['ground'] = bool(fam == 'tree' and rng.random() < 0.6); p['ground_y'] = float(rng.uniform(0.80, 0.9) * PANEL); p['phase'] = float(rng.uniform(0, 6.28))
    p['disc'] = bool(ctx['disc_allowed'] and rng.random() < 0.4); p['disc_r'] = float(rng.uniform(30, 45)); p['disc_off'] = [float(rng.uniform(-.5, .5)), float(rng.uniform(-.5, .5))]
    return p


def mutate_plant(rng, ctx, p):
    q = dict(p); kit = plant_kit_cached(ctx, p['f'], p['rot'], p['mir'])
    q['cx'] += float(rng.normal(0, 8)); q['bottom'] = float(np.clip(q['bottom'] + rng.normal(0, 6), kit['h'] + 6, 320))
    q['disc_off'] = [q['disc_off'][0] + float(rng.normal(0, .1)), q['disc_off'][1] + float(rng.normal(0, .1))]
    return q


def plant_geometry(ctx, p):
    kit = plant_kit_cached(ctx, p['f'], p['rot'], p['mir'])
    t = np.array([p['cx'] - kit['w'] / 2, p['bottom'] - kit['h']])
    if p['ground']:
        t[1] = p['ground_y'] + 0.03 * kit['h'] - kit['h'];
    return dict(t=t, kit=kit)


def paint_plant(cv, ctx, p, g):
    kit, t = g['kit'], g['t']
    if p['disc']:
        c = kit['head_c'] + t + np.array(p['disc_off']) * p['disc_r']; cv.shape(ellipse(c[0], c[1], p['disc_r'], p['disc_r'], n=100), 'disc')
    if p['ground']: cv.band_below(wave(p['ground_y'], 1.5, p['phase']), 'band')
    for sh in kit['shapes']: cv.shape(sh['poly'] + t, sh['role'])


def eval_plant(ctx, p):
    g = plant_geometry(ctx, p); kit, t = g['kit'], g['t']
    cv = Canvas(LOW_PPM); paint_plant(cv, ctx, p, g); parts = {}; flags = []
    o = kit['outline'] + t
    cut_bottom = max(0.0, o[:, 1].max() - PANEL); cut_other = max(0.0, -o[:, 0].min(), o[:, 0].max() - PANEL, -o[:, 1].min())
    ok = cut_other < 3.0 and cut_bottom < 0.08 * kit['h'] and o[:, 1].min() > 3.0
    hc = kit['head_c'] + t; ok = ok and 8 < hc[0] < PANEL - 8 and 8 < hc[1] < PANEL - 8
    parts['frame'] = 0.0 if ok else -3.0
    if not ok: flags.append('subject_cut')
    if p['disc']:
        c = hc + np.array(p['disc_off']) * p['disc_r']; ov = circle_overlap(c, p['disc_r'], hc, kit['head_r'])
        parts['disc'] = -(0.15 if ctx['disc_reason'] == 'scene light' else 0.35) - (0.5 if ov > 0.8 else 0)
    else: parts['disc'] = 0.0
    parts['contact'] = 0.0
    slots, rep, cok, used, shift = colour_check(ctx, cv)
    mn = min_ratio(rep); parts['contrast'] = float(np.clip(mn, 0, 1)) - (0 if cok else 1.0)
    parts['colours'] = 0.0 if 3 <= len(used) <= 6 else -1.0; parts['palette'] = -min(shift, 60) / 60.0
    nc, big, small = cells_and_field(cv); lo, hi = BUDGET['plant']
    parts['budget'] = band_score(nc, lo, hi, 0.15) + (0.0 if small >= 6 else -0.3)
    sm = sum(sh['area'] for sh in kit['shapes']); share = sm / PANEL ** 2
    parts['share'] = band_score(share, 0.08, 0.40, 8.0); parts['field'] = band_score(big, 0.30, 0.85, 4.0)
    bal = 1.0 - min(abs((kit['outline'][:, 0].mean() + t[0]) - PANEL / 2) / (PANEL / 2), 1.0)
    parts['lead'] = 0.5 * bal
    score = sum(W_PART.get(k, 1.0) * v for k, v in parts.items())
    info = dict(parts={k: round(float(v), 3) for k, v in parts.items()}, cells=nc, largest_cell=round(big, 3), smallest_cell=round(small, 1),
                share=round(share, 3), flags=flags, colours=sorted(used), min_dL_ratio=round(mn, 2))
    return score, info, slots, rep, cok


# ------------------------------------------------------------------ LANDSCAPE
def sample_land(rng, ctx):
    z = float(rng.choice([1.0, 0.85, 0.7])); p = dict(z=z, ox=float(rng.uniform(0, 1)), oy=float(rng.uniform(0, 1)), accent=bool(rng.random() < 0.7),
                                                      mirror=bool(rng.random() < 0.5), acc_i=int(rng.integers(0, 4)))
    return p


def mutate_land(rng, ctx, p):
    q = dict(p); q['ox'] = float(np.clip(q['ox'] + rng.normal(0, .12), 0, 1)); q['oy'] = float(np.clip(q['oy'] + rng.normal(0, .12), 0, 1)); return q


def land_geometry(ctx, p):
    layers, accents = ctx['land']; W, H = ctx['frame_px']
    side = p['z'] * min(W, H); x0 = p['ox'] * (W - side); y0 = p['oy'] * (H - side); s = PANEL / side
    def tf(q):
        q = (q - [x0, y0]) * s
        if p['mirror']: q = q * [-1, 1] + [PANEL, 0]
        return q
    L = [dict(fill=l['fill'], poly=tf(l['pts'])) for l in layers]
    acc = []
    if p['accent'] and accents:
        ranked = sorted(accents, key=lambda a: ({'sun': 0, 'moon': 0, 'tree': 1, 'waterfall': 2}.get(a['kind'], 3), -poly_area(a['pts'])))
        ranked = [a for a in ranked if a['kind'] not in ('sun', 'moon') or ctx['disc_allowed']]
        if ranked:
            a = ranked[p['acc_i'] % min(len(ranked), 3)]; acc = [dict(kind=a['kind'], poly=tf(a['pts']))]
    return dict(layers=L, accents=acc)


def paint_land(cv, ctx, p, g, keep=None, assign=None):
    for i, l in enumerate(g['layers']):
        if l['fill'] == 'sky' or (keep is not None and i not in keep): continue
        role = assign[i] if assign else 'layer_' + l['fill']
        cv.fill(l['poly'], role); cv.stroke_inside(np.vstack([l['poly'], l['poly'][:1]]))
    for a in g['accents']:
        cv.shape(a['poly'], 'accent')


def land_assign(layers, keep):
    """kept non-sky layers back to front -> slots by depth rank (aerial perspective: far is lighter and cooler)"""
    order = [i for i in keep if layers[i]['fill'] not in ('water', 'sky')]; pool = {1: ['dark'], 2: ['band', 'dark'], 3: ['water', 'band', 'dark'], 4: ['water', 'band', 'subject', 'dark']}
    seq = pool.get(min(len(order), 4), ['water', 'band', 'subject', 'dark'])
    out = {}
    for k, i in enumerate(order): out[i] = seq[min(k, len(seq) - 1)] if len(order) <= 4 else seq[min(k, 3)]
    for i in keep:
        if layers[i]['fill'] == 'water': out[i] = 'water' if 'water' not in out.values() else 'band'
    return out


def eval_land(ctx, p):
    g = land_geometry(ctx, p); layers = g['layers']; n = len(layers)
    cv = Canvas(LOW_PPM); keep = list(range(n)); assign = land_assign(layers, keep); paint_land(cv, ctx, p, g, keep, assign)
    vis = {i: float(cv.mask(assign[i]).sum()) / LOW_PPM ** 2 / PANEL ** 2 for i in keep if layers[i]['fill'] != 'sky' and i in assign}
    keep2 = [i for i in keep if layers[i]['fill'] == 'sky' or vis.get(i, 0) >= 0.06]
    non_sky = [i for i in keep2 if layers[i]['fill'] != 'sky']
    if len(non_sky) > 4: non_sky = sorted(non_sky, key=lambda i: -vis.get(i, 0))[:4]
    keep2 = sorted(set(non_sky) | {i for i in keep2 if layers[i]['fill'] == 'sky'})
    assign = land_assign(layers, keep2); cv = Canvas(LOW_PPM); paint_land(cv, ctx, p, g, keep2, assign)
    parts = {}; flags = []
    slots, rep, cok, used, shift = colour_check(ctx, cv, amb=18.0)
    mn = min_ratio(rep); parts['contrast'] = float(np.clip(mn, 0, 1)) - (0 if cok else 1.0)
    parts['colours'] = 0.0 if 3 <= len(used) <= 6 else -1.0; parts['palette'] = -min(shift, 60) / 60.0
    nc, big, small = cells_and_field(cv); lo, hi = BUDGET['landscape']
    nb = len([i for i in keep2 if layers[i]['fill'] != 'sky'])
    parts['budget'] = band_score(nc, lo, hi, 0.2) + (0.0 if 2 <= nb <= 4 else -0.8) + (0.0 if small >= 20 else -0.5)
    parts['share'] = 0.0; parts['field'] = band_score(big, 0.12, 0.60, 3.0)
    sky_vis = 1 - sum(vis.get(i, 0) for i in non_sky)
    parts['lead'] = 0.4 if 0.2 <= sky_vis <= 0.55 else 0.0                           # a quiet sky, a third to a half of the panel
    parts['frame'] = 0.0; parts['motif'] = 0.8 if g['accents'] else 0.0; parts['disc'] = (-0.15 if g['accents'] and g['accents'][0]['kind'] in ('sun', 'moon') else 0.0); parts['contact'] = 0.0
    score = sum(W_PART.get(k, 1.0) * v for k, v in parts.items())
    ctx['_assign'] = assign
    info = dict(parts={k: round(float(v), 3) for k, v in parts.items()}, cells=nc, largest_cell=round(big, 3), smallest_cell=round(small, 1),
                bands=nb, sky_share=round(sky_vis, 2), flags=flags, colours=sorted(used), min_dL_ratio=round(mn, 2),
                accent=(g['accents'][0]['kind'] if g['accents'] else None), keep=keep2, assign={str(k): v for k, v in assign.items()})
    return score, info, slots, rep, cok
