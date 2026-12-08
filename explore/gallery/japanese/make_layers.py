"""Make a canon dir (source.png, layers/subject.png, layers/subject_lines.png, layers/water.png) from an image and a maker's box.
Browser-class models only: SlimSAM (box [+ clicks]) and PiDiNet. usage: make_layers.py --image x.png --box x0,y0,x1,y1 [--pos x,y;..] [--neg x,y;..] [--water x,y;..] --out dir
Coordinates are in pixels of the source image."""
import argparse,os,time,numpy as np,torch,cv2
from PIL import Image
torch.set_num_threads(2)
ap=argparse.ArgumentParser(); ap.add_argument("--image"); ap.add_argument("--box"); ap.add_argument("--pos",default=""); ap.add_argument("--neg",default="")
ap.add_argument("--water",default=""); ap.add_argument("--mask_index",type=int,default=-1); ap.add_argument("--out"); ap.add_argument("--crop",default="")
a=ap.parse_args()
pts=lambda s:[[float(v) for v in p.split(",")] for p in s.split(";") if p]
os.makedirs(a.out+"/layers",exist_ok=True)
im=Image.open(a.image).convert("RGB")
if a.crop: im=im.crop(tuple(int(v) for v in a.crop.split(",")))
im.save(a.out+"/source.png")
from transformers import SamModel, SamProcessor
proc=SamProcessor.from_pretrained("nielsr/slimsam-77-uniform"); sam=SamModel.from_pretrained("nielsr/slimsam-77-uniform")
def seg(box=None,pos=(),neg=(),idx=-1):
    kw={}
    P=list(pos)+list(neg)
    if P: kw["input_points"]=[[P]]; kw["input_labels"]=[[[1]*len(pos)+[0]*len(neg)]]
    if box: kw["input_boxes"]=[[box]]
    inp=proc(im,return_tensors="pt",**kw)
    with torch.no_grad(): out=sam(**inp)
    m=proc.image_processor.post_process_masks(out.pred_masks,inp["original_sizes"],inp["reshaped_input_sizes"])[0][0].numpy()
    sc=out.iou_scores[0,0].numpy(); k=int(sc.argmax()) if idx<0 else idx
    return m[k],sc
t=time.time()
box=[float(v) for v in a.box.split(",")]
m,sc=seg(box,pts(a.pos),pts(a.neg),a.mask_index); print("slimsam subject",round(time.time()-t,1),"s scores",sc)
Image.fromarray(m.astype(np.uint8)*255).save(a.out+"/layers/subject.png")
if a.water:
    t=time.time(); w,sc=seg(None,pts(a.water),(),a.mask_index if a.mask_index>=0 else 1); print("slimsam water",round(time.time()-t,1),"s",sc)
    Image.fromarray(w.astype(np.uint8)*255).save(a.out+"/layers/water.png")
from controlnet_aux import PidiNetDetector
t=time.time(); det=PidiNetDetector.from_pretrained("lllyasviel/Annotators")
sz=max(im.size)
o=det(im,detect_resolution=min(1024,sz),image_resolution=sz,safe=False).convert("L").resize(im.size)
o.save(a.out+"/layers/subject_lines.png"); print("pidinet",round(time.time()-t,1),"s")
