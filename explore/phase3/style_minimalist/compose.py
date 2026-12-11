"""Minimalist composer. usage: python compose.py <id> [variant]
Reads scene.json + the designed drawing (p2b_face/out/<id>_minimalist.json); writes out/<id>/ plate_ink.png, _plan.json, decisions.json.
Rules applied (style_grammars.md section 1): subject + support + at most two other elements, 3-6 colours, one small accent,
no frame/halo/ornament, large flat fields, low-centre or third placement, lead room in front of the gaze."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from core import *

OUT = os.path.dirname(os.path.abspath(__file__)) + '/out'


def scene(id_):
    return json.load(open(f'{P3}/scenes/{id_}/scene.json'))


def src_bbox(pts):
    return pts[:, 0].min(), pts[:, 1].min(), pts[:, 0].max(), pts[:, 1].max()


def wave(y_mm, amp_mm=1.8, phase=0.0, period_mm=260.0):
    """one calm horizon: a very gentle swell, spanning past the canvas"""
    xs = np.linspace(-20, C + 20, 160)
    ys = y_mm * PX + amp_mm * PX * np.sin(2 * np.pi * (xs / PX) / period_mm + phase)
    return np.c_[xs, ys]


# ------------------------------------------------------------------ heron
def heron(v=1):
    sc = scene('heron'); d = load_drawing('heron')
    PAL = dict(sky='#CFDCE2', bird='#35424B', water='#6E93A9', ground='#E4DCC3', iris='#D9A428')
    sil = bez_pts(curves(d, 'silhouette')[0])
    x0, y0, x1, y1 = src_bbox(sil)
    water_y = 238.0                      # top of the water band (mm)
    top_mm = 14.0                        # crest 14 mm from the top edge
    foot_mm = water_y + 8.0              # legs end 8 mm below the water line, hidden by the band
    s = (foot_mm - top_mm) / (y1 - y0)   # mm per source px
    cx_mm = 158.0                        # heron faces left: body right of centre, 2:1 lead room for the beak side
    xf = Xf(s, ((x0 + x1) / 2, y0), (cx_mm, top_mm))
    sp = xf(sil)
    ft = sp[sp[:, 1] > sp[:, 1].max() - 12 * PX]      # the feet: bottom 12 mm of the subject
    zone = (ft[:, 0].min() - 8 * PX, ft[:, 0].max() + 8 * PX, sp[:, 1].max() - 95 * PX, C)   # keep the gap between the legs open
    bird = clean_contour(sp, close_mm=8.0, open_mm=0.8, fine=6, coarse=34, zone=zone, zone_close_mm=1.5)
    P = Plate(PAL['sky'])
    # 1. subject
    P.shape(bird, PAL['bird'], name='heron silhouette')
    # identifiers: eye (iris + pupil), beak split (gape), crest
    ec = xf(bez_pts(curves(d, 'eye_iris')[0])).mean(0)
    P.shape(ellipse_pts(ec[0], ec[1], 5.8 * PX, 5.8 * PX), PAL['iris'], name='eye iris (redrawn larger: 5.8 mm radius)')
    P.shape(ellipse_pts(ec[0], ec[1], 2.6 * PX, 2.6 * PX), PAL['bird'], name='eye pupil')
    # 2. water band in front of the legs (they wade): two horizon wires
    top = wave(water_y, 1.6, 0.4); bot = wave(water_y + 30, 1.6, 0.4 + 0.5)
    P.region_below(bot, PAL['ground'])
    xs = np.arange(-20, C + 20)
    band = np.vstack([np.c_[xs, np.interp(xs, top[:, 0], top[:, 1])], np.c_[xs, np.interp(xs, bot[:, 0], bot[:, 1])][::-1]])
    P.shape(band, PAL['water'], line=False); P.line(top); P.line(bot)
    dec = dict(kept=['subject', 'support(water band)', 'ground below band'], dropped=['sky texture', 'foliage/reeds (setting[2], rank .77 but budget: 1 setting element max, support already uses it)', 'vegetation'],
               placement=f'subject height {foot_mm - top_mm:.0f} mm incl. hidden feet, cx {cx_mm} mm (faces left), water top {water_y} mm',
               inventions=['water band between two wires', 'ground field below'], scale_mm_per_px=round(s, 4))
    return P, dec



# ------------------------------------------------------------------ shared motifs
ANTELOPE = np.array([(0,20),(8,14),(12,12),(11,0),(16,11),(20,12),(30,22),(40,30),(46,32),(74,32),(88,36),(90,44),(86,52),(84,62),(83,90),
                     (76,90),(75,64),(70,57),(52,57),(49,90),(42,90),(41,60),(38,52),(30,40),(24,28),(16,25),(8,25)], float)


def antelope(cx_mm, base_mm, h_mm, flip=False):
    """designed antelope silhouette, h_mm tall, standing on base_mm; returns canvas polygon"""
    p = ANTELOPE.copy(); p[:, 0] -= 47.5; p[:, 1] -= 90; k = h_mm / 90.0
    if flip: p[:, 0] *= -1
    p = p * k * PX + np.array([cx_mm, base_mm]) * PX
    return clean_contour(p, close_mm=0.4, open_mm=0.5, blur_px=3, fine=3, coarse=9)


def rosette_sites(mask, x_rng, rows, pitch_px, r_px, edge_k=1.25):
    """two staggered rows following the torso: sites (x,y) where a ring of radius r fits inside the mask"""
    ys, xs = np.nonzero(mask); sites = []
    dist = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
    for ri, off in enumerate(rows):
        x = x_rng[0] + (ri % 2) * pitch_px / 2
        while x < x_rng[1]:
            col = mask[:, int(x)]; yy = np.nonzero(col)[0]
            if len(yy):
                # torso = the first connected run of this column
                top, bot = yy.min(), yy.max(); mid = top + (bot - top) * off
                if dist[int(mid), int(x)] >= edge_k * r_px: sites.append((x, mid, ri))
            x += pitch_px
    return sites


# ------------------------------------------------------------------ leopard
def leopard(v=1):
    d = load_drawing('leopard')
    PAL = dict(field='#F1E4C3', disc='#EBC48A', leo='#C4812F', dark='#3A2A22', band='#9C8FA2', eye='#86A55F')
    sil = bez_pts(curves(d, 'silhouette')[0]); x0, y0, x1, y1 = src_bbox(sil)
    s = 0.238
    xf = Xf(s, (x0, y0), (24, 52))
    P = Plate(PAL['field'])
    # 1. light disc behind the subject (scene light = glow upper right of the head)
    disc_c = np.array([226, 66.0]); P.shape(ellipse_pts(disc_c[0] * PX, disc_c[1] * PX, 36 * PX, 36 * PX, n=120), PAL['disc'], name='sun disc')
    # 2. ground band (antelope plain) with its row of antelope
    band_y = 247.0
    P.region_below(wave(band_y, 1.2, 1.0), PAL['band'])
    for cx, h, fl in [(38, 40, False), (84, 36, False), (130, 33, False), (219, 38, False), (262, 41, False)]:
        P.shape(antelope(cx, 292.0 if True else 0, h, fl), PAL['dark'], name='antelope')
    # 3. branch: one smooth bar under the cat
    poly, top, bot = bar_from_line((-10, 140), (310, 206), 26, bow_mm=-2, taper=(1.1, 0.95))
    P.shape(poly, PAL['dark'], name='branch')
    # 4. subject
    sp = xf(sil)
    ears = [xf(np.array([[ex, ey]])) for ex, ey in ((902, 178), (1048, 176))]
    ear_poly = [ellipse_pts(e[0, 0], e[0, 1], 10.5 * PX, 10.5 * PX) for e in ears]       # ears added as round domes (as the drawing's own face template does)
    body = clean_contour(sp, close_mm=3.0, open_mm=0.8, fine=6, coarse=30, extra=ear_poly)
    P.shape(body, PAL['leo'], name='leopard silhouette')
    bm = mask_of(body)
    # identifiers: eye, nose
    for c in curves(d, 'eye')[:1]: P.shape(xf(bez_pts(c)), PAL['eye'], name='eye')
    for c in curves(d, 'iris')[:1]: P.shape(xf(bez_pts(c)), PAL['dark'], name='iris')
    # species identifier: eight ring rosettes in two staggered rows along the torso
    r = 7.4 * PX
    sites = rosette_sites(bm, (xf((1130, 0))[0], xf((1600, 0))[0]), (0.34, 0.66), 24.5 * PX, r)
    for (x, y, ri) in sites:
        P.shape(ellipse_pts(x, y, r, r * 0.92, rot=0.25), PAL['dark'], name='rosette ring')
        P.shape(ellipse_pts(x, y, r * 0.5, r * 0.46, rot=0.25), PAL['leo'], name='rosette centre')
    dec = dict(kept=['subject', 'support (branch as one bar)', 'light disc', 'secondary[0] antelope as one row of 5 identical silhouettes in a ground band'],
               dropped=['tree (framing, rank .52)', 'hills', 'foliage', 'sky texture', 'bird (secondary[1])', 'texture mask (replaced by a designed rosette row)', 'far eye, ears inner cells, tail rings (face budget: eye + rosettes)'],
               placement='subject 255 mm wide, left edge 24 mm; branch bar crosses the panel behind it; disc upper right; antelope band bottom',
               inventions=['sun disc 72 mm', 'bar-shaped branch', 'designed antelope motif', f'{len(sites)} ring rosettes'], rosettes=len(sites), scale_mm_per_px=s)
    return P, dec



# ------------------------------------------------------------------ squirrel
def squirrel(v=1):
    d = load_drawing('squirrel')
    PAL = dict(field='#A8BB7C', disc='#E4EBAA', sq='#A8431E', log='#43301F', moss='#C2DB3C', eye='#241913', hi='#F3EBD3')
    sil = bez_pts(curves(d, 'silhouette')[0]); x0, y0, x1, y1 = src_bbox(sil)
    s = 0.37
    xf = Xf(s, (x0, y0), (88, 44))
    sp = xf(sil)
    body = clean_contour(sp, close_mm=3.0, open_mm=1.0, fine=6, coarse=30)
    P = Plate(PAL['field'])
    # light disc behind the head and tail (scene light is a glow at the head)
    P.shape(ellipse_pts(170 * PX, 100 * PX, 62 * PX, 62 * PX, n=140), PAL['disc'], name='light disc')
    # log: one straight bar rising to the right, its top edge set 3 mm above the lowest points of the paws
    m_ = -np.tan(np.radians(24)); thick = 36.0
    a = (body[:, 1] - m_ * body[:, 0]).max() - 3 * PX          # top edge y = m x + a (px)
    p0 = np.array([-10 * PX, m_ * -10 * PX + a]); p1 = np.array([310 * PX, m_ * 310 * PX + a])
    poly, top, bot = bar_from_line(tuple(p0 / PX + [0, thick / 2 / np.cos(np.radians(24))]), tuple(p1 / PX + [0, thick / 2 / np.cos(np.radians(24))]), thick * np.cos(np.radians(24)) , extend_mm=20)
    P.shape(poly, PAL['log'], name='log')
    # moss: one lit strip along the top edge, from behind the squirrel to the right edge
    sel = top[:, 0] > 205 * PX
    tt = top[sel]; dd = top[-1] - top[0]; dd /= np.linalg.norm(dd); nrm = np.array([-dd[1], dd[0]]); off = tt + nrm * 10 * PX
    strip = np.vstack([tt, off[::-1]])
    P.shape(strip, PAL['moss'], name='moss strip')
    P.shape(body, PAL['sq'], name='squirrel silhouette')
    ec = xf(bez_pts(curves(d, 'eye')[0])).mean(0)
    P.shape(ellipse_pts(ec[0], ec[1], 4.6 * PX, 4.6 * PX), PAL['eye'], name='eye')
    P.shape(ellipse_pts(ec[0] + 1.5 * PX, ec[1] - 1.5 * PX, 1.4 * PX, 1.4 * PX, n=24), PAL['hi'], name='eye highlight')
    dec = dict(kept=['subject', 'support (log as one bar)', 'moss strip (one cell)', 'light disc (scene glow)'],
               dropped=['backdrop blur', 'vegetation', 'foliage', 'sky', 'ground', 'bark texture', 'ears tufts inner lines', 'chest, mouth, nose lines (face budget: eye only)'],
               placement='subject 195 mm wide, right of centre (faces left), log at 21 degrees rising right, tangent to the paws', inventions=['light disc', 'moss strip'], scale_mm_per_px=s)
    return P, dec



def inside(poly, body_mask):
    """a designed shape clipped to the subject silhouette (so wires never leave the outline)"""
    m = mask_of(poly) & body_mask
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)[:, 0, :].astype(float); c = resample(np.r_[c, c[:1]], 2.0)[:-1]
    return smooth_closed(c, 3, 8)


# ------------------------------------------------------------------ fox
def fox(v=1):
    d = load_drawing('fox')
    PAL = dict(field='#D6E3E8', disc='#F1DA9E', fox='#E0511B', dark='#2A1A18', ruff='#FBF5E6', ground='#6E9A3A')
    sil = bez_pts(curves(d, 'silhouette')[0]); x0, y0, x1, y1 = src_bbox(sil)
    s = 0.80
    xf = Xf(s, (x0, y1), (24, 259))                 # tail rests 24 mm into the ground band, paws stand at the horizon
    P = Plate(PAL['field'])
    P.shape(ellipse_pts(248 * PX, 62 * PX, 32 * PX, 32 * PX, n=120), PAL['disc'], name='light disc')
    P.region_below(wave(238, 1.5, 0.3), PAL['ground'])
    body = clean_contour(xf(sil), close_mm=3.5, open_mm=2.2, fine=6, coarse=28)
    P.shape(body, PAL['fox'], name='fox silhouette'); bm = mask_of(body)
    for c in curves(d, 'ear_dark'): P.shape(inside(xf(bez_pts(c)), bm), PAL['dark'], name='dark ear')
    for c in curves(d, 'ruff'): P.shape(inside(xf(bez_pts(c)), bm), PAL['ruff'], name='white ruff')
    ec = xf(bez_pts(curves(d, 'eye')[0])).mean(0)
    P.shape(ellipse_pts(ec[0], ec[1], 4.2 * PX, 3.2 * PX, rot=-0.15), PAL['dark'], name='eye')
    dec = dict(kept=['subject', 'ground band (support+horizon)', 'light disc (invented: value anchor)', 'dark ears, white ruff as identifiers'],
               dropped=['two tree trunks (setting[2], rank .65: budget, ground band takes the one setting slot)', 'orange hills', 'clouds/sky', 'far-ear mauve cell', 'mouth, nose'],
               placement='subject 183 mm tall, left of centre (faces right), feet 12 mm into the ground band at y=235', inventions=['pale disc'], scale_mm_per_px=s)
    return P, dec


# ------------------------------------------------------------------ builders table
BUILD = dict(heron=heron, leopard=leopard, squirrel=squirrel, fox=fox)

if __name__ == '__main__':
    id_ = sys.argv[1]; v = sys.argv[2] if len(sys.argv) > 2 else '1'
    P, dec = BUILD[id_]()
    od = f'{OUT}/{id_}' + ('' if v == '1' else f'_v{v}'); os.makedirs(od, exist_ok=True)
    dec['colours'] = P.save(od)
    json.dump(dec, open(f'{od}/decisions.json', 'w'), indent=1)
    print(od, dec['colours'])
