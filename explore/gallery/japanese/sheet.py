import json,sys
from PIL import Image,ImageDraw,ImageFont
D="/tmp/claude-0/s/847422254891/scratchpad/dct/gallery/japanese/"
F=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",15)
nm={"J3a":"J3a sparse + moon + flowing water","J3b":"J3b mirrored + mist bands","J4a":"J4a emblem + seigaiha chord","J4b":"J4b emblem + flowing water + moon","J2w":"J2w contour + seigaiha band"}
for n in sys.argv[1:]:
    c=Image.new("RGB",(5*420,470),"white"); d=ImageDraw.Draw(c)
    for i,v in enumerate(nm):
        j=json.load(open(D+f"pat/{n}/{v}.json")); p=Image.open(D+f"pat/{n}/{v}_preview.png").convert("RGB").resize((420,420)); c.paste(p,(i*420,50))
        d.text((i*420+4,4),nm[v],fill="black",font=F); d.text((i*420+4,26),f"{j['wires']} wires {j['total_wire_length_mm']/1000:.2f} m min {j['smallest_cell_mm2']:.1f} mm2 <3mm2: {j['cells_under_3mm2']}",fill=(110,0,0),font=F)
    c.save(D+f"{n}_sheet.png")
