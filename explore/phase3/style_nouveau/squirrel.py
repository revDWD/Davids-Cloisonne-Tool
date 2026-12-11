import sys, os, json, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compose import *
from ornaments import *

ID = 'squirrel'
OUT = HERE + '/out/' + ID
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(5)
curves, mm = load_drawing(f'{BASE}/p2b_face/out/{ID}_nouveau.json')
dec = dict(id=ID, inventions=[], kept=[], dropped=[], hand_tuning=[])
# palette (squirrel plate): source foliage -> greens; source log/moss -> brown + moss
PAL.update(teal='#1E4A32', green='#36714A', olive='#6E8A2E', sage='#A5BC45', plum='#5A4E93', amber='#D9A03A', cream='#E6ECC4',
           brown='#7A4A25', aub='#3A2216', sienna='#B9561E', terracotta='#D9772B')
P = Plate(PAL['teal'])
CX, CY, HR = 150.0, 150.0, 74.0
frame_and_field(P, dec, 'arch', field='green', band='brown', ring='amber', band_w=8.0, ring_w=3.0)
FIELD = P.mask(arch_poly(11.0))
# ---- halo: pale disc, gold ring, scalloped sunflower ring
n_sc = 18
for i in range(n_sc):
    a = 2 * math.pi * (i + 0.5) / n_sc
    base = (CX + (HR - 2) * math.cos(a), CY + (HR - 2) * math.sin(a)); tip = (CX + (HR + 29) * math.cos(a), CY + (HR + 29) * math.sin(a))
    poly, mid = leaf_shape(base, tip, 15.5, 0.0)
    P.poly(poly, PAL['sage'] if i % 2 == 0 else PAL['olive'], name='sun_petal', within=FIELD)
    P.line(mid[3:-3])
P.poly(ellipse_pts((CX, CY), HR + 2.5, HR + 2.5, 0, 220), PAL['amber'], name='halo_ring')
P.poly(ellipse_pts((CX, CY), HR - 3.5, HR - 3.5, 0, 220), PAL['cream'], name='halo')
dec['inventions'].append('halo: pale disc r72, gold ring, 18 outward leaf-petals (sunflower ring, moss/olive, veined)')

# ---- log: shallow S bar with a moss scalloped upper edge (support kept as structure)
lp = catmull([(14, 250), (60, 240), (112, 246), (170, 238), (230, 243), (286, 235)], 24)
lw = 21.0
log_id = P.poly(band_poly(lp, lw), PAL['brown'], name='log', within=FIELD)
T_, N_ = normals(smooth_path(resample(lp, 0.5), 3)); lpr = resample(lp, 0.5); T_, N_ = normals(smooth_path(lpr, 3))
s_ = np.r_[0, np.cumsum(np.hypot(*np.diff(lpr, axis=0).T))]
up = N_ * (-1 if np.mean(N_[:, 1]) > 0 else 1)         # normal pointing up (negative y)
inner = lpr + up * (lw / 2 - 2.5)
outer = lpr + up * (lw / 2 + 3.2 + 2.6 * np.abs(np.sin(np.pi * s_ / 11.0)))[:, None]
moss = np.vstack([outer, inner[::-1]])
P.poly(moss, PAL['sage'], name='moss', within=FIELD)
dec['inventions'].append('log redrawn as a shallow S band with one scalloped moss cell on its upper edge')

# ---- subject
pc, scale = place_curves(curves, None, target_w=156, center=(CX, CY + 7))
sil = [c for c in pc if c['kind'] == 'silhouette'][0]['pts']
Sm = P.mask(sil)
bb = sil.min(0), sil.max(0)
cenx, ceny = [(a + b) / 2 for a, b in zip(*bb)]
wfield = contour_width_field(7, 2.0, 4.6, (cenx, ceny))
strip, dist, rloc = band_strip(Sm, wfield)
hp_avoid = cv2.dilate(Sm.astype(np.uint8), np.ones((41, 41), np.uint8)) > 0
halo_petals(P, (CX, CY), 50, 68, 12, 'sage', 9.0, phase=0.1, dec=dec, avoid=hp_avoid)
P.paint_mask(Sm, PAL['sienna'], name='body')
# tail = part of the silhouette above the tail-base cut
cuts = [c for c in pc if c['kind'] == 'cut']
cA = [c for c in cuts if np.ptp(c['pts'][:, 0]) > np.ptp(c['pts'][:, 1]) * 0.6][0]['pts']
A, B = cA[0], cA[-1]
slope = (B[1] - A[1]) / (B[0] - A[0])
tail = Sm & (YYm < A[1] + slope * (XXm - A[0])) & (XXm > A[0] - 4)
tail = ndi.binary_opening(tail, iterations=3)
lab_, nl = ndi.label(tail); tail = lab_ == np.argmax(np.bincount(lab_.ravel())[1:]) + 1
td = cv2.distanceTransform(tail.astype(np.uint8), cv2.DIST_L2, 5) / K
P.paint_mask(tail, PAL['sienna'], name='tail')
P.paint_mask(tail & (td > 10.5), PAL['terracotta'], name='tail_fur1')
P.paint_mask(tail & (td > 19.0), PAL['sienna'], name='tail_fur2')
P.paint_mask(tail & (td > 27.5), PAL['terracotta'], name='tail_fur3')
# body fur ring + cream chest
body = Sm & ~tail
bd = cv2.distanceTransform((body).astype(np.uint8), cv2.DIST_L2, 5) / K
chest = [c for c in pc if c['kind'] == 'chest'][0]['pts']
poly = np.vstack([chest, [chest[-1][0] + 0, 250], [70, 250], [70, chest[0][1]]])
chestm = Sm & P.mask(poly)
P.paint_mask(chestm, PAL['cream'], name='chest')
P.paint_mask(body & (bd > 11.5) & ~chestm & (XXm > 122), PAL['terracotta'], name='body_fur')
P.paint_mask(strip, PAL['aub'], name='contour')
# face
for c in pc:
    k = c['kind']
    if k == 'eye_ring' or k == 'highlight' or k == 'brow': continue
    if k == 'eye': P.poly(c['pts'], PAL['aub'], name='eye')
    if k == 'nose': P.poly(c['pts'], PAL['aub'], name='nose')
for c in pc:
    if c['kind'] == 'highlight':
        P.poly(c['pts'], PAL['cream'], name='eye_hi')
for c in pc:
    if c['kind'] in ('cheek',) and not c['closed']:
        P.line(c['pts'])
print('tail area', tail.sum() / K / K)
dec['kept'] += ['subject silhouette, eye/highlight/nose, cheek line, chest cell (p2b nouveau drawing)']
dec['dropped'] += ['brow/eye ring/second cheek/mouth ticks (clutter), drawing band curve -> thick-thin strip']
dec['inventions'].append('tail drawn as concentric fur bands (3 nested cells) in two oranges')

# bark swell lines on the log (wire only), clipped to the field
tmp = np.zeros((S, S), np.uint8)
for off in (-4.0, 3.5):
    pp = lpr + (N_ * off); cv2.polylines(tmp, [np.round(pp * K * 16).astype(np.int32)], False, 255, 1, lineType=cv2.LINE_8, shift=4)
P.stroke |= (tmp > 0) & (P.lab == log_id)
border_and_corners(P, dec, rng, 'arch', spacing=50.0, berry_every=1, berry_pair=True, berry_r=3.5)
P.save(OUT, dec)
from collections import Counter
print(Counter(P.names[i] for i in np.unique(P.lab)))
