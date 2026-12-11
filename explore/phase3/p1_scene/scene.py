"""Scene understanding prototype: picture -> scene.json + masks + overlay (see SCENE_CONTRACT.md).
usage: scene.py <id> [--box x0,y0,x1,y1]     (box = the single optional maker input)"""
import sys, os, json, time, argparse
sys.path.insert(0, "/tmp/claude-0/s/847422254891/scratchpad/dct/phase3/p1_scene")
import numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi
import models as M

S = "/tmp/claude-0/s/847422254891/scratchpad/dct/"
SRC = {"leopard": S+"phase3/scenes/leopard_full.png", "squirrel": S+"phase3/scenes/squirrel_full.png",
       "heron": S+"gallery/canon/heron_s7/source.png", "fox": S+"gallery/canon/fox_s6/source.png"}
OUT = S + "phase3/scenes/"
ANIMALS = ["animal", "bird", "cat", "leopard", "dog", "wolf", "fox", "bear", "deer", "antelope", "squirrel", "rabbit"]
GENERIC = {"animal"}
PREDATOR = {"cat", "leopard", "fox", "dog", "wolf", "bear"}; PREY = {"deer", "antelope", "rabbit"}
SUPPORT_PREF = ["branch", "log", "rock", "ground", "water"]
TIMES = M.TIMES

def hexc(c): return "#%02x%02x%02x" % tuple(int(round(v)) for v in c[:3])
def bbox(m):
    ys, xs = np.nonzero(m)
    return [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1] if len(xs) else None
def save_mask(path, m): cv2.imwrite(path, (m > 0).astype(np.uint8) * 255)
def clean(m, close=2, minfrac=0.02):
    m = m.astype(np.uint8)
    if close: m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*close+1,)*2))
    m = ndi.binary_fill_holes(m).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    if n <= 1: return m.astype(bool)
    big = st[1:, 4].max(); keep = [i+1 for i in range(n-1) if st[i+1, 4] >= max(30, minfrac*big)]
    return np.isin(lab, keep)
def kmeans_cols(rgb, mask, k=4, maxn=8000):
    px = rgb[mask].astype(np.float32)
    if len(px) < k: return []
    if len(px) > maxn: px = px[np.random.RandomState(0).choice(len(px), maxn, replace=False)]
    _, lab, cen = cv2.kmeans(px, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 0.5), 2, cv2.KMEANS_PP_CENTERS)
    cnt = np.bincount(lab.ravel(), minlength=k) / len(px)
    o = np.argsort(-cnt); return [(cen[i], float(cnt[i])) for i in o]
def sat(c):
    c = np.array(c, float) / 255; return (c.max() - c.min()) / (c.max() + 1e-6)

# ---------------------------------------------------------------- detection and subject choice
def cluster_boxes(dets, contain=0.6, iou_t=0.5):
    cl = []
    for d in sorted(dets, key=lambda d: -d["score"]):
        for c in cl:
            a, b = c["box"], d["box"]
            ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1])); i = ix*iy
            sm = min((a[2]-a[0])*(a[3]-a[1]), (b[2]-b[0])*(b[3]-b[1]))
            if i / max(sm, 1) > contain or M.iou(a, b) > iou_t:
                c["box"] = [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]
                c["members"].append(d)
                if c["label"] in GENERIC and d["label"] not in GENERIC: c["label"] = d["label"]
                break
        else: cl.append(dict(box=list(d["box"]), score=d["score"], label=d["label"], members=[d]))
    return cl
def saliency(cl, gray, W, H):
    x0, y0, x1, y1 = [int(v) for v in cl["box"]]
    area = (x1-x0)*(y1-y0) / (W*H)
    cx, cy = (x0+x1)/2/W, (y0+y1)/2/H; cen = 1 - min(1, np.hypot(cx-.5, cy-.5)/.7)
    lap = cv2.Laplacian(gray, cv2.CV_32F); sharp = lap[y0:y1, x0:x1].var() / (lap.var() + 1e-6)
    sharp = min(1, sharp / 2)
    s = 0.40*min(1, np.sqrt(area)/0.6) + 0.20*cen + 0.20*sharp + 0.20*min(1, cl["score"]/0.5)
    return s, dict(area=round(area, 3), centrality=round(cen, 2), sharp=round(sharp, 2), conf=round(cl["score"], 2))

def run(sid, box=None):
    im = Image.open(SRC[sid]).convert("RGB"); W, H = im.size
    rgb = np.array(im); gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY); lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    od = OUT + sid + "/"; os.makedirs(od, exist_ok=True); im.save(od + "source.png")
    scale_ref = np.hypot(W, H)
    notes = []; maker = dict(clicks=[], box=box, labels_prompted=[])
    # 1. detect animals
    T = time.time()
    dets = M.detect(im, ANIMALS, thr=0.25, tiles=True); maker["labels_prompted"] = ANIMALS
    dets = [d for d in dets if (d["box"][2]-d["box"][0])*(d["box"][3]-d["box"][1]) > 0.0008*W*H]
    cls = cluster_boxes(dets)
    for c in cls: c["sal"], c["salinfo"] = saliency(c, gray, W, H)
    cls.sort(key=lambda c: -c["sal"])
    if box:
        sub = dict(box=[float(v) for v in box], label=next((c["label"] for c in cls if M.iou(c["box"], box) > .3), "animal"), score=1.0, members=[])
    else: sub = cls[0]
    others = [c for c in cls if c is not sub]
    # 2. parts by Grounding DINO inside the subject box (crop, 10% margin)
    bx = sub["box"]; mx, my = .1*(bx[2]-bx[0]), .1*(bx[3]-bx[1])
    cx0, cy0, cx1, cy1 = [int(v) for v in (max(0, bx[0]-mx), max(0, bx[1]-my), min(W, bx[2]+mx), min(H, bx[3]+my))]
    crop = im.crop((cx0, cy0, cx1, cy1))
    parts = M.detect(crop, ["head", "eye", "ear", "tail", "leg", "paw", "beak", "wing"], thr=0.2)
    for p in parts: p["box"] = [p["box"][0]+cx0, p["box"][1]+cy0, p["box"][2]+cx0, p["box"][3]+cy0]
    # label refinement on the enlarged crop (whole-picture labels between look-alike animals are noisy)
    ldet = [d for d in M.detect(crop, ANIMALS, thr=0.2) if d["label"] not in GENERIC]
    cb = [bx[0]-cx0, bx[1]-cy0, bx[2]-cx0, bx[3]-cy0]
    ldet = [d for d in ldet if M.iou(d["box"], cb) > 0.4]
    labvote = {}
    for d in ldet: labvote[d["label"]] = labvote.get(d["label"], 0) + d["score"]
    if labvote: sub["label_first_pass"] = sub["label"]; sub["label"] = max(labvote, key=labvote.get); sub["members"] = [dict(label=k, score=v) for k, v in labvote.items()]
    # 3. SAM subject: box + seed points from the head colour; negatives from large dissimilar blobs
    E = M.sam_embed(im)
    head = max([p for p in parts if p["label"] == "head"], key=lambda p: p["score"], default=None)
    eyes = sorted([p for p in parts if p["label"] == "eye"], key=lambda p: -p["score"])
    seeds = []
    if head: seeds.append(((head["box"][0]+head["box"][2])/2, (head["box"][1]+head["box"][3])/2))
    if eyes: seeds.append(((eyes[0]["box"][0]+eyes[0]["box"][2])/2, (eyes[0]["box"][1]+eyes[0]["box"][3])/2))
    bxi = [int(v) for v in sub["box"]]
    reg = np.zeros((H, W), bool); reg[bxi[1]:bxi[3], bxi[0]:bxi[2]] = True
    if seeds:
        ref = np.median(np.array([lab[int(y)-6:int(y)+6, int(x)-6:int(x)+6].reshape(-1, 3).mean(0) for x, y in seeds]), 0)
    else:
        ref = np.median(lab[(bxi[1]+bxi[3])//2-20:(bxi[1]+bxi[3])//2+20, (bxi[0]+bxi[2])//2-20:(bxi[0]+bxi[2])//2+20].reshape(-1, 3), 0)
    dist = np.linalg.norm(cv2.GaussianBlur(lab, (0, 0), 3) - ref, axis=2)
    pos = list(seeds)
    ms0, io0 = M.sam_mask(E, box=sub["box"], pos=pos)          # pass 1: head seeds only
    m1 = clean(ms0[int(np.argmax(io0))])
    near = (dist < 30) & m1
    near = cv2.morphologyEx(near.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)).astype(bool)
    dt = cv2.distanceTransform(near.astype(np.uint8), cv2.DIST_L2, 5)
    rad = int(.12*scale_ref)
    for _ in range(2):  # two body points: deep inside head-coloured part of pass-1 mask, away from the existing seeds
        sc = dt.copy()
        for (x, y) in pos: sc[max(0, int(y)-rad):int(y)+rad, max(0, int(x)-rad):int(x)+rad] = 0
        if sc.max() > 4: yy, xx = np.unravel_index(sc.argmax(), sc.shape); pos.append((float(xx), float(yy)))
    mmed = np.median(lab[m1], 0); far = (dist > 45) & (np.linalg.norm(cv2.GaussianBlur(lab, (0, 0), 3) - mmed, axis=2) > 38) & m1                                      # leak candidates: part of pass-1 mask unlike the head
    far = cv2.morphologyEx(far.astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8)).astype(bool)
    dtn = cv2.distanceTransform(far.astype(np.uint8), cv2.DIST_L2, 5); neg = []
    for _ in range(2):
        if dtn.max() > 10:
            yy, xx = np.unravel_index(dtn.argmax(), dtn.shape); neg.append((float(xx), float(yy)))
            dtn[max(0, yy-80):yy+80, max(0, xx-80):xx+80] = 0
    barea = (bxi[2]-bxi[0])*(bxi[3]-bxi[1])
    msA, ioA = M.sam_mask(E, box=sub["box"], pos=pos)
    msB, ioB = M.sam_mask(E, box=sub["box"], pos=pos, neg=neg) if neg else (msA, ioA)
    pbx = [p for p in parts if p["label"] in ("head", "eye", "ear", "leg", "paw", "tail") and p["score"] >= 0.3 and (p["box"][2]-p["box"][0])*(p["box"][3]-p["box"][1]) < 0.5*barea]
    def pcov(m):
        r = [m[int(p["box"][1]):int(p["box"][3]), int(p["box"][0]):int(p["box"][2])].mean() >= 0.2 for p in pbx]; return float(np.mean(r)) if r else 1.0
    mA, mB = clean(msA[int(np.argmax(ioA))]), clean(msB[int(np.argmax(ioB))])
    useB = bool(neg) and pcov(mB) >= pcov(mA) - 1e-6 and mB.sum() >= 0.5*mA.sum()
    ms, ious = (msB, ioB) if useB else (msA, ioA); sub_negs_used = useB
    if not useB: neg = []
    best, bs = None, -1
    for i in range(3):
        a = ms[i].sum() / barea; ok = all(ms[i][int(y), int(x)] for x, y in pos[:2]) and 0.08 < a < 0.95
        s_ = ious[i] * (1 if ok else 0.3)
        if s_ > bs: best, bs = i, s_
    subm = ms[best].copy()
    # remove green leaves that overlap the animal (occluders), unless the animal itself is green
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(np.float32); hh = hsv[..., 0]*2
    leaf = (hh > 60) & (hh < 170) & (hsv[..., 1] > 70)
    mainhue = np.median(hh[subm & (hsv[..., 1] > 70)]) if (subm & (hsv[..., 1] > 70)).any() else 0
    if not (60 < mainhue < 170):
        lf = cv2.morphologyEx((leaf & subm).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)).astype(bool)
        lf = cv2.dilate(lf.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool) & leaf
        subm = subm & ~lf
    subm = clean(subm, close=3)
    sub_info = dict(negatives_used=bool(sub_negs_used), sam_iou=[round(float(v), 3) for v in ious], chosen=best, pos=[[round(a), round(b)] for a, b in pos], neg=[[round(a), round(b)] for a, b in neg])
    # 4. support
    sup = None; cand = []
    sb = bbox(subm); lowy = sb[1] + .7*(sb[3]-sb[1])
    strip = np.zeros((H, W), bool); strip[int(lowy):sb[3], :] = subm[int(lowy):sb[3], :]
    sx = np.nonzero(strip.any(0))[0]
    sdet = M.detect(im, SUPPORT_PREF, thr=0.25)
    for d in sdet:
        b = d["box"]
        xo = (min(b[2], sx.max()) - max(b[0], sx.min())) if len(sx) else -1
        vy = b[1] < sb[3] + .06*H and b[3] > lowy - .03*H
        if xo > .25*(sx.max()-sx.min()+1) and vy: cand.append(d)
    if cand:
        top = max(d["score"] for d in cand)   # branch/log/rock win unless clearly weaker than ground/water
        cand.sort(key=lambda d: ((SUPPORT_PREF.index(d["label"]) > 2) if d["score"] >= 0.75*top else 1, -d["score"]))
    supm = None; suplab = "none"; supinfo = {}
    if cand:
        d = cand[0]; below = np.zeros((H, W), bool); ds = ndi.binary_dilation(subm, iterations=6) & ~subm
        ys, xs = np.nonzero(ds & (np.arange(H)[:, None] >= lowy - 10))
        npos = []
        if len(xs):
            ring = ds & (np.arange(H)[:, None] >= lowy - 10); ref2 = np.median(lab[ring], 0)
            bb = [int(v) for v in d["box"]]; inb = np.zeros((H, W), bool); inb[bb[1]:bb[3], bb[0]:bb[2]] = True
            sim = (np.linalg.norm(cv2.GaussianBlur(lab, (0, 0), 3) - ref2, axis=2) < 25) & inb & ~ndi.binary_dilation(subm, iterations=10)
            sim = cv2.morphologyEx(sim.astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7), np.uint8)).astype(bool)
            dts = cv2.distanceTransform(sim.astype(np.uint8), cv2.DIST_L2, 5)
            for _k in range(3):
                if dts.max() > 5:
                    yy, xx = np.unravel_index(dts.argmax(), dts.shape); npos.append((float(xx), float(yy))); dts[max(0, yy-int(.1*H)):yy+int(.1*H), max(0, xx-int(.1*W)):xx+int(.1*W)] = 0
            npos.append((float(np.median(xs)), float(np.median(ys))))
        negp = [tuple(p) for p in pos[:2]]
        ms2, io2 = M.sam_mask(E, box=d["box"], pos=npos, neg=negp)
        # support must not be the subject: union of the masks that barely overlap it (the branch is lit and shaded; SAM splits it)
        u = np.zeros((H, W), bool); keepj = []
        for j in range(3):
            ov = (ms2[j] & subm).sum() / max(1, ms2[j].sum())
            if io2[j] > 0.8 and ov < 0.15: u |= ms2[j]; keepj.append(j)
        if not keepj: j0 = int(np.argmax(io2)); u = ms2[j0]; keepj = [j0]
        bestj = keepj
        bb_ = [int(v) for v in d["box"]]; padx, pady = int(.03*W), int(.03*H); clipb = np.zeros((H, W), bool); clipb[max(0, bb_[1]-pady):bb_[3]+pady, max(0, bb_[0]-padx):bb_[2]+padx] = True
        supm = clean(u & ~subm & clipb, close=3); suplab = d["label"]; supinfo = dict(box=[round(v) for v in d["box"]], score=round(d["score"], 2), sam_iou=[round(float(v), 3) for v in io2], chosen=bestj)
    # subject clean-up against support: if SAM leaked into the support, subtract it where support SAM is confident
    # 5. secondary
    sec = []
    allowed = [c for c in others if c["score"] >= 0.28]
    allowed = [c for c in allowed if M.iou(c["box"], sub["box"]) < .2 and not (supm is not None and False)]
    groups = []
    for c in allowed:
        b = [int(v) for v in c["box"]]; ov = np.zeros((H, W), bool); ov[b[1]:b[3], b[0]:b[2]] = True
        if (ov & subm).sum() / ov.sum() > .4: continue
        ar = (b[2]-b[0])*(b[3]-b[1]); cy = (b[1]+b[3])/2/H
        for g in groups:
            if g["label"] == c["label"] or (0.4 < ar/g["ar"] < 2.5 and abs(cy-g["cy"]) < .12): g["c"].append(c); break
        else: groups.append(dict(label=c["label"], ar=ar, cy=cy, c=[c]))
    for g in groups:
        um = np.zeros((H, W), bool)
        for c in g["c"]:
            m2, io3 = M.sam_mask(E, box=c["box"]); um |= m2[int(np.argmax(io3))]
        um = clean(um & ~subm, close=1, minfrac=0.0)
        lab_ = max(g["c"], key=lambda c: c["score"] * (c["label"] not in GENERIC))["label"]
        sec.append(dict(label=lab_, mask=um, boxes=[[round(v) for v in c["box"]] for c in g["c"]], count=len(g["c"]), scores=[round(c["score"], 2) for c in g["c"]]))
    return dict(im=im, rgb=rgb, lab=lab, gray=gray, W=W, H=H, od=od, sub=sub, subm=subm, sub_info=sub_info, parts=parts, cls=cls, supm=supm, suplab=suplab, supinfo=supinfo, sec=sec,
                E=E, maker=maker, notes=notes, t_subject=time.time()-T)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("id"); ap.add_argument("--box"); ap.add_argument("--label"); a = ap.parse_args()
    import stage2
    R = run(a.id, [float(v) for v in a.box.split(",")] if a.box else None)
    if a.label: R["sub"]["label"] = a.label; R["maker"]["labels_confirmed"] = [a.label]
    stage2.finish(R, a.id)
