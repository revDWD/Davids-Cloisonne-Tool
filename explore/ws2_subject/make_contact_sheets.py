"""make_contact_sheets.py - blind-review contact sheets: source photo beside each style's
composed plate, per cohort id. Writes ONLY to external session-state storage (DCT_WS2_WORK),
never to the repo. No per-picture JSON or images are read back into the repository by this
script; it only reads existing external renders and writes an external image.

Each sheet is unlabeled regarding runner/script provenance (no identifying text burned into the
sheet itself) beyond the plain id and style name needed to tell images apart during review -
this is NOT a reviewer-score file; no scores are invented or recorded here.
"""
import json
import os
from PIL import Image, ImageDraw, ImageFont

SESSION_WORK = os.environ.get("DCT_WS2_WORK", os.path.join(
    os.path.expanduser("~"), ".copilot", "session-state",
    "e40be9fd-c696-426e-a477-f79e6332f3ef", "files", "ws2_work"))
OUT_DIR = os.environ.get("DCT_WS2_OUT", os.path.join(SESSION_WORK, "out"))
RENDER_ROOT = os.environ.get("DCT_WS2_RENDER_ROOT", os.path.join(SESSION_WORK, "render"))
SHEET_DIR = os.environ.get("DCT_WS2_SHEETS", os.path.join(SESSION_WORK, "contact_sheets"))
STYLES = ["japanese", "nouveau"]
TILE = 360
PAD = 16
LABEL_H = 28

def _font():
    try:
        return ImageFont.truetype("arial.ttf", 18)
    except Exception:
        return ImageFont.load_default()

def _tile(path, label, font):
    im = Image.new("RGB", (TILE, TILE + LABEL_H), (235, 235, 230))
    d = ImageDraw.Draw(im)
    if path and os.path.exists(path):
        src = Image.open(path).convert("RGB")
        src.thumbnail((TILE, TILE))
        x = (TILE - src.width) // 2
        im.paste(src, (x, 0))
    else:
        d.text((8, TILE // 2), "missing", fill=(200, 30, 30), font=font)
    d.text((6, TILE + 4), label, fill=(20, 20, 20), font=font)
    return im

def build_sheet(pid, font):
    manifest_entry = json.load(open(os.path.join(OUT_DIR, pid, "manifest_entry.json")))
    label = manifest_entry.get("label", pid)
    tiles = [(_tile(os.path.join(SESSION_WORK, pid, "source.png"), "source", font), f"source: {label}")]
    for style in STYLES:
        p = os.path.join(RENDER_ROOT, style, pid, "plate_render.png")
        tiles.append((_tile(p, style, font), style))
    n = len(tiles)
    sheet = Image.new("RGB", (n * TILE + (n + 1) * PAD, TILE + LABEL_H + 2 * PAD), (255, 255, 255))
    x = PAD
    for im, _ in tiles:
        sheet.paste(im, (x, PAD))
        x += TILE + PAD
    return sheet

def main():
    os.makedirs(SHEET_DIR, exist_ok=True)
    font = _font()
    manifest = json.load(open(os.path.join(OUT_DIR, "manifest.json")))
    ids = [e["id"] for e in manifest]
    written = []
    for pid in ids:
        sheet = build_sheet(pid, font)
        outp = os.path.join(SHEET_DIR, f"{pid}.png")
        sheet.save(outp)
        written.append(outp)
        print("wrote", outp)
    print(f"\n{len(written)} contact sheets -> {SHEET_DIR}")

if __name__ == "__main__":
    main()
