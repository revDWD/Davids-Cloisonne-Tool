import json
from PIL import Image,ImageDraw,ImageFont
B="/tmp/claude-0/s/847422254891/scratchpad/dct/style_japanese/"; T="/tmp/claude-0/s/847422254891/scratchpad/dct/testset/"
names={"J1":"J1 Fine and full","J2":"J2 Bold contour + wave pattern","J3":"J3 Sparse and open (off-centre)","J4":"J4 Emblem frame"}
try: F=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",17)
except: F=ImageFont.load_default()
import sys
for n in ["ill_heron_reeds","hand_heron_reeds","ill_lake_pines","svg_waves_mountain"]:
    src=Image.open(B+f"work/{n}_in.png") if n.startswith("hand") else Image.open(T+n+".png"); src=src.convert("RGB")
    c=Image.new("RGB",(5*480,540),"white"); d=ImageDraw.Draw(c)
    s=src.copy(); s.thumbnail((480,480)); c.paste(s,(0,50)); d.text((6,8),f"SOURCE {n}",fill="black",font=F)
    for i,k in enumerate(["J1","J2","J3","J4"]):
        j=json.load(open(B+f"pat/{n}_{k}.json")); p=Image.open(B+f"pat/{n}_{k}_preview.png").convert("RGB"); p.thumbnail((480,480)); c.paste(p,((i+1)*480,50))
        d.text(((i+1)*480+6,6),names[k],fill="black",font=F)
        d.text(((i+1)*480+6,28),f"{j['cells']} cells  {j['wires']} wires  {j['total_wire_length_mm']/1000:.1f} m  <3mm2: {j['cells_under_3mm2']}",fill=(90,0,0),font=F)
    c.save(B+f"sheets/{n}_sheet.png")
