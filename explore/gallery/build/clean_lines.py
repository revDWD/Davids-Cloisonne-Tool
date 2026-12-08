import numpy as np, cv2
from PIL import Image
from scipy.interpolate import splprep, splev
from scipy import ndimage as ndi
G="/tmp/claude-0/s/847422254891/scratchpad/dct/gallery/"
m=np.array(Image.open(G+"canon/heron_s7_clean/layers/subject.png"))>127
dist=ndi.distance_transform_edt(m)
curves=[ [(291,247),(296,290),(308,331),(330,367),(352,396)],
         [(318,246),(352,300),(388,365),(425,440),(452,500)] ]
o=np.zeros(m.shape,np.uint8)
for c in curves:
    c=np.array(c,float); tck,_=splprep([c[:,0],c[:,1]],s=0,k=3); x,y=splev(np.linspace(0,1,400),tck)
    p=np.stack([x,y],1); print("min dist to edge px",dist[p[:,1].round().astype(int),p[:,0].round().astype(int)].min())
    cv2.polylines(o,[p.round().astype(np.int32)],False,255,1)
Image.fromarray(o).save(G+"canon/heron_s7_clean/layers/subject_lines.png")
src=np.array(Image.open(G+"canon/heron_s7/source.png").convert("RGB")); src[o>0]=(255,255,0)
Image.fromarray(src[200:540,260:500]).resize((720,1020),0).save(G+"build/wing_lines.png")
