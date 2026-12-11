"""FIXTURES, not results: tiny hand-written subject drawings that follow the phase 4 contract, to exercise the plant and
landscape paths of auto.py before the real subject agents deliver. A 5-petal flower and a three-layer landscape (+ a sun)."""
import json, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
MARK = 'FIXTURE: hand-written test input for the code path. Not a result, not a picture of anything real.'


def seg(p, q):
    p, q = np.array(p, float), np.array(q, float); return [list(p), list(p + (q - p) / 3), list(p + 2 * (q - p) / 3), list(q)]


def poly_bez(pts, closed=True):
    pts = [list(map(float, p)) for p in pts]; out = [seg(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    if closed: out.append(seg(pts[-1], pts[0]))
    return out


def ellipse_bez(cx, cy, rx, ry, rot=0.0):
    k = 0.5523; base = [(1, 0), (1, k), (k, 1), (0, 1), (-k, 1), (-1, k), (-1, 0), (-1, -k), (-k, -1), (0, -1), (k, -1), (1, -k), (1, 0)]
    c, s = np.cos(rot), np.sin(rot); pts = [[cx + c * x * rx - s * y * ry, cy + s * x * rx + c * y * ry] for x, y in base]
    return [pts[i:i + 4] for i in range(0, 12, 3)]


def save(name, entry, scene, curves, meta):
    d = f'{HERE}/fixtures/{name}'; os.makedirs(d, exist_ok=True)
    json.dump(entry, open(d + '/entry.json', 'w'), indent=1); json.dump(scene, open(d + '/scene.json', 'w'), indent=1)
    json.dump(dict(subject=entry['label'], style='minimalist', kind=entry['kind'], family=entry['family'], units='source pixels', mm_per_px=0.3, fixture=MARK, curves=curves), open(d + '/minimalist.json', 'w'), indent=1)
    json.dump(dict(meta, fixture=MARK), open(d + '/meta.json', 'w'), indent=1)


# ---- 5-petal flower on a stem with two leaves (source frame 1000 x 1200)
cx, cy = 500.0, 420.0; curves = []
curves.append(dict(kind='stem', closed=False, fill=None, beziers=[[[500, 1150], [490, 900], [510, 700], [500, 520]]]))
curves.append(dict(kind='leaf', closed=True, fill=None, beziers=ellipse_bez(380, 900, 130, 48, rot=-0.55)))
curves.append(dict(kind='leaf', closed=True, fill=None, beziers=ellipse_bez(625, 780, 120, 44, rot=0.6)))
for k in range(5):
    a = np.radians(-90 + 72 * k); px, py = cx + 150 * np.cos(a), cy + 150 * np.sin(a)
    curves.append(dict(kind='petal', closed=True, fill='mid', beziers=ellipse_bez(px, py, 130, 80, rot=a)))
curves.append(dict(kind='centre', closed=True, fill='accent', beziers=ellipse_bez(cx, cy, 62, 62)))
scene = dict(id='fixture_flower', image_px=[1000, 1200], subject=dict(label='flower', facing='viewer', gaze=None, eye=None, head=None, pose='other',
             colours=dict(main='#c8456f', secondary='#8e2b4c', accent='#e8b830')), support=dict(label='none'), secondary=[], setting=[],
             horizon=dict(kind='none'), light=dict(kind='none', position=None, colour=None),
             palette=[dict(hex='#c8456f', role='subject', area_frac=0.1), dict(hex='#e9e3cf', role='sky', area_frac=0.6), dict(hex='#4f8a3e', role='support', area_frac=0.08), dict(hex='#e8b830', role='accent', area_frac=0.01)], notes=[MARK])
save('flower', dict(id='fixture_flower', kind='plant', family='flower', label='flower', habitat='garden', group='botanical', attributes=dict(pose='n/a')), scene, curves, dict(quality='good', note='fixture'))

# ---- three-layer landscape + sun (source frame 1600 x 1200)
xs = np.linspace(0, 1600, 33)
far = [(x, 640 - 150 * np.exp(-((x - 400) / 260) ** 2) - 90 * np.exp(-((x - 1150) / 300) ** 2)) for x in xs] + [(1600, 1200), (0, 1200)]
mid = [(x, 800 - 70 * np.sin(x / 260.0) - 30) for x in xs] + [(1600, 1200), (0, 1200)]
near = [(x, 1000 - 40 * np.sin(x / 180.0 + 1)) for x in xs] + [(1600, 1200), (0, 1200)]
curves = [dict(kind='layer', closed=True, fill='sky', beziers=poly_bez([(0, 0), (1600, 0), (1600, 1200), (0, 1200)])),
          dict(kind='layer', closed=True, fill='far', beziers=poly_bez(far)), dict(kind='layer', closed=True, fill='middle', beziers=poly_bez(mid)),
          dict(kind='layer', closed=True, fill='near', beziers=poly_bez(near)),
          dict(kind='sun', closed=True, fill='accent', beziers=ellipse_bez(1150, 330, 110, 110))]
scene = dict(id='fixture_landscape', image_px=[1600, 1200], subject=dict(label='landscape', facing='viewer', colours={}), support=dict(label='none'), secondary=[], setting=[],
             horizon=dict(kind='land'), light=dict(kind='sun', position=[1150, 330], colour='#f3d9a0'),
             palette=[dict(hex='#bcd4e6', role='sky', area_frac=0.4), dict(hex='#7d93b5', role='support', area_frac=0.2), dict(hex='#5e8a5a', role='ground', area_frac=0.2), dict(hex='#3b4a2f', role='ground', area_frac=0.1), dict(hex='#e88a3a', role='accent', area_frac=0.01)], notes=[MARK])
save('landscape', dict(id='fixture_landscape', kind='landscape', family='landscape', label='landscape', habitat='mountain', group='nature', attributes=dict(pose='n/a')), scene, curves, dict(quality='good', note='fixture'))
print('fixtures written')

# ---- a deer-like animal with antlers (appendage path) in a forest; frame 1000 x 800
body = ellipse_bez(450, 450, 230, 120); 
sil = [(250, 400), (330, 330), (520, 330), (640, 380), (700, 330), (760, 250), (800, 250), (830, 300), (800, 360), (720, 440), (690, 640), (660, 640), (650, 480), (480, 500), (440, 640), (410, 640), (400, 500), (320, 500), (300, 640), (270, 640), (260, 500), (230, 470)]
antler = [(770, 250), (740, 120), (710, 60), (730, 140), (780, 110), (790, 40), (800, 120), (820, 170), (800, 250)]
curves = [dict(kind='silhouette', closed=True, fill=None, beziers=poly_bez(sil)), dict(kind='antler', closed=True, fill='dark', beziers=poly_bez(antler)),
          dict(kind='eye', closed=True, fill='eye', beziers=ellipse_bez(790, 290, 9, 9)), dict(kind='nose', closed=True, fill='dark', beziers=ellipse_bez(820, 330, 10, 8))]
scene = dict(id='fixture_deer', image_px=[1000, 800], subject=dict(label='deer', facing='right', eye=[790, 290], head=dict(box=[700, 240, 840, 370], center=[770, 305]), pose='standing',
             colours=dict(main='#9a6a3c', secondary='#4a3a28', accent='#3a2a1a', eye='#2a1a10')), support=dict(label='ground', contact=[470, 640]), secondary=[], setting=[],
             horizon=dict(kind='land', y_norm=0.8), light=dict(kind='none'), palette=[dict(hex='#9a6a3c', role='subject', area_frac=0.1), dict(hex='#c9d6c0', role='sky', area_frac=0.4), dict(hex='#4f6a3a', role='ground', area_frac=0.2)], notes=[MARK])
save('deer_antler', dict(id='fixture_deer', kind='animal', family='ungulate', label='deer', habitat='forest', group='wildlife', attributes=dict(pose='profile')), scene, curves, dict(quality='good', note='fixture'))
