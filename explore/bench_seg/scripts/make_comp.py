import os, json, numpy as np, cv2
D="/tmp/claude-0/s/847422254891/scratchpad/dct/bench_seg"
R=D+"/comp/raw"; rng=np.random.default_rng(7)
def key2(img,tol=5):
    bl=cv2.GaussianBlur(cv2.cvtColor(img,cv2.COLOR_RGB2BGR),(0,0),1.5); h,w=bl.shape[:2]
    mk=np.zeros((h+2,w+2),np.uint8)
    for x in range(0,w,16):
        for y in (1,h-2):
            if mk[y+1,x+1]==0: cv2.floodFill(bl.copy(),mk,(x,y),(0,0,0),(tol,)*3,(tol,)*3,4|cv2.FLOODFILL_MASK_ONLY|(255<<8))
    for y in range(0,h,16):
        for x in (1,w-2):
            if mk[y+1,x+1]==0: cv2.floodFill(bl.copy(),mk,(x,y),(0,0,0),(tol,)*3,(tol,)*3,4|cv2.FLOODFILL_MASK_ONLY|(255<<8))
    fg=(mk[1:-1,1:-1]==0).astype(np.uint8)
    fg=cv2.morphologyEx(fg,cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
    n,l,st,_=cv2.connectedComponentsWithStats(fg)
    if n>1: fg=(l==1+np.argmax(st[1:,4])).astype(np.uint8)
    ff=fg.copy(); mk=np.zeros((h+2,w+2),np.uint8); cv2.floodFill(ff,mk,(0,0),2)
    return (ff!=2).astype(np.uint8)
def key(img):
    lab=cv2.cvtColor(img,cv2.COLOR_RGB2LAB).astype(np.float32)
    b=np.concatenate([lab[:6].reshape(-1,3),lab[-6:].reshape(-1,3),lab[:,:6].reshape(-1,3),lab[:,-6:].reshape(-1,3)])
    bg=np.median(b,0); d=np.linalg.norm(lab-bg,axis=2)
    # grabcut seeded from distance
    m=np.full(d.shape,cv2.GC_PR_BGD,np.uint8); m[d>14]=cv2.GC_PR_FGD; m[d>35]=cv2.GC_FGD; m[d<5]=cv2.GC_BGD
    m[:4]=cv2.GC_BGD;m[-4:]=cv2.GC_BGD;m[:,:4]=cv2.GC_BGD;m[:,-4:]=cv2.GC_BGD
    bgm=np.zeros((1,65));fgm=np.zeros((1,65))
    cv2.grabCut(cv2.cvtColor(img,cv2.COLOR_RGB2BGR),m,None,bgm,fgm,4,cv2.GC_INIT_WITH_MASK)
    fg=((m==1)|(m==3)).astype(np.uint8)
    fg=cv2.morphologyEx(fg,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    n,l,st,_=cv2.connectedComponentsWithStats(fg)
    if n>1: fg=(l==1+np.argmax(st[1:,4])).astype(np.uint8)
    # fill holes
    ff=fg.copy(); h,w=ff.shape; mk=np.zeros((h+2,w+2),np.uint8); cv2.floodFill(ff,mk,(0,0),2)
    fg=((ff!=2)).astype(np.uint8)
    return fg
KEY2=set()
pairs=[("fox","bg_forest_ill"),("heron","bg_reeds_ill"),("stag","bg_meadow_ill"),("owl","bg_forest_ill"),("butterfly","bg_lake_ill"),
("rabbit","bg_meadow_ill"),("kingfisher","bg_reeds_ill"),("squirrel","bg_forest_photo"),("frog","bg_forest_photo"),("parrot","bg_reeds_photo")]
import shutil
for dd in ("img","gt"): shutil.rmtree(D+"/comp/"+dd,ignore_errors=True)
os.makedirs(D+"/comp/img",exist_ok=True); os.makedirs(D+"/comp/gt",exist_ok=True); os.makedirs(D+"/comp/subj",exist_ok=True)
meta=[]
for s,b in pairs:
    sub=cv2.cvtColor(cv2.imread(f"{R}/{s}.png"),cv2.COLOR_BGR2RGB); bg=cv2.cvtColor(cv2.imread(f"{R}/{b}.png"),cv2.COLOR_BGR2RGB)
    fg=key2(sub) if s in KEY2 else key(sub); ys,xs=np.where(fg); y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1
    crop=sub[y0:y1,x0:x1]; m=fg[y0:y1,x0:x1]
    sc=min(0.62*512/max(crop.shape[:2]),2.0)
    crop=cv2.resize(crop,None,fx=sc,fy=sc,interpolation=cv2.INTER_CUBIC); m=cv2.resize(m,(crop.shape[1],crop.shape[0]),interpolation=cv2.INTER_NEAREST)
    # shrink 1px to drop white halo, soften edge, colour-match toward background
    m=cv2.erode(m,np.ones((3,3),np.uint8))
    h,w=m.shape; ox=int(rng.integers(40,512-w-40+1)) if 512-w-80>0 else 0; oy=int(rng.integers(60,512-h-20+1)) if 512-h-80>0 else 0
    ox=max(0,min(512-w,ox)); oy=max(0,min(512-h,oy))
    gt=np.zeros((512,512),np.uint8); gt[oy:oy+h,ox:ox+w]=m
    canvas=bg.astype(np.float32); alpha=cv2.GaussianBlur(gt.astype(np.float32),(0,0),1.2)[...,None]
    layer=np.zeros((512,512,3),np.float32); layer[oy:oy+h,ox:ox+w]=crop
    # mild colour match: pull subject mean 12% toward bg mean, add bg-like noise
    layer=layer*0.9+bg.reshape(-1,3).mean(0)*0.1
    out=canvas*(1-alpha)+layer*alpha
    out=out+rng.normal(0,1.5,out.shape)
    out=np.clip(out,0,255).astype(np.uint8)
    n=f"c_{s}_{b[3:]}"
    cv2.imwrite(f"{D}/comp/img/{n}.png",cv2.cvtColor(out,cv2.COLOR_RGB2BGR)); cv2.imwrite(f"{D}/comp/gt/{n}.png",gt*255)
    meta.append(dict(id=n,subject=s,bg=b,area_frac=round(float(gt.mean()),3),bbox=[int(ox),int(oy),int(ox+w),int(oy+h)]))
json.dump(meta,open(D+"/comp/meta.json","w"),indent=1)
# quick sheet
tiles=[]
for mm in meta:
    a=cv2.imread(f"{D}/comp/img/{mm['id']}.png"); g=cv2.imread(f"{D}/comp/gt/{mm['id']}.png"); tiles.append(np.hstack([a,g]))
rows=[np.hstack(tiles[i:i+2]) for i in range(0,len(tiles),2)]
tiles=tiles+([tiles[0]*0] if len(tiles)%2 else []); rows=[np.hstack(tiles[i:i+2]) for i in range(0,len(tiles),2)]; sheet=np.vstack(rows); cv2.imwrite(D+"/sheets/00_composites_gt.png",cv2.resize(sheet,None,fx=0.5,fy=0.5,interpolation=cv2.INTER_AREA))
