import sys, os, json, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compose import *
from ornaments import *

ID = 'heron'
OUT = HERE + '/out/' + ID
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(9)
curves, mm = load_drawing(f'{BASE}/p2b_face/out/{ID}_nouveau.json')
dec = dict(id=ID, inventions=[], kept=[], dropped=[], hand_tuning=[])
PAL.update(teal='#1B4B57', green='#2C6B7A', cream='#F0E7C8', amber='#D9A03A', olive='#6F7F2E', sage='#A9BE8A', plum='#D9A03A',
           aub='#16202C', sienna='#3A4F63', terracotta='#8FA6B3', brown='#7A4A25')
P = Plate(PAL['teal'])
CX, CY, HR = 150.0, 154.0, 86.0
frame_and_field(P, dec, 'arch', field='green', band='aub', ring='amber', band_w=5.5, ring_w=3.5)
FIELD = P.mask(arch_poly(9.0))
# halo: disc + ring + crown of long lancet petals over the top half only (ordered, symmetric)
n_cr = 11
for i in range(n_cr):
    a = math.pi + math.pi * (i + 0.5) / n_cr
    base = (CX + (HR - 2) * math.cos(a), CY + (HR - 2) * math.sin(a)); tip = (CX + (HR + 27) * math.cos(a), CY + (HR + 27) * math.sin(a))
    poly, mid = leaf_shape(base, tip, 14.5, 0.0)
    P.poly(poly, PAL['sage'] if i % 2 == 0 else PAL['olive'], name='crown_petal', within=FIELD)
    P.line(mid[3:-3])
P.poly(ellipse_pts((CX, CY), HR + 2.5, HR + 2.5, 0, 220), PAL['amber'], name='halo_ring')
P.poly(ellipse_pts((CX, CY), HR - 3.5, HR - 3.5, 0, 220), PAL['cream'], name='halo')
dec['inventions'].append('halo: cream disc r82, gold ring, crown of 11 veined lancet petals over the upper half')

# subject
pc, scale = place_curves(curves, None, target_h=168, center=(CX - 6, CY + 5))
sil = [c for c in pc if c['kind'] == 'silhouette'][0]['pts']
Sm = P.mask(sil)
bb = sil.min(0), sil.max(0)
cenx, ceny = [(a + b) / 2 for a, b in zip(*bb)]
print('bbox', bb)
wfield = contour_width_field(2, 2.0, 4.8, (cenx, ceny))
strip, dist, rloc = band_strip(Sm, wfield)
hp_avoid = cv2.dilate(Sm.astype(np.uint8), np.ones((41, 41), np.uint8)) > 0
halo_petals(P, (CX, CY), 50, 74, 18, 'sage', 9.0, phase=0.2, dec=dec, avoid=hp_avoid)
P.paint_mask(Sm, PAL['terracotta'], name='body_mist')
legs = Sm & (YYm > 188) & (rloc < 6.5)
yb = 111 + 0.62 * (XXm - 139) + 2.5 * np.sin((XXm - 139) / 6.0)
wing = Sm & (YYm > yb) & (YYm < 216) & (XXm > 128 + 0.18 * np.maximum(YYm - 116, 0)) & ~legs
wing = ndi.binary_opening(wing, iterations=4)
l_, n_ = ndi.label(wing); wing = l_ == (np.argmax(np.bincount(l_.ravel())[1:]) + 1)
P.paint_mask(wing, PAL['sienna'], name='wing')
P.paint_mask(legs, PAL['olive'], name='legs')
beak = Sm & (XXm < 123) & (YYm < 94)
P.paint_mask(beak, PAL['amber'], name='beak')
P.paint_mask(strip, PAL['aub'], name='contour')
# feathers: staggered lattice of lens cells down the wing
u = np.array([0.30, 0.954]); v = np.array([0.954, -0.30])
Ls, Wd = 13.0, 7.2
wd_in = cv2.erode(wing.astype(np.uint8), np.ones((31, 31), np.uint8)) > 0
nf = 0; cols = [PAL['aub'], PAL['terracotta']]
row = 0
for t in np.arange(-10, 110, 9.4):
    for s_ in np.arange(-70, 70, 9.8):
        o = np.array([160.0, 120.0]) + u * t + v * (s_ + (4.9 if row % 2 else 0))
        tip = o + u * Ls
        ix, iy = int(o[0] * K), int(o[1] * K); jx, jy = int(tip[0] * K), int(tip[1] * K)
        if not (0 <= ix < S and 0 <= iy < S and 0 <= jx < S and 0 <= jy < S): continue
        mid_ = (o + tip) / 2; mx, my = int(mid_[0] * K), int(mid_[1] * K)
        if wd_in[iy, ix] and wd_in[my, mx] and wd_in[jy, jx]:
            poly, mid = leaf_shape(o, tip, Wd, 0.0)
            P.poly(poly, cols[row % 2], name='feather'); nf += 1
    row += 1
print('feathers', nf)
# face
for c in pc:
    k = c['kind']
    if k == 'eye_ring': P.poly(c['pts'], PAL['cream'], name='eye_ring')
for c in pc:
    k = c['kind']
    if k == 'eye_iris': P.poly(c['pts'], PAL['amber'], name='iris')
for c in pc:
    k = c['kind']
    if k == 'eye_pupil': P.poly(c['pts'], PAL['aub'], name='pupil')
    if k == 'nostril': P.poly(c['pts'], PAL['aub'], name='nostril')
for c in pc:
    if c['kind'] == 'gape' and not c['closed']: P.line(c['pts'])
dec['kept'] += ['silhouette, eye (ring/iris/pupil), nostril, gape line, crest plumes (in silhouette)']
dec['dropped'] += ['lore, crest and eye-sweep strokes (clutter at 9 mm eye), drawing band curve -> thick-thin strip', 'texture (scene rule drop) -> designed feather lenses']
dec['inventions'] += ['wing: ' + str(nf) + ' staggered lens feathers, two blues', 'beak painted gold, legs olive', 'cattail/reed clumps in the lower corners', 'water band with gold rail']

# water band over the feet
wy = 243.0
xs = np.linspace(0, 300, 400)
top = wy + 2.2 * np.sin(2 * math.pi * xs / 46.0)
water_poly = np.vstack([np.stack([xs, top], 1), [[300, 300], [0, 300]]])
rail_poly = np.vstack([np.stack([xs, top - 2.6], 1), np.stack([xs, top][::1], 1)[::-1]])
P.poly(rail_poly, PAL['amber'], name='water_rail', within=FIELD)
P.poly(water_poly, PAL['teal'], name='water', within=FIELD)
# reeds / cattails: tall veined blades fanning from the lower corners + a cattail each
fid = P.lab[int(170 * K), int(45 * K)]
reed_ids = []
def clump(x0, sx):
    angs = [-80, -66, -52, -38]; Ls_ = [104, 88, 74, 58]
    for j, (a, L) in enumerate(zip(angs, Ls_)):
        r = math.radians(a); dx = math.cos(r) * sx
        base = (x0, 262); tip = (x0 + dx * L * 0.55 + sx * 6, 262 + math.sin(r) * L)
        poly, mid = leaf_shape(base, tip, 8.0 if j else 9.0, bend=0.13 * sx * (-1 if j % 2 else 1))
        within = (P.lab == fid) | np.isin(P.lab, reed_ids)
        rid = P.poly(poly, PAL['sage'] if j % 2 else PAL['olive'], name='reed', within=within)
        reed_ids.append(rid)
        P.line(mid[2:-2])
clump(42, 1); clump(258, -1)
for x0, sx in ((56, 1), (244, -1)):
    st = catmull([(x0, 262), (x0 + sx * 3, 230), (x0 + sx * 2, 195), (x0 + sx * 6, 168)], 20)
    P.poly(band_poly(st, 2.8), PAL['olive'], name='cattail_stem', within=FIELD)
    rod = ellipse_pts((x0 + sx * 6.2, 174), 3.6, 11, math.radians(8 * sx), 32)
    P.poly(rod, PAL['brown'], name='cattail', within=FIELD)
# lotus blossoms on the water (five-petal fans)
for lx in (100, 214):
    for j, a in enumerate([-90, -62, -118, -36, -144]):
        r = math.radians(a); base = (lx, 262); tip = (lx + 16 * math.cos(r), 262 + 16 * math.sin(r))
        poly, mid = leaf_shape(base, tip, 7.0, 0.0)
        P.poly(poly, PAL['cream'] if j < 3 else PAL['sage'], name='lotus', within=FIELD)
border_and_corners(P, dec, rng, 'arch', spacing=50.0)
P.save(OUT, dec)
from collections import Counter
print(Counter(P.names[i] for i in np.unique(P.lab)))
