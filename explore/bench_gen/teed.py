import sys; sys.path.insert(0,"/tmp/claude-0/s/847422254891/scratchpad/dct/bench_gen")
from lib import *
import torch,time; torch.set_num_threads(2)
from controlnet_aux import TEEDdetector
from PIL import Image
det=TEEDdetector.from_pretrained("fal-ai/teed",filename="5_model.pth")
for n in IMGS:
    img=load(n,512); pil=Image.fromarray(cv2.cvtColor(img,cv2.COLOR_BGR2RGB))
    t=time.time(); out=det(pil,detect_resolution=512); dt=time.time()-t
    a=np.array(out.convert("L")); print(n,a.shape,round(dt,2),a.mean(),flush=True)
    a=cv2.resize(a,(img.shape[1],img.shape[0])); cv2.imwrite(f"{BG}/maps/{n}__teed_raw.png",a)
