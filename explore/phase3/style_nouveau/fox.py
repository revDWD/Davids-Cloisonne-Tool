import sys, os, json, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compose import *
from ornaments import *

ID = 'fox'
OUT = HERE + '/out/' + ID
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(13)
curves, mm = load_drawing(f'{BASE}/p2b_face/out/{ID}_nouveau.json')
dec = dict(id=ID, inventions=[], kept=[], dropped=[], hand_tuning=[])
PAL.update(teal='#4A2145', green='#256F72', cocoa='#1F4A3A', cream='#F4EBD0', amber='#D9A03A', olive='#7B8A2E', sage='#A9BE8A', plum='#D9A03A',
           aub='#2A1620', sienna='#E2571E', terracotta='#F2902F', brown='#7A4A25')
OV = dict(a=120.0, b=128.0)
P = Plate(PAL['teal'])
frame_and_field(P, dec, 'oval', field='green', band='cocoa', ring='amber', band_w=5.5, ring_w=3.5, **OV)
FIELD = P.mask(oval_poly(9.0, **OV))
# subject placement first (head halo follows the head)
pc, scale = place_curves(curves, None, target_w=150, center=(133, 152))
sil = [c for c in pc if c['kind'] == 'silhouette'][0]['pts']
Sm = P.mask(sil)
eye = [c for c in pc if c['kind'] == 'eye'][0]['pts'].mean(0)
HC = (eye[0] + 2, eye[1] + 2); HR = 38.0
print('head centre', HC, 'bbox', sil.min(0), sil.max(0))

# ---- grass blade border at the bottom (ground), stylised tall repeated blades
gy = 266.0
blade_ids = []
for i, x in enumerate(np.arange(60, 245, 11.5)):
    L = 46 + 7 * math.sin(i * 1.7)
    lean = 3.0 * math.sin(i * 0.9)
    poly, mid = leaf_shape((x, gy), (x + lean, gy - L), 8.2, bend=0.06 * (1 if i % 2 else -1))
    P.poly(poly, PAL['sage'] if i % 2 else PAL['olive'], name='blade', within=FIELD)
P.poly(np.array([(0, gy - 1), (300, gy - 1), (300, 300), (0, 300)]), PAL['olive'], name='meadow', within=FIELD)
dec['inventions'].append('ground as a border of 16 tall repeated grass blades over an olive meadow band')

# ---- halo around the head: cream disc, gold ring, olive ring band, thin gold outer ring
P.poly(ellipse_pts(HC, HR + 15, HR + 15, 0, 200), PAL['amber'], name='halo_outer', within=FIELD)
P.poly(ellipse_pts(HC, HR + 11.5, HR + 11.5, 0, 200), PAL['olive'], name='halo_band', within=FIELD)
P.poly(ellipse_pts(HC, HR + 4, HR + 4, 0, 200), PAL['amber'], name='halo_ring', within=FIELD)
P.poly(ellipse_pts(HC, HR, HR, 0, 200), PAL['cream'], name='halo')
dec['inventions'].append('head halo: cream disc r38 with gold ring, olive band and outer gold ring (concentric)')

# ---- whiplash vine from the lower-left corner sweeping up round the fox's back, ending in a spiral against the halo
sp = spiral_pts((92, 66), 12, 4.5, math.pi * 0.15, 1.4, -1, 60)
vine = catmull([(50, 232), (44, 196), (52, 160), (62, 124), (80, 96), (100, 78)] + [tuple(p) for p in sp[::5]], 20)
vp = resample(vine, 0.5); nv = len(vp)
P.poly(band_poly(vp, 4.2 * np.interp(np.linspace(0, 1, nv), [0, 0.85, 1], [1, 0.9, 0.35])), PAL['olive'], name='vine_main', within=FIELD)
T_, N_ = normals(smooth_path(vp, 3))
for j, (t, side, L) in enumerate([(0.12, 1, 24), (0.24, -1, 22), (0.36, 1, 22), (0.48, -1, 20), (0.60, 1, 20)]):
    i = int(t * (nv - 1)); a = math.radians(55)
    dirv = math.cos(a) * T_[i] + side * math.sin(a) * N_[i]
    poly, mid = leaf_shape(vp[i], vp[i] + dirv * L, 9.0, 0.08 * side)
    P.poly(poly, PAL['sage'] if j % 2 else PAL['olive'], name='vine_leaf2', within=(P.lab == P.lab[int(150*K), int(40*K)]) | (P.lab == P.lab[int(100*K), int(60*K)]))
    P.line(mid[2:-1])
for t in (0.30, 0.55, 0.70):
    i = int(t * (nv - 1))
    P.poly(ellipse_pts(vp[i] + N_[i] * 5.5, 3.2, 3.2, 0, 24), PAL['amber'], name='berry', within=FIELD)
dec['inventions'].append('vine: whiplash S from the lower-left, 5 veined leaves, 3 berries, ending in a spiral beside the halo (fills the empty field behind the fox)')

# ---- subject
bb = sil.min(0), sil.max(0)
cenx, ceny = [(a + b) / 2 for a, b in zip(*bb)]
wfield = contour_width_field(4, 2.0, 4.6, (cenx, ceny))
strip, dist, rloc = band_strip(Sm, wfield)
P.paint_mask(Sm, PAL['sienna'], name='body')
thick = rloc > 13
legs = Sm & (YYm > 180) & (XXm > 142)
body_ring = Sm & thick & (dist > 9.5) & ~legs & (XXm < 172)
P.paint_mask(body_ring, PAL['terracotta'], name='fur1')
P.paint_mask(Sm & thick & (dist > 19) & ~legs & (XXm < 168), PAL['sienna'], name='fur2')
P.paint_mask(Sm & (np.hypot(XXm - 80, YYm - 223) < 17) & ~legs, PAL['cream'], name='tail_tip')
P.paint_mask(legs, PAL['aub'], name='legs')
for c in pc:
    k = c['kind']
    if k == 'ruff': P.poly(c['pts'], PAL['cream'], name='ruff')
for c in pc:
    k = c['kind']
    if k in ('ear_dark', 'ear_far'): P.poly(c['pts'], PAL['aub'], name='ear')
    if k == 'nose': P.poly(c['pts'], PAL['aub'], name='nose')
P.paint_mask(strip, PAL['aub'], name='contour')
for c in pc:
    k = c['kind']
    if k == 'eye': P.poly(c['pts'], PAL['cream'], name='eye')
for c in pc:
    if c['kind'] == 'pupil': P.poly(c['pts'], PAL['aub'], name='pupil')
    if c['kind'] == 'mouth' and not c['closed']: P.line(c['pts'])
dec['kept'] += ['silhouette, ruff, ears (far ear recoloured dark), eye/pupil, nose, mouth line']
dec['dropped'] += ['eyeliner strokes and cut line (free ends), drawing band curve -> thick-thin strip', "scene's trees and hills (setting) -> replaced by vine and blade border"]
dec['inventions'].append('two concentric fur bands in body and tail, cream tail tip, dark legs (source colours kept by role)')
border_and_corners(P, dec, rng, 'oval', spacing=50.0, **OV)
P.save(OUT, dec)
from collections import Counter
print(Counter(P.names[i] for i in np.unique(P.lab)))
