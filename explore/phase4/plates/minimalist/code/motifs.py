"""Small motif vocabulary, chosen by habitat (never by picture). Each motif is a function of a height (mm) returning shapes in
local coordinates: base at y = 0, growing upwards (negative y), centred at x = 0.  A shape is (polygon, role)."""
import numpy as np
from core import *

HABITAT_MOTIF = dict(forest='conifer', wetland='reeds', river='pebbles', mountain='ridge', prairie='tuft', savanna='acacia',
                     garden='leafpair', sky='cloudbar', snow='drift', none=None)
GROUND_BASED = {'conifer', 'reeds', 'ridge', 'tuft', 'acacia', 'leafpair', 'drift', 'pebbles'}
# habitats in which a sun / moon disc is part of the vocabulary (open sky). Others never get one unless the scene has a light.
DISC_HABITATS = {'savanna', 'prairie', 'mountain', 'sky', 'snow'}


def _lens(base, h, lean, w):
    """thin pointed blade from (base) to height h, leaning by 'lean' mm"""
    t = np.linspace(0, 1, 18); cx = base + lean * t ** 1.6; y = -h * t
    wd = w * np.sin(np.pi * np.clip(t * 0.9 + 0.05, 0, 1)) ** 0.8 + 0.5
    left = np.c_[cx - wd / 2, y]; right = np.c_[cx + wd / 2, y]
    return np.vstack([left, right[::-1]])


def conifer(h):
    w = 0.5 * h; R = [(0, -h), (.22, -.66), (.10, -.66), (.34, -.36), (.16, -.36), (.5, -.1), (.07, -.1), (.07, 0)]
    right = np.array([(x * w, y * h if abs(y) > 1 else y * h) for x, y in R]); right[0] = (0, -h)
    left = right[::-1].copy(); left[:, 0] *= -1
    return [(np.vstack([right, left[1:-1]]), 'motif')]


def reeds(h):
    return [(_lens(x, h * k, l, 3.4), 'motif') for x, k, l in ((-7, 0.8, -4), (0, 1.0, 1.5), (7, 0.68, 5))]


def pebbles(h):
    return [(ellipse(x, -r * 0.55, r, r * 0.6), 'motif') for x, r in ((-1.1 * h * .5, h * .3), (0, h * .22), (1.0 * h * .45, h * .27))]


def ridge(h):
    w = 2.2 * h
    return [(np.array([(-w / 2, 0), (-0.12 * w, -h), (-0.03 * w, -0.88 * h), (0.5 * w, 0)]), 'motif_band')]


def tuft(h):
    return [(_lens(0, h * k, l, 3.2), 'motif') for k, l in ((0.8, -9), (1.0, 0), (0.8, 9))]


def acacia(h):
    trunk = np.array([(-1.8, 0), (-1.2, -0.62 * h), (1.2, -0.62 * h), (1.8, 0)])
    return [(trunk, 'motif'), (ellipse(0, -0.72 * h, 0.5 * h, 0.13 * h), 'motif')]


def leafpair(h):
    stem = np.array([(-1.0, 0), (-0.8, -h * .8), (0.8, -h * .8), (1.0, 0)])
    return [(stem, 'motif'), (ellipse(-0.18 * h, -0.55 * h, 0.2 * h, 0.075 * h, rot=-0.6), 'motif'),
            (ellipse(0.18 * h, -0.8 * h, 0.2 * h, 0.075 * h, rot=0.6), 'motif')]


def cloudbar(h):
    w = 3.0 * h; return [(ellipse(0, -h / 2, w / 2, h * 0.5, n=48), 'motif_band')]


def drift(h):
    w = 3.2 * h; t = np.linspace(np.pi, 0, 40)
    return [(np.vstack([np.c_[w / 2 * np.cos(t), -h * np.sin(t)]]), 'motif_band')]


MOTIFS = dict(conifer=conifer, reeds=reeds, pebbles=pebbles, ridge=ridge, tuft=tuft, acacia=acacia, leafpair=leafpair,
              cloudbar=cloudbar, drift=drift)


def place(name, x, base_y, h, count=1, spacing=None):
    """shapes in panel mm. count > 1: the same motif repeated at 1, .78, .62 of the height (a small family, not a stamp row)"""
    out = []; ks = [1.0, 0.78, 0.62][:count]; sp = spacing or 0.55 * h
    for i, k in enumerate(ks):
        dx = (i - (count - 1) / 2) * sp * (1 if i % 2 == 0 else 1)
        for poly, role in MOTIFS[name](h * k):
            out.append((poly + [x + dx, base_y], role))
    return out
