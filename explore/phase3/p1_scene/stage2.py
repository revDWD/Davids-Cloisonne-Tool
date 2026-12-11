import sys, os, json, time
sys.path.insert(0, "/tmp/claude-0/s/847422254891/scratchpad/dct/phase3/p1_scene")
import numpy as np, cv2
from scipy import ndimage as ndi
import models as M
from scene import hexc, bbox, save_mask, clean, kmeans_cols, sat, PREDATOR, PREY

RULES = [
 "subject: score 1.0, always. head 0.95 and eye 0.97, always (the gaze is where every line goes).",
 "subject features (ear, tail, leg, paw, muzzle/beak): 0.5 + 0.4*sqrt(area share of the subject), capped at 0.9; always when the feature box is >= 5% of the subject box, else style.",
 "subject texture (spots, stripes): never an element: keep=drop, score 0.3. The size statistics are there so a style can choose a reduced, size-ranked set.",
 "support: in contact with the subject -> 0.8 (+0.1 if >= 8% of the picture), always. No contact -> 0.3, style.",
 "secondary group: 0.35 + 0.25*(prey or companion of the subject) + 0.15*min(1,count/4) + 0.1*(subject faces it). Prey/companion with count >= 3 -> always (a rhythm is part of the story), else style.",
 "setting layer: 0.12 + 0.35*sqrt(min(area,0.4)/0.4) + 0.2*colour contrast with the subject's main colour + 0.1 if touching the subject's box (framing) + role bonus (field/moss +0.1, backdrop 0). >= 0.3 style, < 0.3 drop. A sky or backdrop over 15% of the picture is always (it sets the palette).",
 "horizon 0.45 style; light 0.4 style (mood is carried by colour alone).",
]

def contain(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    return ix*iy / max(1, min((a[2]-a[0])*(a[3]-a[1]), (b[2]-b[0])*(b[3]-b[1])))
def dist_lab(a, b): return float(np.linalg.norm(np.array(a, float) - np.array(b, float)))
def rgb2lab1(c): return cv2.cvtColor(np.uint8([[c]]), cv2.COLOR_RGB2LAB)[0, 0].astype(float)

def pca_axis(m):
    ys, xs = np.nonzero(m); P = np.stack([xs, ys], 1).astype(float); c = P.mean(0)
    w, v = np.linalg.eigh(np.cov((P - c).T)); d = v[:, 1]
    ang = np.degrees(np.arctan2(-d[1], d[0])); ang = (ang + 90) % 180 - 90
    return c, ang, float(np.sqrt(w[1] / max(w[0], 1e-9)))

def texture(R, subm, hullframe=None):
    gray = R["gray"].astype(np.float32); A = subm.sum(); s = np.sqrt(A)
    loc = gray - cv2.GaussianBlur(gray, (0, 0), max(3, 0.04*s))
    inner = cv2.erode(subm.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    sd = loc[inner].std()
    dark = (loc < -max(28, 0.55*sd)) & inner
    dark = cv2.morphologyEx(dark.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(dark, connectivity=8)
    lo, hi = (0.012*s)**2, (0.25*s)**2
    idx = [i for i in range(1, n) if lo <= st[i, 4] <= hi]
    if not idx: return "none", np.zeros_like(subm), 0, [0, 0, 0], 0
    areas = np.array([st[i, 4] for i in idx]); asp = np.array([max(st[i, 2], st[i, 3]) / max(1, min(st[i, 2], st[i, 3])) for i in idx])
    cov = areas.sum() / A; mask = np.isin(lab, idx)
    d = 2*np.sqrt(areas/np.pi)
    if len(idx) >= 15 and 0.03 < cov < 0.5 and np.median(asp) < 2.6: kind = "spots"
    elif len(idx) >= 15 and np.median(asp) >= 3: kind = "stripes"
    else: kind = "none"
    return kind, mask, len(idx), [round(float(d.min()), 1), round(float(np.median(d)), 1), round(float(d.max()), 1)], round(float(cov), 3)

def finish(R, sid):
    T = time.time()
    W, H, rgb, lab, gray, od, im = R["W"], R["H"], R["rgb"], R["lab"], R["gray"], R["od"], R["im"]
    sub, subm, supm, parts = R["sub"], R["subm"], R["supm"], R["parts"]
    TS = {}
    def lap(name, t0): TS[name] = round(time.time() - t0, 2)
    is_bird = sub["label"] == "bird"
    # ---- subject geometry
    t0 = time.time()
    c, axis_deg, elong = pca_axis(subm); sb = bbox(subm)
    head = max([p for p in parts if p["label"] == "head" and (p["box"][0] < sb[2] and p["box"][2] > sb[0])], key=lambda p: p["score"], default=None)
    notes = list(R["notes"])
    if head:
        hb = [max(sb[0], head["box"][0]), max(sb[1], head["box"][1]), min(sb[2], head["box"][2]), min(sb[3], head["box"][3])]
        hc = [(hb[0]+hb[2])/2, (hb[1]+hb[3])/2]
    else:
        notes.append("head: no detection; fallback = extremity of the body axis")
        ys, xs = np.nonzero(subm); P = np.stack([xs, ys], 1); d = np.array([np.cos(np.radians(axis_deg)), -np.sin(np.radians(axis_deg))])
        proj = (P - c) @ d; far = P[proj.argmax()] if abs(proj.max()) > abs(proj.min()) else P[proj.argmin()]
        r = 0.12*np.sqrt(subm.sum()); hb = [int(far[0]-r), int(far[1]-r), int(far[0]+r), int(far[1]+r)]; hc = [float(far[0]), float(far[1])]
    eyes = [p for p in parts if p["label"] == "eye" and hb[0]-20 < (p["box"][0]+p["box"][2])/2 < hb[2]+20 and hb[1]-20 < (p["box"][1]+p["box"][3])/2 < hb[3]+20 and (p["box"][2]-p["box"][0]) < 0.6*(hb[2]-hb[0])]
    eyes = [e for e in eyes if subm[int((e["box"][1]+e["box"][3])/2), int((e["box"][0]+e["box"][2])/2)]]
    eyes.sort(key=lambda p: -p["score"])
    eye = eye2 = None
    if eyes:
        e = eyes[0]; eye = [(e["box"][0]+e["box"][2])/2, (e["box"][1]+e["box"][3])/2]
        for e2 in eyes[1:]:
            q = [(e2["box"][0]+e2["box"][2])/2, (e2["box"][1]+e2["box"][3])/2]
            if np.hypot(q[0]-eye[0], q[1]-eye[1]) > 0.2*(hb[2]-hb[0]): eye2 = q; break
    else:
        notes.append("eye: no detection; fallback = darkest blob in the head box")
        g = cv2.GaussianBlur(gray, (0, 0), 2).astype(float); g[~subm] = 999
        sub_g = g[hb[1]:hb[3], hb[0]:hb[2]]; yy, xx = np.unravel_index(sub_g.argmin(), sub_g.shape); eye = [float(xx+hb[0]), float(yy+hb[1])]
    facing = "left" if hc[0] < c[0] else "right"
    hv = np.array([hc[0]-c[0], (hc[1]-c[1])*0.3]); hs = max(1.0, hb[2]-hb[0])
    ev = (np.array(eye) - np.array(hc)) / hs * 0.5
    gz = hv/np.linalg.norm(hv) + ev; gz = gz/np.linalg.norm(gz)
    legs = []
    for p in sorted([p for p in parts if p["label"] == "leg" and p["score"] >= 0.25], key=lambda p: -p["score"]):
        if not any(contain(q["box"], p["box"]) > .6 or M.iou(q["box"], p["box"]) > .4 for q in legs): legs.append(p)
    # ---- features
    feats = []
    names = {"ear", "tail", "leg", "paw"} | ({"beak", "wing"} if is_bird else set())
    kept = []
    for p in sorted(parts, key=lambda p: -p["score"]):
        if p["label"] not in names or p["score"] < 0.25: continue
        b = [int(v) for v in p["box"]]; bm = subm[b[1]:b[3], b[0]:b[2]]
        if bm.size == 0 or bm.mean() < 0.2: continue
        if any(k["label"] == p["label"] and (M.iou(k["box"], p["box"]) > .4 or contain(k["box"], p["box"]) > .7) for k in kept): continue
        # a "tail" box that is the whole body is not a tail
        if (b[2]-b[0])*(b[3]-b[1]) > 0.7*(sb[2]-sb[0])*(sb[3]-sb[1]): continue
        kept.append(p)
        ys, xs = np.nonzero(bm); feats.append(dict(name=p["label"] if is_bird or p["label"] != "beak" else "muzzle", box=b, mask_or_point=[round(float(xs.mean())+b[0]), round(float(ys.mean())+b[1])],
                   why="Grounding DINO part box, score %.2f; subject coverage %.0f%%; point = centroid of mask inside the box" % (p["score"], 100*bm.mean()), _area=int(bm.sum())))
    if not is_bird:
        mz = [p for p in parts if p["label"] == "beak" and p["score"] >= 0.25 and bbox(subm) and hb[0]-30 < (p["box"][0]+p["box"][2])/2 < hb[2]+30]
        if mz and not any(f["name"] == "muzzle" for f in feats):
            p = max(mz, key=lambda p: p["score"]); b = [int(v) for v in p["box"]]; feats.append(dict(name="muzzle", box=b, mask_or_point=[(b[0]+b[2])//2, (b[1]+b[3])//2], why="DINO 'beak' box used as muzzle, score %.2f" % p["score"], _area=(b[2]-b[0])*(b[3]-b[1])))
    # ---- pose
    wh = (sb[2]-sb[0])/(sb[3]-sb[1])
    if is_bird:
        pose = "standing" if (len(legs) >= 1 and wh < 1.6 and R["suplab"] in ("water", "ground", "none")) else ("perched" if R["suplab"] in ("branch", "rock", "log") else "other")
    else:
        if elong > 1.5 and abs(axis_deg) < 40 and len(legs) <= 1: pose = "lying"
        elif len(legs) >= 2: pose = "standing"
        else: pose = "sitting"
    lap("subject_geometry", t0)
    # texture
    t0 = time.time(); tk, tmask, tn, tsz, tcov = texture(R, subm); lap("texture", t0)
    save_mask(od + "subject.png", subm); save_mask(od + "subject_texture.png", tmask)
    # colours
    cols = kmeans_cols(rgb, subm, k=5)
    main = cols[0][0]; secd = next((c_ for c_, f in cols[1:] if dist_lab(rgb2lab1(c_), rgb2lab1(main)) > 25), cols[1][0] if len(cols) > 1 else main)
    accent = max([c_ for c_, f in cols[1:]] + [main], key=lambda c_: sat(c_) * dist_lab(rgb2lab1(c_), rgb2lab1(main)) / 50)
    ex, ey = int(eye[0]), int(eye[1]); eyec = rgb[max(0, ey-3):ey+4, max(0, ex-3):ex+4].reshape(-1, 3).mean(0)
    lc = {}
    for mm in sub.get("members", []): lc[mm["label"]] = max(lc.get(mm["label"], 0), round(mm["score"], 2))
    subject = dict(label=sub["label"], label_candidates=lc, label_note="Grounding DINO tiny noun; unreliable between similar animals (see notes)", mask="subject.png", box=sb,
                   head=dict(box=[int(v) for v in hb], center=[round(hc[0]), round(hc[1])]) , eye=[round(eye[0]), round(eye[1])], eye2=([round(eye2[0]), round(eye2[1])] if eye2 else None),
                   facing=facing, gaze=[round(float(gz[0]), 2), round(float(gz[1]), 2)], axis_deg=round(float(axis_deg), 1), axis_elongation=round(elong, 2), pose=pose,
                   features=[{k: v for k, v in f.items() if k != "_area"} for f in feats],
                   texture=dict(kind=tk, mask="subject_texture.png", count=tn, size_px=tsz, coverage=tcov),
                   colours=dict(main=hexc(main), secondary=hexc(secd), accent=hexc(accent), eye=hexc(eyec)), area_frac=round(float(subm.mean()), 4))
    # ---- support
    t0 = time.time(); depth = M.depth(im); cv2.imwrite(od + "depth.png", (depth*255).astype(np.uint8)); lap("depth_model", t0)
    if supm is not None:
        rg = ndi.binary_dilation(subm, iterations=8) & supm
        if rg.sum() > 50:
            dref = np.median(depth[rg]); keep = depth > dref - 0.25
            supm2 = clean(supm & keep, close=3)
            if supm2.sum() > 0.5*supm.sum(): notes.append("support trimmed to the depth of its contact (%.0f%% removed)" % (100*(1-supm2.sum()/supm.sum()))); supm = supm2; R["supm"] = supm
    t0 = time.time(); support = dict(label="none", mask=None, axis=[], contact=None)
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(np.float32); hdeg = hsv[..., 0]*2
    mossm = None
    if supm is not None and R["suplab"] in ("branch", "log", "rock"):
        g_ = supm & (hdeg > 60) & (hdeg < 175) & (hsv[..., 1] > 110) & (hsv[..., 2] > 110)
        g_ = cv2.morphologyEx(g_.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); g_ = cv2.morphologyEx(g_, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)).astype(bool) & supm
        if g_.mean() > 0.01 and g_.sum() > 0.05*supm.sum(): mossm = clean(g_, close=2, minfrac=0.01); supm = supm & ~mossm; R["supm"] = supm; notes.append("moss carved out of the support mask into its own setting layer")
    if supm is not None and supm.sum() > 0:
        save_mask(od + "support.png", supm); xs0 = np.nonzero(supm.any(0))[0]; ax = []
        for x in range(xs0.min(), xs0.max(), max(1, (xs0.max()-xs0.min())//200)):
            col = np.nonzero(supm[:, x])[0]
            if len(col) > 6: ax.append((x, float(np.median(col))))
        if len(ax) > 5:
            ax = np.array(ax); ys_s = ndi.uniform_filter1d(ax[:, 1], max(3, len(ax)//15)); idx = np.linspace(0, len(ax)-1, 14).astype(int); ax = [[int(ax[i, 0]), int(ys_s[i])] for i in idx]
        ring = ndi.binary_dilation(subm, iterations=8) & supm; cy_, cx_ = np.nonzero(ring)
        contact = [int(cx_.mean()), int(cy_.mean())] if len(cx_) else None
        support = dict(label=R["suplab"], mask="support.png", axis=ax if isinstance(ax, list) else [], contact=contact, area_frac=round(float(supm.mean()), 4), contact_px=int(ring.sum()), detector=R["supinfo"])
    lap("support_axis", t0)
    # ---- secondary
    secd_ = []
    for i, s in enumerate(R["sec"]):
        save_mask(od + "secondary_%d.png" % i, s["mask"]); ys, xs = np.nonzero(s["mask"]); cen = np.array([xs.mean(), ys.mean()])
        v = cen - np.array(hc); faces = float(np.dot(v/np.linalg.norm(v), gz))
        rel = "prey" if (sub["label"] in PREDATOR and s["label"] in PREY) else ("companion" if s["label"] == sub["label"] else "other")
        secd_.append(dict(label=s["label"], mask="secondary_%d.png" % i, boxes=s["boxes"], count=s["count"], relation=rel, scores=s["scores"], subject_faces_cos=round(faces, 2), area_frac=round(float(s["mask"].mean()), 4)))
    # ---- depth, setting
    t0 = time.time()
    occ = subm | (supm if supm is not None else False) | (mossm if mossm is not None else False)
    for s_ in R["sec"]: occ = occ | s_["mask"]
    Rm = ~cv2.dilate(occ.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    # horizon: row of minimum (far) median depth in the lower part, accepted only if the ground then rises clearly
    rowd = np.array([np.median(depth[y][Rm[y]]) if Rm[y].sum() > 0.15*W else np.nan for y in range(H)])
    rowd = ndi.uniform_filter1d(np.nan_to_num(rowd, nan=np.nanmedian(rowd)), max(3, H//60))
    lo, hi = int(.4*H), int(.93*H); mn = rowd[lo:hi].min(); hy = lo + int(np.nonzero(rowd[lo:hi] <= mn + 0.04)[0].max()); rise = float(rowd[min(H-1, hy+int(.05*H)):].max() - rowd[hy]) if hy+int(.05*H) < H else 0
    has_h = rise > 0.12 and hy < 0.9*H; hnorm = hy / H if has_h else None
    sob = np.hypot(cv2.Sobel(cv2.GaussianBlur(gray, (0, 0), 3), cv2.CV_32F, 1, 0), cv2.Sobel(cv2.GaussianBlur(gray, (0, 0), 3), cv2.CV_32F, 0, 1)) / 255
    gref = float(np.median(sob[Rm])); gref = max(gref, 0.008); smooth = sob < 2.5*gref
    green_px = (hdeg > 60) & (hdeg < 175) & (hsv[..., 1] > 70)
    # trees: detector box + SAM, kept only where darker than the local surroundings (twigs and trunks, not the sky between)
    tdet = [d for d in M.detect(im, ["tree"], thr=0.3) if (d["box"][2]-d["box"][0])*(d["box"][3]-d["box"][1]) < 0.7*W*H]
    treem = np.zeros((H, W), bool)
    for d in tdet[:4]:
        m2, io2 = M.sam_mask(R["E"], box=d["box"]); treem |= m2[int(np.argmax(io2))]
    if treem.any():
        w_ = Rm.astype(np.float32); bg = cv2.GaussianBlur(gray.astype(np.float32)*w_, (0, 0), 40) / (cv2.GaussianBlur(w_, (0, 0), 40) + 1e-3)
        treem = treem & Rm & (gray < bg - 6) & ~green_px
        treem = cv2.morphologyEx(treem.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); treem = cv2.morphologyEx(treem, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(bool)
        treem = clean(treem, close=0, minfrac=0.02) if treem.sum() > 0.004*W*H else np.zeros((H, W), bool)
    # sky: smooth, not green, above the horizon (or in the top half when there is none), joined to the top edge or large
    above = np.arange(H)[:, None] < (hy*0.99 if has_h else 1.0*H)
    skyc = (smooth & ~green_px & above & Rm & ~treem).astype(np.uint8)
    skyc = cv2.morphologyEx(skyc, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    n, cl, st, _ = cv2.connectedComponentsWithStats(skyc, connectivity=8)
    skym = np.isin(cl, [i for i in range(1, n) if st[i, 4] > 0.01*W*H and (st[i, 1] <= 0.03*H or st[i, 4] > 0.04*W*H) and hsv[..., 2][cl == i].mean() > 0.35*255])
    skym = cv2.morphologyEx(skym.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8)).astype(bool) & Rm & ~treem
    if skym.mean() < 0.05 and has_h: has_h = False; hnorm = None   # no sky -> no horizon claimed (forest interior)
    # blurred green backdrop (no sky): smooth green touching the top
    blurm = np.zeros((H, W), bool)
    if skym.mean() < 0.03:
        bc = (smooth & green_px & Rm & ~treem & (np.arange(H)[:, None] < 0.7*H)).astype(np.uint8); bc = cv2.morphologyEx(bc, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
        n, cl, st, _ = cv2.connectedComponentsWithStats(bc, connectivity=8)
        blurm = np.isin(cl, [i for i in range(1, n) if st[i, 4] > 0.02*W*H])
    rest = Rm & ~treem & ~skym & ~blurm
    f = 400/max(W, H); sw, sh = int(W*f), int(H*f)
    labs = cv2.resize(lab, (sw, sh), interpolation=cv2.INTER_AREA); ds = cv2.resize(depth.astype(np.float32), (sw, sh), interpolation=cv2.INTER_AREA)
    yy = np.repeat(np.linspace(0, 1, sh)[:, None], sw, 1)
    feat = np.dstack([labs, ds[..., None]*110, yy[..., None]*60]).astype(np.float32)
    rm_s = cv2.resize(rest.astype(np.uint8), (sw, sh), interpolation=cv2.INTER_NEAREST).astype(bool)
    K = 6; layers = {}; cand_info = []
    if rm_s.sum() > 500:
        _, lb, cen = cv2.kmeans(feat[rm_s], K, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5), 3, cv2.KMEANS_PP_CENTERS)
        fy, fx = np.nonzero(rest); ff = np.dstack([lab, depth[..., None]*110, np.repeat(np.linspace(0, 1, H)[:, None], W, 1)[..., None]*60])[rest].astype(np.float32)
        d2 = ((ff[:, None, :] - cen[None]) ** 2).sum(2); lm = -np.ones((H, W), np.int16); lm[fy, fx] = d2.argmin(1)
        lm = cv2.medianBlur((lm+1).astype(np.uint8), 9).astype(np.int16) - 1; lm[~rest] = -1
        for k in range(K):
            mk = (lm == k).astype(np.uint8); n, cl, st, _ = cv2.connectedComponentsWithStats(mk, connectivity=4)
            for i in range(1, n):
                if st[i, 4] < 0.006*W*H: continue
                m_full = cv2.morphologyEx((cl == i).astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8)).astype(bool)
                if m_full.sum() < 0.006*W*H: continue
                bb = bbox(m_full); ar = m_full.mean(); col = rgb[m_full].mean(0); h_, s_, v_ = hsv[m_full].mean(0); h_ *= 2; s_ /= 255; v_ /= 255
                far = 1 - depth[m_full].mean(); yc = np.nonzero(m_full)[0].mean()/H; asp = (bb[2]-bb[0])/max(1, bb[3]-bb[1]); gr = sob[m_full].mean() / max(gref, 1e-3)
                bot = bb[3] >= 0.98*H; gfrac = float(green_px[m_full].mean()); green = gfrac > 0.5; edge = bb[0] <= 0.02*W or bb[2] >= 0.98*W
                below = has_h and yc > hnorm
                if green and s_ > 0.5 and v_ > 0.45 and gr > 1.2 and supm is not None and (m_full & cv2.dilate(supm.astype(np.uint8), np.ones((41, 41), np.uint8)).astype(bool)).mean() > 0.3*m_full.mean(): lbl, role = "moss", "field"
                elif green: lbl, role = "vegetation", "framing" if edge else "field"
                elif has_h and far > 0.5 and abs(yc-hnorm) < 0.12 and asp > 2.5: lbl, role = "hills", "backdrop"
                elif below and (bot or yc > hnorm+0.05): lbl, role = ("water" if (180 < h_ < 260 and s_ > 0.25) else "ground"), "ground"
                elif v_ < 0.3: lbl, role = "foliage" if edge or yc < 0.6 else "ground", "framing" if edge else "field"
                else: lbl, role = "foliage", "framing" if edge else "field"
                cand_info.append((lbl, round(float(ar), 3), round(float(far), 2), round(float(yc), 2), round(gr, 2), round(gfrac, 2)))
                layers.setdefault(lbl, dict(label=lbl, role=role, m=np.zeros((H, W), bool)))["m"] |= m_full
    for lbl, role, m in (("sky", "backdrop", skym), ("backdrop_blur", "backdrop", blurm), ("tree", "framing", treem), ("moss", "field", mossm if mossm is not None else np.zeros((H, W), bool))):
        if m.any():
            L = layers.setdefault(lbl, dict(label=lbl, role=role, m=np.zeros((H, W), bool))); L["m"] = L["m"] | m
    setting = []
    for lbl, L in layers.items():
        m = L["m"]
        if m.mean() < 0.008: continue
        save_mask(od + "setting_%s.png" % lbl, m)
        setting.append(dict(label=lbl, mask="setting_%s.png" % lbl, role=L["role"], depth=round(float(1-depth[m].mean()), 2), area_frac=round(float(m.mean()), 4), colour=hexc(rgb[m].mean(0)), _m=m))
    lap("setting_layers", t0)
    if not has_h:
        cands_ = [s_ for s_ in setting if s_["label"] in ("ground", "water", "moss", "vegetation") and s_["area_frac"] > 0.05 and bbox(s_["_m"])[3] >= 0.97*H and np.nonzero(s_["_m"])[0].mean()/H > 0.7]
        pool = [s_["_m"] for s_ in cands_]
        if supm is not None and R["suplab"] in ("ground", "water") and supm.mean() > 0.05 and bbox(supm)[3] >= 0.97*H: pool.append(supm)
        if pool and skym.any():
            m_ = max(pool, key=lambda m: m.sum()); tops = [np.nonzero(m_[:, x])[0].min() for x in range(0, W, 4) if m_[:, x].any()]
            hnorm = float(np.percentile(tops, 20))/H; has_h = True; notes.append("horizon from the top edge of the lowest big ground layer (depth gave none)")
    hz = dict(y_norm=round(hnorm, 3), kind="water" if any(s_["label"] == "water" for s_ in setting) else ("land" if any(s_["label"] == "ground" for s_ in setting) else "haze")) if has_h else dict(y_norm=None, kind="none")
    if supm is not None: save_mask(od + "support.png", supm)
    if mossm is not None: pass
    # ---- light
    t0 = time.time(); g0 = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
    zone = (skym | blurm) if (skym | blurm).sum() > 0.03*W*H else (Rm & (np.arange(H)[:, None] < 0.6*H))
    bm = np.zeros((H, W), bool); bd = int(.04*min(W, H)); bm[bd:-bd, bd:-bd] = True; zone = zone & bm
    w_ = zone.astype(np.float32); sg = 0.05*max(W, H)
    lum = cv2.GaussianBlur(g0*w_, (0, 0), sg) / (cv2.GaussianBlur(w_, (0, 0), sg) + 1e-3)
    light = dict(kind="none", position=None, colour=None)
    if zone.sum() > 0.03*W*H:
        lz = np.where(zone, lum, -1); yx = np.unravel_index(lz.argmax(), lz.shape); contrast = (lz[yx] - np.median(lum[zone])) / 255
        if contrast > 0.12:
            kind = "sun" if (g0[max(0, yx[0]-10):yx[0]+10, max(0, yx[1]-10):yx[1]+10].mean() > 235) else "glow"
            light = dict(kind=kind, position=[int(yx[1]), int(yx[0])], colour=hexc(rgb[max(0, yx[0]-10):yx[0]+10, max(0, yx[1]-10):yx[1]+10].reshape(-1, 3).mean(0)), contrast=round(float(contrast), 3))
    lap("light", t0)
    # ---- palette by role
    t0 = time.time(); pal = []
    def addp(mask, role, k):
        if mask.sum() < 50: return
        for c_, fr in kmeans_cols(rgb, mask, k=k)[:k]:
            if fr > 0.1: pal.append(dict(hex=hexc(c_), role=role, area_frac=round(float(fr*mask.mean()), 4)))
    addp(subm, "subject", 3)
    if supm is not None: addp(supm, "support", 2)
    for s in setting:
        role = "sky" if s["label"] in ("sky", "backdrop_blur") else ("ground" if s["role"] == "ground" else None)
        if role: addp(s["_m"], role, 1)
    pal.append(dict(hex=hexc(accent), role="accent", area_frac=round(float((subm.mean())*0.02), 4), note="subject accent colour"))
    if sat(eyec) > 0.35: pal.append(dict(hex=hexc(eyec), role="accent", area_frac=0.0005, note="eye"))
    lap("palette", t0)
    # ---- importance
    imp = []
    def add(ref, score, keep, why): imp.append(dict(ref=ref, score=round(float(score), 2), keep=keep, why=why))
    add("subject", 1.0, "always", "the animal; picked by size, centrality, sharpness and detector score (saliency %.2f)" % sub.get("sal", 1.0))
    add("subject.head", 0.95, "always", "head box from the part detector")
    add("subject.eye", 0.97, "always", "single most important small cell; the gaze starts here")
    sarea = (sb[2]-sb[0])*(sb[3]-sb[1])
    for f_, fo in zip(feats, subject["features"]):
        share = f_["_area"] / max(1, subm.sum()); sc = min(0.9, 0.5 + 0.4*np.sqrt(share))
        add("subject.%s" % fo["name"], sc, "always" if (fo["box"][2]-fo["box"][0])*(fo["box"][3]-fo["box"][1]) >= 0.05*sarea else "style", "feature of the subject (%.0f%% of its mask)" % (100*share))
    if tk != "none": add("subject.texture", 0.3, "drop", "%s: %d marks, median %.0f px; a zone, not an element (style may keep a size-ranked few)" % (tk, tn, tsz[1]))
    if supm is not None and supm.sum() > 0:
        con = support["contact_px"] > 50
        add("support", 0.8 + (0.1 if supm.mean() >= 0.08 else 0) if con else 0.3, "always" if con else "style", "%s %s the subject (%d px contact)" % (support["label"], "carries" if con else "does not touch", support["contact_px"]))
    for i, s in enumerate(secd_):
        sc = 0.35 + 0.25*(s["relation"] in ("prey", "companion")) + 0.15*min(1, s["count"]/4) + 0.1*(s["subject_faces_cos"] > 0.3)
        add("secondary[%d]" % i, sc, "always" if (s["relation"] in ("prey", "companion") and s["count"] >= 3) else "style", "%s x%d, relation %s (subject faces it: cos %.2f)" % (s["label"], s["count"], s["relation"], s["subject_faces_cos"]))
    mainlab = rgb2lab1(main)
    for i, s in enumerate(setting):
        m = s["_m"]; contrast = min(1, dist_lab(rgb2lab1(rgb[m].mean(0)), mainlab)/80)
        bb = bbox(m); frame = bb[0] < sb[2] and bb[2] > sb[0] and bb[1] < sb[3] and bb[3] > sb[1]
        sc = 0.12 + 0.35*np.sqrt(min(s["area_frac"], 0.4)/0.4) + 0.2*contrast + 0.1*frame + (0.1 if s["role"] == "field" else 0)
        keep = "always" if (s["role"] == "backdrop" and s["area_frac"] > 0.15) else ("style" if sc >= 0.3 else "drop")
        add("setting[%d]" % i, sc, keep, "%s (%s), %.0f%% of picture, depth %.2f, contrast %.2f" % (s["label"], s["role"], 100*s["area_frac"], s["depth"], contrast))
    if hz["y_norm"] is not None: add("horizon", 0.45, "style", "%s horizon at y %.2f (row of far-most depth, ground rises below)" % (hz["kind"], hz["y_norm"]))
    if light["kind"] != "none": add("light", 0.4, "style", "%s at brightest smooth region of the sky, contrast %.2f" % (light["kind"], light["contrast"]))
    imp.sort(key=lambda d: -d["score"])
    notes += ["setting layer labels come from colour/depth/position rules, not a classifier: check the overlay"]
    out = dict(id=sid, image_px=[W, H], subject=subject, support=support, secondary=secd_,
               setting=[{k: v for k, v in s.items() if k != "_m"} for s in setting], horizon=hz, light=light, palette=pal, depth="depth.png", importance=imp,
               importance_rules=RULES, notes=notes, maker_inputs=R["maker"], timings_s=dict(TS, **{k: round(v, 2) for k, v in M.TIMES.items()}, subject_stage_total=round(R["t_subject"], 1)),
               debug=dict(sub_sam=R["sub_info"], saliency=[(c["label"], [int(v) for v in c["box"]], round(float(c["sal"]), 2)) for c in R["cls"][:6]], setting_candidates=cand_info))
    json.dump(out, open(od + "scene.json", "w"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    overlay(R, out, setting, treem, od)
    print(sid, "subject", subject["label"], "pose", pose, "facing", facing, "tex", tk, tn, tsz)
    print(" support", support["label"], "sec", [(s["label"], s["count"], s["relation"]) for s in secd_])
    print(" setting", [(s["label"], s["area_frac"]) for s in setting], "horizon", hz, "light", light)
    print(" importance", [(d["ref"], d["score"], d["keep"]) for d in imp]); print(" times", out["timings_s"])

def overlay(R, out, setting, treem, od):
    rgb = R["rgb"].copy(); H, W = rgb.shape[:2]; ov = rgb.astype(np.float32)
    pal = {"sky": (120, 170, 255), "backdrop_blur": (60, 200, 140), "hills": (150, 120, 200), "ground": (200, 170, 70), "water": (60, 120, 220), "vegetation": (40, 170, 60), "moss": (160, 255, 60), "tree": (150, 90, 40), "foliage": (30, 110, 50), "horizon_band": (200, 150, 200)}
    for s in setting: m = s["_m"]; ov[m] = ov[m]*0.5 + np.array(pal.get(s["label"], (128, 128, 128)))*0.5
    if R["supm"] is not None: m = R["supm"]; ov[m] = ov[m]*0.5 + np.array((255, 160, 0))*0.5
    for s in R["sec"]: m = s["mask"]; ov[m] = ov[m]*0.4 + np.array((255, 0, 255))*0.6
    m = R["subm"]; ov[m] = ov[m]*0.5 + np.array((255, 0, 0))*0.5
    tm = cv2.imread(od + "subject_texture.png", 0) > 0; ov[tm] = ov[tm]*0.5 + np.array((255, 255, 0))*0.5
    o = np.clip(ov, 0, 255).astype(np.uint8); fs = max(0.6, W/1600); th = max(1, int(W/800))
    def txt(s, p, col=(255, 255, 255)):
        cv2.putText(o, s, p, cv2.FONT_HERSHEY_SIMPLEX, fs, (0, 0, 0), th+3); cv2.putText(o, s, p, cv2.FONT_HERSHEY_SIMPLEX, fs, col, th)
    sj = out["subject"]; 
    if sj["head"]: b = sj["head"]["box"]; cv2.rectangle(o, tuple(b[:2]), tuple(b[2:]), (255, 255, 255), th)
    if sj["eye"]: cv2.circle(o, tuple(sj["eye"]), int(8*fs), (0, 255, 255), -1); a = np.array(sj["eye"]); cv2.arrowedLine(o, tuple(a), tuple((a + np.array(sj["gaze"])*0.12*W).astype(int)), (0, 255, 255), th+1, tipLength=.25)
    for f in sj["features"]: b = f["box"]; cv2.rectangle(o, tuple(b[:2]), tuple(b[2:]), (0, 255, 255), max(1, th-1)); txt(f["name"], (b[0], max(15, b[1]-4)), (0, 255, 255))
    ax = out["support"]["axis"]
    if len(ax) > 1: cv2.polylines(o, [np.array(ax, np.int32)], False, (255, 255, 255), th+1)
    if out["support"]["contact"]: cv2.circle(o, tuple(out["support"]["contact"]), int(9*fs), (255, 255, 255), -1)
    if out["horizon"]["y_norm"] is not None: hy = int(out["horizon"]["y_norm"]*H); cv2.line(o, (0, hy), (W, hy), (255, 255, 255), max(1, th-1), cv2.LINE_AA); txt("horizon %s" % out["horizon"]["kind"], (8, hy-6))
    if out["light"]["position"]: cv2.drawMarker(o, tuple(out["light"]["position"]), (255, 255, 0), cv2.MARKER_STAR, int(40*fs), th+1); txt("light:" + out["light"]["kind"], (out["light"]["position"][0]+20, out["light"]["position"][1]))
    names = {d["ref"]: d for d in out["importance"]}
    b = sj["box"]; txt("SUBJECT %s %s facing %s" % (sj["label"], sj["pose"], sj["facing"]), (b[0], max(20, b[1]-30)), (255, 120, 120))
    for i, s in enumerate(R["sec"]):
        bb = bbox(s["mask"]); d = names.get("secondary[%d]" % i); txt("%s x%d %.2f %s" % (s["label"], s["count"], d["score"], d["keep"]), (bb[0], bb[1]-8), (255, 120, 255))
    if R["supm"] is not None:
        bb = bbox(R["supm"]); d = names["support"]; txt("support:%s %.2f %s" % (out["support"]["label"], d["score"], d["keep"]), (bb[0]+10, bb[3]-10), (255, 190, 80))
    for i, s in enumerate(setting):
        bb = bbox(s["_m"]); ys, xs = np.nonzero(s["_m"]); d = names["setting[%d]" % i]
        txt("%s %.2f %s" % (s["label"], d["score"], d["keep"]), (int(np.median(xs)) - 60, int(np.median(ys))))
    cv2.imwrite(od + "overlay.png", cv2.cvtColor(o, cv2.COLOR_RGB2BGR))
    sc = 1100/W; cv2.imwrite("/tmp/claude-0/s/847422254891/scratchpad/dct/phase3/p1_scene/v/%s_overlay_small.png" % out["id"], cv2.cvtColor(cv2.resize(o, (1100, int(H*sc)), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2BGR))
