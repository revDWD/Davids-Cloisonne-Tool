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
    ms,sc=models.sam_mask(E,box=box,pos=pos)
    bx=(box[2]-box[0])*(box[3]-box[1])
    # rule: take the best-scoring candidate; if it covers more than 75% of the box (it has leaked into the
    # background) take the best-scoring candidate under 75% that still covers half of the clicks (6 px tolerance)
    def cov(m):
        k=0
        for p in pos:
            x,y=int(p[0]),int(p[1]); k+=m[max(0,y-6):y+7,max(0,x-6):x+7].any()
        return k/len(pos)
    order=sorted(range(len(ms)),key=lambda k:-sc[k]); best=None
    cands=[(ms[k],sc[k],ms[k].sum()/bx) for k in order if 0.04<ms[k].sum()/bx]
    best=cands[0] if cands else (ms[order[0]],sc[order[0]],ms[order[0]].sum()/bx)
    if best[2]>0.75:
        for c in cands[1:]:
            if c[2]<=0.75 and cov(c[0])>=0.5: best=c; break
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
    cv2.rectangle(ov,tuple(box[:2]),tuple(box[2:]),(255,255,0),2)
    cv2.imwrite(f'{out}/seg_overlay.jpg',cv2.cvtColor(ov,cv2.COLOR_RGB2BGR))
    return dict(id=i,score=float(best[1]),box_frac=float(best[2]),area_frac=float(m.sum()/(W*H)),t=time.time()-t0,clicks=[c['name'] for c in mk['clicks'] if not c['name'].startswith(NOT_BIRD)])
if __name__=='__main__':
    ids=sys.argv[1:] or IDS; res=[]
    for i in ids:
        r=run(i); print(r,flush=True); res.append(r)
    json.dump(res,open('seg_log.json','w'),indent=1)
