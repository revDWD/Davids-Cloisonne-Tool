"""canon -> inks -> harness -> render. usage: build.py <canon_id> [--eye x,y]"""
import sys,os,json,subprocess
from PIL import Image
G="/tmp/claude-0/s/847422254891/scratchpad/dct/gallery/"; V="/tmp/claude-0/s/847422254891/scratchpad/dct/venv/bin/python"
cid=sys.argv[1]; eye=sys.argv[sys.argv.index("--eye")+1] if "--eye" in sys.argv else ""
variants=sys.argv[sys.argv.index("--variants")+1] if "--variants" in sys.argv else "J3a,J3b,J4a,J2w"
out=G+f"japanese/{cid}"; os.makedirs(out,exist_ok=True)
subprocess.run([V,"-I",G+"japanese/japanese.py","--canon",G+f"canon/{cid}","--out",out,"--variants",variants]+(["--eye",eye] if eye else []),check=True,stdout=subprocess.DEVNULL)
Image.fromarray(__import__("numpy").full((64,64),255,"uint8")).save(out+"/_all.png")
SUBJ=sys.argv[sys.argv.index("--subject-colour")+1] if "--subject-colour" in sys.argv else "#1C1C1E"
COL={"moon":"#B3302A","mist":"#9DB4AE","water_a":"#9DB4AE","water_b":"#1F2F4F","reeds":"#6B7A3A","ring_band":"#1F2F4F"}
for v in variants.split(","):
    subprocess.run("npx tsx run.mjs --ink %s/%s_ink.png --size 300x300 --level 1.5 --name %s --out %s/h"%(out,v,v,out),shell=True,cwd=G+"render",check=True,stdout=subprocess.DEVNULL)
    layers=[{"mask":out+"/_all.png","color":"#EFE6D2","min_cover":0.0}]
    for k in ["mist","water_a","water_b","reeds","moon","ring_band"]:
        f=f"{out}/{v}_layers/{k}.png"
        if os.path.exists(f): layers.append({"mask":f,"color":COL[k],"min_cover":0.5})
    layers.append({"mask":f"{out}/{v}_layers/subject.png","color":SUBJ,"min_cover":0.5})
    if os.path.exists(f"{out}/{v}_layers/eye.png"): layers.append({"mask":f"{out}/{v}_layers/eye.png","color":"#EFE6D2","min_cover":0.5})
    json.dump({"layers":layers},open(f"{out}/{v}_plan_in.json","w"))
    subprocess.run([V,"-I",G+"render/render_cloisonne.py","--harness",f"{out}/h/{v}","--source",G+f"canon/{cid}/source.png","--out",f"{out}/{v}","--mode","palette","--palette","japanese","--overrides",f"{out}/{v}_plan_in.json"],check=True,stdout=subprocess.DEVNULL)
print("ok",cid)
