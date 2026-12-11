import sys,os,time,json
sys.path.insert(0,'/tmp/claude-0/s/847422254891/scratchpad/dct/phase3/p1_scene')
import numpy as np, cv2
from PIL import Image
import models
R='/tmp/claude-0/s/847422254891/scratchpad/dct/phase4'
ids="forest_photo river_photo mountain_photo waterfall_photo prairie_photo forest_painting river_painting mountain_painting waterfall_painting prairie_painting ink_landscape woodcut_wave".split()
T={}
for i in ids:
    t=time.time(); os.makedirs(f'{R}/scenes/{i}',exist_ok=True)
    im=Image.open(f'{R}/testset/{i}/source.png').convert('RGB')
    d=models.depth(im); cv2.imwrite(f'{R}/scenes/{i}/depth.png',(d*255).astype(np.uint8)); T[i]=round(time.time()-t,1); print(i,T[i],flush=True)
json.dump(T,open(f'{R}/stage_landscapes/depth_times.json','w'))
