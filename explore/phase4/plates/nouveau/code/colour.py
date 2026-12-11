"""Colour rules: Lab helpers, jewel-tone mapping by role, habitat palettes, contrast checks."""
import math
import numpy as np
from skimage import color as skc


def hex2rgb(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb2hex(c):
    return '#%02X%02X%02X' % tuple(int(max(0, min(255, round(v)))) for v in c)


def lab(h):
    rgb = np.array(hex2rgb(h), float)[None, None, :] / 255.0
    return skc.rgb2lab(rgb)[0, 0]


def from_lab(L, a, b):
    rgb = skc.lab2rgb(np.array([[[L, a, b]]], float))[0, 0]
    return rgb2hex(np.clip(rgb, 0, 1) * 255)


def Lstar(h):
    return float(lab(h)[0])


def dE(h1, h2):
    return float(np.linalg.norm(lab(h1) - lab(h2)))


def lch(h):
    L, a, b = lab(h)
    return L, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360


def from_lch(L, C, H):
    r = math.radians(H)
    # reduce chroma until in gamut
    for _ in range(30):
        rgb = skc.lab2rgb(np.array([[[L, C * math.cos(r), C * math.sin(r)]]], float))[0, 0]
        lab_back = skc.rgb2lab(np.clip(rgb, 0, 1)[None, None, :])[0, 0]
        if np.linalg.norm(lab_back - np.array([L, C * math.cos(r), C * math.sin(r)])) < 2.5:
            break
        C *= 0.92
    return rgb2hex(np.clip(rgb, 0, 1) * 255)


# role -> (L range, chroma range, neutral fallback hue)
ROLE_RANGE = dict(main=(38, 66, 26, 58, 250), mid=(36, 74, 24, 56, 40), accent=(58, 82, 34, 66, 75),
                  support=(24, 50, 20, 44, 55), light=(80, 92, 8, 24, 85), dark=(10, 20, 8, 22, 300))


def jewel(hexv, role='main', hue_fb=None):
    """map a source colour into a muted jewel tone for the role: clamp lightness and chroma, keep the hue
    (neutral greys get the role's fallback hue)."""
    L0, C0, H0 = lch(hexv)
    l0, l1, c0, c1, hfb = ROLE_RANGE[role]
    if C0 < 9:
        H0 = hue_fb if hue_fb is not None else hfb
    L = min(max(L0, l0), l1)
    C = min(max(C0 * 1.15, c0), c1)
    return from_lch(L, C, H0)


# named anchors used by motifs (all muted jewel tones)
ANCH = dict(cream='#F1E7C6', ivory='#F6F0DC', amber='#D9A03A', gold='#D9A03A', olive='#7B7A33', sage='#A9B88F', moss='#8FA040',
            teal='#1F5B5E', green='#2B5A3A', navy='#1F2F5E', plum='#5A2A4E', aub='#33192F', rose='#C98C86', ruby='#8E2F45',
            terracotta='#B4572F', sienna='#C0762F', brown='#8A5128', cocoa='#6B4426', blue='#4C5A8A', ice='#A9C4D6',
            slate='#3A4F63', ochre='#B38A2E', lilac='#8E7CB3')

# habitat -> alternatives (ground, field, band, leaf_a, leaf_b, berry, tint)
HAB = {
    'forest':  [dict(ground='#1E4A32', field='#2F6B4A', band='#7A4A25', leaf_a='#7B7A33', leaf_b='#A9B88F', berry='#5A4E93', tint='#A5BC45'),
                dict(ground='#33401F', field='#3F6B3A', band='#5A3A1E', leaf_a='#8FA040', leaf_b='#C9D49A', berry='#B4572F', tint='#D9A03A')],
    'wetland': [dict(ground='#1B4B57', field='#2C6B7A', band='#16202C', leaf_a='#6F7F2E', leaf_b='#A9BE8A', berry='#D9A03A', tint='#8FC0C0'),
                dict(ground='#1C3F4A', field='#3A7C72', band='#2B2B4A', leaf_a='#7B8A33', leaf_b='#B8C98F', berry='#C98C86', tint='#A7D0C4')],
    'river':   [dict(ground='#1F3B63', field='#2F6F8F', band='#5A2A4E', leaf_a='#3F7F6A', leaf_b='#A9C8B0', berry='#D9A03A', tint='#7FB5C8'),
                dict(ground='#23406B', field='#3B7DA0', band='#33192F', leaf_a='#5E8F5A', leaf_b='#B5D0B0', berry='#C98C86', tint='#9CC5D6')],
    'mountain': [dict(ground='#2B2F4F', field='#4C5A8A', band='#33192F', leaf_a='#4F7A6E', leaf_b='#A9B88F', berry='#C98C86', tint='#8E9CC4'),
                 dict(ground='#2E3B45', field='#5B7388', band='#4A2B3F', leaf_a='#5A7F55', leaf_b='#B8C7A0', berry='#D9A03A', tint='#A3B5C8')],
    'prairie': [dict(ground='#4B2A44', field='#B08A2E', band='#2A2A3E', leaf_a='#6F7F2E', leaf_b='#D9CC8A', berry='#8E2F45', tint='#E0C060'),
                dict(ground='#3A2A4E', field='#9C7A32', band='#5A2A2A', leaf_a='#7B8A33', leaf_b='#E0D49A', berry='#B4572F', tint='#D9B24A')],
    'savanna': [dict(ground='#5A2A4E', field='#B4572F', band='#33192F', leaf_a='#7B7A33', leaf_b='#D2BC6A', berry='#F1E7C6', tint='#D9A03A'),
                dict(ground='#4A2A3A', field='#A8672F', band='#2B3A2E', leaf_a='#6F7F2E', leaf_b='#C9B66A', berry='#F1E7C6', tint='#E0A850')],
    'garden':  [dict(ground='#5A2A4E', field='#2B5A3A', band='#33192F', leaf_a='#7B7A33', leaf_b='#A9B88F', berry='#C98C86', tint='#8E7CB3'),
                dict(ground='#3A2A5A', field='#2F6B5A', band='#5A2A4E', leaf_a='#6F8F4A', leaf_b='#B5C79A', berry='#D9A03A', tint='#C98C86')],
    'sky':     [dict(ground='#1F2F5E', field='#3E5FA0', band='#33192F', leaf_a='#5E7FA8', leaf_b='#C4D4E4', berry='#D9A03A', tint='#8FA9D0'),
                dict(ground='#2A2A5E', field='#5A6FB0', band='#4A2B3F', leaf_a='#7B8FC0', leaf_b='#D2DCEA', berry='#C98C86', tint='#A3B5D8')],
    'snow':    [dict(ground='#1F3552', field='#5E86A8', band='#33192F', leaf_a='#4F7A6E', leaf_b='#D6E4EC', berry='#8E2F45', tint='#BCD3E2'),
                dict(ground='#2A3A55', field='#7A9AB5', band='#2B2B4A', leaf_a='#5A8A80', leaf_b='#E0ECF2', berry='#B4572F', tint='#CBDCE8')],
    'none':    [dict(ground='#1F5B5E', field='#2B5A3A', band='#5A2A4E', leaf_a='#7B7A33', leaf_b='#A9B88F', berry='#5A2A4E', tint='#A9B88F'),
                dict(ground='#5A2A4E', field='#1F5B5E', band='#33192F', leaf_a='#7B7A33', leaf_b='#A9B88F', berry='#D9A03A', tint='#C98C86')],
}


def pick_habitat_palette(habitat, ref_hex_list):
    """choose between the habitat's two alternatives by closeness of the field colour to the scene's
    non-subject colours (sky/ground/foliage)."""
    alts = HAB.get(habitat, HAB['none'])
    if not ref_hex_list:
        return alts[0], 0
    best, bi, bs = None, 0, 1e9
    for i, a in enumerate(alts):
        s = min(dE(a['field'], r) for r in ref_hex_list)
        if s < bs:
            best, bi, bs = a, i, s
    return best, bi


def worst_dL(sub_cols, other, min_frac=0.06):
    """sub_cols: list of (hex, area_frac). min over colours with frac >= min_frac of |L*diff|."""
    ds = [abs(Lstar(c) - Lstar(other)) for c, f in sub_cols if f >= min_frac]
    return min(ds) if ds else 99.0


def choose_halo_colour(sub_cols, candidates, field, min_gap=25, min_field=15):
    """halo disc colour: maximise the worst L* gap to the subject colours; must also differ from the field."""
    best, bs = None, -1
    for c in candidates:
        g = worst_dL(sub_cols, c)
        gf = abs(Lstar(c) - Lstar(field))
        s = min(g, 60) + (0 if gf >= min_field else -30)
        if s > bs:
            best, bs = c, s
    return best, worst_dL(sub_cols, best), abs(Lstar(best) - Lstar(field))
