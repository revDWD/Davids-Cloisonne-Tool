import sys; sys.path.insert(0,"/tmp/claude-0/s/847422254891/scratchpad/dct/phase4/stage_mammals")
import json,cv2,numpy as np
from ids import *
tiles=[]
for i in IDS:
    im=cv2.imread(f'{ROOT}/testset/{i}/source.png'); m=json.load(open(f'{ROOT}/testset/{i}/maker.json'))
    if m['box']: x0,y0,x1,y1=m['box']; cv2.rectangle(im,(x0,y0),(x1,y1),(0,0,255),4)
    for c in m['clicks']: cv2.circle(im,tuple(c['xy']),max(im.shape)//90,(0,255,0),-1)
    s=400/max(im.shape[:2]); im=cv2.resize(im,None,fx=s,fy=s); 
    t=np.full((400,400,3),255,np.uint8); t[:im.shape[0],:im.shape[1]]=im; cv2.putText(t,i,(5,20),0,0.6,(0,0,0),2); tiles.append(t)
rows=[np.hstack(tiles[k:k+6]) for k in range(0,24,6)]
cv2.imwrite('src_sheet.png',np.vstack(rows))
