"""Segmentation arms for DCT23 Workstream 1: identical maker.json box/click prompts into
three interchangeable segmenters, SlimSAM/current (arm A), SAM 2.1 Large (arm B), and
BiRefNet (arm C, no-prompt salient-object — see note below). Each arm returns a boolean
mask at the input image's native resolution plus a small info dict (never fabricated:
load/infer times and the model's own score where one exists).

BiRefNet takes no box/click prompt; it is a no-prompt salient-object model (this is the
whole point of including it per docs/DCT_DISCOVERY.md's follow-up question: does no-prompt
subject-finding recover failures that box+click segmentation does not). The identical
maker.json prompt is still recorded per id for arms A/B and for the blind review sheets.
"""
import time

import cv2
import numpy as np
import torch
from PIL import Image
from scipy import ndimage as ndi

torch.set_num_threads(2)


def _keep_main_component(mask, clicks_xy):
    """From a (possibly multi-blob) mask, keep the component nearest the click prompts,
    falling back to the largest. Ported from explore/phase4/stage_mammals/seg.py so the
    same tie-break rule applies to SAM-family masks here."""
    m = mask.astype(np.uint8)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(m)
    if n < 2:
        return m.astype(bool)
    cnt = np.zeros(n)
    for x, y in clicks_xy:
        x = int(np.clip(x, 0, m.shape[1] - 1))
        y = int(np.clip(y, 0, m.shape[0] - 1))
        for r in (0, 6, 12):
            sub = labels[max(y - r, 0):y + r + 1, max(x - r, 0):x + r + 1]
            v = np.bincount(sub.ravel(), minlength=n)
            v[0] = 0
            if v.sum():
                cnt[np.argmax(v)] += 1
                break
    cnt[0] = -1
    score = cnt * 1e9 + stats[:, 4]
    score[0] = -1
    k = int(np.argmax(score))
    return (labels == k)


class _SamArm:
    """Shared loader/runner for the two SAM-family arms (SlimSAM via SamModel/SamProcessor,
    SAM2.1 via Sam2Model/Sam2Processor). Box prompt is required (matches maker.json); click
    prompts are used as positive points only to break ties among the model's own mask
    proposals (see _keep_main_component), never as extra positive-point conditioning passed
    into the model itself, so the box-only IoU numbers in docs/research/dct_bench_segmentation.md
    stay comparable across arms."""

    def __init__(self, repo, v2):
        self.v2 = v2
        t0 = time.time()
        if v2:
            from transformers import Sam2Model, Sam2Processor
            self.proc = Sam2Processor.from_pretrained(repo)
            self.model = Sam2Model.from_pretrained(repo).eval()
        else:
            from transformers import SamModel, SamProcessor
            self.proc = SamProcessor.from_pretrained(repo)
            self.model = SamModel.from_pretrained(repo).eval()
        self.load_s = time.time() - t0

    @torch.no_grad()
    def segment(self, image_rgb, box, clicks):
        pil = Image.fromarray(image_rgb)
        t0 = time.time()
        names = [name for name, _ in clicks]
        points = [xy for _, xy in clicks]
        core = [xy for name, xy in clicks if name.startswith(("eye", "nose"))]
        body = [xy for name, xy in clicks if name.startswith(("eye", "nose", "hoof", "paw", "tail", "ear"))]
        variants = (("box", []), ("box+core", core), ("box+body", body))
        candidates = []
        for variant, positive in variants:
            proc_args = {"images": pil, "input_boxes": [[list(map(float, box))]]}
            if positive:
                proc_args["input_points"] = [[list(map(lambda p: list(map(float, p)), positive))]]
                proc_args["input_labels"] = [[list(map(lambda _: 1, positive))]]
            inp = self.proc(**proc_args, return_tensors="pt")
            out = self.model(**inp, multimask_output=True)
            if self.v2:
                masks = self.proc.post_process_masks(out.pred_masks.cpu(), inp["original_sizes"])[0]
            else:
                masks = self.proc.image_processor.post_process_masks(
                    out.pred_masks.cpu(), inp["original_sizes"], inp["reshaped_input_sizes"]
                )[0]
            masks = masks[0].numpy().astype(bool)
            scores = out.iou_scores.detach().cpu().numpy().reshape(-1)
            for k in range(masks.shape[0]):
                candidates.append((variant, k, _keep_main_component(masks[k], points), float(scores[k])))

        h, w = image_rgb.shape[:2]
        lab = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
        x0, y0, x1, y1 = [int(v) for v in box]
        box_area = max(1, (x1 - x0) * (y1 - y0))
        ring = np.zeros((h, w), bool)
        gap = max(int(0.04 * max(x1 - x0, y1 - y0)), 8)
        ring[max(y0 - gap, 0):min(y1 + gap, h), max(x0 - gap, 0):min(x1 + gap, w)] = True
        ring[max(y0, 0):y1, max(x0, 0):x1] = False
        if ring.sum() < 2000:
            ring[:] = False
            ring[:gap] = True
            ring[-gap:] = True
            ring[:, :gap] = True
            ring[:, -gap:] = True
        background = np.median(lab[ring], axis=0)
        core_points = core or points
        best = None
        for variant, k, mask, model_score in candidates:
            if mask.sum() < 500:
                continue
            ys, xs = np.nonzero(mask)
            area = float(mask.sum())
            tol = max(int(0.02 * np.hypot(x1 - x0, y1 - y0)), 8)
            coverage = float(np.mean([
                mask[max(y - tol, 0):y + tol + 1, max(x - tol, 0):x + tol + 1].any()
                for x, y in core_points
            ]))
            coverage_all = float(np.mean([
                mask[max(y - tol, 0):y + tol + 1, max(x - tol, 0):x + tol + 1].any()
                for x, y in points
            ]))
            background_fraction = float((np.linalg.norm(lab[ys, xs] - background, axis=1) < 16).mean())
            fill = area / ((xs.max() - xs.min() + 1) * (ys.max() - ys.min() + 1))
            box_fraction = area / box_area
            score = (
                coverage * 1.5 + coverage_all * 2.5 + model_score
                - background_fraction * 3
                - (1.0 if fill > 0.7 else 0.0)
                - 3 * max(0.0, box_fraction - 0.55)
                - (1.0 if area > 0.85 * w * h else 0.0)
            )
            if best is None or score > best[0]:
                best = (score, variant, k, mask, model_score, coverage, box_fraction)
        if best is None:
            raise RuntimeError("all SlimSAM/SAM2 mask candidates were degenerate")
        score, variant, k, mask, model_score, coverage, box_fraction = best
        mask = ndi.binary_fill_holes(mask).astype(bool)
        return mask, {
            "route": f"{variant} mult{k}",
            "model_score": model_score,
            "model_score_kind": "predicted_iou",
            "selection_score": score,
            "click_coverage": coverage,
            "box_fraction": box_fraction,
            "prompt_names": names,
            "infer_s": time.time() - t0,
            "load_s": self.load_s,
        }


class _BiRefNetArm:
    """BiRefNet via AutoModelForImageSegmentation(trust_remote_code=True); 1024x1024
    salient-object model, no box/click input. Matches the handler.py pattern cached
    alongside the model weights (ZhengPeng7/BiRefNet_lite snapshot)."""

    RES = (1024, 1024)

    def __init__(self, repo):
        from transformers import AutoModelForImageSegmentation
        t0 = time.time()
        self.model = AutoModelForImageSegmentation.from_pretrained(repo, trust_remote_code=True).eval()
        self.load_s = time.time() - t0

    @torch.no_grad()
    def segment(self, image_rgb, box, clicks):
        from torchvision import transforms
        pil = Image.fromarray(image_rgb).convert("RGB")
        tr = transforms.Compose([
            transforms.Resize(self.RES),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ])
        x = tr(pil).unsqueeze(0)
        t0 = time.time()
        pred = self.model(x)[-1].sigmoid()[0, 0].numpy()   # (1024,1024) in [0,1]
        infer_s = time.time() - t0
        h, w = image_rgb.shape[:2]
        alpha = cv2.resize(pred, (w, h), interpolation=cv2.INTER_LINEAR)
        mask = alpha > 0.5
        clicks_xy = [xy for _, xy in clicks]
        if clicks_xy:
            mask = _keep_main_component(mask, clicks_xy)
        return mask, {"route": "no_prompt_salient", "model_score": float(alpha.mean()),
                      "model_score_kind": "mean_sigmoid_probability",
                      "infer_s": infer_s, "load_s": self.load_s}


_CACHE = {}


def get_arm(name):
    """Lazily construct and cache (per process) one arm's model. Raises a plain Exception
    with the underlying message on load failure — callers must catch this and record it,
    never hide it."""
    if name in _CACHE:
        return _CACHE[name]
    import common
    repo = common.ARM_MODEL_ID[name]
    if name == "slimsam":
        arm = _SamArm(repo, v2=False)
    elif name == "sam2_large":
        arm = _SamArm(repo, v2=True)
    elif name == "birefnet":
        arm = _BiRefNetArm(repo)
    else:
        raise ValueError(f"unknown arm {name!r}")
    _CACHE[name] = arm
    return arm


def segment(arm_name, image_rgb, box, clicks):
    """image_rgb: HxWx3 uint8 numpy array. box: [x0,y0,x1,y1] in image pixels (required
    for slimsam/sam2_large; ignored by birefnet, which has no box input). clicks: list of
    (name, (x, y)) in image pixels, used only to disambiguate SAM's own mask candidates.
    Returns (mask: bool HxW ndarray, info: dict)."""
    arm = get_arm(arm_name)
    return arm.segment(image_rgb, box, clicks)

