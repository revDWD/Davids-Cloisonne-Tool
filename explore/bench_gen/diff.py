import sys; sys.path.insert(0,"/tmp/claude-0/s/847422254891/scratchpad/dct/bench_gen")
from lib import *
import torch, time, json
torch.set_num_threads(2)
from diffusers import StableDiffusionControlNetPipeline, ControlNetModel, LCMScheduler
from PIL import Image
t=time.time()
cn=ControlNetModel.from_pretrained("lllyasviel/control_v11p_sd15_lineart",torch_dtype=torch.float32,variant="fp16")
pipe=StableDiffusionControlNetPipeline.from_pretrained("stable-diffusion-v1-5/stable-diffusion-v1-5",controlnet=cn,torch_dtype=torch.float32,variant="fp16",safety_checker=None,requires_safety_checker=False)
pipe.scheduler=LCMScheduler.from_config(pipe.scheduler.config)
pipe.load_lora_weights("latent-consistency/lcm-lora-sdv1-5"); pipe.fuse_lora()
print("load",round(time.time()-t,1),flush=True)
SUB={"ill_fox_forest":"a fox sitting in a forest","ill_heron_reeds":"a heron standing among reeds at a pond","ill_owl_branch":"an owl on a leafy branch",
 "hand_fox_ferns":"a fox face among ferns","photo_deer_clearing":"a deer in a forest clearing","svg_leaf_branch":"two small birds on a leafy branch"}
STY={"minimal":("monochrome minimalist line art of {s}, a few bold clean continuous outlines, flat simple shapes, large open areas, vector logo, monochrome, black ink only, white background, no colour",0.9),
 "ukiyo":("{s}, Japanese ukiyo-e woodblock print, bold black contour lines, calligraphic brush outline, key block line drawing, monochrome black ink only, white paper, no colour",0.75),
 "nouveau":("{s}, Art Nouveau stained glass design, flowing whiplash curves, botanical ornament, bold black leading lines between panes, Mucha, monochrome black ink outline only, white background, no colour",0.6)}
NEG="color, colour, shading, gradient, grey, photo, blurry, texture, text, watermark, noisy"
imgs=sys.argv[1].split(",") ; sty=sys.argv[2].split(",") if len(sys.argv)>2 else list(STY)
import os
T=json.load(open(f'{BG}/gen/times.json')) if os.path.exists(f'{BG}/gen/times.json') else {}
for n in imgs:
    c=cv2.imread(f"{BG}/maps/{n}__lineart_raw.png",0); c=cv2.resize(c,(512,512)); ctrl=Image.fromarray(np.stack([c]*3,-1))
    for k in sty:
        if os.path.exists(f'{BG}/gen/{n}__sd_{k}_raw.png'): continue
        p,cs=STY[k]; t=time.time()
        g=torch.Generator().manual_seed(7)
        out=pipe(p.format(s=SUB[n]),negative_prompt=NEG,image=ctrl,num_inference_steps=6,guidance_scale=1.0,controlnet_conditioning_scale=cs,generator=g,height=512,width=512).images[0]
        dt=time.time()-t; out.save(f"{BG}/gen/{n}__sd_{k}_raw.png"); T[f"{n}__{k}"]=dt; print(n,k,round(dt,1),flush=True)
        json.dump(T,open(f"{BG}/gen/times.json","w"))
