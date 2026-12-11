"""FIXTURES ONLY: tiny hand-written synthetic drawings used to exercise the plant and landscape code paths.
They are test inputs written by the composer's author, NOT outputs of any subject agent and NOT results."""
import json, math, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)) + "/"
def segs(pts, closed=True):
    pts = [np.array(p, float) for p in pts]; out = []; n = len(pts); rng = range(n if closed else n - 1)
    for i in rng:
        a, b = pts[i], pts[(i + 1) % n]; out.append([list(a), list(a + (b - a) / 3), list(a + 2 * (b - a) / 3), list(b)])
    return out
def ell(cx, cy, rx, ry, rot=0, n=24):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False); r = math.radians(rot); x = rx * np.cos(t); y = ry * np.sin(t)
    return [(cx + x[i] * math.cos(r) - y[i] * math.sin(r), cy + x[i] * math.sin(r) + y[i] * math.cos(r)) for i in range(n)]
def curve(kind, pts, fill=None, closed=True): return dict(kind=kind, closed=closed, fill=fill, beziers=segs(pts, closed))
def write(name, entry, scene, drawing, meta):
    d = HERE + name + "/"; os.makedirs(d, exist_ok=True)
    for f, o in (("manifest_entry.json", entry), ("scene.json", scene), ("japanese.json", drawing), ("meta.json", meta)): json.dump(o, open(d + f, "w"), indent=1)

# ---- plant: a branch with three leaves and one five-petal blossom (FIXTURE)
branch = [(0, 640), (200, 590), (400, 500), (560, 380), (620, 300), (610, 290), (550, 365), (390, 480), (200, 575), (0, 625)]
cur = [curve("trunk", branch)]
for (cx, cy, rot) in [(250, 560, -35), (430, 460, -60), (330, 540, 25)]: cur.append(curve("leaf", ell(cx, cy - 20, 60, 20, rot)))
cx, cy = 620, 250
for k in range(5):
    a = 2 * math.pi * k / 5 - math.pi / 2; cur.append(curve("petal", ell(cx + 52 * math.cos(a), cy + 52 * math.sin(a), 48, 34, math.degrees(a))))
cur.append(curve("petal", ell(cx, cy, 20, 20), fill="accent"))
write("plant_blossom_branch", dict(id="fixture_plant", kind="plant", family="branch", habitat="garden", label="blossom"),
      dict(id="fixture_plant", subject=dict(label="blossom", colours=dict(main="#6a8a3a", accent="#d9a0a0")), palette=[dict(hex="#d9a0a0", role="subject", area_frac=0.02), dict(hex="#5c7d36", role="subject", area_frac=0.03), dict(hex="#dfe6e8", role="sky", area_frac=0.6)], setting=[], light=dict(kind="none")),
      dict(subject="blossom", style="japanese", kind="plant", family="branch", units="source pixels", mm_per_px=0.3, curves=cur), dict(kind="plant", quality="fixture"))

# ---- landscape: sky + far ridge + middle hills + near bank, one sun accent and one tree (FIXTURE)
Wd, Hd = 1000, 800; xs = np.linspace(0, Wd, 40)
def band(f, base): return [(x, f(x)) for x in xs] + [(Wd, Hd), (0, Hd)]
layers = [curve("layer", [(0, 0), (Wd, 0), (Wd, Hd), (0, Hd)], "sky"),
          curve("layer", band(lambda x: 380 - 120 * math.exp(-((x - 650) / 220) ** 2) - 40 * math.exp(-((x - 200) / 160) ** 2), 0), "far"),
          curve("layer", band(lambda x: 470 - 50 * math.sin(x / 190) , 0), "middle"),
          curve("layer", band(lambda x: 640 + 25 * math.sin(x / 130), 0), "near")]
acc = [curve("sun", ell(300, 190, 70, 70)), curve("trunk", [(790, 700), (806, 700), (800, 520), (792, 520)]), curve("crown", ell(796, 500, 70, 36))]
write("landscape_three_layers", dict(id="fixture_land", kind="landscape", family="landscape", habitat="mountain", label="landscape"),
      dict(id="fixture_land", subject=dict(label="landscape", colours=dict(main="#6b7a3a")), palette=[dict(hex="#b3a7c2", role="sky", area_frac=0.5)], setting=[], light=dict(kind="sun")),
      dict(subject="landscape", style="japanese", kind="landscape", family="landscape", units="source pixels", mm_per_px=0.3, curves=layers + acc), dict(kind="landscape", quality="fixture"))
