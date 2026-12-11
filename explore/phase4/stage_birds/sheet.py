import sys,cv2,numpy as np
sys.path.insert(0,'.')
from common_ids import *
def sheet(name,pat,cols=7,cell=300):
    ims=[]
    for i in IDS:
        im=cv2.imread(pat.format(root=ROOT,i=i))
        if im is None: im=np.full((cell,cell,3),255,np.uint8)
        h,w=im.shape[:2]; s=cell/max(h,w); im=cv2.resize(im,(int(w*s),int(h*s)))
        c=np.full((cell,cell,3),255,np.uint8); c[:im.shape[0],:im.shape[1]]=im
        cv2.putText(c,i,(4,14),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,0,255),1); ims.append(c)
    while len(ims)%cols: ims.append(np.full((cell,cell,3),255,np.uint8))
    cv2.imwrite(name,np.vstack([np.hstack(ims[k:k+cols]) for k in range(0,len(ims),cols)]))
sheet('seg_sheet.jpg','{root}/scenes/{i}/seg_overlay.jpg')
