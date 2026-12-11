"""Model wrappers (CPU). Each call records its wall time in TIMES."""
import os, time, numpy as np, torch
os.environ.setdefault("HF_HUB_OFFLINE", "1")
torch.set_num_threads(4)
from PIL import Image
TIMES = {}
def tick(name, t0): TIMES[name] = TIMES.get(name, 0.0) + time.time() - t0

_dino = _sam = _depth = None
def dino():
    global _dino
    if _dino is None:
        from transformers import AutoProcessor, AutoModelForZeroShotObjectDetection
        n = "IDEA-Research/grounding-dino-tiny"
        _dino = (AutoProcessor.from_pretrained(n), AutoModelForZeroShotObjectDetection.from_pretrained(n).eval())
    return _dino

def _nms(dets, thr=0.5):
    dets = sorted(dets, key=lambda d: -d["score"]); keep = []
    for d in dets:
        ok = True
        for k in keep:
            if k["label"] == d["label"] and iou(k["box"], d["box"]) > thr: ok = False; break
        if ok: keep.append(d)
    return keep
def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    i = ix * iy; u = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - i
    return i / max(u, 1e-9)

def detect(im, labels, thr=0.25, tiles=False, side=800):
    """Grounding DINO. labels: list of single nouns. Returns [{box,score,label}] in source px.
    Phrase labels are mapped back to the single noun in `labels` that they contain (first match)."""
    t0 = time.time(); p, m = dino(); W, H = im.size
    text = ". ".join(labels) + "."
    wins = [(0, 0, W, H)]
    if tiles and max(W, H) >= 1000:
        for fx in (0, 1):
            for fy in (0, 1):
                w, h = int(W * 0.6), int(H * 0.6); wins.append((int(fx * (W - w)), int(fy * (H - h)), int(fx * (W - w)) + w, int(fy * (H - h)) + h))
    out = []
    for (x0, y0, x1, y1) in wins:
        c = im.crop((x0, y0, x1, y1)); sc = side / max(c.size); c2 = c.resize((max(1, int(c.size[0]*sc)), max(1, int(c.size[1]*sc))))
        inp = p(images=c2, text=text, return_tensors="pt")
        with torch.no_grad(): o = m(**inp)
        ids = inp.input_ids[0].tolist(); lg = o.logits[0].sigmoid()          # (queries, tokens)
        # per-noun score = max over the noun's own tokens (the stock post-processor returns merged phrases)
        pos = {}
        for n in labels:
            t = p.tokenizer(n, add_special_tokens=False).input_ids; L = len(t)
            for i in range(len(ids) - L + 1):
                if ids[i:i+L] == t: pos.setdefault(n, []).extend(range(i, i+L)); break
        ns = [n for n in labels if n in pos]
        sc_ = torch.stack([lg[:, pos[n]].max(1).values for n in ns], 1)   # (queries, nouns)
        best, bi = sc_.max(1); keep = (best >= thr).nonzero().flatten().tolist()
        cx = o.pred_boxes[0]
        for q in keep:
            cxn, cyn, wn, hn = cx[q].tolist(); w2, h2 = c2.size
            bb = [(cxn-wn/2)*w2/sc + x0, (cyn-hn/2)*h2/sc + y0, (cxn+wn/2)*w2/sc + x0, (cyn+hn/2)*h2/sc + y0]
            bb = [max(0, bb[0]), max(0, bb[1]), min(W, bb[2]), min(H, bb[3])]
            out.append(dict(box=[float(v) for v in bb], score=float(best[q]), label=ns[bi[q]]))
    tick("dino", t0); return _nms(out)

def sam():
    global _sam
    if _sam is None:
        from transformers import SamModel, SamProcessor
        n = "nielsr/slimsam-77-uniform"; _sam = (SamProcessor.from_pretrained(n), SamModel.from_pretrained(n).eval())
    return _sam
def sam_embed(im):
    t0 = time.time(); p, m = sam()
    inp = p(images=im, return_tensors="pt")
    with torch.no_grad(): e = m.get_image_embeddings(inp["pixel_values"])
    tick("sam_embed", t0); return dict(e=e, orig=inp["original_sizes"], resh=inp["reshaped_input_sizes"], im=im)
def sam_mask(E, box=None, pos=(), neg=()):
    """returns (masks[3] bool, iou[3])"""
    t0 = time.time(); p, m = sam()
    pts = list(pos) + list(neg); lab = [1]*len(pos) + [0]*len(neg)
    kw = {}
    if box is not None: kw["input_boxes"] = [[list(map(float, box))]]
    if pts: kw["input_points"] = [[ [list(map(float, q)) for q in pts] ]]; kw["input_labels"] = [[lab]]
    inp = p(images=E["im"], **kw, return_tensors="pt")
    with torch.no_grad():
        o = m(image_embeddings=E["e"], **{k: v for k, v in inp.items() if k in ("input_boxes", "input_points", "input_labels")}, multimask_output=True)
    ms = p.image_processor.post_process_masks(o.pred_masks.cpu(), inp["original_sizes"], inp["reshaped_input_sizes"])[0][0].numpy()
    tick("sam_mask", t0); return ms.astype(bool), o.iou_scores.cpu().numpy().ravel()

def depth(im):
    """Depth Anything V2 small. Returns float [0,1], 1 = NEAR."""
    global _depth
    t0 = time.time()
    if _depth is None:
        from transformers import AutoImageProcessor, AutoModelForDepthEstimation
        n = "depth-anything/Depth-Anything-V2-Small-hf"; _depth = (AutoImageProcessor.from_pretrained(n), AutoModelForDepthEstimation.from_pretrained(n).eval())
    p, m = _depth
    inp = p(images=im, return_tensors="pt")
    with torch.no_grad(): d = m(**inp).predicted_depth
    d = torch.nn.functional.interpolate(d[None], size=im.size[::-1], mode="bicubic", align_corners=False)[0, 0].numpy()
    d = (d - np.percentile(d, 1)) / (np.percentile(d, 99) - np.percentile(d, 1) + 1e-9)
    tick("depth", t0); return np.clip(d, 0, 1)
