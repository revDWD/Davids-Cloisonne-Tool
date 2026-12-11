import sys, json, numpy as np, math
from jp import *
SC = "/tmp/claude-0/s/847422254891/scratchpad/dct/phase3/scenes/"

def heron(seed=7):
    rng = np.random.default_rng(seed); P = Plate(); dec = {}
    # water first (far), then reeds, disc, mist, subject last
    sub = Subject("heron", flip=False, long_mm=176, tl=(0, 0), sil_sigma=1.1, clean=(2.0, 1.0), keep=(0.62, 1.0, 0.0, 0.74))       # faces left already
    X = 0.67 * W - sub.w_mm / 2; Y = 0.81 * W - sub.h_mm                             # feet at 81 % height
    sub = Subject("heron", flip=False, long_mm=176, tl=(X, Y), sil_sigma=1.1, clean=(2.0, 1.0), keep=(0.62, 1.0, 0.0, 0.74))
    disc = (0.27 * W, 0.27 * W, 24)
    P.poly(circle(*disc), "vermilion", True)
    mist(P, "lav", 0.05 * W, 0.46 * W, 0.47 * W, 8, rng)
    cur = waves(P, 0.795 * W, 0.97 * W, 4, 1.7, 95, rng, colours=["sea", "indigo"])
    reed_group(P, "moss", 0.15 * W, 1.0 * W + 3, 5, 0.26 * W, 0.46 * W, 0.08 * W, rng)
    reed_group(P, "moss", 0.31 * W, 1.0 * W + 3, 3, 0.15 * W, 0.26 * W, 0.045 * W, rng, lean=-0.4, wmm=7)
    sub.draw(P, "ink", dict(mid="ochre", eye="ink", dark="ash", pale="white"), skip=("cut", "echo", "eye_iris", "eye_pupil"))
    ec = sub.T(np.array([[212.0, 57.0]]))[0]                       # eye centre from the drawing; ring enlarged (the drawn ring was a 2 mm cell)
    P.poly(circle(*ec, 3.3), "ochre", True); P.poly(circle(*ec, 1.5), "ink", True)
    dec.update(subject_long_mm=176, anchor_pct=(67, 81), faces="left (source), into the open space", disc="vermilion r=24 at (27,27)%",
               mist=1, waves=4, reeds="5+3 clustered blades", dropped="feather texture, grass tuft, source horizon (dissolved into waves)")
    return P, dec

SCENES = dict(heron=heron)
def leopard(seed=7):
    rng = np.random.default_rng(seed); P = Plate()
    sub = Subject("leopard", flip=False, long_mm=150, tl=(124, 50), sil_sigma=0.6, clean=(1.6, 0.5))      # faces left already, towards the sun
    # sun (behind the head), mist, ground band, antelope, branch, sprig, then the cat
    P.poly(circle(116, 66, 30), "persimmon", True)
    for (x0, x1, y, h) in [(14, 215, 196, 10), (150, 296, 202, 9), (30, 170, 222, 8)]: mist(P, "lav", x0, x1, y, h, rng)
    xs = np.linspace(-5, 305, 200); gy = 258 + 2.2 * np.sin(xs / 31.0 + 1.0) + 1.0 * np.sin(xs / 9.0)
    P.poly(np.vstack([np.stack([xs, gy], 1), [[305, 305], [-5, 305]]]), "paleg", True)
    for x, h in [(30, 23), (62, 21), (100, 19)]:
        yy = float(np.interp(x, xs, gy)) + 1.5; P.poly(antelope(x + h * 0.5, yy, h, -1), "ink", True)
    sprig(P, [(171, 112), (156, 150), (140, 172), (124, 190)], None, "moss", n_leaf=6, lmin=13, lmax=20, wid=7, side0=1, rng=rng)
    cen = spl([(306, 146), (262, 140), (216, 128), (172, 114), (136, 108), (104, 106)], 120)
    P.poly(ribbon(cen, 27, 3.5), "brown", True)
    sub.draw(P, "tawny", dict(dark="ink", mid="brown", eye="ink", pale="white"), skip=("cut",))
    return P, dict(
        kept=["leopard (always; p2b japanese drawing, tawny, 8 rosettes + solid spots, ringed tail)", "branch (support, always) as one tapering brown ribbon entering from the right frame edge, no bark",
              "antelope (secondary, prey, rank high): reduced from 5 to 3 designed silhouettes, small, far lower left", "foliage (setting, style): reduced to ONE hanging sprig, 7 leaves, grown from the branch",
              "hills/horizon (style): dissolved into 3 lavender mist lens bands", "ground (style): one flat pale-gold band with a calm wavy top", "light (style): invented persimmon sun disc r=30 behind the head"],
        dropped=["two acacia trees (rank low, would crowd the empty quadrant)", "sky gradient (one flat cream field)", "bark and leaf texture", "cat 'cut' line (arbitrary divider)"],
        placement="leopard long side 150 mm = 50 % of P (above the 25-45 % band: needed for the rosette face to read), bbox x 124..274, y 50..152, centroid offset about 22 % of P; faces left toward the sun and into the empty field; not mirrored",
        inventions=["sun disc", "mist bands", "ground band", "antelope silhouettes", "sprig", "branch ribbon"],
        colours=dict(ground="rice paper", sun="persimmon (the single saturated accent)", cat="tawny", rosettes="ink + dark brown", branch="dark brown", mist="lavender", sprig="moss", antelope="ink", ground_band="pale gold"),
        hand_tuning=["sun x moved twice so the head just overlaps it", "branch centre line and width tuned by eye to meet the paws and belly", "sprig start moved to the branch underside", "antelope polygon redesigned after the first looked like a llama", "mist band extents by eye", "silhouette cleanup (close 1.6 mm, open 0.5 mm)"])

SCENES["leopard"] = leopard

def squirrel(seed=7):
    rng = np.random.default_rng(seed); P = Plate(); LONG = 118
    s0 = Subject("squirrel", long_mm=LONG, sil_sigma=0.7); Y = 228.5 - s0.h_mm
    sub = Subject("squirrel", long_mm=LONG, tl=(50, Y), sil_sigma=0.7)
    tip = sub.sil[np.argmin(sub.sil[:, 1])]; r = 34; th = math.radians(38)
    mc = tip + 0.7 * r * np.array([math.cos(th), -math.sin(th)])
    P.poly(circle(*mc, r), "gold", True)
    mist(P, "lav", 118, 292, 282, 9, rng); mist(P, "lav", 62, 212, 293, 7, rng)
    # log: ribbon from the left edge to a cut end on the right (end-grain ellipse, flush with the ribbon)
    cen = spl([(-6, 258), (50, 255), (110, 249), (176, 241)], 100)
    P.poly(ribbon(cen, 38, 34), "brown", True)
    P.poly(ellipse(177.5, 240.5, 8.5, 17.5, -4), "gold", True); P.poly(ellipse(177.5, 240.5, 3.6, 10.0, -4), "ground", True)
    for (y0, y1, x1) in [(262, 259, 80), (268, 265.5, 122)]:                        # two brush-like grain wires entering from the frame
        P.line(spl([(-3, y0), (x1 * 0.4, y0 - 0.6), (x1 * 0.75, y1 - 1.8), (x1, y1 - 1.3)], 60))
    top = spl([(-6, 240), (50, 237), (110, 231.5), (156, 227)], 100)
    P.poly(scallop_band(top, 3.2, 12.0, 6.5), "moss", True)
    cen = sprig(P, [(-6, 6), (20, 24), (38, 56), (46, 92), (45, 124)], None, "moss", n_leaf=6, lmin=12, lmax=19, wid=7, side0=1, rng=rng)
    for t, off in [(0.72, (7, 3)), (0.84, (-6, 5)), (0.95, (6, 6))]:
        p = cen[int(t * (len(cen) - 1))]; q = p + np.array(off) * 1.6; P.line(np.array([p, q])); P.poly(circle(*(q + [0, 2.6]), 3.2), "indigo", True)
    P.poly(lens((30, 138), (41, 150), 6.5, bend=0.12), "moss", True)
    sub.draw(P, "persimmon", dict(dark="ink", eye="ink", pale="ground", mid="brown"), skip=("highlight", "eye", "eye_ring"))
    ec = sub.T(np.array([[np.mean(bez([c for c in sub.curves if c["kind"] == "eye"][0]["beziers"])[:, 0]), np.mean(bez([c for c in sub.curves if c["kind"] == "eye"][0]["beziers"])[:, 1])]]))[0]
    P.poly(circle(*ec, 3.4), "ink", True)                                   # designed eye: one dark cell (the drawn ring and highlight were sub-2 mm cells)
    return P, dict(
        kept=["squirrel (always; p2b japanese drawing: tufted ears, eye, nose, cheek, one echo sweep)", "log (support, always) as a rising ribbon entering from the left frame edge, ending in a gold end-grain ellipse with a cream heart, two grain wires",
              "moss (setting field, rank 0.62): reduced to one scalloped olive band on the log's upper edge", "bilberry twig (the curved branch at left and the sprigs were never found as elements; invented per the artist report): 6 leaves, 3 indigo berries, one falling leaf",
              "glow behind the head (light): moon disc, pale gold, r=34, placed so the tail tip overlaps its lower left", "forest blur/backdrop: dissolved to the flat cream field", "mist: 2 lavender lens bands lower right"],
        dropped=["forest trees, vegetation, sky layers", "bark texture and the second log", "all of the bokeh"],
        placement=f"squirrel long side {LONG} mm = 39 % of P; bbox x 50.., feet on the moss at y 228.5; centroid offset about 20 % of P; faces left toward the twig and berries; upper right empty except the moon; not mirrored",
        moon=dict(centre=[round(float(mc[0]), 1), round(float(mc[1]), 1)], r=r), eye="drawn ring and highlight were sub-2 mm cells; replaced by one ink cell r=3.4 mm",
        colours=dict(squirrel="persimmon accent", moon="pale gold", log="dark brown", moss="moss green", berries="indigo (second accent)", mist="lavender"),
        hand_tuning=["moon offset set by rule (tail tip 0.7 r from centre at 38 deg) then checked by eye", "log ribbon height and end ellipse tuned after the first looked like a cannon (flush end, grain wires, curved top)", "eye replaced", "twig control points by eye"])

SCENES["squirrel"] = squirrel

def fox(seed=7):
    rng = np.random.default_rng(seed); P = Plate(); LONG = 120; GY = 253.0
    s0 = Subject("fox", long_mm=LONG, sil_sigma=0.7); sub = Subject("fox", long_mm=LONG, tl=(28, GY - s0.h_mm + 1.0), sil_sigma=0.7)
    P.poly(circle(226, 72, 29), "gold", True)
    mist(P, "lav", 176, 304, 118, 9, rng); mist(P, "lav", 140, 238, 132, 8, rng)
    xs = np.linspace(-5, 305, 200); gy = GY + 2.0 * np.sin(xs / 29.0 + 0.6) + 0.9 * np.sin(xs / 8.0)
    P.poly(np.vstack([np.stack([xs, gy], 1), [[305, 305], [-5, 305]]]), "sage", True)
    # grass: lean-over blades along the ground line, clusters of 3-4 (cells, base-anchored), plus a susuki sprig entering from the right edge
    for xc, n, hh in [(18, 3, 26), (127, 3, 20), (176, 4, 28)]:
        reed_group(P, "moss", xc, float(np.interp(xc, xs, gy)) + 3, n, hh * 0.8, hh * 1.2, 7, rng, lean=0.5, wmm=5.5)
    for (x0, tx, ty, ang) in [(262, 232, 196, 0), (278, 250, 172, 0), (294, 276, 198, 0)]:
        stem = spl([(x0, GY + 2), (x0 - 3, (GY + ty) / 2 + 10), (tx + 5, ty + 24), (tx, ty)], 60); P.line(stem)
        d = stem[-1] - stem[-6]; d /= np.hypot(*d); P.poly(lens(stem[-1] - d * 2, stem[-1] + d * 32, 9, bend=0.06), "gold", True)
    sub.draw(P, "persimmon", dict(dark="ink", mid="ink", pale="white", eye="ink"), skip=("eye", "pupil", "ear_far"))
    ec = sub.T(np.array([[np.mean(bez([c for c in sub.curves if c["kind"] == "eye"][0]["beziers"])[:, 0]), np.mean(bez([c for c in sub.curves if c["kind"] == "eye"][0]["beziers"])[:, 1])]]))[0]
    P.poly(circle(*ec, 3.5), "gold", True); P.poly(circle(*ec, 1.7), "ink", True)
    return P, dict(
        kept=["fox (always; p2b japanese drawing: dark ear, white ruff, eye, nose, echo sweep)", "meadow (support/ground): one flat sage band with a calm wavy top", "light: invented pale gold moon (the source has none)", "susuki sprig (the source has no reeds; grass vocabulary replaces the gallery's water, per the documented J3a-on-fox miss)",
              "grass: 3 clusters of lean-over blade cells", "hills (style): dissolved into 2 lavender mist bands high on the right"],
        dropped=["both tree trunks (rank low, a quadrant must stay empty)", "far (grey) ear: it read as a horn once recoloured", "the source's sky"],
        placement=f"fox long side {LONG} mm = 40 % of P at the lower-left anchor, feet on the ground line y 253; faces right toward the moon (not mirrored); upper left quadrant has no wire at all",
        colours=dict(fox="persimmon (single saturated accent)", moon="pale gold", ground="sage", blades="moss", mist="lavender"),
        hand_tuning=["moon/mist/susuki positions by eye", "mist bands moved up after one touched the muzzle", "eye redrawn (pupil was below 2 mm)", "far ear skipped"])

SCENES["fox"] = fox

if __name__ == "__main__":
    pid = sys.argv[1]; P, dec = SCENES[pid]()
    st = build(P, pid, SC + pid + "/source.png"); st["decisions"] = dec
    json.dump(st, open(OUT + f"out/{pid}/plate.json", "w"), indent=1); print(json.dumps({k: v for k, v in st.items() if k not in ("decisions", "palette")}))
