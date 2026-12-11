import sys; sys.path.insert(0,"/tmp/claude-0/s/847422254891/scratchpad/dct/phase4/stage_mammals")
from ids import *
import cv2, numpy as np, json
def sheet(ids, out, w=520):
    rows=[]
    for i in ids:
        src=cv2.imread(f'{ROOT}/testset/{i}/source.png'); tiles=[src]
        for s in ('minimalist','japanese','nouveau'):
            im=cv2.imread(f'{ROOT}/subjects/{i}/{s}.png'); tiles.append(im if im is not None else np.full((300,300,3),200,np.uint8))
        hh=int(max(t.shape[0]*w/t.shape[1] for t in tiles)); hh=min(hh,w*1.6) if False else hh
        row=[]
        for t,lab in zip(tiles,[i,'minimalist','japanese','nouveau']):
            r=cv2.resize(t,(w,int(t.shape[0]*w/t.shape[1]))); c=np.full((hh,w,3),255,np.uint8); c[:r.shape[0]]=r[:hh]
            cv2.putText(c,lab,(8,24),0,0.7,(0,0,0),2); row.append(c)
        rows.append(np.hstack(row))
    cv2.imwrite(out,np.vstack(rows))
if __name__=='__main__':
    ids=sys.argv[2:] or IDS; sheet(ids,sys.argv[1])
