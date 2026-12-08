import os, json, time, torch, numpy as np, cv2
torch.set_num_threads(2)
from diffusers import AutoPipelineForText2Image
from PIL import Image
D="/tmp/claude-0/s/847422254891/scratchpad/dct/bench_seg/comp"
os.makedirs(D+"/raw",exist_ok=True)
p=AutoPipelineForText2Image.from_pretrained("stabilityai/sd-turbo",torch_dtype=torch.float32,variant="fp16")
p.set_progress_bar_config(disable=True)
subj_old=[("fox","a red fox sitting, full body, flat colour illustration, bold shapes, isolated on a plain white background",1,"ill"),
("heron","a grey heron standing, full body, flat colour illustration, isolated on a plain white background",2,"ill"),
("stag","a deer stag standing, full body, storybook illustration, isolated on a plain white background",3,"ill"),
("owl","an owl perched, full body, flat colour illustration, isolated on a plain white background",4,"ill"),
("iris","a purple iris flower with green leaves, botanical illustration, isolated on a plain white background",5,"ill"),
("butterfly","a orange and black butterfly, wings open, illustration, isolated on a plain white background",6,"ill"),
("rabbit","a brown rabbit sitting, full body, flat colour illustration, isolated on a plain white background",7,"ill"),
("kingfisher","a blue kingfisher bird perched, illustration, isolated on a plain white background",8,"ill"),
("hedgehog","photo of a hedgehog, full body, studio photograph, isolated on a plain white background",9,"photo"),
("squirrel","photo of a red squirrel sitting, studio photograph, isolated on a plain white background",10,"photo"),
("frog","photo of a green tree frog, studio photograph, isolated on a plain white background",11,"photo"),
("stag_photo","photo of a deer stag standing, full body, studio photograph, isolated on a plain white background",12,"photo")]
subj=[("stag","a deer stag standing, side view, storybook illustration, die-cut sticker, pure white background, no shadow, no ground, no frame",103,"ill"),
("iris","a single purple iris flower with leaves, botanical illustration, die-cut sticker, pure white background, no frame",105,"ill"),
("kingfisher","a blue kingfisher bird, illustration, die-cut sticker on a pure white background, no branch, no frame",108,"ill"),
("hedgehog","photo of a hedgehog, studio photograph, floating cutout on a pure white background, no shadow, no ground",109,"photo"),
("squirrel","photo of a red squirrel, studio photograph, floating cutout on a pure white background, no shadow, no ground",110,"photo"),
("stag_photo","photo of a deer stag standing, studio photograph, cutout on a pure white background, no shadow, no ground, no frame",112,"photo")]
bgs=[("bg_forest_ill","a dense forest with tall trees, flat colour landscape illustration, simple shapes",21),
("bg_reeds_ill","reeds and a pond, painterly illustration, watercolour, soft colours",22),
("bg_meadow_ill","a wildflower meadow with hills, flat colour illustration, stylised",23),
("bg_lake_ill","a lake with pine trees, storybook illustration, gouache",24),
("bg_forest_photo","photo of a forest floor with ferns and trees, natural light, photograph",31),
("bg_reeds_photo","photo of reeds by a pond, natural light, photograph",32),
("bg_meadow_photo","photo of a wildflower meadow, natural light, photograph",33)]
meta=[]
for kind,items in (("subj",subj),("bg",bgs)):
  for it in items:
    n,pr,seed=it[0],it[1],it[2]; t=time.time()
    if kind=='bg': continue
    im=p(pr,num_inference_steps=2,guidance_scale=0.0,height=512,width=512,generator=torch.Generator().manual_seed(seed)).images[0]
    im.save(f"{D}/raw/{n}.png"); print(n,round(time.time()-t,1),flush=True)
    meta.append(dict(id=n,prompt=pr,seed=seed,seconds=round(time.time()-t,1)))

