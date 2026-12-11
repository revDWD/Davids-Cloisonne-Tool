import sys, os, json, time
sys.path.insert(0,"/tmp/claude-0/s/847422254891/scratchpad/dct/phase4/stage_mammals")
sys.path.insert(0,"/tmp/claude-0/s/847422254891/scratchpad/dct/phase3/p1_scene")
os.environ['HF_HOME']='/tmp/claude-0/s/847422254891/scratchpad/dct/hf_cache'; os.environ['HF_HUB_OFFLINE']='1'; os.environ['OMP_NUM_THREADS']='2'
import math, numpy as np, cv2, torch
torch.set_num_threads(2)
from PIL import Image
import models
from ids import *
from scipy import ndimage as ndi

def keep_main(m, pts):
    m=m.astype(np.uint8); n,l,st,_=cv2.connectedComponentsWithStats(m)
    if n<2: return m
    # component containing most click points, else largest
    cnt=np.zeros(n)
    for x,y in pts:
        x=int(np.clip(x,0,m.shape[1]-1)); y=int(np.clip(y,0,m.shape[0]-1))
        for r in (0,6,12):
            sub=l[max(y-r,0):y+r+1,max(x-r,0):x+r+1]; v=np.bincount(sub.ravel(),minlength=n); v[0]=0
            if v.sum(): cnt[np.argmax(v)]+=1; break
    cnt[0]=-1; sc=cnt*1e9+st[:,4]; sc[0]=-1
    k=int(np.argmax(sc)); return (l==k).astype(np.uint8)

def run(i):
    t0=time.time()
    d=f'{ROOT}/testset/{i}'; mk=json.load(open(d+'/maker.json')); im=Image.open(d+'/source.png').convert('RGB')
    W,H=im.size; box=mk['box'] or [0,0,W,H]; clicks=[tuple(c['xy']) for c in mk['clicks']]
    names=[c['name'] for c in mk['clicks']]
    E=models.sam_embed(im)
    cands=[]
    core=[c for c,n in zip(clicks,names) if n.startswith(('eye','nose'))]
    body=[c for c,n in zip(clicks,names) if n.startswith(('eye','nose','hoof','paw','tail','ear'))]
    # antler tips are never used as prompts: thin parts pull the segmenter onto background (designed later anyway)
    for variant,pos in (('box',[]),('box+core',core),('box+body',body)):
        ms,sc=models.sam_mask(E,box=box,pos=pos)
        for k in range(3): cands.append((variant,k,ms[k],float(sc[k])))
    arr=np.array(im); lab=cv2.cvtColor(arr,cv2.COLOR_RGB2LAB).astype(np.float32)
    bx0,by0,bx1,by1=[int(v) for v in box]; barea=(bx1-bx0)*(by1-by0)
    # background model: ring just outside the maker box (clipped to the picture) or the picture border
    ring=np.zeros((H,W),bool); g=max(int(0.04*max(bx1-bx0,by1-by0)),8)
    ring[max(by0-g,0):min(by1+g,H),max(bx0-g,0):min(bx1+g,W)]=True; ring[max(by0,0):by1,max(bx0,0):bx1]=False
    if ring.sum()<2000: ring[:]=False; ring[:g,:]=True; ring[-g:,:]=True; ring[:,:g]=True; ring[:,-g:]=True
    bgc=np.median(lab[ring],axis=0)
    best=None
    coreclicks=core or clicks
    for v,k,m,s in cands:
        m8=keep_main(m,clicks)
        a=m8.sum()
        if a<500: continue
        ys,xs=np.nonzero(m8); fr=a/barea
        tol=max(int(0.02*math.hypot(bx1-bx0,by1-by0)),8)
        cov=np.mean([m8[max(int(y)-tol,0):int(y)+tol+1,max(int(x)-tol,0):int(x)+tol+1].any() for x,y in coreclicks])
        covall=np.mean([m8[max(int(y)-tol,0):int(y)+tol+1,max(int(x)-tol,0):int(x)+tol+1].any() for x,y in clicks])
        bgfrac=float((np.linalg.norm(lab[ys,xs]-bgc,axis=1)<16).mean())
        bb=(xs.max()-xs.min()+1)*(ys.max()-ys.min()+1); fill=a/bb
        edge=int((xs.min()<=2)+(xs.max()>=W-3)+(ys.min()<=2)+(ys.max()>=H-3))
        score=cov*1.5+covall*2.5+s-bgfrac*3-(1.0 if fill>0.7 else 0)-3*max(0,fr-0.55)-(1.0 if a>0.85*W*H else 0)
        if os.environ.get('DBG'): print(i,v,k,'iou %.2f cov %.2f covall %.2f bg %.2f fill %.2f fr %.2f score %.2f'%(s,cov,covall,bgfrac,fill,fr,score))
        if best is None or score>best[0]: best=(score,v,k,m8,s,cov,fr)
    sc,v,k,m8,s,cov,fr=best
    # fill holes, light cleanup
    m8=ndi.binary_fill_holes(m8).astype(np.uint8)
    out=f'{ROOT}/scenes/{i}'; os.makedirs(out,exist_ok=True)
    cv2.imwrite(out+'/subject_raw.png',m8*255)
    if os.environ.get('DBG'): cv2.imwrite(out+'/dbg_best.png',m8*255)
    info=dict(id=i,route=f"SlimSAM {v} mult{k}",iou=float(s),click_cov=float(cov),box_frac=float(fr),secs=time.time()-t0)
    json.dump(info,open(out+'/seg_info.json','w'))
    print(i,info,flush=True)
    # overlay
    ov=np.array(im)[...,::-1].copy(); cs,_=cv2.findContours(m8,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); cv2.drawContours(ov,cs,-1,(0,0,255),max(2,W//300))
    cv2.imwrite(out+'/seg_overlay.jpg',cv2.resize(ov,None,fx=600/max(W,H),fy=600/max(W,H)))

if __name__=='__main__':
    for i in (sys.argv[1:] or IDS): run(i)
