import os, sys, time, json, numpy as np, torch
torch.set_num_threads(4)
from PIL import Image
from transformers import AutoProcessor, AutoModelForZeroShotObjectDetection
S="/tmp/claude-0/s/847422254891/scratchpad/dct/"
IMS={"leopard":S+"phase3/scenes/leopard_full.png","squirrel":S+"phase3/scenes/squirrel_full.png","heron":S+"gallery/canon/heron_s7/source.png","fox":S+"gallery/canon/fox_s6/source.png"}
name="IDEA-Research/grounding-dino-tiny"
p=AutoProcessor.from_pretrained(name); m=AutoModelForZeroShotObjectDetection.from_pretrained(name).eval()
text="an animal. a bird. a mammal. a cat. a squirrel. a deer. a fox."
for k,f in IMS.items():
    im=Image.open(f).convert("RGB"); W,H=im.size; sc=800/max(W,H); im2=im.resize((int(W*sc),int(H*sc)))
    t=time.time()
    inp=p(images=im2,text=text,return_tensors="pt")
    with torch.no_grad(): o=m(**inp)
    r=p.post_process_grounded_object_detection(o,inp.input_ids,threshold=0.25,text_threshold=0.2,target_sizes=[im2.size[::-1]])[0]
    print(k,round(time.time()-t,1),"s")
    for b,s,l in zip(r["boxes"],r["scores"],r["labels"]): print("  ",[int(x/sc) for x in b.tolist()],round(float(s),2),l)
