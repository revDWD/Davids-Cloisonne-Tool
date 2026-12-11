"""Colour by role: scene palette -> the style's jars, with computed L* contrast constraints (all thresholds assumed)."""
import math, numpy as np
from jplib import *

SUBJ = ["persimmon", "vermilion", "tawny", "umber", "brown", "ink", "ash", "ochre", "indigo", "moss", "sage", "white", "sea", "plum", "rose", "gold", "lav"]
MIN_FIELD = 25.0      # subject vs adjacent field, L* points (grammar 0.2)
MIN_NEIGH = 10.0      # any two neighbouring cells
MIN_PAPER = 12.0      # an added band vs the paper

def pick(cands, vs):
    best = None
    for c in cands:
        m = min([abs(L(c) - L(o)) - need for o, need in vs] or [99.0])
        if m >= 0: return c
        if best is None or m > best[0]: best = (m, c)
    return best[1]
def by_dist(hexc, names): return sorted(names, key=lambda n: float(np.linalg.norm(jar_lab(n) - lab(hexc))))
def hue_deg(hexc): l = lab(hexc); return math.degrees(math.atan2(l[2], l[1])) % 360, math.hypot(l[1], l[2])

class Cols(dict):
    def fill_for(s, fill, kind):
        if fill in ("dark",): return s["dark"]
        if fill in ("mid",): return s["mid"]
        if fill in ("pale", "light"): return s["pale"]
        if fill == "eye": return "ink"
        if fill == "accent": return s["accent2"]
        if fill is None or fill == "":
            if kind in ("nose", "ear_dark", "pupil"): return s["dark"]
            if kind in ("ruff", "chest", "blaze"): return s["pale"]
            return s["mid"]
        return s["mid"]

def sky_hex(scene):
    for p in (scene or {}).get("palette", []):
        if p.get("role") == "sky": return p["hex"]
    for s in (scene or {}).get("setting", []):
        if s.get("label") == "sky": return s.get("colour")
    return None
def ground_hex(scene, support_kind=None):
    for p in (scene or {}).get("palette", []):
        if p.get("role") == "ground": return p["hex"]
    if support_kind in ("ground", "water"):
        for p in (scene or {}).get("palette", []):
            if p.get("role") == "support": return p["hex"]
    for s in (scene or {}).get("setting", []):
        if s.get("label") in ("ground", "grass", "vegetation"): return s.get("colour")
    return None

def plan_common(scene, main_jar, support_jar, paper, support_kind=None):
    """roles shared by every kind: mist, water, ground, leaf, far, trunk. Constraints use the paper and the subject's main jar."""
    sk = sky_hex(scene); mist_c = ["sea", "lav", "sage"]
    if sk:
        h, c = hue_deg(sk)
        if c >= 6:
            if 250 <= h <= 350 or h < 25: mist_c = ["lav", "sea", "sage"]         # warm or violet sky: dusk lavender
            elif 120 <= h < 250: mist_c = ["sea", "lav", "sage"]
            else: mist_c = ["sage", "sea", "lav"]
    mist = pick(mist_c, [(paper, MIN_PAPER)])
    gh = ground_hex(scene, support_kind); gc = ["sage", "gold", "sea", "ash", "umber"]
    if gh:
        h, c = hue_deg(gh)
        gc = ["sage", "moss", "gold", "ash"] if (c >= 10 and 60 <= h <= 160) else (["gold", "sage", "umber", "ash"] if c >= 10 else ["sage", "ash", "gold", "umber"])
    ground = pick(gc, [(paper, MIN_PAPER)] + ([(main_jar, 15)] if support_kind in ("ground", "water") else []))
    w1 = pick(["sea", "lav", "indigo", "ash"], [(paper, MIN_PAPER), (main_jar, 15)])
    w2 = pick(["indigo", "ash", "paleg", "lav", "sea"], [(w1, MIN_NEIGH + 6)])
    return dict(paper=paper, mist=mist, ground=ground, water1=w1, water2=w2, leaf=pick(["moss", "sage"], [(paper, MIN_PAPER)]),
                far=pick(["lav", "sea", "sage", "ash"], [(paper, MIN_PAPER)]), trunk=pick(["brown", "ink", "umber"], [(paper, 40)]))

def plan_animal(scene, subj, support_kind, light_ok):
    sj = (scene or {}).get("subject", {}); pal = [p for p in (scene or {}).get("palette", []) if p.get("role") == "subject"]
    if pal:                                   # the most chromatic of the substantial subject colours (the species colour), not the muddy mean
        amax = max(p.get("area_frac", 0.0) for p in pal); big = [p for p in pal if p.get("area_frac", 0.0) >= 0.2 * amax] or pal
        mean_hex = max(big, key=lambda p: chroma(p["hex"]) + 0.5 * float(lab(p["hex"])[0]))["hex"]
        if chroma(mean_hex) < 12: mean_hex = sj.get("colours", {}).get("main") or max(big, key=lambda p: p.get("area_frac", 0.0))["hex"]       # achromatic subject: the scene's main (darkest body) tone
    else: mean_hex = sj.get("colours", {}).get("main", "#8a5a2b")
    paper = "ground"
    cand = by_dist(mean_hex, SUBJ)
    if chroma(mean_hex) >= 25:                # push toward the most saturated of the three nearest jars (grammar 2.6)
        top = cand[:3]; best = max(top, key=lambda n: chroma(C[n])); cand = [best] + [c for c in cand if c != best]
    # support: wood or stone are dark; water/ground are chosen by plan_common
    sup = pick(by_dist((sj.get("colours") or {}).get("secondary", "#3a2b24"), ["brown", "ink", "umber", "ash"]), [(paper, 40)]) if support_kind in ("branch", "log", "rock") else None
    main = pick(cand[:8], [(paper, MIN_FIELD)] + ([(sup, MIN_FIELD - 3)] if sup else []))
    dark_field = False
    if L(main) > 74:
        dark_field = True; paper = "indigo"; main = pick([c for c in cand if L(c) > 60] or cand, [(paper, MIN_FIELD)])
    if sup is None and support_kind in ("branch", "log", "rock"): sup = "brown"
    col = Cols(plan_common(scene, main, sup, paper, support_kind)); col.update(paper=paper, main=main, support=sup or col["trunk"], endgrain="gold")
    col["dark"] = "ink" if L(main) > 40 else "ash"
    col["mid"] = pick(by_dist(sj.get("colours", {}).get("secondary", "#3a2b24"), ["brown", "umber", "tawny", "ochre", "ash", "ink", "indigo"]), [(main, 14)])
    col["pale"] = pick(["white", "paleg", "gold"], [(main, 14)]) if not dark_field else "white"
    col["accent2"] = "gold" if L(main) < 40 else "ink"
    sat = chroma(C[main]) >= 50
    col["disc_options"] = (["gold"] if sat else ["persimmon", "vermilion", "gold"]) if not dark_field else ["gold", "white", "paleg"]
    col["disc_options"] = [d for d in col["disc_options"] if abs(L(d) - L(paper)) >= 8]
    col["subject_saturated"] = bool(sat); col["dark_field"] = dark_field
    return col

def flower_jar(scene, paper="ground"):
    pal = [p for p in (scene or {}).get("palette", [])]; best = None
    for p in pal:
        h, c = hue_deg(p["hex"])
        if 70 <= h <= 190 and c > 8: continue                                # skip foliage greens
        if best is None or c > best[0]: best = (c, p["hex"])
    base = by_dist(best[1], ["persimmon", "vermilion", "rose", "lav", "plum", "gold", "ochre", "sea", "white"]) if best else ["persimmon", "rose", "lav", "plum"]
    return pick(base, [(paper, MIN_PAPER + 4)])

def plan_plant(scene, subj):
    paper = "ground"; col = Cols(plan_common(scene, "moss", "brown", paper)); fl = flower_jar(scene, paper)
    col.update(paper=paper, main="moss", support="brown", petal=fl, flower=fl, stem="moss", wood=pick(["brown", "umber", "ink"], [(paper, 40)]), leaf="moss")
    col["dark"] = "ink"; col["mid"] = pick(["brown", "umber", "plum", "ochre"], [(fl, 14)]); col["pale"] = pick(["white", "paleg", "gold"], [(fl, 14)]); col["accent2"] = pick(["gold", "ochre", "ink"], [(fl, 18)])
    col["disc_options"] = [d for d in (["gold"] if chroma(C[fl]) >= 45 else ["persimmon", "vermilion", "gold"]) if abs(L(d) - L(paper)) >= 8 and abs(L(d) - L(fl)) >= 14] or ["gold"]
    col.fill_for = lambda fill, kind: col["mid"]
    col["subject_saturated"] = chroma(C[fl]) >= 50; col["dark_field"] = False
    return col

def plan_landscape(scene):
    paper = "ground"; col = Cols(plan_common(scene, "moss", "brown", paper))
    col["far"] = pick(["lav", "sea", "sage"], [(paper, MIN_PAPER)])
    col["middle"] = pick(["moss", "ash", "umber", "indigo"], [(col["far"], 12), (paper, 20)])
    col["near"] = pick(["brown", "indigo", "ink", "umber"], [(col["middle"], 14)])
    if L(col["near"]) >= L(col["middle"]): col["near"] = pick(["brown", "indigo", "ink"], [(col["middle"], 14)])
    col["water"] = pick(["sea", "indigo", "lav"], [(paper, MIN_PAPER)])
    col["mist"] = pick(["paleg", "sea", "sage", "lav"], [(col["far"], 10), (paper, 4)])
    col["accent_main"] = "vermilion"
    col["disc_options"] = ["vermilion", "persimmon", "gold"]; col["subject_saturated"] = False; col["dark_field"] = False; col["main"] = col["near"]
    col.update(paper=paper, support="brown", wood="brown", petal="persimmon", mid="umber", dark="ink", pale="white", accent2="gold")
    return col
