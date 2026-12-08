import sys,json; sys.path.insert(0,"/tmp/claude-0/s/847422254891/scratchpad/dct/bench_seg/scripts")
from common import *
meta=json.load(open(D+"/comp/meta.json")); out=open(D+"/out/res_florence.jsonl","w")
for k in ("dinotiny","dinobase","florence"):
    d=json.load(open(D+f"/out/det_{k}.json")); print(k,"load",round(d["_load_s"],1))
    bi=[];ts=[]
    for mm in meta:
        n=mm["id"]; gt=cv2.imread(D+f"/comp/gt/{n}.png",0)>127; gb=gt_box(gt,0); e=d[n]
        if k=="florence":
            g=e.get("ground",{}).get("boxes"); bi.append(box_iou(g[0],gb) if g else 0); ts.append(e["ground_t"])
            od=e.get("od",{}).get("boxes"); 
            if od:
                # unprompted: take the largest box
                b=max(od,key=lambda b:(b[2]-b[0])*(b[3]-b[1])); r=dict(box_iou=box_iou(b,gb),n=len(od),labels=e["od"]["labels"][:4])
            else: r=dict(box_iou=0,n=0)
            print(" ",n,"ground box IoU %.2f"%bi[-1],"| OD largest box IoU %.2f"%r["box_iou"],r.get("labels"),"| t ground/od/refseg %.0f/%.0f/%.0f"%(e["ground_t"],e["od_t"],e["refseg_t"]))
            pth=D+f"/masks/florence_refseg_{n}.png"
            if os.path.exists(pth):
                m=cv2.imread(pth,0)>127; out.write(json.dumps(dict(model="florence",group="comp",image=n,prompt="text_refseg_direct",enc_s=e["refseg_t"],dec_s=0,load_s=d["_load_s"],**metrics(m,gt)))+"\n")
            else: out.write(json.dumps(dict(model="florence",group="comp",image=n,prompt="text_refseg_direct",enc_s=e["refseg_t"],dec_s=0,load_s=d["_load_s"],iou=0,bf2=0,bf1pct=0))+"\n")
            out.write(json.dumps(dict(model="florence",group="det",image=n,prompt="od_largest_box",box_iou=r["box_iou"]))+"\n")
        else:
            bi.append(box_iou(e["box"],gb) if e.get("box") else 0); ts.append(e["t"])
    print(k,"mean box IoU %.3f  min %.2f  median t %.1fs"%(np.mean(bi),min(bi),np.median(ts)))
    out.write(json.dumps(dict(model=k,group="det",prompt="text_box",box_iou=float(np.mean(bi)),t=float(np.median(ts))))+"\n")
