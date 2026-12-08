import sys; sys.path.insert(0,'/tmp/claude-0/s/847422254891/scratchpad/dct/style_minimalist')
from models import *
m,p=load_sam()
img=Image.open('/tmp/claude-0/s/847422254891/scratchpad/dct/testset/ill_fox_forest.png').convert('RGB')
emb,inp=sam_embed(m,p,img)
ms,sc=sam_masks(m,p,img,emb,inp,[(260,330)])
print(ms.shape,sc)
for i in range(3): cv2.imwrite(R+f'/t0_{i}.png',ms[0,i].astype(np.uint8)*255)
