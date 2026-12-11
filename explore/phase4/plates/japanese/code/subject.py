"""Subject loading and rule-based simplification (animal, plant, landscape). Works in source pixels until placed."""
import math, numpy as np, cv2
from jplib import *

class Unusable(Exception): pass

EYE_KINDS = {"eye", "iris", "eye_iris", "eye_pupil", "eye_ring", "pupil", "highlight", "eyeliner", "tear"}
TEXTURE_KINDS = {"spot", "crescent", "rosette_centre", "tail_ring", "stripe", "scale", "feather", "dot", "band", "speckle"}
DROP_KINDS = {"cut", "echo_far"}
FLOWER_KINDS = {"petal", "flower", "bloom", "blossom", "corolla", "bud"}
WOOD_KINDS = {"trunk", "branch", "bark", "twig"}
LEAF_KINDS = {"leaf", "needle", "frond", "crown", "foliage", "blade"}

def _curve_pts(c, step_px):
    pts = bez(c["beziers"], 14); return resample(pts, step_px, c["closed"]) if len(pts) > 3 else pts

class Animal:
    def __init__(s, d, scene, meta):
        cur = d.get("curves") or []
        sils = [c for c in cur if c.get("kind") == "silhouette" and c.get("beziers")]
        if not sils: raise Unusable("drawing has no silhouette curve")
        sp = max((bez(c["beziers"], 14) for c in sils), key=lambda p: np.ptp(p[:, 0]) * np.ptp(p[:, 1]))
        x0, y0 = sp.min(0); x1, y1 = sp.max(0); s.long_px = max(x1 - x0, y1 - y0)
        if s.long_px < 20 or not np.isfinite(s.long_px): raise Unusable("silhouette degenerate")
        sp = smooth(sp, 0.0045 * s.long_px, True, step=0.0015 * s.long_px)
        s.sil = s._cleanup(sp)
        s.x0, s.y0 = s.sil.min(0); x1, y1 = s.sil.max(0); s.w_px = x1 - s.x0; s.h_px = y1 - s.y0
        s.curves = []
        for c in cur:
            if c.get("kind") == "silhouette" or not c.get("beziers"): continue
            s.curves.append(dict(kind=c["kind"], closed=bool(c["closed"]), fill=c.get("fill"), pts=_curve_pts(c, 0.003 * s.long_px)))
        sj = scene.get("subject", {}) if scene else {}
        ec = [c for c in s.curves if c["kind"] in ("eye", "iris", "eye_iris") and c["closed"]]
        s.eye = (np.mean(ec[0]["pts"], 0) if ec else (np.array(sj["eye"], float) if sj.get("eye") else None))
        hb = (sj.get("head") or {}).get("box")
        if hb: s.head = np.array(hb, float)
        elif s.eye is not None: r = 0.14 * s.long_px; s.head = np.array([s.eye[0] - r, s.eye[1] - r, s.eye[0] + r, s.eye[1] + r])
        else: s.head = None
        g = sj.get("gaze"); fc = sj.get("facing")
        if g and abs(g[0]) >= 0.25: s.front = 1 if g[0] > 0 else -1; s.frontal = False
        elif fc in ("left", "right"): s.front = -1 if fc == "left" else 1; s.frontal = False
        else: s.front = 0; s.frontal = True                       # facing the viewer / unknown: side chosen by the search
        s.pose = sj.get("pose", "other"); s.main = (sj.get("colours") or {}).get("main", "#8a5a2b"); s.second = (sj.get("colours") or {}).get("secondary", "#3a2b24")
        # contact: feet for standing-type poses, else median lower edge over the central columns
        if s.pose in ("standing", "sitting", "walking", "perched"): s.contact_frac = 1.0; s.contact_rule = "feet (lowest point)"
        else:
            m = np.zeros((600, 600), np.uint8); sc = 599 / max(s.w_px, s.h_px); q = ((s.sil - [s.x0, s.y0]) * sc).astype(np.int32); cv2.fillPoly(m, [q], 1)
            xs = range(int(0.2 * s.w_px * sc), int(0.8 * s.w_px * sc)); bot = [np.where(m[:, x])[0].max() for x in xs if m[:, x].any()]
            s.contact_frac = float(np.median(bot) / (s.h_px * sc)) if bot else 1.0; s.contact_rule = "median lower edge of the central 60 % columns"
    def _cleanup(s, sp):
        """close slivers (1.1 % of the long side) and open ragged tips (0.4 %), proportional so it is scale free"""
        r = 1500.0 / s.long_px; x0, y0 = sp.min(0); q = np.round((sp - [x0, y0]) * r).astype(np.int32) + 40
        sz = int(np.ptp(sp, 0).max() * r) + 90; m = np.zeros((sz, sz), np.uint8); cv2.fillPoly(m, [q], 1)
        ke = lambda rr: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(2 * rr) | 1, int(2 * rr) | 1))
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, ke(0.011 * 1500)); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, ke(0.004 * 1500))
        cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        if not cs: return sp
        c0 = (max(cs, key=len)[:, 0, :].astype(float) - 40) / r + [x0, y0]
        return smooth(c0, 0.003 * s.long_px, True, step=0.0015 * s.long_px)
    def interior(s, k, cols):
        """interior drawing kept at scale k (mm per px): minimum feature size, texture cap, line cap. Returns (closed list, open list, dropped counts)"""
        closed, opened, drop = [], [], dict(small=0, eye=0, divider=0, same_colour=0, cap=0, short=0, replaced=0)
        hb = s.head
        in_head = lambda pts: hb is not None and hb[0] <= pts[:, 0].mean() <= hb[2] and hb[1] <= pts[:, 1].mean() <= hb[3]
        cen = [c for c in s.curves if c["kind"] == "rosette_centre" and c["closed"]]
        for c in cen:                       # designed rosette: a dark ring of at least 2 mm band round the centre cell (the drawn crescents are replaced, never kept as hairlines)
            ctr = c["pts"].mean(0); r_in = max(math.sqrt(poly_area(c["pts"]) / math.pi), 1.5 / k); r_out = max(1.7 * r_in, r_in + 2.2 / k)
            a = np.linspace(0, 2 * np.pi, 40, endpoint=False); ring = ctr + r_out * np.stack([np.cos(a), np.sin(a)], 1); core = ctr + r_in * np.stack([np.cos(a), np.sin(a)], 1)
            closed.append((math.pi * (r_out * k) ** 2, True, dict(kind="rosette", closed=True, fill="dark", pts=ring), cols.fill_for("dark", "rosette")))
            closed.append((math.pi * (r_in * k) ** 2 + 1e-3, True, dict(kind="rosette_centre", closed=True, fill="mid", pts=core), cols.fill_for("mid", "rosette_centre")))
        for c in s.curves:
            kd = c["kind"]; pts = c["pts"]
            if cen and kd in ("crescent", "rosette_centre"): drop["replaced"] += 1; continue
            if kd in EYE_KINDS: drop["eye"] += 1; continue
            if kd in DROP_KINDS or kd.endswith("_far") or kd == "cut": drop["divider"] += 1; continue
            if c["closed"]:
                A = poly_area(pts) * k * k; Pm = poly_perim(pts) * k; wd = 2 * A / max(Pm, 1e-6)
                tex = kd in TEXTURE_KINDS
                hd = in_head(pts)
                if A < (8 if tex else (4 if hd else 6)) or wd < (2.2 if tex else (1.4 if hd else 1.8)): drop["small"] += 1; continue
                jar = cols.fill_for(c["fill"], kd)
                if jar is None or jar == cols["main"]: drop["same_colour"] += 1; continue
                closed.append((A, tex, c, jar))
            else:
                Lm = poly_perim(pts, False) * k
                if Lm < (6 if in_head(pts) else 14): drop["short"] += 1; continue
                opened.append((Lm + (100 if in_head(pts) else 0), c))       # face lines first, then the long sweeps
        tex = sorted([x for x in closed if x[1]], key=lambda x: -x[0]); feat = [x for x in closed if not x[1]]
        keep_tex = tex[:18]; drop["cap"] += len(tex) - len(keep_tex)
        opened = sorted(opened, key=lambda x: -x[0]); keep_open = opened[:6]; drop["cap"] += len(opened) - len(keep_open)
        return feat + keep_tex, keep_open, drop

class Plant:
    def __init__(s, d, scene, meta):
        cur = [c for c in (d.get("curves") or []) if c.get("beziers")]
        if not cur: raise Unusable("drawing has no curves")
        s.curves = [dict(kind=c.get("kind", "leaf"), closed=bool(c["closed"]), fill=c.get("fill"), pts=_curve_pts(c, 1.0)) for c in cur]
        allp = np.vstack([c["pts"] for c in s.curves]); s.x0, s.y0 = allp.min(0); x1, y1 = allp.max(0); s.w_px = x1 - s.x0; s.h_px = y1 - s.y0
        s.long_px = max(s.w_px, s.h_px)
        if s.long_px < 20: raise Unusable("plant drawing degenerate")
        for c in s.curves: c["pts"] = resample(c["pts"], 0.004 * s.long_px, c["closed"]) if len(c["pts"]) > 3 else c["pts"]
        fl = [c for c in s.curves if c["kind"] in FLOWER_KINDS and c["closed"]]
        if fl: fp = np.vstack([c["pts"] for c in fl]); s.head = np.array([*fp.min(0), *fp.max(0)])
        else: s.head = None
        wood = [c for c in s.curves if c["kind"] in WOOD_KINDS or c["kind"] == "stem"]
        bp = np.vstack([c["pts"] for c in wood]) if wood else allp
        # stem base: the stem point nearest to the bottom / left / right bbox edge, whichever the stem touches most closely
        dist = {"bottom": y1 - bp[:, 1].max(), "left": bp[:, 0].min() - s.x0, "right": x1 - bp[:, 0].max()}
        s.edge = min(dist, key=dist.get)
        s.base = {"bottom": bp[np.argmax(bp[:, 1])], "left": bp[np.argmin(bp[:, 0])], "right": bp[np.argmax(bp[:, 0])]}[s.edge]
        sj = (scene or {}).get("subject", {}); s.main = (sj.get("colours") or {}).get("main", "#4a7a3a"); s.accent = (sj.get("colours") or {}).get("accent")
        s.pal = (scene or {}).get("palette", [])

class Landscape:
    def __init__(s, d, scene, meta):
        cur = [c for c in (d.get("curves") or []) if c.get("beziers")]
        if not cur: raise Unusable("drawing has no curves")
        s.curves = [dict(kind=c.get("kind", "layer"), closed=bool(c["closed"]), fill=c.get("fill"), pts=_curve_pts(c, 2.0)) for c in cur]
        s.layers = [c for c in s.curves if c["kind"] == "layer"]
        if not s.layers: raise Unusable("landscape drawing has no layer curves")
        sky = [c for c in s.layers if c["fill"] == "sky"]; ref = sky[0]["pts"] if sky else np.vstack([c["pts"] for c in s.layers])
        s.x0, s.y0 = ref.min(0); x1, y1 = ref.max(0); s.w_px = x1 - s.x0; s.h_px = y1 - s.y0
        if min(s.w_px, s.h_px) < 20: raise Unusable("landscape extent degenerate")
        s.accents = [c for c in s.curves if c["kind"] != "layer"]
