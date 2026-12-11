"""Colour by role: scene palette -> the style's seven slots, with an L* contrast fix between touching cells."""
import numpy as np
from core import *

# element role -> slot (colour). Roles equal to a slot name map to themselves.
ROLE_SLOT = dict(field='field', disc='light', band='band', water='water', support='dark', motif='dark', motif_band='band',
                 subject='subject', mark_dark='dark', mark_pale='white', hi='white', iris='accent', pupil='dark',
                 ring='dark', ring_core='subject', accent='accent', layer_sky='field', layer_far='water', layer_middle='band',
                 layer_near='dark', layer_water='water', leaf='band', stem='dark')
PRI = dict(subject=6, accent=5, dark=4, band=3, water=3, field=2, light=1, white=1)
RANGE = dict(subject=(20, 82), dark=(6, 40), accent=(40, 85), band=(10, 92), water=(10, 92), field=(10, 96), light=(70, 97), white=(86, 98))


def slot_of(role): return ROLE_SLOT.get(role, role)


def need_dL(a, b, amb=12.0):
    """required L* difference between touching cells: structural pairs 25 (the style rule), accent 18, ambient 12"""
    if 'subject' in (a, b) or 'dark' in (a, b): return 25.0
    if 'white' in (a, b) and 'accent' not in (a, b): return 6.0      # pale marks and highlights may sit tone on tone with the field
    if {a, b} == {'light', 'field'}: return 8.0                      # a pale disc on a pale field may be tone on tone
    if 'accent' in (a, b): return 18.0
    return amb


def _clampLC(hex_, Lr=None, Cmax=None, Cmin=None, Cmul=1.0):
    L, C, h = lch(hex_lab(hex_))
    C = C * Cmul
    if Cmax is not None: C = min(C, Cmax)
    if Cmin is not None and C > 6: C = max(C, Cmin)
    if Lr is not None: L = min(max(L, Lr[0]), Lr[1])
    lab = from_lch(L, C, h)
    return with_L(lab_hex(lab), L)


def _pal(scene, *roles):
    return sorted([p for p in scene.get('palette', []) if p.get('role') in roles], key=lambda p: -p.get('area_frac', 0))


def _setting(scene, *labels):
    for s in scene.get('setting', []) or []:
        if s.get('label') in labels and s.get('colour'): return s['colour']
    return None


def derive_slots(scene, kind='animal', habitat='none', support='none'):
    """returns {slot: hex}; every choice is a rule on the scene palette (nothing per picture)"""
    sc = scene.get('subject', {}).get('colours', {}) or {}
    pal = scene.get('palette', [])
    main = sc.get('main') or (_pal(scene, 'subject') or [{'hex': '#9A7B4F'}])[0]['hex']
    subject = _clampLC(main, Lr=(30, 72), Cmax=62, Cmin=30, Cmul=1.2)
    sub_h = lch(hex_lab(subject))[2]
    dark_src = None
    for p in _pal(scene, 'support', 'ground'):
        dark_src = p['hex']; break
    dark_src = dark_src or sc.get('secondary') or main
    dark = _clampLC(dark_src, Lr=(10, 24), Cmax=20)
    field_src = _setting(scene, 'sky', 'backdrop_blur') or (_pal(scene, 'sky') or [{}])[0].get('hex')
    if not field_src:
        others = sorted([p for p in pal if p.get('role') != 'subject'], key=lambda p: -p.get('area_frac', 0))
        field_src = others[0]['hex'] if others else '#EFE6CF'
    field = _clampLC(field_src, Lr=(42, 90), Cmax=34)
    band_src = (_pal(scene, 'ground', 'support') or [{}])[0].get('hex') or _setting(scene, 'ground', 'vegetation', 'hills')
    if not band_src or dE(band_src, field_src) < 8: band_src = lab_hex(from_lch(max(20, L_of(field) - 22), 28, (lch(hex_lab(field))[2] + 40) % 360))
    band = _clampLC(band_src, Lr=(30, 78), Cmax=48)
    w_src = _setting(scene, 'water')
    if not w_src:
        fh = lch(hex_lab(field))[2]; w_src = lab_hex(from_lch(58, 26, fh if 190 < fh < 260 else 232))
    water = _clampLC(w_src, Lr=(35, 75), Cmax=40)
    if support == 'water':                                   # wading: the water takes the support colour, the ground below it is a pale sand
        sup = (_pal(scene, 'support') or [{}])[0].get('hex')
        if sup: water = _clampLC(sup, Lr=(35, 75), Cmax=40)
        band = lab_hex(from_lch(80, 16, 85))
    cands = [sc.get('eye'), sc.get('accent')] + [p['hex'] for p in _pal(scene, 'accent')]
    cands = [c for c in cands if c]
    best = max(cands, key=lambda c: lch(hex_lab(c))[1]) if cands else None
    if best is None or lch(hex_lab(best))[1] < 14:
        accent = lab_hex(from_lch(68, 56, (sub_h + 150) % 360)); acc_rule = 'complement of subject hue'
    else:
        accent = _clampLC(best, Lr=(55, 78), Cmax=80, Cmin=48, Cmul=1.3); acc_rule = 'scene accent boosted'
    lc = (scene.get('light') or {}).get('colour')
    light = _clampLC(lc, Lr=(80, 95), Cmax=40) if lc else _clampLC(field, Lr=(90, 95), Cmax=24)
    if kind in ('plant', 'landscape'):
        greens = [p for p in sorted(pal, key=lambda p: -p.get('area_frac', 0)) if 70 <= lch(hex_lab(p['hex']))[2] <= 170 and lch(hex_lab(p['hex']))[1] > 14]
        if greens: band = _clampLC(greens[0]['hex'], Lr=(30, 70), Cmax=52, Cmin=28)
        elif kind == 'plant': band = lab_hex(from_lch(48, 38, 135))
    white = lab_hex(from_lch(96, 5, lch(hex_lab(field))[2]))
    return dict(field=field, subject=subject, dark=dark, accent=accent, band=band, water=water, light=light, white=white), dict(accent_rule=acc_rule)


def fix_contrast(slots, pairs, amb=12.0):
    """pairs: iterable of (slotA, slotB) that touch. Adjust the lowest-priority slot of a failing pair to the nearest legal L*.
    returns (slots, report, ok)"""
    slots = dict(slots); pairs = {tuple(sorted(p)) for p in pairs if p[0] != p[1]}
    Lc = {k: L_of(v) for k, v in slots.items()}; stuck = set()
    for it in range(14):
        bad = [(a, b) for a, b in pairs if abs(Lc[a] - Lc[b]) < need_dL(a, b, amb) - 0.5
               and not (need_dL(a, b, amb) <= amb and dE(slots[a], slots[b]) >= 22.0)]   # ambient pairs may differ by hue instead of lightness
        if not bad: break
        inv = {x for p in bad for x in p} - stuck
        if not inv: break
        s = min(inv, key=lambda k: PRI.get(k, 0))
        cons = [(o, need_dL(s, o, amb)) for p in pairs if s in p for o in p if o != s]
        lo, hi = RANGE.get(s, (8, 96))
        cands = [v for v in range(lo, hi + 1, 2) if all(abs(v - Lc[o]) >= n for o, n in cons)]
        if not cands: stuck.add(s); continue
        v = min(cands, key=lambda c: abs(c - Lc[s])); Lc[s] = v; slots[s] = with_L(slots[s], v)
    rep = [dict(a=a, b=b, dL=round(abs(Lc[a] - Lc[b]), 1), need=need_dL(a, b, amb)) for a, b in sorted(pairs)]
    for r in rep: r['dE'] = round(dE(slots[r['a']], slots[r['b']]), 1)
    ok = all(r['dL'] >= r['need'] - 0.5 or (r['need'] <= amb and r['dE'] >= 22.0) for r in rep)
    return slots, rep, ok
