#!/usr/bin/env python
"""Realistic cloisonne preview: coloured sand cells + raised gold wire.
Inputs: harness outputs (<name>_labels.png, <name>_wires.json), source image, colour plan.
Usage: render_cloisonne.py --harness DIR/NAME --source img.png --out OUTPREFIX [--mode sample|palette]
        [--palette minimal|japanese|nouveau] [--jars 10] [--overrides plan.json] [--wire-mm 0.8] [--no-border] [--px 1600] [--seed 1]
Outputs: OUT_preview.png (render + stats card), OUT_render.png, OUT_wire.png, OUT_plan.json
Overrides JSON: {"cells": {"12": "#aabbcc"}, "layers": [{"mask": "mask.png", "color": "#223355", "min_cover": 0.5, "invert": false}], "palette_add": ["#hex"]}
  (mask: grayscale PNG, any size, >127 = in layer; a cell is in the layer when >= min_cover of its pixels are in the mask. Later layers win.)"""
import argparse, json, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

PALETTES = {
 "minimal":  {"cream": "#F2EBDD", "sage": "#A9B8A0", "dusty blue": "#8FA7B8", "stone": "#C9C5BC", "charcoal": "#4A4A4A", "clay": "#C98B6B"},
 "japanese": {"indigo": "#1F2F4F", "ink": "#1C1C1E", "rice paper": "#EFE6D2", "persimmon": "#D9622B", "moss": "#6B7A3A", "gold ochre": "#C99A2E",
              "pale sea": "#9DB4AE", "vermilion": "#B3302A", "ash": "#8A8A84"},
 "nouveau":  {"teal": "#1F6F6B", "amber": "#D9A03A", "olive": "#6F7332", "plum": "#5E2A4F", "cream": "#EFE3C2", "terracotta": "#B4572F",
              "sage": "#9CA989", "deep green": "#284B35", "dust rose": "#C78F8A"},
}
def hex2rgb(h): h = h.lstrip("#"); return np.array([int(h[i:i+2], 16) for i in (0, 2, 4)], np.float32)
def rgb2hex(c): return "#%02X%02X%02X" % tuple(int(round(v)) for v in np.clip(c, 0, 255))
def lab(rgb): return cv2.cvtColor(np.asarray(rgb, np.uint8).reshape(-1, 1, 3), cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32)

def load_labels(path):
    a = np.array(Image.open(path).convert("RGB")).astype(np.int64)
    L = a[..., 0] + 256 * a[..., 1] + 65536 * a[..., 2]
    if (L == 0).any():                       # wire pixels: take the nearest cell so every cell reaches the wire centre
        idx = ndi.distance_transform_edt(L == 0, return_distances=False, return_indices=True)
        L = L[idx[0], idx[1]]
    return L.astype(np.int32)

def cell_colours(L, src, ids):
    """median source colour per cell (source stretched to the label grid)."""
    img = np.array(src.convert("RGB").resize((L.shape[1], L.shape[0]), Image.LANCZOS))
    order = np.argsort(L.ravel(), kind="stable"); sl = L.ravel()[order]; flat = img.reshape(-1, 3)[order]
    bounds = np.searchsorted(sl, ids), np.searchsorted(sl, ids, side="right")
    return {int(i): np.median(flat[a:b], axis=0) for i, a, b in zip(ids, *bounds) if b > a}

def kmeans_jars(cols, areas, n, iters=25):
    ids = list(cols); X = lab(np.stack([cols[i] for i in ids])); w = np.array([areas[i] for i in ids], np.float32)
    n = min(n, len(ids)); cen = [X[np.argmax(w)]]
    for _ in range(n - 1):                    # weighted k-means++ (deterministic: farthest-weighted)
        d = np.min([((X - c) ** 2).sum(1) for c in cen], axis=0) * w; cen.append(X[np.argmax(d)])
    cen = np.array(cen)
    for _ in range(iters):
        a = np.argmin(((X[:, None] - cen[None]) ** 2).sum(2), axis=1)
        for k in range(n):
            m = a == k
            if m.any(): cen[k] = (X[m] * w[m, None]).sum(0) / w[m].sum()
    a = np.argmin(((X[:, None] - cen[None]) ** 2).sum(2), axis=1)
    jars = []
    for k in range(n):                        # jar colour = area-weighted mean of member source colours (a real colour)
        m = a == k
        if m.any(): jars.append(np.average(np.stack([cols[ids[j]] for j in np.where(m)[0]]), axis=0, weights=w[m]))
    jars = np.array(jars); la = lab(jars)
    return {i: int(np.argmin(((la - lab(cols[i])) ** 2).sum(1))) for i in ids}, jars, None

def nearest_palette(cols, pal):
    names = list(pal); P = np.stack([hex2rgb(pal[n]) for n in names]); lp = lab(P)
    return {i: int(np.argmin(((lp - lab(c)) ** 2).sum(1))) for i, c in cols.items()}, P, names

def apply_overrides(plan, L, spec, areas):
    for k, v in spec.get("cells", {}).items(): plan[int(k)] = hex2rgb(v)
    for lay in spec.get("layers", []):
        m = np.array(Image.open(lay["mask"]).convert("L").resize((L.shape[1], L.shape[0]), Image.NEAREST)) > 127
        if lay.get("invert"): m = ~m
        ids = np.unique(L); cover = ndi.mean(m.astype(np.float32), labels=L, index=ids)
        for i, c in zip(ids, cover):
            if c >= lay.get("min_cover", 0.5) and int(i) in plan: plan[int(i)] = hex2rgb(lay["color"])
    return plan

def lines_mask(polys, scale, shape, width_px, ss=3):
    H, W = shape; m = np.zeros((H * ss, W * ss), np.uint8); t = max(1, int(round(width_px * ss)))
    for p in polys:
        pts = (np.array(p, np.float64) * scale * ss).round().astype(np.int32).reshape(-1, 1, 2)
        if len(pts) > 1: cv2.polylines(m, [pts], False, 255, t, cv2.LINE_AA)
    return cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255

def gold_shade(m, width_px):
    """raised round wire: height profile from the mask, lit from the top-left."""
    h = cv2.GaussianBlur(m, (0, 0), max(0.6, width_px * 0.30))
    gx = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3)
    k = 1.0 / (np.abs(h).max() + 1e-6) * 2.2
    nx, ny = -gx * k * width_px, -gy * k * width_px; nz = np.ones_like(nx); n = np.sqrt(nx**2 + ny**2 + nz**2)
    l = np.array([-0.55, -0.6, 0.58]); l /= np.linalg.norm(l)
    diff = np.clip((nx * l[0] + ny * l[1] + nz * l[2]) / n, 0, 1)
    spec = np.clip((nx * -0.3 + ny * -0.35 + nz * 0.9) / n, 0, 1) ** 24
    ridge = np.clip(cv2.GaussianBlur(m, (0, 0), max(0.5, width_px * 0.2)), 0, 1) ** 3
    base = np.array([201, 160, 52], np.float32); hi = np.array([255, 233, 150], np.float32); lo = np.array([112, 80, 20], np.float32)
    t = np.clip(diff[..., None] * 1.15 - 0.2 + ridge[..., None] * 0.25, 0, 1.2)
    col = np.where(t < 0.55, lo + (base - lo) * (t / 0.55), base + (hi - base) * np.clip((t - 0.55) / 0.65, 0, 1))
    return np.clip(col + spec[..., None] * 90, 0, 255)

def sand(L_out, colour_img, rng, grain):
    H, W = L_out.shape
    g = rng.normal(0, 1, (H, W)).astype(np.float32)
    g = cv2.GaussianBlur(g, (0, 0), 0.7) * 2.2 + rng.normal(0, 0.35, (H, W)).astype(np.float32)     # fine grains
    low = cv2.GaussianBlur(rng.normal(0, 1, (H // 6 + 1, W // 6 + 1)).astype(np.float32), (0, 0), 3)
    low = cv2.resize(low, (W, H), interpolation=cv2.INTER_CUBIC) * 4                                  # clumping / mottling
    spk = (rng.random((H, W)) > 0.985).astype(np.float32) * rng.choice([-1, 1], (H, W)) * 0.5        # odd light/dark grains
    jitter = rng.normal(1, 0.025, int(L_out.max()) + 1).astype(np.float32)[L_out]                    # per-cell batch variation
    return np.clip(colour_img * jitter[..., None] + (g * 9 + low * 4 + spk * 22 * np.abs(g))[..., None], 0, 255)

def font(sz):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf"):
        if os.path.exists(f): return ImageFont.truetype(f, sz)
    return ImageFont.load_default()

def stats_card(st, jars_used, width, px_h=230):
    card = Image.new("RGB", (width, px_h), (245, 240, 228)); d = ImageDraw.Draw(card); f, fb = font(20), font(24)
    lines = [f"cells {st['cells']}    wires {st['wires']}    wire length {st['wire_m']:.1f} m (incl. border)",
             f"smallest cell {st['smallest_mm2']:.1f} mm2    cells under 3 mm2: {st['under3']}    palette: {st['palette']} jars",
             f"piece {st['size_mm'][0]:g} x {st['size_mm'][1]:g} mm    wire {st['wire_mm']:g} mm    plan: {st['plan']}"]
    for i, t in enumerate(lines): d.text((24, 16 + i * 32), t, fill=(40, 36, 30), font=f if i else fb)
    x = 24; y = 130
    for rgb, share in jars_used[:14]:
        d.rectangle([x, y, x + 48, y + 48], fill=tuple(int(v) for v in rgb), outline=(60, 60, 60)); d.text((x, y + 52), f"{share:.0f}%", fill=(40, 36, 30), font=font(16)); x += 62
    return card

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--harness", required=True, help="DIR/NAME prefix of harness outputs")
    ap.add_argument("--source", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--mode", default="sample", choices=["sample", "palette"]); ap.add_argument("--palette", default="minimal")
    ap.add_argument("--jars", type=int, default=10); ap.add_argument("--overrides"); ap.add_argument("--wire-mm", type=float, default=0.8)
    ap.add_argument("--no-border", action="store_true"); ap.add_argument("--px", type=int, default=1600); ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--crop-source", help="x0,y0,x1,y1 fractions of the source that the harness window covers (default 0,0,1,1)")
    a = ap.parse_args(); rng = np.random.default_rng(a.seed)
    wj = json.load(open(a.harness + "_wires.json")); L = load_labels(a.harness + "_labels.png")
    Wmm, Hmm = wj["window_mm"]; scale = a.px / max(Wmm, Hmm); OW, OH = round(Wmm * scale), round(Hmm * scale)
    src = Image.open(a.source).convert("RGB")
    if a.crop_source:
        x0, y0, x1, y1 = map(float, a.crop_source.split(",")); w, h = src.size; src = src.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))
    ids = [c["id"] for c in wj["cells"]]; areas = {c["id"]: c["area_mm2"] for c in wj["cells"]}
    cols = cell_colours(L, src, np.array(ids))
    if a.mode == "sample": asg, P, names = kmeans_jars(cols, areas, a.jars); names = [f"jar{k+1}" for k in range(len(P))]
    else: asg, P, names = nearest_palette(cols, PALETTES[a.palette])
    plan = {i: P[k].copy() for i, k in asg.items()}
    if a.overrides: plan = apply_overrides(plan, L, json.load(open(a.overrides)), areas)
    # quantise override colours into the used-jar count
    used = {}
    for i, c in plan.items(): used.setdefault(rgb2hex(c), []).append(i)
    # render
    Lo = cv2.resize(L.astype(np.float32), (OW, OH), interpolation=cv2.INTER_NEAREST).astype(np.int32)
    lut = np.zeros((int(L.max()) + 1, 3), np.float32)
    for i, c in plan.items(): lut[i] = c
    base = sand(Lo, lut[Lo], rng, 1.0)
    wpx = a.wire_mm * scale
    polys = [w["points_mm"] for w in wj["walls"]]
    if not a.no_border:
        e = a.wire_mm / 2; polys.append([[e, e], [Wmm - e, e], [Wmm - e, Hmm - e], [e, Hmm - e], [e, e]])
    m = lines_mask(polys, scale, (OH, OW), wpx)
    # contact shadow on the sand, and a soft ambient occlusion around the wire
    sh = cv2.GaussianBlur(np.roll(np.roll(m, int(round(wpx * 0.35)), 0), int(round(wpx * 0.35)), 1), (0, 0), wpx * 0.6)
    ao = cv2.GaussianBlur(m, (0, 0), wpx * 1.2)
    sandimg = base * (1 - 0.45 * sh[..., None]) * (1 - 0.12 * ao[..., None])
    gold = gold_shade(m, wpx)
    out = sandimg * (1 - m[..., None]) + gold * m[..., None]
    out = np.clip(out, 0, 255).astype(np.uint8)
    wire = np.full((OH, OW, 3), (243, 236, 218), np.float32); wire = wire * (1 - 0.3 * sh[..., None]); wire = wire * (1 - m[..., None]) + gold * m[..., None]
    # stats
    chain_len = sum(w["length_mm"] for w in wj["wires"]) + (0 if a.no_border else 2 * (Wmm + Hmm))
    ar = sorted(areas.values()); tot = sum(ar)
    jars_used = sorted([(hex2rgb(h), 100 * sum(areas[i] for i in v) / tot) for h, v in used.items()], key=lambda t: -t[1])
    st = dict(cells=len(ids), wires=len(wj["wires"]) + (0 if a.no_border else 1), wire_m=chain_len / 1000, smallest_mm2=ar[0], under3=sum(x < 3 for x in ar),
              palette=len(used), size_mm=[Wmm, Hmm], wire_mm=a.wire_mm, plan=a.mode + (":" + a.palette if a.mode == "palette" else f":{a.jars} jars") + ("+overrides" if a.overrides else ""))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    Image.fromarray(out).save(a.out + "_render.png"); Image.fromarray(wire.clip(0, 255).astype(np.uint8)).save(a.out + "_wire.png")
    card = stats_card(st, jars_used, OW); prev = Image.new("RGB", (OW, OH + card.height)); prev.paste(Image.fromarray(out), (0, 0)); prev.paste(card, (0, OH))
    prev.save(a.out + "_preview.png")
    json.dump(dict(stats=st, palette=[dict(hex=h, cells=v) for h, v in used.items()], cell_colours={str(i): rgb2hex(c) for i, c in plan.items()}), open(a.out + "_plan.json", "w"), indent=1)
    print(json.dumps(st))
main()
