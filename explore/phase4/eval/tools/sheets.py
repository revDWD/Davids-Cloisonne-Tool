"""Contact sheets -> eval/sheets/<id>.jpg (about 2400 px wide) and eval/sheets/group_<group>.jpg.
One picture per sheet: source + three renders in a 2x2 grid (source, minimalist / japanese / nouveau),
labelled; a thin footer carries id, label and the key build numbers. Group sheets: small thumbnails,
one row per picture (source + three renders). Reads eval/measured/build.csv if present.
"""
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
import csv, os
from PIL import Image, ImageDraw, ImageFont
from common import *

FD = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
def font(n): return ImageFont.truetype(FD, n)

def fit(im, w, h, bg=(255, 255, 255)):
    im = im.convert("RGB"); im.thumbnail((w, h), Image.LANCZOS)
    c = Image.new("RGB", (w, h), bg); c.paste(im, ((w - im.width) // 2, (h - im.height) // 2)); return c

def main():
    info, _ = label_info()
    ps = [p for p in plates() if p["id"] in info]
    build = {}
    bp = os.path.join(P4, "eval", *(["tools", "validation"] if mode() == "phase3" else []), "measured", "build.csv")
    if os.path.exists(bp):
        for r in csv.DictReader(open(bp)): build[(r["id"], r["style"])] = r
    sd = os.path.join(P4, "eval", "sheets" if mode() == "phase4" else "tools/validation/sheets"); os.makedirs(sd, exist_ok=True)
    ids = sorted({p["id"] for p in ps}); by = {(p["id"], p["style"]): p for p in ps}
    cell = 1180; gap = 20; head = 56; foot = 150; W = 2 * cell + 3 * gap
    thumbs = {}
    for i in ids:
        v = info[i]
        src = Image.open(v["source"]) if os.path.exists(v["source"]) else None
        tiles = [("source", src, "")]
        for s in STYLES:
            p = by.get((i, s))
            r = build.get((i, s))
            cap = ""
            if r:
                cap = f"{r['band']}  cells {r['cells']}  wires {r['wires']}  {r['wire_m']} m  min cell {r['smallest_cell_mm2']} mm2  <10 mm {r['pieces_under_10mm']}"
            tiles.append((s, Image.open(p["render"]) if p else None, cap))
        thumbs[i] = tiles
        sh = Image.new("RGB", (W, gap + 2 * (head + cell + gap) + foot), (245, 245, 245))
        d = ImageDraw.Draw(sh)
        for k, (name, im, cap) in enumerate(tiles):
            x = gap + (k % 2) * (cell + gap); y = gap + (k // 2) * (head + cell + gap)
            d.text((x, y + 8), {"source": "source picture"}.get(name, name.capitalize()), fill=(20, 20, 20), font=font(34))
            if im is not None: sh.paste(fit(im, cell, cell), (x, y + head))
            else: d.rectangle([x, y + head, x + cell, y + head + cell], outline=(180, 0, 0)); d.text((x + 20, y + head + 20), "no plate", fill=(180, 0, 0), font=font(30))
        y = gap + 2 * (head + cell + gap)
        d.text((gap, y + 10), f"{i}   label: {v['label']}   group: {v['group']}", fill=(60, 60, 60), font=font(24))
        for k, (name, im, cap) in enumerate(tiles[1:]):
            d.text((gap, y + 50 + k * 30), f"{name:11s} {cap}", fill=(90, 90, 90), font=font(20))
        sh.save(os.path.join(sd, f"{i}.jpg"), quality=88)
    groups = {}
    for i in ids: groups.setdefault(info[i]["group"], []).append(i)
    t = 360
    for g, lst in groups.items():
        sh = Image.new("RGB", (4 * t + 5 * 10 + 200, len(lst) * (t + 10) + 10), (245, 245, 245)); d = ImageDraw.Draw(sh)
        for r, i in enumerate(lst):
            y = 10 + r * (t + 10)
            d.text((8, y + t // 2 - 12), i[:20], fill=(40, 40, 40), font=font(16))
            for k, (name, im, cap) in enumerate(thumbs[i]):
                if im is not None: sh.paste(fit(im, t, t), (200 + 10 + k * (t + 10), y))
        sh.save(os.path.join(sd, f"group_{g}.jpg"), quality=85)
    print("wrote", len(ids), "sheets and", len(groups), "group sheets to", sd)

main()
