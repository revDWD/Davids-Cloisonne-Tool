"""Stage 1: segmentation. SlimSAM, box + positive clicks (all clicks that lie on the bird). Generic rule, no per-id."""
import os, sys, json, time
os.environ['OMP_NUM_THREADS']='2'; os.environ['HF_HOME']='/tmp/claude-0/s/847422254891/scratchpad/dct/hf_cache'; os.environ['HF_HUB_OFFLINE']='1'
sys.path.insert(0,'/tmp/claude-0/s/847422254891/scratchpad/dct/phase3/p1_scene')
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
import torch; torch.set_num_threads(2)
import models
from PIL import Image
from scipy import ndimage as ndi
from common_ids import *
NOT_BIRD=('flower','reed')
def run(i):
    t0=time.time()
    d=f'{ROOT}/testset/{i}'; mk=json.load(open(d+'/maker.json')); im=Image.open(d+'/source.png').convert('RGB')
    W,H=im.size
    pos=[c['xy'] for c in mk['clicks'] if not c['name'].startswith(NOT_BIRD)]
    box=mk['box']
    E=models.sam_embed(im)
    arr=np.array(im); lab_=cv2.cvtColor(cv2.medianBlur(arr,7),cv2.COLOR_RGB2LAB).astype(float)
    def cov(m):
        k=0
        for p in pos:
            x,y=int(p[0]),int(p[1]); k+=m[max(0,y-6):y+7,max(0,x-6):x+7].any()
        return k/len(pos)
    def choose(ms,sc):
        order=sorted(range(len(ms)),key=lambda k:-sc[k]); bx=(box[2]-box[0])*(box[3]-box[1])
        cands=[(ms[k],sc[k],ms[k].sum()/bx) for k in order if 0.04<ms[k].sum()/bx]
        if not cands: k=order[0]; return (ms[k],sc[k],ms[k].sum()/bx)
        best=cands[0]
        if best[2]>0.75:
            for c in cands[1:]:
                if c[2]<=0.75 and cov(c[0])>=0.5: best=c; break
        return best
    ms,sc=models.sam_mask(E,box=box,pos=pos); best=choose(ms,sc); route='box+clicks'
    # second pass: negative points on pixels that look like the background (colour model from a ring just outside the box,
    # or the picture border when the box fills the picture). Accepted only if all clicks stay covered. Generic rule.
    bw,bh=box[2]-box[0],box[3]-box[1]; pad=int(0.06*max(bw,bh)); ring=np.zeros((H,W),bool)
    ring[max(0,box[1]-pad):min(H,box[3]+pad),max(0,box[0]-pad):min(W,box[2]+pad)]=True
    ring[box[1]:box[3],box[0]:box[2]]=False
    if ring.sum()<0.02*H*W:
        ring[:]=False; q=int(0.03*max(H,W)); ring[:q]=True; ring[-q:]=True; ring[:,:q]=True; ring[:,-q:]=True
    bgc=np.median(lab_[ring],axis=0)
    dist=np.linalg.norm(lab_-bgc,axis=2); cand=np.zeros((H,W),bool); cand[box[1]:box[3],box[0]:box[2]]=dist[box[1]:box[3],box[0]:box[2]]<12
    for p in pos: cv2.circle(cand.view(np.uint8),(int(p[0]),int(p[1])),int(0.05*max(bw,bh)),0,-1)
    cand=cv2.erode(cand.astype(np.uint8),np.ones((9,9),np.uint8))>0
    ys_,xs_=np.nonzero(cand); neg=[]
    if len(xs_)>200:
        pts=np.c_[xs_,ys_].astype(float); chosen=[pts[len(pts)//2]]
        for _ in range(5):
            dmin=np.min(np.linalg.norm(pts[:,None,:]-np.array(chosen)[None,:,:],axis=2),axis=1) if len(pts)<30000 else np.min(np.linalg.norm(pts[::7][:,None,:]-np.array(chosen)[None,:,:],axis=2),axis=1)
            src=pts if len(pts)<30000 else pts[::7]
            chosen.append(src[int(np.argmax(dmin))])
        neg=[list(c) for c in chosen]
    if neg:
        ms2,sc2=models.sam_mask(E,box=box,pos=pos,neg=neg); b2=choose(ms2,sc2)
        if cov(b2[0])>=0.8 and b2[2]>0.04 and b2[0].sum()<best[0].sum():
            best=b2; route='box+clicks+background negatives (%d)'%len(neg)
    m=best[0].astype(np.uint8)
    # clean: open small, keep comps >=10% of largest, fill holes
    r=max(2,int(0.004*np.sqrt(m.sum())))
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)))
    n,l,st,_=cv2.connectedComponentsWithStats(m)
    if n>1:
        big=st[1:,4].max(); keep=[k for k in range(1,n) if st[k,4]>=0.10*big]
        m=np.isin(l,keep).astype(np.uint8)
    m=ndi.binary_fill_holes(m).astype(np.uint8)
    out=f'{ROOT}/scenes/{i}'; os.makedirs(out,exist_ok=True)
    cv2.imwrite(out+'/subject.png',m*255)
    ov=np.array(im).copy(); ov[m>0]=(0.5*ov[m>0]+0.5*np.array([255,0,0])).astype(np.uint8)
    for p in pos: cv2.circle(ov,tuple(int(v) for v in p),6,(0,255,0),-1)
    [cv2.circle(ov,tuple(int(v) for v in q),6,(0,0,255),-1) for q in neg]
    cv2.rectangle(ov,tuple(box[:2]),tuple(box[2:]),(255,255,0),2)
    cv2.imwrite(f'{out}/seg_overlay.jpg',cv2.cvtColor(ov,cv2.COLOR_RGB2BGR))
    return dict(route=route,id=i,score=float(best[1]),box_frac=float(best[2]),area_frac=float(m.sum()/(W*H)),t=time.time()-t0,clicks=[c['name'] for c in mk['clicks'] if not c['name'].startswith(NOT_BIRD)])
if __name__=='__main__':
    ids=sys.argv[1:] or IDS; res=[]
    for i in ids:
        r=run(i); print(r,flush=True); res.append(r)
    json.dump(res,open('seg_log.json','w'),indent=1)
