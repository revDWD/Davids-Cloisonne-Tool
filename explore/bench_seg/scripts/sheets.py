import sys,json,glob; sys.path.insert(0,"/tmp/claude-0/s/847422254891/scratchpad/dct/bench_seg/scripts")
from common import *
meta=json.load(open(D+"/comp/meta.json")); S=200
rows=[json.loads(l) for f in glob.glob(D+"/out/res_*.jsonl") for l in open(f)]
iouof={(r["model"],r["prompt"],r["image"]):r["iou"] for r in rows if "image" in r and "iou" in r}
def tile(img,mask,label,iv=None):
    im=cv2.resize(img,(S,S),interpolation=cv2.INTER_AREA).copy()
    if mask is not None:
        m=cv2.resize(mask.astype(np.uint8),(S,S),interpolation=cv2.INTER_NEAREST)>0
        ov=im.copy(); ov[m]=(0.45*im[m]+0.55*np.array([0,0,255])).astype(np.uint8)
        cnt,_=cv2.findContours(m.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); cv2.drawContours(ov,cnt,-1,(255,255,0),1); im=ov
    cv2.rectangle(im,(0,0),(S,16),(0,0,0),-1); cv2.putText(im,label+("" if iv is None else " %.2f"%iv),(3,12),cv2.FONT_HERSHEY_SIMPLEX,0.4,(255,255,255),1,cv2.LINE_AA)
    return im
cols=[("GT",None,None),("grabcut box","nomodel","grabcut_box",),("saliency","nomodel","saliency_sr"),("kmeans","nomodel","kmeans_lab"),("depthV2s","depth","auto_otsu_depth"),
("BiRefNet-lite","birefnet","auto_salient"),("SlimSAM box","slimsam","box"),("SlimSAM click","slimsam","click"),("SAM2-T box","sam2tiny","box"),("SAM2-L click","sam2large","click"),("SAM-H box","samh","box"),("SAM-H click","samh","click"),("DINO-T>SAM-H","samh","text_dinotiny"),("DINO-T>SlimSAM","slimsam","text_dinotiny")]
def get(model,prompt,n):
    p=D+f"/masks/{model}/{prompt}__{n}.png"; return cv2.imread(p,0)>127 if os.path.exists(p) else None
def build(ids,fn,half=None):
    out=[]
    for n in ids:
        img=load_rgb(D+f"/comp/img/{n}.png"); row=[tile(img,None,"input")]
        for c in cols:
            if c[0]=="GT": row.append(tile(img,cv2.imread(D+f"/comp/gt/{n}.png",0)>127,"GT")); continue
            m=get(c[1],c[2],n); row.append(tile(img,m,c[0],iouof.get((c[1],c[2],n))) if m is not None else np.zeros((S,S,3),np.uint8))
        out.append(np.hstack(row))
    cv2.imwrite(fn,cv2.cvtColor(np.vstack(out),cv2.COLOR_RGB2BGR))
ids=[m["id"] for m in meta]; build(ids,D+"/sheets/01_subject_masks_all_methods.png")
# partition sheet
svgs=["logo_leaf_monogram","logo_tree_circle","svg_leaf_branch","svg_waves_mountain"]; out=[]
for n in svgs:
    img=load_rgb(T+f"/{n}.png"); row=[cv2.resize(img,(S,S),interpolation=cv2.INTER_AREA)]
    row.append(cv2.resize(cv2.imread(D+f"/masks/svg_gt/{n}_labels.png"),(S,S),interpolation=cv2.INTER_NEAREST)[:,:,::-1])
    Z=cv2.cvtColor(img,cv2.COLOR_RGB2LAB).reshape(-1,3).astype(np.float32); cv2.setRNGSeed(1); _,l,cen=cv2.kmeans(Z,8,None,(cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER,20,0.5),2,cv2.KMEANS_PP_CENTERS)
    km=cv2.cvtColor(cen[l.flatten()].reshape(img.shape).astype(np.uint8),cv2.COLOR_LAB2RGB); row.append(cv2.resize(km,(S,S),interpolation=cv2.INTER_NEAREST))
    for k in ("slimsam","sam2tiny","sam2large","samh"):
        p=D+f"/masks/{k}/auto_overlay__{n}.png"; row.append(cv2.resize(cv2.imread(p)[:,:,::-1],(S,S),interpolation=cv2.INTER_AREA))
    labs=["input","true regions","k-means k=8 (no model)","SlimSAM grid","SAM2-T grid","SAM2-L grid","SAM-H grid"]
    row=[cv2.rectangle(r.copy(),(0,0),(S,16),(0,0,0),-1) for r in row]
    for i,r in enumerate(row): cv2.putText(r,labs[i],(3,12),cv2.FONT_HERSHEY_SIMPLEX,0.38,(255,255,255),1,cv2.LINE_AA)
    out.append(np.hstack(row))
cv2.imwrite(D+"/sheets/02_partition_svg_auto_grid.png",cv2.cvtColor(np.vstack(out),cv2.COLOR_RGB2BGR))
