"""FIXTURES ONLY (not results): tiny hand-written plant and landscape subject drawings, written to the contract in
phase4/DISCOVERY_BRIEF.md, so auto.py can be exercised before the real plant/landscape subjects exist.
Run: venv/bin/python -I make_fixtures.py"""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))


def poly_beziers(pts, closed=True):
    pts = list(pts) + ([pts[0]] if closed else [])
    out = []
    for a, b in zip(pts[:-1], pts[1:]):
        out.append([list(a), [a[0] + (b[0] - a[0]) / 3, a[1] + (b[1] - a[1]) / 3], [a[0] + 2 * (b[0] - a[0]) / 3, a[1] + 2 * (b[1] - a[1]) / 3], list(b)])
    return out


def smooth_closed(pts):
    """closed curve through pts as Catmull-Rom -> Bezier."""
    n = len(pts); out = []
    for i in range(n):
        p0, p1, p2, p3 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        c1 = [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6]
        c2 = [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6]
        out.append([list(p1), c1, c2, list(p2)])
    return out


def smooth_open(pts):
    n = len(pts); out = []
    for i in range(n - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n - 1)]
        out.append([list(p1), [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6], [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6], list(p2)])
    return out


def lens(base, tip, w):
    bx, by = base; tx, ty = tip; dx, dy = tx - bx, ty - by; L = math.hypot(dx, dy); nx, ny = -dy / L, dx / L
    mid = ((bx + tx) / 2, (by + ty) / 2)
    return smooth_closed([base, (mid[0] + nx * w / 2, mid[1] + ny * w / 2), tip, (mid[0] - nx * w / 2, mid[1] - ny * w / 2)])


def circle(c, r, n=12):
    return smooth_closed([(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n)) for i in range(n)])


def write(id_, drawing, scene, entry):
    d = os.path.join(HERE, id_); os.makedirs(d, exist_ok=True)
    json.dump(drawing, open(d + '/nouveau.json', 'w'))
    json.dump(scene, open(d + '/scene.json', 'w'), indent=1)
    json.dump(dict(kind=entry['kind'], family=entry['family'], quality='fixture', note='FIXTURE: hand-written test input, not a result'), open(d + '/meta.json', 'w'))
    return entry


# ---- 5-petal flower on a stem with two leaves (900 x 600 px picture)
cx, cy = 300, 190
curves = []
for i in range(5):
    a = -math.pi / 2 + 2 * math.pi * i / 5
    curves.append(dict(kind='petal', closed=True, fill='accent', beziers=lens((cx + 22 * math.cos(a), cy + 22 * math.sin(a)), (cx + 130 * math.cos(a), cy + 130 * math.sin(a)), 92)))
curves.append(dict(kind='centre', closed=True, fill='dark', beziers=circle((cx, cy), 30)))
curves.insert(0, dict(kind='stem', closed=False, fill=None, beziers=smooth_open([(cx, cy + 30), (cx + 14, cy + 200), (cx - 10, cy + 400), (cx + 6, cy + 640)])))
curves.append(dict(kind='leaf', closed=True, fill='mid', beziers=lens((cx + 8, cy + 360), (cx + 170, cy + 290), 70)))
curves.append(dict(kind='leaf', closed=True, fill='mid', beziers=lens((cx - 4, cy + 470), (cx - 160, cy + 410), 64)))
flower_scene = dict(id='fixture_flower', image_px=[600, 900], subject=dict(label='flower', box=[130, 40, 470, 840], head=dict(box=[150, 40, 450, 340], center=[300, 190]), eye=None,
                    facing='viewer', gaze=None, axis_deg=-90, pose='other', features=[], texture=dict(kind='none'), colours=dict(main='#c2476a', secondary='#3d7a4a', accent='#e8c24a')),
                    support=dict(label='none', axis=[]), secondary=[], setting=[], horizon=dict(y_norm=None, kind='none'), light=dict(kind='none'),
                    palette=[dict(hex='#c2476a', role='subject', area_frac=0.1), dict(hex='#3d7a4a', role='support', area_frac=0.05), dict(hex='#d9cfa8', role='sky', area_frac=0.6)],
                    importance=[], notes=['FIXTURE'], maker_inputs=dict(clicks=[dict(name='flower centre', xy=[300, 190]), dict(name='stem base', xy=[306, 830])], box=[130, 40, 470, 840]))
fe = write('fixture_flower', dict(subject='flower', style='nouveau', kind='plant', family='flower', units='source pixels', mm_per_px=0.3, curves=curves), flower_scene,
           dict(id='fixture_flower', group='botanical', category='flowers', kind='plant', family='flower', label='flower', medium='generated', habitat='garden', attributes=dict(pose='n/a'), source='FIXTURE', licence='n/a'))

# ---- three-layer landscape (1000 x 700 px): sky, far mountains, middle hills, near foreground, water strip, sun
W, H = 1000, 700
sky = poly_beziers([(0, 0), (W, 0), (W, 420), (0, 420)])
far = smooth_closed([(0, 420), (0, 300), (160, 230), (300, 290), (460, 190), (640, 280), (800, 240), (W, 300), (W, 420)])
mid_ = smooth_closed([(0, 560), (0, 400), (200, 350), (420, 400), (640, 340), (W, 390), (W, 560)])
water = poly_beziers([(0, 520), (W, 520), (W, 600), (0, 600)])
near = smooth_closed([(0, H), (0, 560), (240, 520), (520, 590), (800, 540), (W, 580), (W, H)])
lcurves = [dict(kind='layer', closed=True, fill='sky', beziers=sky), dict(kind='sun', closed=True, fill='accent', beziers=circle((700, 170), 52)),
           dict(kind='layer', closed=True, fill='far', beziers=far), dict(kind='layer', closed=True, fill='middle', beziers=mid_),
           dict(kind='layer', closed=True, fill='water', beziers=water), dict(kind='layer', closed=True, fill='near', beziers=near)]
land_scene = dict(id='fixture_landscape', image_px=[W, H], subject=dict(label='landscape', box=[0, 0, W, H], head=None, eye=None, facing='viewer', gaze=None, axis_deg=0, pose='other', features=[],
                  texture=dict(kind='none'), colours=dict(main='#4a6a8a', secondary='#3d6a4a', accent='#f0c050')), support=dict(label='none', axis=[]), secondary=[], setting=[],
                  horizon=dict(y_norm=0.6, kind='land'), light=dict(kind='sun', position=[700, 170], colour='#f0c050'),
                  palette=[dict(hex='#e8c890', role='sky', area_frac=0.4), dict(hex='#4a6a8a', role='subject', area_frac=0.2), dict(hex='#2f5a3a', role='ground', area_frac=0.3)],
                  importance=[], notes=['FIXTURE'], maker_inputs=dict(clicks=[], box=None))
le = write('fixture_landscape', dict(subject='landscape', style='nouveau', kind='landscape', family='landscape', units='source pixels', mm_per_px=0.3, curves=lcurves), land_scene,
           dict(id='fixture_landscape', group='nature', category='mountain', kind='landscape', family='landscape', label='landscape', medium='generated', habitat='mountain', attributes=dict(pose='n/a'), source='FIXTURE', licence='n/a'))

# the four phase 3 pictures, mapped to the phase 4 manifest vocabulary (fallback until the test set lands)
P3 = [dict(id='leopard', group='wildlife', category='leopard', kind='animal', family='felid', label='leopard', medium='painting', habitat='savanna'),
      dict(id='squirrel', group='wildlife', category='squirrel', kind='animal', family='rodent', label='squirrel', medium='photo', habitat='forest'),
      dict(id='heron', group='wildlife', category='heron', kind='animal', family='wader', label='heron', medium='flat_illustration', habitat='wetland'),
      dict(id='fox', group='wildlife', category='fox', kind='animal', family='canid', label='fox', medium='flat_illustration', habitat='prairie')]
for e in P3:
    e.update(attributes=dict(pose='n/a'), source='phase 3 fallback entry', licence='see phase 3')
# failure-handling fixtures: a manifest entry with no files, and one with a corrupt drawing
os.makedirs(HERE + '/fixture_corrupt', exist_ok=True)
open(HERE + '/fixture_corrupt/nouveau.json', 'w').write('{"curves": [ not json')
json.dump(json.load(open(HERE + '/fixture_flower/scene.json')), open(HERE + '/fixture_corrupt/scene.json', 'w'))
FAILS = [dict(id='fixture_missing', group='botanical', category='flowers', kind='plant', family='flower', label='flower', medium='generated', habitat='garden', attributes={}, source='FIXTURE', licence='n/a'),
         dict(id='fixture_corrupt', group='botanical', category='flowers', kind='plant', family='flower', label='flower', medium='generated', habitat='garden', attributes={}, source='FIXTURE', licence='n/a')]
json.dump([fe, le] + FAILS + P3, open(HERE + '/manifest.json', 'w'), indent=1)
print('fixtures written')
