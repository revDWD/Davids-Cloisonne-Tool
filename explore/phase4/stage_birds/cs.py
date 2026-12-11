import sys,cv2,numpy as np
sys.path.insert(0,'.')
from common_ids import ROOT
ids=sys.argv[2:]; out=sys.argv[1]
ims=[cv2.imread(f'{ROOT}/subjects/{i}/contact_row.png') for i in ids]
ims=[cv2.resize(i,(1800,int(i.shape[0]*1800/i.shape[1]))) for i in ims if i is not None]
cv2.imwrite(out,np.vstack(ims))
