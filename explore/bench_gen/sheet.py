import sys; sys.path.insert(0,"/tmp/claude-0/s/847422254891/scratchpad/dct/bench_gen")
from lib import *
import glob, json
from PIL import Image, ImageDraw, ImageFont
F=ImageFont.load_default(size=15) if hasattr(ImageFont,"load_default") else None
GROUPS=[("no model",["adapt","canny","km4","km8","km12","slic","felz","ms8"]),("small learned",["hed","pidi","lineart","lineart_anime","teed"]),("SD1.5+CN+LCM",["sd_minimal","sd_ukiyo","sd_nouveau"])]
TW=360
def tile(n,k):
    im=Image.new("RGB",(TW,TW+34),"white"); d=ImageDraw.Draw(im)
    p=f"{BG}/out/{n}__{k}_preview.png"; j=f"{BG}/out/{n}__{k}.json"
    if os.path.exists(p):
        a=Image.open(p).convert("RGB"); a.thumbnail((TW,TW)); im.paste(a,(0,34))
        s=json.load(open(j)); 
        d.text((3,1),k,fill="black",font=F); d.text((3,17),f"{s['cells']}c {s['wires']}w {s['total_wire_length_mm']/1000:.1f}m <3mm2:{s['cells_under_3mm2']}",fill=(40,40,160),font=F)
    else:
        d.text((3,1),k+" (no result)",fill="red",font=F)
        if os.path.exists(j): d.text((3,17),json.load(open(j)).get("error","")[:50],fill="red",font=F)
    return im
def sheet(n):
    src=Image.open(f"{ROOT}/testset/{n}.png").convert("RGB"); src.thumbnail((TW,TW))
    rows=[]
    for g,ks in GROUPS:
        ks=[k for k in ks]; 
        rows.append((g,ks))
    cols=6; tiles=[("SOURCE",src)]
    for g,ks in rows:
        for k in ks: tiles.append((g,tile(n,k)))
    nr=(len(tiles)+cols-1)//cols
    W=Image.new("RGB",(cols*TW,nr*(TW+34)),"white")
    for i,(g,t) in enumerate(tiles):
        if g=="SOURCE": 
            c=Image.new("RGB",(TW,TW+34),"white"); ImageDraw.Draw(c).text((3,1),n+" (source)",fill="black",font=F); c.paste(t,(0,34)); t=c
        W.paste(t,((i%cols)*TW,(i//cols)*(TW+34)))
    W.save(f"{BG}/sheets/{n}.png")
if __name__=="__main__":
    for n in (sys.argv[1:] or IMGS): sheet(n)
