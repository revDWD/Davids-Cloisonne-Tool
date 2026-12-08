import json
from PIL import Image,ImageDraw,ImageFont
G="/tmp/claude-0/s/847422254891/scratchpad/dct/gallery/"; J=G+"japanese/"
F=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",17); Fb=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",18)
NM={"J3a":"J3a Off-centre + moon + reeds","J3b":"J3b Small subject, mist, ma","J4a":"J4a Crest ring + wave band","J2w":"J2w Contour + seigaiha band"}
rows={}
for cid,vs in [("heron_s7",["J3a","J3b","J4a","J2w"]),("heron_paint_s5",["J3a","J4a"]),("fox_s6",["J3a","J4a"])]:
    T=480; n=len(vs)+1; c=Image.new("RGB",(n*T,T+78),"white"); d=ImageDraw.Draw(c)
    src=Image.open(G+f"canon/{cid}/source.png").convert("RGB"); src.thumbnail((T,T)); c.paste(src,(0,78)); d.text((6,6),f"SOURCE {cid}",fill="black",font=Fb)
    for i,v in enumerate(vs):
        p=json.load(open(J+f"{cid}/{v}_plan.json"))["stats"]; w=json.load(open(J+f"{cid}/h/{v}_wires.json")); free=sum(1 for x in w["walls"] if x["free"])
        k=json.load(open(J+f"{cid}/{v}_knobs.json"))
        im=Image.open(J+f"{cid}/{v}_render.png").convert("RGB").resize((T,T)); c.paste(im,((i+1)*T,78))
        d.text(((i+1)*T+6,6),NM[v][:44],fill="black",font=Fb)
        d.text(((i+1)*T+6,30),f"{p['wires']} wires  {p['wire_m']:.2f} m  min cell {p['smallest_mm2']:.1f} mm2",fill=(110,0,0),font=F)
        d.text(((i+1)*T+6,52),f"<3 mm2: {p['under3']}   free wires: {free}   jars: {p['palette']}",fill=(110,0,0),font=F)
        rows[(cid,v)]=dict(wires=p["wires"],length_m=round(p["wire_m"],2),smallest=p["smallest_mm2"],under3=p["under3"],free=free,jars=p["palette"],cells=p["cells"])
    c.save(J+f"{cid}_sheet.png")
json.dump({f"{a}/{b}":v for (a,b),v in rows.items()},open(J+"stats.json","w"),indent=1)
for k,v in rows.items(): print(k,v)
