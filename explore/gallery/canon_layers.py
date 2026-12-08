"""Stage 2: clean subject, lines (PiDiNet+TEED), legs, scene layers, horizon, supporting, overlay."""
import os, json, sys, numpy as np, cv2, torch
torch.set_num_threads(2)
from PIL import Image
from scipy import ndimage as ndi
from skimage.morphology import skeletonize, remove_small_objects
G = os.path.dirname(os.path.abspath(__file__)); C = G + "/canon"
PICK = {"heron_s7": 1, "heron_paint_s5": 1, "fox_s6": 1}
def disk(r): return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*r+1, 2*r+1))
def clean_sub(m):
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, disk(1)) > 0
    m = ndi.binary_fill_holes(m)
    lab, n = ndi.label(m); sz = ndi.sum(m, lab, range(1, n+1)); keep = np.zeros(n+1, bool); keep[1:] = sz >= 40   # specks only; thin legs are connected
    return keep[lab]
def save(d, name, m): cv2.imwrite(f"{d}/layers/{name}.png", (m > 0).astype(np.uint8) * 255)
def fill_regions(cls, order_ok):
    """cls: int map, -1 unassigned -> nearest assigned"""
    idx = ndi.distance_transform_edt(cls < 0, return_distances=False, return_indices=True); return cls[idx[0], idx[1]]
def smooth_cls(cls, k=5):
    out = cls.copy(); n = cls.max() + 1
    votes = np.stack([cv2.blur((cls == i).astype(np.float32), (k, k)) for i in range(n)]); return np.argmax(votes, 0)
def rmspecks(m, a): return remove_small_objects(m.astype(bool), a) if m.any() else m.astype(bool)

# line detectors
from controlnet_aux import PidiNetDetector, TEEDdetector
pidi = PidiNetDetector.from_pretrained("lllyasviel/Annotators"); teed = TEEDdetector.from_pretrained("fal-ai/teed", filename="5_model.pth")
def lines(img_pil, sub, pxmm):
    w, h = img_pil.size; res = max(w, h)
    a = np.array(pidi(img_pil, detect_resolution=res, image_resolution=res, safe=False).convert("L").resize((w, h))).astype(np.float32) / 255
    b = np.array(teed(img_pil, detect_resolution=res).convert("L").resize((w, h))).astype(np.float32) / 255
    r = np.maximum(a / (np.percentile(a, 99.5) + 1e-6), b / (np.percentile(b, 99.5) + 1e-6)).clip(0, 1)
    inner = cv2.erode(sub.astype(np.uint8), disk(3)) > 0          # keep clear of the silhouette edge
    from skimage.filters import apply_hysteresis_threshold
    sk_strong = skeletonize(apply_hysteresis_threshold(r, 0.5, 0.85) & inner)
    allm = skeletonize((r > 0.30) & inner)
    allm = rmspecks(cv2.dilate(allm.astype(np.uint8), disk(1)) > 0, 6); allm = skeletonize(allm)
    lab, n = ndi.label(sk_strong, structure=np.ones((3, 3)))
    ids = np.arange(1, n+1); ln = ndi.sum(sk_strong, lab, ids); mr = ndi.mean(r, lab, ids)
    strong = np.isin(lab, ids[(ln >= 8.0 / pxmm) & (mr >= 0.6)])                   # >= 8 mm long, mean response >= 0.5
    return allm, strong, r

for k in ["heron_s7", "heron_paint_s5", "fox_s6"]:
    d = f"{C}/{k}"; P = json.load(open(d + "/_prompts.json")); src = Image.open(d + "/source.png").convert("RGB"); S = np.array(src); H, W = S.shape[:2]
    pxmm = 300.0 / max(W, H)                                    # mm per px with the long side fitted to 300 mm
    sub = clean_sub(cv2.imread(f"{d}/layers/_sam{PICK[k]}.png", 0) > 0); save(d, "subject", sub)
    allm, strong, r = lines(src, sub, pxmm); save(d, "subject_lines_all", allm); save(d, "subject_lines", strong)
    ys, xs = np.where(sub); y0, y1 = ys.min(), ys.max()
    thin = sub & ~(cv2.morphologyEx(sub.astype(np.uint8), cv2.MORPH_OPEN, disk(5)) > 0)      # narrower than 11 px = 5.2 mm (legs are 8-10 px = 4 mm wide in these 512-px images)
    if k.startswith("heron"):
        legs = thin.copy(); legs[: int(y0 + 0.55 * (y1 - y0))] = False
        legs = rmspecks(legs, 25)
        legs = (cv2.dilate(legs.astype(np.uint8), disk(10)) > 0) & sub; legs[: int(y0 + 0.55 * (y1 - y0))] = False; save(d, "legs", legs)   # bridge knees/ankles wider than the width cut
    save(d, "thin_parts", rmspecks(thin, 6))
    hsv = cv2.cvtColor(S, cv2.COLOR_RGB2HSV).astype(int); V = hsv[..., 2]; Hh = hsv[..., 0]; Ss = hsv[..., 1]
    yy = np.arange(H)[:, None] * np.ones((1, W)); notsub = ~(cv2.dilate(sub.astype(np.uint8), disk(1)) > 0)
    layers = {}; supp = []; hz = {}
    if k == "heron_s7":
        green = (Hh > 35) & (Hh < 95) & (Ss > 60) & (V < 140) & (yy > 440) & notsub
        reeds = cv2.morphologyEx(green.astype(np.uint8), cv2.MORPH_CLOSE, disk(3)) > 0; reeds = rmspecks(reeds, 150); reeds = ndi.binary_fill_holes(cv2.morphologyEx(reeds.astype(np.uint8), cv2.MORPH_CLOSE, disk(7)) > 0) & notsub
        dark = (V < 125) & notsub & ~reeds & (yy > 500); rows = dark.sum(1); hy = int(np.argmax(rows > 6 )) if (rows > 6).any() else 572
        hy = min(hy, 575); water = (yy >= hy) & notsub & ~reeds; sky = notsub & ~reeds & ~water
        layers = dict(sky=sky, water=water, reeds=reeds); hz = dict(y_norm=round(hy / H, 4), kind="water")
        ry, rx = np.where(reeds); supp = [dict(name="reed tuft", layer="reeds", box_px=[int(rx.min()), int(ry.min()), int(rx.max()), int(ry.max())])]
    elif k == "heron_paint_s5":
        gray = V; veg = ((gray < 95) | ((Hh > 30) & (Hh < 90) & (Ss > 40) & (gray < 150))) & (yy > 400) & notsub
        veg = rmspecks(veg, 12)
        top = np.array([np.argmax(veg[:, x]) if veg[:, x].any() else H for x in range(W)], float); top = cv2.GaussianBlur(top.reshape(1, -1), (0, 0), 25).ravel()
        cov = cv2.GaussianBlur(veg.mean(1).astype(np.float32).reshape(-1, 1), (1, 1), 0).ravel(); cov = np.convolve(cov, np.ones(9) / 9, "same")
        hy = int(np.argmax(cov > 0.08)); h50 = int(np.argmax(cov > 0.6)); ground = (yy >= h50) & notsub & ~veg; ground = rmspecks(ground, 30)
        vegm = veg; sky = notsub & ~vegm & ~ground
        layers = dict(sky=sky, ground=ground, vegetation=vegm); hz = dict(y_norm=round(hy / H, 4), kind="ground")
        supp = [dict(name="marsh grass band", layer="vegetation", box_px=[0, int(top.min()), W, H]), dict(name="warm sky glow", layer="sky", box_px=[0, 0, W, int(0.3 * H)])]
    else:
        trunk = (V < 90) & notsub; trunk = rmspecks(cv2.morphologyEx(trunk.astype(np.uint8), cv2.MORPH_CLOSE, disk(2)) > 0, 200)
        green = (Hh > 25) & (Hh < 50) & (Ss > 120) & (yy > 330) & notsub & ~trunk
        ochre = (Hh >= 10) & (Hh < 24) & (Ss > 120) & (V > 150) & notsub & ~trunk & (yy < 470)
        skyc = ((Hh > 85) & (Hh < 110)) | ((Ss < 60) & (V > 190)); sky = skyc & notsub & ~trunk
        cls = -np.ones((H, W), int); cls[sky] = 0; cls[ochre] = 1; cls[green] = 2; cls[trunk] = 3
        cls = fill_regions(cls, None); cls = smooth_cls(cls, 5); cls[sub] = -1
        for i, nm in enumerate(["sky", "hills", "ground", "vegetation"]): layers[nm] = rmspecks(cls == i, 60)
        gt = layers["ground"]; top = np.array([np.argmax(gt[:, x]) if gt[:, x].any() else H for x in range(W)], float); hz = dict(y_norm=round(float(np.median(top)) / H, 3), kind="ground")
        for nm, key, lay in [("left trunk", "vegetation", None), ("right trunk (forked)", "vegetation", None)]: pass
        vl, nv = ndi.label(layers["vegetation"]); 
        for i in range(1, nv+1):
            yv, xv = np.where(vl == i)
            if len(xv) > 800: supp.append(dict(name="tree trunk", layer="vegetation", box_px=[int(xv.min()), int(yv.min()), int(xv.max()), int(yv.max())]))
        supp += [dict(name="clouds", layer="sky", box_px=[60, 55, 512, 215]), dict(name="ochre hills", layer="hills", box_px=[0, 215, 512, 400])]
    for nm, m in layers.items(): save(d, nm, m)
    json.dump(hz, open(d + "/layers/horizon.json", "w")); json.dump(supp, open(d + "/layers/supporting.json", "w"), indent=1)
    meta = dict(id=k, source_candidate=P["src"], faces=P["faces"], piece_mm=[300, 300], image_px=[W, H], mm_per_px_long_side_300mm=round(pxmm, 4),
                maker_inputs=dict(model="nielsr/slimsam-77-uniform", subject_box_px=P["box"], positive_points_px=P["pos"], negative_points_px=P["neg"], multimask_index_chosen=PICK[k], iou_scores=P["iou"],
                                  cleanup="close r1, fill holes, drop specks < 40 px", scene_layers="colour/row rules (HSV) + nearest-label fill, no SAM"),
                lines=dict(detectors="PiDiNet(table5)+TEED max-fused, skeletonised; _all: response>0.30, inside silhouette eroded 3px; strong: hysteresis 0.5/0.85 on fused response, components >=8 mm long (17 px) with mean response>=0.6"),
                layers=sorted(os.listdir(d + "/layers")))
    json.dump(meta, open(d + "/meta.json", "w"), indent=1)
    # overlay
    pal = dict(subject=(255, 40, 40), legs=(255, 255, 0), water=(40, 120, 255), reeds=(0, 200, 80), vegetation=(0, 200, 80), ground=(160, 110, 40), sky=(120, 200, 255), hills=(230, 150, 30))
    ov = S.astype(np.float32).copy()
    for nm in ["sky", "water", "ground", "hills", "reeds", "vegetation", "subject"]:
        p = f"{d}/layers/{nm}.png"
        if os.path.exists(p): m = cv2.imread(p, 0) > 0; ov[m] = 0.55 * ov[m] + 0.45 * np.array(pal[nm])
    ov = ov.astype(np.uint8)
    for nm, col in [("subject_lines_all", (255, 200, 0)), ("subject_lines", (255, 255, 255))]:
        m = cv2.imread(f"{d}/layers/{nm}.png", 0) > 0; ov[m] = col
    if os.path.exists(d + "/layers/legs.png"): ov[cv2.imread(d + "/layers/legs.png", 0) > 0] = (255, 255, 0)
    Image.fromarray(ov).save(d + "/layers_overlay.png"); print(k, "done", hz, {n: int(m.sum()) for n, m in layers.items()}, "lines", int(allm.sum()), int(strong.sum()), flush=True)
