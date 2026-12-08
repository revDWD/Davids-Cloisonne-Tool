"""Post-process raw T2I images into the final test set, build manifest + contact sheet."""
import json, os, shutil, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
D = os.path.dirname(os.path.abspath(__file__)) + "/testset"
meta = {m["id"]: m for m in json.load(open(D + "/raw/t2i_meta.json"))}
LIC = "stabilityai/sd-turbo: Stability AI research artifact (model card gives no SPDX licence; commercial use requires stability.ai/license). Internal research only, never shipped."
rng = np.random.default_rng(7)

def phone_scan(img_path, out, seed):
    r = np.random.default_rng(seed)
    g = cv2.imread(img_path, 0).astype(np.float32)
    g = cv2.resize(g, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    h, w = g.shape
    lo, hi = np.percentile(g, 1), np.percentile(g, 70)           # paper = bright majority, ink = dark tail
    g = np.clip((g - lo) / max(hi - lo, 1), 0, 1)
    ink = 1 - g
    # line-weight variation: low-frequency field blends thin and thickened ink
    field = cv2.GaussianBlur(r.random((h // 64 + 2, w // 64 + 2)).astype(np.float32), (0, 0), 1)
    field = cv2.resize(field, (w, h), interpolation=cv2.INTER_CUBIC); field = (field - field.min()) / (field.max() - field.min())
    thick = cv2.dilate(ink, np.ones((3, 3), np.uint8)); thin = cv2.erode(ink, np.ones((2, 2), np.uint8))
    ink = field * thick + (1 - field) * thin
    ink = cv2.GaussianBlur(ink, (0, 0), 1.0)
    # paper: warm tint, fibre noise, blotchy grain
    fibre = cv2.GaussianBlur(r.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 1.2) * 9
    blot = cv2.resize(cv2.GaussianBlur(r.normal(0, 1, (h // 16, w // 16)).astype(np.float32), (0, 0), 2), (w, h)) * 14
    paper = np.stack([np.full((h, w), 214), np.full((h, w), 232), np.full((h, w), 240)], -1).astype(np.float32) + (fibre + blot)[..., None]
    col = np.array([60, 48, 45], np.float32)                       # ink colour (BGR-ish bluish-black)
    img = paper * (1 - ink[..., None]) + col * ink[..., None] * 0.9 + paper * ink[..., None] * 0.1
    # uneven lighting: directional gradient + vignette + a soft shadow band
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    light = 0.86 + 0.18 * (xx / w * 0.8 + (1 - yy / h) * 0.5) / 1.3
    light *= 1 - 0.28 * (((xx - w / 2) / w) ** 2 + ((yy - h / 2) / h) ** 2) * 2
    band = np.exp(-((xx - 0.15 * w - 0.2 * yy) ** 2) / (2 * (0.06 * w) ** 2)); light *= 1 - 0.15 * band
    img = img * light[..., None]
    # perspective + rotation, on a slightly darker desk
    s = 0.04 * min(h, w)
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]]); dst = src + r.uniform(-s, s, (4, 2)).astype(np.float32) + np.float32([s, s]) * 1.2
    M = cv2.getPerspectiveTransform(src, dst)
    W, H = int(w + 2.6 * s), int(h + 2.6 * s)
    img = cv2.warpPerspective(img, M, (W, H), borderMode=cv2.BORDER_CONSTANT, borderValue=(70, 80, 95))
    img = cv2.GaussianBlur(img, (0, 0), 0.7) + r.normal(0, 3, img.shape)
    cv2.imwrite(out, np.clip(img, 0, 255).astype(np.uint8))

manifest = []
for id_, m in meta.items():
    src = f"{D}/raw/{id_}.png"; dst = f"{D}/{id_}.png"
    if m["cls"] == "hand_drawing":
        phone_scan(src, dst, hash(id_) % 1000)
        how = "T2I line art (sd-turbo) -> OpenCV phone-scan simulation: contrast stretch, line-weight variation, paper fibre/blotch texture, uneven lighting, shadow band, perspective/rotation, blur+sensor noise; 2x upscaled"
    else:
        shutil.copy(src, dst); how = "text-to-image, sd-turbo, no post-processing"
    manifest.append(dict(id=id_, cls=m["cls"], file=f"{id_}.png", how_made=how, prompt=m["prompt"], seed=m["seed"], model=m["model"], steps=m["steps"], gen_res=m["res"], gen_seconds_cpu=m["seconds"], generator_licence=LIC))
svgs = [("svg_leaf_branch", "svg_art", "800x800: branch, leaves, two birds, berries (strokes+fills)", "hand-written SVG"),
        ("svg_waves_mountain", "svg_art", "1000x700: sun, mountains, pines, waves, gulls (strokes+fills)", "hand-written SVG"),
        ("logo_tree_circle", "logo", "600x600: tree in a circle, flat two-colour mark", "hand-written SVG"),
        ("logo_leaf_monogram", "logo", "600x600: leaf with M monogram, flat mark", "hand-written SVG")]
for id_, cls, desc, how in svgs:
    shutil.copy(f"{D}/svg/{id_}.png", f"{D}/{id_}.png")
    manifest.append(dict(id=id_, cls=cls, file=f"{id_}.png", svg=f"svg/{id_}.svg", how_made=f"{how} ({desc}); PNG rendered with Playwright Chromium", prompt=None, seed=None, model=None, generator_licence="original work by the agent; no third-party material; free to use"))
json.dump(dict(note="All images original. See generator_licence for T2I outputs.", images=manifest), open(D + "/manifest.json", "w"), indent=1)

# contact sheet
T = 300; cols = 4; rows = (len(manifest) + cols - 1) // cols
sheet = Image.new("RGB", (cols * T, rows * (T + 34)), "white"); dr = ImageDraw.Draw(sheet)
for i, m in enumerate(manifest):
    im = Image.open(f"{D}/{m['file']}").convert("RGB"); im.thumbnail((T - 8, T - 8))
    x, y = (i % cols) * T, (i // cols) * (T + 34)
    sheet.paste(im, (x + 4 + (T - 8 - im.width) // 2, y + 4))
    dr.text((x + 6, y + T + 2), f"{m['id']}", fill="black"); dr.text((x + 6, y + T + 16), f"[{m['cls']}]", fill=(90, 90, 90))
sheet.save(D + "/contact_sheet.png")
print(len(manifest), "images")
