import sys; sys.path.insert(0,"/tmp/claude-0/s/847422254891/scratchpad/dct/phase4/stage_mammals")
from ids import *
import cv2,numpy as np,os
ids=[i for i in (sys.argv[2:] or IDS) if os.path.exists(f'{ROOT}/scenes/{i}/seg_overlay.jpg')]
ts=[]
for i in ids:
    im=cv2.imread(f'{ROOT}/scenes/{i}/seg_overlay.jpg'); im=cv2.resize(im,(400,int(im.shape[0]*400/im.shape[1])))
    t=np.full((400,400,3),255,np.uint8); t[:min(400,im.shape[0])]=im[:400]; cv2.putText(t,i,(5,20),0,0.6,(255,255,0),2); ts.append(t)
while len(ts)%6: ts.append(np.full((400,400,3),255,np.uint8))
cv2.imwrite(sys.argv[1],np.vstack([np.hstack(ts[k:k+6]) for k in range(0,len(ts),6)]))
