import sys; sys.path.insert(0,"/tmp/claude-0/s/847422254891/scratchpad/dct/bench_gen")
from lib import *
import torch, time, numpy as np, cv2, traceback
torch.set_num_threads(2)
from controlnet_aux import HEDdetector, PidiNetDetector, LineartDetector, LineartAnimeDetector
from PIL import Image
def mk():
    d={}
    for nm,cls in [("hed",HEDdetector),("pidi",PidiNetDetector),("lineart",LineartDetector),("lineart_anime",LineartAnimeDetector)]:
        try: d[nm]=cls.from_pretrained("lllyasviel/Annotators")
        except Exception as e: print("load fail",nm,repr(e)[:200])
    try:
        from controlnet_aux import TEEDdetector
        d["teed"]=TEEDdetector.from_pretrained("fal-ai/teed",filename="5_model.pth")
    except Exception as e: print("teed fail",repr(e)[:300])
    return d
D=mk(); print(list(D),flush=True)
for n in IMGS:
    img=load(n,512); pil=Image.fromarray(cv2.cvtColor(img,cv2.COLOR_BGR2RGB))
    for k,det in D.items():
        t=time.time()
        try:
            kw=dict(detect_resolution=512,image_resolution=512)
            if k=="pidi": kw["safe"]=False
            out=det(pil,**kw)
        except Exception as e: print("fail",k,n,repr(e)[:200]); continue
        dt=time.time()-t
        a=np.array(out.convert("L")); cv2.imwrite(f"{BG}/maps/{n}__{k}_raw.png",a)
        print(n,k,round(dt,2),a.mean(),flush=True)
