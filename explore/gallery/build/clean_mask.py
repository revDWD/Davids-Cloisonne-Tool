import numpy as np, cv2, shutil, os
from PIL import Image
G="/tmp/claude-0/s/847422254891/scratchpad/dct/gallery/"
m=(np.array(Image.open(G+"canon/heron_s7/layers/subject.png"))>127).astype(np.uint8)
x0,y0=388,415
roi=np.zeros_like(m); roi[y0:, x0:]=1
sub=m*roi
# convex hull of tail piece inside ROI (diagonal lower-left edge, straight, with the tip kept)
pts=cv2.findNonZero(sub); hull=cv2.convexHull(pts)
h=np.zeros_like(m); cv2.fillConvexPoly(h,hull,1)
# limit growth: only fill pixels within 14 px of existing mask (no new bulges) then smooth
k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*14+1,)*2)
near=cv2.dilate(m,k)
new=np.where(roi>0, (m|(h&near)), m).astype(np.uint8)
# smooth the edge within ROI
sm=cv2.GaussianBlur(new.astype(np.float32),(0,0),2.0)>0.5
new=np.where(roi>0, sm, new>0).astype(np.uint8)
new|=m&(1-roi)
# keep legs: never remove original leg pixels
new|=m&(np.arange(m.shape[1])[None,:]<x0)
# legs: thicken by ~1 px each side below the thigh (rows >= 468, x < 380), smoothed
lr=np.zeros_like(m); lr[468:, :380]=1
d=cv2.dilate(new, np.ones((3,3),np.uint8))
dl=cv2.GaussianBlur(np.where(lr>0,d,new).astype(np.float32),(0,0),0.8)>0.5
new=np.where(lr>0, dl|(new>0), new>0).astype(np.uint8)
out=G+"canon/heron_s7_clean"
if not os.path.exists(out): shutil.copytree(G+"canon/heron_s7",out)
Image.fromarray(new*255).save(out+"/layers/subject.png")
print(m.sum(),new.sum(),(new&(1-m)).sum(),(m&(1-new)).sum())
src=Image.open(G+"canon/heron_s7/source.png").convert("RGB"); b=(360,380,512,560)
a=np.array(src.crop(b)); o=np.zeros_like(a); o[m[b[1]:b[3],b[0]:b[2]]>0]=(255,255,255); o[(new&(1-m))[b[1]:b[3],b[0]:b[2]]>0]=(255,0,0); o[(m&(1-new))[b[1]:b[3],b[0]:b[2]]>0]=(0,0,255)
Image.fromarray(np.hstack([a,o])).resize((152*6,180*3),0).save(G+"build/tail_out.png")
