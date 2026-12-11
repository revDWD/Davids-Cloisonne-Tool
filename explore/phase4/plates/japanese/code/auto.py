"""Automatic Japanese-inspired composer (phase 4). One id in, one plate out, no per-id constants.
Usage: python -I auto.py <id> [--fixture NAME] [--force] [--no-harness]"""
import sys, os, json, time, zlib, math, argparse, subprocess, traceback, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from jplib import *
from motifs import *
from subject import *
from colours import *
from checks import *

SCR = "/tmp/claude-0/s/847422254891/scratchpad/dct/"; P4 = SCR + "phase4/"; P3 = SCR + "phase3/"; HERE = os.path.dirname(os.path.abspath(__file__)) + "/"
OUTROOT = P4 + "plates/japanese/"; G = SCR + "gallery/"; VPY = SCR + "venv/bin/python"
ALIAS = {"leopard_painting": "leopard", "squirrel_photo": "squirrel", "heron_flat": "heron", "fox_flat": "fox"}   # phase 4 ids -> phase 3 fallback folders

# ---------------------------------------------------------------- habitat vocabulary (chosen by habitat, never by picture)
HAB = dict(
    forest=dict(disc=False, mist=(0, 2), sprig="leaf", trunk=True),
    wetland=dict(disc=True, mist=(0, 2), water=True, reeds=1.0),
    river=dict(disc=True, mist=(1, 2), water=True, reeds=0.6),
    mountain=dict(disc=True, mist=(1, 2), ridge=True, sprig="pine"),
    prairie=dict(disc=True, mist=(1, 2), grass=True, plumes=True),
    savanna=dict(disc=True, mist=(1, 2), grass=True, acacia=True, sprig="leaf"),
    garden=dict(disc=False, mist=(0, 1), sprig="blossom", grass=True),
    sky=dict(disc=True, mist=(2, 3), cloud=True),
    snow=dict(disc=True, mist=(1, 2), sprig="pine", snow=True),
    none=dict(disc=True, mist=(1, 2)))

def jload(p): return json.load(open(p))
def stable_seed(pid): return zlib.crc32(pid.encode()) & 0x7fffffff

# ---------------------------------------------------------------- inputs (contract: DISCOVERY_BRIEF.md, SCENE_CONTRACT.md)
class Env: pass
def load_inputs(pid, fixture=None):
    e = Env(); e.pid = pid; e.notes = []
    if fixture:
        b = HERE + "fixtures/" + fixture + "/"; e.entry = jload(b + "manifest_entry.json"); e.scene = jload(b + "scene.json"); e.drawing = jload(b + "japanese.json")
        e.meta = jload(b + "meta.json") if os.path.exists(b + "meta.json") else {}; e.source = None; e.outdir = HERE + "fixtures_out/" + fixture + "/"; e.fallback = "fixture"
        e.pid = fixture
        return e
    al = ALIAS.get(pid, pid); e.outdir = OUTROOT + pid + "/"; e.fallback = None
    sub4 = P4 + f"subjects/{pid}/japanese.json"; sub3 = P3 + f"p2b_face/out/{al}_japanese.json"
    if os.path.exists(sub4): sp = sub4
    elif os.path.exists(sub3): sp = sub3; e.fallback = "phase3 subject drawing"
    else: raise Unusable("subject file missing: subjects/%s/japanese.json" % pid)
    try: e.drawing = jload(sp)
    except Exception as ex: raise Unusable("subject file unreadable: %s" % ex)
    sc4 = P4 + f"scenes/{pid}/scene.json"; sc3 = P3 + f"scenes/{al}/scene.json"
    e.scene = jload(sc4) if os.path.exists(sc4) else (jload(sc3) if os.path.exists(sc3) else {})
    if not e.scene: e.notes.append("no scene.json: palette, gaze, head and support unknown; defaults used")
    m4 = P4 + f"subjects/{pid}/meta.json"; e.meta = jload(m4) if os.path.exists(m4) else {}
    e.entry = None
    mp = P4 + "testset/manifest.json"
    if os.path.exists(mp):
        for x in jload(mp):
            if x.get("id") == pid: e.entry = x
    if e.entry is None:
        fb = jload(HERE + "fixtures/fallback_manifest.json"); e.entry = fb.get(pid) or fb.get(al)
        if e.entry: e.notes.append("manifest entry from the phase-3 stand-in (fixtures/fallback_manifest.json)")
    if e.entry is None:
        e.entry = dict(id=pid, kind=e.drawing.get("kind", "animal"), family=e.drawing.get("family", "other"), habitat="none", label=e.drawing.get("subject", pid)); e.notes.append("no manifest entry: kind from the drawing, habitat none")
    for s_ in (P4 + f"testset/{pid}/source.png", P3 + f"scenes/{al}/source.png", P4 + f"scenes/{pid}/source.png"):
        if os.path.exists(s_): e.source = s_; break
    else: e.source = None
    return e

# ---------------------------------------------------------------- scene -> composition decisions
def support_kind(e, subj):
    lab_ = ((e.scene.get("support") or {}).get("label") or "none").lower(); hab = e.entry.get("habitat", "none")
    m = dict(ground="ground", grass="ground", soil="ground", snow="ground", sand="ground", field="ground", water="water", river="water", lake="water", pond="water",
             branch="branch", twig="branch", perch="branch", limb="branch", log="log", stump="log", trunk="log", rock="rock", stone="rock", boulder="rock")
    k = m.get(lab_)
    if k is None:
        pose = getattr(subj, "pose", "other")
        if pose == "flying": k = "none"
        elif hab in ("wetland", "river") and e.entry.get("family") in ("wader",): k = "water"
        elif pose == "perched": k = "branch"
        elif hab == "mountain": k = "rock"
        else: k = "ground"
        e.notes.append(f"support '{lab_}' unknown: rule from pose/habitat gives {k}")
    if k == "ground" and hab in ("wetland", "river") and e.entry.get("family") in ("wader",): k = "water"      # waders stand in their water
    if getattr(subj, "pose", "") == "flying": k = "none"
    return k

def head_rect_mm(sj, k, tl, front):
    if sj.head is None: return None
    x0, y0, x1, y1 = sj.head; a = (np.array([[x0, y0], [x1, y1]]) - [sj.x0, sj.y0]) * k + tl
    r = [a[0, 0], a[0, 1], a[1, 0], a[1, 1]]; ext = max(8.0, 0.25 * min(r[2] - r[0], r[3] - r[1]))
    e = [0, 0, 0, 0]
    if front > 0: e[2] = ext
    elif front < 0: e[0] = ext
    else: e[0] = e[2] = ext * 0.5
    return r, tuple(e)

# ---------------------------------------------------------------- ANIMAL
def sample_animal(rng, e, base=None):
    sj = e.subj; asp = sj.h_px / sj.w_px; front = sj.front or int(rng.choice([-1, 1]))
    size = rng.uniform(0.30, 0.46 * (1.3 if asp > 1.3 else 1.0)); long_mm = size * 300; k = long_mm / sj.long_px; w = sj.w_px * k; h = sj.h_px * k
    cx = float(np.clip(150 - front * rng.uniform(45, 100), 8 + w / 2, 292 - w / 2))
    if e.support != "none":
        yc = rng.uniform(0.76, 0.88) * 300 if e.support in ("ground", "water") else rng.uniform(0.62, 0.84) * 300; yc = max(yc, 8 + sj.contact_frac * h); yc = min(yc, 292 - (1 - sj.contact_frac) * h + 0 if e.support in ("ground", "water") else 300)
        ty = yc - sj.contact_frac * h
    else: ty = float(np.clip(rng.uniform(0.28, 0.52) * 300 - h / 2, 8, 292 - h))
    prm = dict(front=front, k=k, tl=(cx - w / 2, ty), size=size)
    prm.update(disc=None, nmist=int(rng.integers(0, 4)), sprig=bool(rng.random() < 0.65), far_ground=bool(rng.random() < 0.6), seed=int(rng.integers(1 << 30)))
    if e.disc_ok and rng.random() < 0.55:
        r = rng.uniform(22, 34); prm["disc"] = (rng.uniform(r + 8, 292 - r), rng.uniform(r + 8, 0.62 * 300), r, str(rng.choice(e.col["disc_options"])))
    return prm

def mutate(rng, e, prm, kind):
    p = dict(prm); r = rng.random()
    if r < 0.4: p["seed"] = int(rng.integers(1 << 30)); p["nmist"] = int(np.clip(p["nmist"] + rng.integers(-1, 2), 0, 3))
    elif r < 0.7 and kind != "landscape":
        if kind == "animal":
            sj = e.subj; k = p["k"] * rng.uniform(0.92, 1.08); k = float(np.clip(k, 0.26 * 300 / sj.long_px, 0.5 * 300 / sj.long_px)); w = sj.w_px * k
            dx = rng.uniform(-14, 14); x = float(np.clip(p["tl"][0] + dx + (p["k"] * sj.w_px - w) / 2, 8, 292 - w)); p["tl"] = (x, p["tl"][1] + (p["k"] * sj.h_px - sj.h_px * k) * (sj.contact_frac if e.support != "none" else 0.5)); p["k"] = k
        else:                       # plant: slide along the edge it enters from (the stem base stays on the frame edge)
            dv = rng.uniform(-12, 12); p["tl"] = (p["tl"][0] + dv, p["tl"][1]) if e.subj.edge == "bottom" else (p["tl"][0], p["tl"][1] + dv)
    else:
        if p["disc"] is not None and rng.random() < 0.8:
            cx, cy, rr, c = p["disc"]; p["disc"] = (float(np.clip(cx + rng.uniform(-25, 25), rr + 6, 294 - rr)), float(np.clip(cy + rng.uniform(-25, 25), rr + 6, 0.7 * 300)), rr, c)
        elif e.disc_ok:
            rr = rng.uniform(22, 34); p["disc"] = None if p["disc"] is not None else (rng.uniform(rr + 8, 292 - rr), rng.uniform(rr + 8, 0.62 * 300), rr, str(rng.choice(e.col["disc_options"])))
    return p

def draw_eye(P, sj, T, col, long_mm):
    if sj.eye is None: return
    ec = T(np.array([sj.eye]))[0]; er = float(np.clip(0.02 * long_mm, 2.4, 3.6))
    if L(col["main"]) < 38: P.poly(circle(*ec, er), col["accent2"], True, "subject"); P.poly(circle(*ec, er * 0.5), "ink", True, "subject")
    else: P.poly(circle(*ec, er * 0.9), "ink", True, "subject")

def draw_mist(P, e, rng, n, avoid_front=0):
    hab = e.hab; kinds = [mist_cloud] if hab.get("cloud") else [mist_lens, mist_cloud, mist_streak]
    for i in range(n):
        fn = kinds[int(rng.integers(len(kinds)))]; ln = rng.uniform(70, 190); x0 = rng.uniform(-12, 300 - ln + 12); y = rng.uniform(0.40, 0.93) * 300
        fn(P, e.col["mist"], x0, x0 + ln, y, rng.uniform(6, 10), rng)

def build_animal(P, e, prm):
    rng = np.random.default_rng(prm["seed"]); sj = e.subj; col = e.col; hab = e.hab; k = prm["k"]; tl = np.array(prm["tl"]); front = prm["front"]
    w = sj.w_px * k; h = sj.h_px * k; things = {"subject"}
    T = lambda p: (np.asarray(p, float) - [sj.x0, sj.y0]) * k + tl
    contact_y = tl[1] + sj.contact_frac * h; bbox = (tl[0], tl[1], tl[0] + w, tl[1] + h)
    ctx = dict(bbox=bbox, w=w, h=h, front=front, contact_y=contact_y - (1.5 if e.support != "none" else 0), col=col)
    P.track = True
    if prm["disc"] is not None:
        cx, cy, r, dc = prm["disc"]; disc(P, cx, cy, r, dc); things.add("disc")
    if hab.get("ridge"):
        for i in range(int(rng.integers(1, 3))): x0 = rng.uniform(-20, 140); mountain(P, x0, x0 + rng.uniform(110, 230), rng.uniform(0.55, 0.78) * 300, rng.uniform(28, 62), col["far"], rng)
        things.add("far")
    sk = e.support; gy_far = None
    if hab.get("trunk") and sk in ("ground", "rock", "none") and rng.random() < 0.6:
        trunk_edge(P, ctx, rng, col["trunk"], -front); things.add("far")
    nm = int(np.clip(prm["nmist"], hab["mist"][0], hab["mist"][1])); draw_mist(P, e, rng, nm)
    if nm: things.add("mist")
    if sk in ("branch", "log", "rock", "none") and (hab.get("grass") or hab.get("acacia")) and prm["far_ground"]:
        gy_far = float(rng.uniform(0.86, 0.93) * 300); ground_band(P, gy_far, col["ground"], rng); things.add("ground")
        if hab.get("acacia"):
            for i in range(int(rng.integers(1, 3))):
                x = rng.uniform(20, 280)
                if abs(x - (tl[0] + w / 2)) > w * 0.6: acacia(P, x, gy_far + 1, rng.uniform(15, 22), col["trunk"], col["leaf"], rng)
            things.add("far")
    if sk == "ground":
        xs, gy = ground_band(P, contact_y + 1.0, col["ground"] if not hab.get("snow") else col["mist"], rng, drift=bool(hab.get("snow"))); things.add("ground")
        if hab.get("grass") or hab.get("snow") or hab.get("plumes"):
            n = int(rng.integers(2, 5))
            for i in range(n):
                xc = float(rng.uniform(12, 288))
                if abs(xc - (tl[0] + w / 2)) < w / 2 + 12: continue
                hh = rng.uniform(16, 28); reed_group(P, col["leaf"], xc, float(np.interp(xc, xs, gy)) + 3, 3, hh * 0.8, hh * 1.2, 7, rng, lean=0.5, wmm=5.5, role="motif")
            things.add("grass")
        if hab.get("plumes"):
            plume_col = pick(["gold", "ochre", "umber"], [(col["paper"], 12), (prm["disc"][3] if prm["disc"] else col["paper"], 14), (col["main"], 14)])
            for i in range(int(rng.integers(2, 4))):
                xb = float(rng.uniform(20, 285))
                if abs(xb - (tl[0] + w / 2)) < w / 2 + 14: continue
                susuki(P, (xb, contact_y + 3), rng.uniform(-24, 24), rng.uniform(46, 80), plume_col, rng)
            things.add("grass")
    elif sk == "water":
        y0 = contact_y - 4; ys1 = 0.975 * 300; nb = int(np.clip((ys1 - y0) / 11, 3, 5))
        waves(P, y0, ys1, nb, 1.7, 95, rng, [col["water1"], col["water2"]]); things.add("water")
        if hab.get("reeds") and rng.random() < 0.9 * hab["reeds"] + 0.1:
            side = front                                                # reeds on the open side, low in the corner
            xc = (300 - rng.uniform(22, 70)) if side > 0 else rng.uniform(22, 70); hmx = rng.uniform(0.20, 0.40) * 300 * (0.7 if hab.get("reeds", 1) < 1 else 1)
            xr = xc + rng.uniform(-10, 10)
            reed_group(P, col["leaf"], xr, 303, int(rng.integers(4, 6)), hmx * 0.55, hmx, 0.08 * 300, rng, lean=0.6, wmm=8, role="motif")
            reed_group(P, col["leaf"], xr + side * rng.uniform(26, 44), 303, 3, hmx * 0.3, hmx * 0.55, 0.045 * 300, rng, lean=-0.4, wmm=7, role="motif"); things.add("reeds")
    elif sk in ("branch", "log", "rock"):
        sup = (perch_branch if sk == "branch" else perch_rock if sk == "rock" else (lambda P_, c_, r_: perch_log(P_, c_, r_, moss=any(s_.get("label") == "moss" for s_ in e.scene.get("setting", [])))))(P, ctx, rng)
        things.add("support")
        if hab.get("sprig") and prm["sprig"]:
            kind = hab["sprig"]
            if sk == "branch":
                c = sup["centre"]; j = int(rng.uniform(0.3, 0.85) * (len(c) - 1)); st = c[j] + np.array([0, sup["width"] * (1 - j / len(c)) * 0.4 + 1]); d = rng.choice([-1, 1]); L_ = min(rng.uniform(40, 75), 283 - st[1])
                stem = [tuple(st), (st[0] + d * 6, st[1] + L_ * 0.35), (st[0] + d * 14, st[1] + L_ * 0.7), (st[0] + d * 12, st[1] + L_)]
            else:
                x_s = rng.uniform(30, 270); d = rng.choice([-1, 1]); L_ = rng.uniform(60, 105)
                stem = [(x_s, -6), (x_s + d * 8, L_ * 0.35), (x_s + d * 18, L_ * 0.7), (x_s + d * 14, L_)]
            stem = [(float(np.clip(x_, 16, 284)), y_) for x_, y_ in stem]
            if kind == "leaf": leaf_sprig(P, stem, col["leaf"], rng, n_leaf=int(rng.integers(5, 8)))
            elif kind == "pine": pine_sprig(P, stem, col["leaf"], rng, n_tuft=3)
            else: blossom_sprig(P, stem, "rose", "gold", rng, n=3)
            things.add("sprig")
    # sprig for ground / water / none supports (enters from the top edge, away from the face)
    if sk in ("ground", "water", "none") and hab.get("sprig") and prm["sprig"]:
        x_s = rng.uniform(30, 270); d = rng.choice([-1, 1]); L_ = rng.uniform(55, 95); stem = [(x_s, -6), (x_s + d * 8, L_ * 0.35), (x_s + d * 18, L_ * 0.7), (x_s + d * 14, L_)]; kind = hab["sprig"]
        stem = [(float(np.clip(x_, 16, 284)), y_) for x_, y_ in stem]
        if kind == "leaf": leaf_sprig(P, stem, col["leaf"], rng, n_leaf=int(rng.integers(5, 8)))
        elif kind == "pine": pine_sprig(P, stem, col["leaf"], rng, n_tuft=3)
        else: blossom_sprig(P, stem, "rose", "gold", rng, n=3)
        things.add("sprig")
    # ---- the subject, last (it occludes everything behind it)
    P.poly(T(sj.sil), col["main"], True, "subject")
    closed, opened, drop = sj.interior(k, col)
    for A, tex, c, jar in sorted(closed, key=lambda x: -x[0]): P.poly(smooth(T(c["pts"]), 0.25, True), jar, True, "subject")
    for Lm, c in opened: P.line(smooth(T(c["pts"]), 0.4, False), role="subject")
    draw_eye(P, sj, T, col, max(w, h))
    hr = head_rect_mm(sj, k, tl, front); hm = None
    if hr: hm = rect_mask(P, hr[0], 4.0, hr[1])
    eye_mm = T(np.array([sj.eye]))[0] if sj.eye is not None else None
    info = dict(front=front if not sj.frontal else 0, head_mask=hm, support=(sk != "none"), things=things, main=col["main"], subject_pairs=True, eye_mm=eye_mm,
                interior=dict(closed=len(closed), open=len(opened), dropped=drop))
    return info

# ---------------------------------------------------------------- PLANT
def sample_plant(rng, e, base=None):
    sj = e.subj; size = rng.uniform(0.5, 0.85)
    for _ in range(8):
        k = size * 300 / sj.long_px; w = sj.w_px * k; h = sj.h_px * k
        u = float(rng.choice([rng.uniform(0.22, 0.4), rng.uniform(0.6, 0.78)])) * 300; bx, by = (sj.base - [sj.x0, sj.y0]) * k
        if sj.edge == "bottom": lo, hi = 8 + bx, 292 - (w - bx); u = float(np.clip(u, lo, hi)) if lo <= hi else 150; tl = (u - bx, 303 - by)
        elif sj.edge == "left": lo, hi = 8 + by, 292 - (h - by); u = float(np.clip(u, lo, hi)) if lo <= hi else 150; tl = (-3 - bx, u - by)
        else: lo, hi = 8 + by, 292 - (h - by); u = float(np.clip(u, lo, hi)) if lo <= hi else 150; tl = (303 - bx, u - by)
        if (lo <= hi) and (8 <= tl[1] or sj.edge == "bottom"): break
        size *= 0.9
    prm = dict(k=k, tl=tl, size=size, front=0)
    prm.update(disc=None, nmist=int(rng.integers(0, 3)), sprig=False, far_ground=False, seed=int(rng.integers(1 << 30)))
    if e.disc_ok and rng.random() < 0.6:
        r = rng.uniform(22, 36)
        if sj.head is not None and rng.random() < 0.6:
            hc = ((sj.head[:2] + sj.head[2:]) / 2 - [sj.x0, sj.y0]) * k + tl; cx, cy = hc[0] + rng.uniform(-0.9, 0.9) * r, hc[1] + rng.uniform(-1.0, 0.4) * r
        else: cx, cy = rng.uniform(r + 8, 292 - r), rng.uniform(r + 8, 0.6 * 300)
        prm["disc"] = (float(np.clip(cx, r + 4, 296 - r)), float(np.clip(cy, r + 4, 296 - r)), r, str(rng.choice(e.col["disc_options"])))
    return prm

def plant_jar(c, col):
    kd, fl = c["kind"], c["fill"]
    if fl == "accent": return col["accent2"]
    if fl == "dark": return "ink"
    if fl in ("light", "pale"): return col["pale"]
    if fl == "mid" and kd not in FLOWER_KINDS and kd not in LEAF_KINDS: return col["mid"]
    if kd in FLOWER_KINDS: return col["petal"]
    if kd in WOOD_KINDS: return col["wood"]
    if kd == "stem": return col["stem"]
    return col["leaf"]

def build_plant(P, e, prm):
    rng = np.random.default_rng(prm["seed"]); sj = e.subj; col = e.col; hab = e.hab; k = prm["k"]; tl = np.array(prm["tl"]); things = {"subject"}
    T = lambda p: (np.asarray(p, float) - [sj.x0, sj.y0]) * k + tl
    P.track = True
    if prm["disc"] is not None: cx, cy, r, dc = prm["disc"]; disc(P, cx, cy, r, dc); things.add("disc")
    nm = int(np.clip(prm["nmist"], hab["mist"][0], hab["mist"][1])); draw_mist(P, e, rng, nm)
    if nm: things.add("mist")
    kept = dropped = 0
    for c in sj.curves:
        pts = T(c["pts"])
        if c["closed"]:
            A = poly_area(pts); wd = 2 * A / max(poly_perim(pts), 1e-6)
            if A < 6 or wd < 1.8: dropped += 1; continue
            jar = plant_jar(c, col); P.poly(smooth(pts, 0.25, True), jar, True, "subject"); kept += 1
        else:
            if poly_perim(pts, False) < 14: dropped += 1; continue
            P.line(smooth(pts, 0.4, False), role="subject"); kept += 1
    hm = None
    if sj.head is not None:
        a = (np.array([sj.head[:2], sj.head[2:]]) - [sj.x0, sj.y0]) * k + tl; hm = rect_mask(P, [a[0, 0], a[0, 1], a[1, 0], a[1, 1]], 3.0)
    bleed = {"bottom": ("b",), "left": ("l",), "right": ("r",)}[sj.edge]
    return dict(front=0, head_mask=hm, head_disc_frac=0.3, support=False, things=things, main=col["petal"], subject_pairs=False, eye_mm=None, bleed=bleed, tension=(0.10, 0.40),
                interior=dict(kept=kept, dropped=dropped))

# ---------------------------------------------------------------- LANDSCAPE
def sample_land(rng, e, base=None):
    z = rng.uniform(1.0, 1.3); prm = dict(z=z, ox=rng.uniform(0, 1), oy=rng.uniform(0.3, 1), front=0, size=z, k=1.0, tl=(0, 0))
    prm.update(disc=None, nmist=int(rng.integers(1, 3)), sprig=False, far_ground=False, seed=int(rng.integers(1 << 30)))
    if rng.random() < 0.6:
        r = rng.uniform(20, 30); prm["disc"] = (rng.uniform(r + 12, 288 - r), rng.uniform(r + 10, 0.4 * 300), r, str(rng.choice(e.col["disc_options"])))
    return prm

def build_land(P, e, prm):
    rng = np.random.default_rng(prm["seed"]); sj = e.subj; col = e.col; things = {"far"}
    s = prm["z"] * 300 / min(sj.w_px, sj.h_px); offx = prm["ox"] * max(0, sj.w_px * s - 300); offy = prm["oy"] * max(0, sj.h_px * s - 300)
    T = lambda p: (np.asarray(p, float) - [sj.x0, sj.y0]) * s - [offx, offy]
    P.track = True
    if prm["disc"] is not None: cx, cy, r, dc = prm["disc"]; disc(P, cx, cy, r, dc); things.add("disc")
    order = [c for c in sj.layers if c["fill"] != "sky"]; mist_done = False; nm = prm["nmist"]
    for i, c in enumerate(order):
        pts = np.clip(T(c["pts"]), -12, 312); jar = col.get(c["fill"] or "middle", col["middle"])
        P.poly(smooth(pts, 0.5, True), jar, True, "ground" if c["fill"] in ("near", "water") else "motif")
        if not mist_done and (c["fill"] == "far" or i == 0) and nm:
            draw_mist(P, e, rng, nm); things.add("mist"); mist_done = True
    for c in sj.accents:
        kd = c["kind"]; pts = T(c["pts"])
        if kd in ("sun", "moon", "disc", "light"): continue                    # replaced by the style's own disc rule
        if not c["closed"]:
            if poly_perim(pts, False) >= 14: P.line(smooth(pts, 0.4, False), role="motif")
            continue
        A = poly_area(pts)
        if A < 8 or 2 * A / max(poly_perim(pts), 1e-6) < 1.8: continue
        jar = col["wood"] if kd in WOOD_KINDS else (col["near"] if kd in LEAF_KINDS or kd == "tree" else ("white" if kd in ("waterfall", "ribbon") else col["accent2"]))
        P.poly(smooth(pts, 0.4, True), jar, True, "motif"); things.add("sprig")
    return dict(front=0, head_mask=None, support=False, things=things, main=col["near"], subject_pairs=False, eye_mm=None, tension=(0, 1), need_subject=False, interior=dict(layers=len(order)))

BUILD = dict(animal=(sample_animal, build_animal), plant=(sample_plant, build_plant), landscape=(sample_land, build_land))

# ---------------------------------------------------------------- search
def run_candidate(e, prm, kind):
    P = Plate(S=750, lw_mm=0.8); info = BUILD[kind][1](P, e, prm); info.setdefault("bleed", ())
    pen, det = evaluate(P, e, info); return pen, det, info

def search(e, kind, n_rand=110, n_mut=90, budget=14.0):
    t0 = time.time(); rng = np.random.default_rng(e.seed); samp = BUILD[kind][0]; best = None; tried = []; fails = 0
    def consider(prm, tag):
        nonlocal best, fails
        try: pen, det, info = run_candidate(e, prm, kind)
        except Exception as ex: fails += 1; e.errs = getattr(e, "errs", []) + [repr(ex)]; return
        tried.append(round(pen, 1))
        if best is None or pen < best[0]: best = (pen, prm, det, info, tag)
    for i in range(n_rand):
        consider(samp(rng, e), "random")
        if time.time() - t0 > budget * 0.6: break
    if best is None: raise RuntimeError("no candidate could be built: " + "; ".join(getattr(e, "errs", [])[:2]))
    for j in range(n_mut):
        consider(mutate(rng, e, best[1], kind), "mutation")
        if time.time() - t0 > budget: break
    e.search_log = dict(candidates=len(tried), failed_builds=fails, best_penalty=round(best[0], 2), median_penalty=round(float(np.median(tried)), 1), worst_penalty=round(max(tried), 1), seconds=round(time.time() - t0, 1), found_by=best[4])
    return best

# ---------------------------------------------------------------- harness and renderer
def harness(P, e, outdir, source):
    tag = "plate"; os.makedirs(outdir + "work", exist_ok=True); work = outdir + "work/"
    P.save_ink(outdir + tag + "_ink.png")
    subprocess.run(f"npx tsx run.mjs --ink {outdir}{tag}_ink.png --size 300x300 --level 1.5 --name {tag} --out {work}h", shell=True, cwd=G + "render", check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    lay = P.layers(work + "layers"); json.dump({"layers": lay}, open(work + "plan_in.json", "w"))
    if source is None:
        source = work + "blank.png"; cv2.imwrite(source, np.full((64, 64, 3), (210, 230, 239), np.uint8))
    subprocess.run([VPY, "-I", G + "render/render_cloisonne.py", "--harness", work + "h/" + tag, "--source", source, "--out", outdir + tag, "--mode", "palette", "--palette", "japanese",
                    "--overrides", work + "plan_in.json", "--px", "1600"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    h = json.load(open(work + "h/" + tag + ".json")); wj = json.load(open(work + "h/" + tag + "_wires.json")); pl = json.load(open(outdir + tag + "_plan.json"))
    st = dict(cells=h["cells"], wires=len(wj["wires"]), harness_wire_m=round(h["total_wire_length_mm"] / 1000, 2), smallest_cell_mm2=h["smallest_cell_mm2"], median_cell_mm2=h["median_cell_mm2"],
              cells_under_6mm2=sum(1 for c in wj["cells"] if c["area_mm2"] < 6), cells_under_3mm2=h["cells_under_3mm2"], short_pieces_under_10mm=sum(1 for w in wj["wires"] if w["length_mm"] < 10),
              free_walls=sum(1 for w in wj["walls"] if w.get("free")), jars=len(P.pal), palette=P.pal)
    shutil.rmtree(work + "layers", ignore_errors=True)
    for f in ("plan_in.json",): 
        if os.path.exists(work + f): os.remove(work + f)
    return st

# ---------------------------------------------------------------- main
def write_fail(outdir, pid, reason, extra=None):
    os.makedirs(outdir, exist_ok=True); d = dict(id=pid, style="japanese", status="pipeline_failed", reason=reason, failure_tag="pipeline_failed"); d.update(extra or {})
    json.dump(d, open(outdir + "plate.json", "w"), indent=1); return d

def make_plate(pid, fixture=None, harness_on=True):
    t0 = time.time(); outdir = (OUTROOT + pid + "/") if not fixture else HERE + "fixtures_out/" + fixture + "/"
    try:
        e = load_inputs(pid, fixture); outdir = e.outdir; os.makedirs(outdir, exist_ok=True)
        kind = e.entry.get("kind", e.drawing.get("kind", "animal")); e.kind = kind; e.seed = stable_seed(pid)
        if kind not in BUILD: raise Unusable(f"unknown kind '{kind}'")
        if os.path.exists(outdir + "plate.json"): os.remove(outdir + "plate.json")
        e.subj = dict(animal=Animal, plant=Plant, landscape=Landscape)[kind](e.drawing, e.scene, e.meta)
        hab_name = e.entry.get("habitat", "none"); e.hab = HAB.get(hab_name, HAB["none"]); light = (e.scene.get("light") or {}).get("kind", "none")
        e.disc_ok = bool(e.hab["disc"] or light in ("sun", "glow", "moon")); e.disc_reason = ("scene light: " + light) if light in ("sun", "glow", "moon") else ("habitat " + hab_name if e.hab["disc"] else "none")
        if kind == "animal": e.support = support_kind(e, e.subj); e.col = plan_animal(e.scene, e.subj, e.support, e.disc_ok)
        elif kind == "plant": e.support = "none"; e.col = plan_plant(e.scene, e.subj)
        else: e.support = "none"; e.col = plan_landscape(e.scene)
        best = search(e, kind); pen, prm, det, info, tag = best
        # final build at full resolution with the winning parameters (same seed -> same geometry)
        P = Plate(S=3000, lw_mm=0.8); info = BUILD[kind][1](P, e, prm); P.track = False
        stats = harness(P, e, outdir, e.source) if harness_on else {}
        j = dict(id=pid, style="japanese", status="ok", kind=kind, family=e.entry.get("family"), habitat=hab_name, label=e.entry.get("label"), subject_quality=e.meta.get("quality"),
                 input_fallback=e.fallback, notes=e.notes, runtime_s=round(time.time() - t0, 1), search=e.search_log, penalty=round(pen, 2),
                 scores=det, checks_passed={k_: v for k_, v in det.items() if k_.endswith("_ok")},
                 params={k_: (list(map(lambda x: round(float(x), 2) if not isinstance(x, str) else x, v)) if isinstance(v, tuple) else (round(v, 3) if isinstance(v, float) else v)) for k_, v in prm.items()},
                 decisions=dict(support=e.support, disc_allowed=e.disc_ok, disc_reason=e.disc_reason, disc_used=prm["disc"] is not None, front=prm.get("front"), flip="never (anchor chosen by gaze)",
                                interior=info.get("interior"), things=sorted(info["things"]), colours={k_: v for k_, v in e.col.items() if isinstance(v, (str, bool))}, disc_options=e.col.get("disc_options")),
                 harness=stats)
        json.dump(j, open(outdir + "plate.json", "w"), indent=1, default=str)
        return j
    except Exception as ex:
        tb = traceback.format_exc().strip().splitlines()[-3:]
        return write_fail(outdir, pid if not fixture else fixture, f"{type(ex).__name__}: {ex}", dict(trace=tb, runtime_s=round(time.time() - t0, 1)))

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("id"); ap.add_argument("--fixture"); ap.add_argument("--force", action="store_true"); ap.add_argument("--no-harness", action="store_true"); a = ap.parse_args()
    od = (OUTROOT + a.id + "/") if not a.fixture else HERE + "fixtures_out/" + a.fixture + "/"
    if not a.force and os.path.exists(od + "plate.json"):
        try:
            if json.load(open(od + "plate.json")).get("status") == "ok": print(a.id, "skip (finished)"); sys.exit(0)
        except Exception: pass
    r = make_plate(a.id, a.fixture, not a.no_harness)
    print(a.id, r["status"], r.get("runtime_s"), r.get("penalty", r.get("reason")), json.dumps(r.get("harness", {}) and {k: v for k, v in r["harness"].items() if k != "palette"}))
