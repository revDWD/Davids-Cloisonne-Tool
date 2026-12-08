import json, os
from PIL import Image, ImageDraw, ImageFont
D = os.path.dirname(os.path.abspath(__file__)) + "/candidates"
m = json.load(open(D + "/candidates.json")); T = 300; cols = 5
rows = (len(m) + cols - 1) // cols
sheet = Image.new("RGB", (cols * (T + 8) + 8, rows * (T + 30) + 8), (235, 235, 235)); d = ImageDraw.Draw(sheet)
f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
for k, e in enumerate(m):
    im = Image.open(f"{D}/{e['file']}"); im.thumbnail((T, T)); x = 8 + (k % cols) * (T + 8); y = 8 + (k // cols) * (T + 30)
    sheet.paste(im, (x, y)); d.text((x, y + T + 4), e["id"], fill=(0, 0, 0), font=f)
sheet.save(D + "/contact_sheet.png")
