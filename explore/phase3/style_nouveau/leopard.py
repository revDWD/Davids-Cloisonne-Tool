import sys, os, json, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compose import *
from ornaments import *

ID = 'leopard'
VAR = os.environ.get('VAR', '')
OUT = HERE + '/out/' + ID + ('/' + VAR if VAR else '')
os.makedirs(OUT, exist_ok=True)
t0 = time.time()
rng = np.random.default_rng(11)
curves, mm = load_drawing(f'{BASE}/p2b_face/out/{ID}_nouveau.json')
dec = dict(id=ID, inventions=[], kept=[], dropped=[], hand_tuning=[])

P = Plate(PAL['teal'])
CX, CY, HR = 150.0, 138.0, (98.0 if VAR == 'b' else 90.0)
SW = 192 if VAR == 'b' else 172
frame_and_field(P, dec)
FIELD = P.mask(arch_poly(9.0))
halo(P, (CX, CY), HR, 12, FIELD, dec, seg_w=(10 if VAR == 'b' else 12))
pc, scale = place_curves(curves, None, target_w=SW, center=(CX, CY + 4))
sil = [c for c in pc if c['kind'] == 'silhouette'][0]['pts']
Sm = P.mask(sil)
bb = sil.min(0), sil.max(0)
cenx, ceny = [(a + b) / 2 for a, b in zip(*bb)]
# ------------------------------------------------------------ branch (behind the cat): whiplash S ending in a spiral
sp = spiral_pts((236, 205), 17, 5.0, -math.pi / 2, 1.45, +1, 70)
way = [(24, 176), (62, 162), (100, 150), (140, 156), (178, 172), (208, 184)]
# join the spiral start to the way-points
path = catmull(way + [tuple(p) for p in sp[4::5]] + [tuple(sp[-1])], 20)
n = len(path)
t_ = np.linspace(0, 1, n); nsp = len(sp[4::5]) + 1
cut = 1 - nsp / (len(way) + nsp) * 1.0
wprof = (10.5 + 3.0 * np.sin(np.linspace(0, 3.2, n))) * np.interp(t_, [0, 0.62, 0.82, 1.0], [1, 1, 0.42, 0.2])
BR = P.mask(band_poly(path, wprof)) & FIELD
halo_petals(P, (CX, CY), HR - 26, HR - 4, 18, 'sage', 9.0, phase=0.0, dec=dec, avoid=cv2.dilate((Sm | BR).astype(np.uint8), np.ones((41, 41), np.uint8)) > 0)
P.poly(band_poly(path, wprof), PAL['brown'], name='branch_dark', within=FIELD)
P.poly(band_poly(path, wprof * 0.62), PAL['sienna'], name='branch_mid', within=FIELD)
hp = path.copy(); _, N_ = normals(smooth_path(resample(path, 0.5), 3))
P.poly(band_poly(path + 0.0, wprof * 0.24), PAL['amber'], name='branch_hi', within=FIELD)
dec['inventions'].append('support (branch) redrawn as a three-band whiplash S ending in a spiral')


# ------------------------------------------------------------ subject
wfield = contour_width_field(3, 2.0, 4.6, (cenx, ceny))
strip, dist, rloc = band_strip(Sm, wfield)
P.paint_mask(Sm, PAL['sienna'], name='body')
P.paint_mask(strip, PAL['aub'], name='contour')
# fills from the designed drawing
_ex = sorted([c['pts'].mean(0)[0] for c in pc if c['kind'] == 'eye'])
hc0 = np.array([(_ex[0] + _ex[1]) / 2, 0])
role = {'eye': PAL['cream'], 'iris': PAL['aub'], 'nose': PAL['aub'], 'ear_inner': PAL['brown'], 'ear_inner2': PAL['aub'], 'tail_ring': PAL['aub']}
for c in pc:
    if c['kind'] in ('eye', 'iris') and c['pts'].mean(0)[0] < hc0[0]:
        continue                                    # far eye sits on the silhouette edge: dropped
    if c['kind'] in role and c['closed']:
        P.poly(c['pts'], role[c['kind']], name=c['kind'])
for c in pc:
    if c['kind'] in ('jaw2',) and not c['closed']:
        P.line(c['pts'])
dec['kept'] += ['subject silhouette + face (eyes, iris, nose, ears, mouth/jaw lines) from p2b_face nouveau drawing', 'tail rings']
dec['dropped'] += ['far eye (cut by the outline), mouth and muzzle ticks, one of two jaw lines', 'drawing rosettes/spots/crescents (too few, loose rows) -> regenerated as designed rows', 'drawing double-contour band -> thick-thin strip', 'tear lines, cut line (free ends)']

# rosettes in rows that follow the body (iso-distance rows)
eyes = [c['pts'].mean(0) for c in pc if c['kind'] == 'eye']
hc = np.mean(eyes, 0) + np.array([4, 4]); 
forbid = (np.hypot(XXm - hc[0], YYm - hc[1]) < 24)
for c in pc:
    if c['kind'] == 'tail_ring':
        forbid |= (np.hypot(XXm - c['pts'].mean(0)[0], YYm - c['pts'].mean(0)[1]) < 7)
inner_ok = dist > 7.5
def size_ros(rl, d):
    if rl < 5.2 or d < 6.0: return None, None
    a = min(5.6, 0.8 * rl); b = a * 0.74
    return a, b
placed = place_rows(Sm, dist, rloc, rng, [7.5, 18.5, 29.5, 40.5, 51.5], 10.8, size_ros, forbid)
for (x, y, ang, lv, a, b) in placed:
    rosette(P, x, y, ang, a, b, PAL['aub'], PAL['brown'], 'rosette', rng)
nros = len(placed)
def size_spot(rl, d):
    if rl < 3.3 or d < 2.8: return None, None
    a = min(2.9, 0.62 * rl); return a, a * 0.8
spots = []
for gx in np.arange(60, 240, 6.2):
    for gy in np.arange(80, 200, 6.2):
        x = gx + rng.uniform(-1.8, 1.8); y = gy + rng.uniform(-1.8, 1.8)
        ix, iy = int(x * K), int(y * K)
        if not Sm[iy, ix] or forbid[iy, ix]: continue
        a, b = size_spot(rloc[iy, ix], dist[iy, ix])
        if a is None: continue
        spots.append((x, y, rng.uniform(0, 3.14), 0, a, a * 0.8))
# remove spots overlapping rosettes
good = []
for s_ in spots:
    if all(math.hypot(s_[0] - r[0], s_[1] - r[1]) > r[4] + s_[4] + 1.8 for r in placed):
        good.append(s_)
for (x, y, ang, lv, a, b) in good:
    rosette(P, x, y, ang, a, b, PAL['aub'], None, 'spot', rng)
dec['rosettes'] = nros; dec['spots'] = len(good)
print('rosettes', nros, 'spots', len(good))

# ------------------------------------------------------------ frieze
sprig(P, [(42, 234), (46, 214), (54, 198), (66, 190)], [(0.3, 1), (0.55, -1), (0.85, 1)], [(0.45, -1), (0.75, 1)], leaf_len=14, leaf_w=7.0, within=(P.lab == P.lab[int(225*K), int(60*K)]))
frieze(P, dec, y0=233, y1=268, x0=58, x1=242)
border_and_corners(P, dec, rng)
P.save(OUT, dec)
from collections import Counter
ids = np.unique(P.lab)
print(Counter(P.names[i] for i in ids))
