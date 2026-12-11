from compose import *

ANTELOPE = np.array([(0.0,6.4),(1.0,4.9),(2.7,4.0),(3.0,1.2),(3.8,-0.8),(4.6,2.6),(5.5,3.4),(6.2,0.6),(7.0,-1.2),(7.4,3.2),(8.6,5.8),(11,8.0),(19,7.6),(27,7.2),
 (30.8,10.8),(28.6,11.2),(28.0,15),(27.0,19.5),(27.9,28),(24.9,28),(24.8,20),(23.6,17),(22.0,14),(18,13.2),(13.6,14.2),(13.6,20),(13.4,28),(10.4,28),(10.6,20.5),(9.6,14.5),
 (8.3,11),(5.6,8.2),(3.2,7.0)], float)


def chaikin(P, it=1):
    P = np.asarray(P, float)
    for _ in range(it):
        Q = []
        for i in range(len(P)):
            a, b = P[i], P[(i + 1) % len(P)]
            Q += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
        P = np.array(Q)
    return P


def antelope_poly(x, ground_y, h, mirror=False):
    A = ANTELOPE.copy(); A[:, 1] -= 28.0           # feet at y=0
    s = h / 29.5
    A = A * s
    A[:, 0] -= 15.5 * s
    if mirror:
        A[:, 0] = -A[:, 0]
    return chaikin(A + np.array([x, ground_y]), 1)


SHAPES = dict(arch=arch_poly, rrect=rrect_poly, oval=oval_poly)


def frame_and_field(P, dec, kind='arch', field='green', band='plum', ring='amber', band_w=5.5, ring_w=3.5, **kw):
    f = SHAPES[kind]
    P.poly(f(0, **kw), PAL[ring], name='frame_ring')
    P.poly(f(ring_w, **kw), PAL[band], name='frame_band')
    P.poly(f(ring_w + band_w, **kw), PAL[field], name='field')
    dec['inventions'].append(f'{kind} frame: {ring} ring {ring_w} mm + {band} band {band_w} mm; flat {field} field')


def halo(P, c, HR, nseg, FIELD, dec, disc='cream', ringc='amber', seg=('olive', 'sage'), ring_w=6.0, seg_w=12.0):
    petal_ring(P, c, HR + 2, HR + 2 + seg_w, nseg, [PAL[s] for s in seg], phase=0.0, within=FIELD)
    P.poly(ellipse_pts(c, HR + 2, HR + 2, 0, 220), PAL[ringc], name='halo_ring')
    P.poly(ellipse_pts(c, HR + 2 - ring_w, HR + 2 - ring_w, 0, 220), PAL[disc], name='halo')
    dec['inventions'].append(f'halo: {disc} disc r{HR-4}, {ringc} ring, {nseg}-segment ring {seg}')


def frieze(P, dec, y0=236, y1=266, n=5, x0=52, x1=248, band='sage', fig='plum', rail='amber', rail_w=2.6, mirror=True):
    FIELD = P.lab > 0
    P.poly(np.array([(0, y0), (300, y0), (300, y1), (0, y1)]), PAL[rail], name='frieze_rail', within=FIELD & (P.lab != 0))
    inner = np.array([(0, y0 + rail_w), (300, y0 + rail_w), (300, y1 - rail_w), (0, y1 - rail_w)])
    P.poly(inner, PAL[band], name='frieze_band', within=FIELD & (P.lab != 0))
    h = (y1 - y0) - 2 * rail_w - 3.5
    for i in range(n):
        x = x0 + (x1 - x0) * i / (n - 1)
        P.poly(antelope_poly(x, y1 - rail_w - 2.5, h), PAL[fig], name='antelope')
    dec['inventions'].append(f'frieze of {n} antelope (simplified silhouettes, all facing left) in a {band} band with {rail} rails, y {y0}-{y1}')


def border_and_corners(P, dec, rng, kind='arch', spacing=54.0, leaf_len=24, leaf_w=9.5, off=-12.0, fan=True, berry_every=2, berry_pair=False, berry_r=3.1, **kw):
    G = (P.lab == 0)
    f = SHAPES[kind]
    path = poly_perimeter(f(off, **kw))
    T, N = normals(path)
    # make normals point outward from the frame centre
    ctr = np.array([150.0, 150.0])
    flip = np.sign(np.sum((path - ctr) * N, 1).mean()); N = N * flip
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(path, axis=0).T))]
    leaves = []
    k = 0; s = spacing * 0.5
    while s < d[-1] - 8:
        i = int(np.searchsorted(d, s)); i = min(i, len(path) - 1)
        side = 1 if k % 2 == 0 else -1
        ang = math.radians(50)
        dirv = math.cos(ang) * T[i] + side * math.sin(ang) * N[i]
        tip = path[i] + dirv * leaf_len
        poly, mid = leaf_shape(path[i], tip, leaf_w, bend=0.08 * side)
        leaves.append((poly, path[i], side)); k += 1; s += spacing
    nfan = 0
    if fan:
        corners = {'arch': [(8, 8), (292, 8)], 'rrect': [(8, 8), (292, 8), (8, 292), (292, 292)], 'oval': [(8, 8), (292, 8), (8, 292), (292, 292)]}[kind]
        for (cx, cy) in corners:
            sx = 1 if cx < 150 else -1; sy = 1 if cy < 150 else -1
            angs = [12, 36, 60, 84]
            Ls = [58, 56, 56, 42] if kind == 'arch' else [58, 54, 54, 42]
            cols = [PAL['olive'], PAL['sage'], PAL['olive'], PAL['sage']]
            for j, (a, L) in enumerate(zip(angs, Ls)):
                r = math.radians(a)
                dx, dy = math.cos(r) * sx, math.sin(r) * sy
                tip = (cx + dx * L, cy + dy * L)
                poly, mid = leaf_shape((cx, cy), tip, 9.0 if kind == 'arch' else 8, bend=0.07 * (1 if j % 2 else -1))
                P.poly(poly, cols[j], name='fan_leaf', within=G)
                P.line(mid[2:-1]); nfan += 1
            for (bx, by) in [(cx + sx * 14, cy + sy * 3.5), (cx + sx * 3.5, cy + sy * 14)]:
                P.poly(ellipse_pts((bx, by), 3.4, 3.4, 0, 24), PAL['plum'], name='berry', within=G)
    # vine stem then leaves (leaves under the stem)
    for j, (poly, base, side) in enumerate(leaves):
        P.poly(poly, PAL['sage'] if j % 2 == 0 else PAL['olive'], name='vine_leaf', within=G)
    P.poly(band_poly(path, 3.2), PAL['olive'], name='vine', within=G)
    # berries at leaf bases (every second leaf), on the opposite side
    nb = 0
    for j, (poly, base, side) in enumerate(leaves):
        if j % berry_every == 0:
            i = int(np.argmin(np.hypot(*(path - base).T)))
            bpos = path[i] - side * N[i] * 4.2 + T[i] * 5
            P.poly(ellipse_pts(bpos, berry_r, berry_r, 0, 24), PAL['plum'], name='berry', within=G)
            nb += 1
            if berry_pair:
                P.poly(ellipse_pts(bpos - T[i] * 7.5 + side * N[i] * 1.0, berry_r * 0.9, berry_r * 0.9, 0, 24), PAL['plum'], name='berry', within=G); nb += 1
    dec['inventions'].append(f'border vine ({len(leaves)} leaves, {nb} berries) following the frame at {-off} mm; corner leaf fans ({nfan} leaves) with berry clusters')


def halo_petals(P, c, r0, r1, n, colour='amber', width=11.0, phase=0.0, dec=None, rid_name='halo_petal', avoid=None):
    """ring of n inward-pointing lens petals between radii r1 (base, outer) and r0 (tip)."""
    skipped = 0
    for i in range(n):
        a = phase + 2 * math.pi * (i + 0.5) / n
        base = (c[0] + r1 * math.cos(a), c[1] + r1 * math.sin(a))
        tip = (c[0] + r0 * math.cos(a), c[1] + r0 * math.sin(a))
        poly, mid = leaf_shape(base, tip, width, bend=0.0)
        if avoid is not None and (P.mask(poly) & avoid).any():
            skipped += 1
            continue
        P.poly(poly, PAL[colour], name=rid_name)
    if dec is not None:
        dec['inventions'].append(f'ring of {n - skipped} inward-pointing petals ({colour}) inside the halo: background pattern for the largest cell')


def sprig(P, stem, leaves, berries, within=None, stem_w=2.6, c_stem='olive', cols=('sage', 'olive'), c_berry='plum', leaf_len=19, leaf_w=8.0):
    """stem: waypoints; leaves: list of (t along stem 0..1, side +-1); berries: list of (t, side)."""
    path = resample(catmull(stem, 16), 0.5)
    T, N = normals(smooth_path(path, 3))
    n = len(path)
    for j, (t, side) in enumerate(leaves):
        i = min(int(t * (n - 1)), n - 1)
        dirv = math.cos(math.radians(50)) * T[i] + side * math.sin(math.radians(50)) * N[i]
        poly, mid = leaf_shape(path[i], path[i] + dirv * leaf_len, leaf_w, bend=0.08 * side)
        P.poly(poly, PAL[cols[j % 2]], name='sprig_leaf', within=within)
        P.line(mid[2:-1])
    P.poly(band_poly(path, stem_w * taper(n, 0.02, 0.4, 0.5)), PAL[c_stem], name='sprig_stem', within=within)
    for (t, side) in berries:
        i = min(int(t * (n - 1)), n - 1)
        P.poly(ellipse_pts(path[i] + side * N[i] * 4.5, 3.0, 3.0, 0, 24), PAL[c_berry], name='berry', within=within)
