import json, time, os, sys, torch
torch.set_num_threads(2)
from diffusers import StableDiffusionPipeline, LCMScheduler
D = os.path.dirname(os.path.abspath(__file__)) + "/candidates"
p = StableDiffusionPipeline.from_pretrained("stable-diffusion-v1-5/stable-diffusion-v1-5", torch_dtype=torch.float32, variant="fp16", safety_checker=None)
p.scheduler = LCMScheduler.from_config(p.scheduler.config)
p.load_lora_weights("latent-consistency/lcm-lora-sdv1-5", weight_name="pytorch_lora_weights.safetensors")
p.fuse_lora(); p.set_progress_bar_config(disable=True)
NEG = "text, watermark, signature, frame, border, deformed, extra legs, extra limbs, blurry, cropped, multiple animals, photo"
FLAT = "flat colour poster illustration, bold simple shapes, clean vector style, limited palette, negative space"
PAINT = "refined painterly illustration, gouache, soft gradients, elegant composition, negative space"
jobs = []
def add(id_, sub, style, seeds, w=512, h=640, steps=6):
    for s in seeds: jobs.append((f"{id_}_s{s}", f"{sub}, {style}", s, w, h, steps))
add("heron_flat", "a single tall grey heron standing in shallow marsh water, long neck, long beak, long thin legs, reeds, pale moon, distant shore", FLAT, [3,7,12])
add("heron_paint", "a single tall grey heron standing in shallow marsh water, long neck, long beak, reeds, low sun, misty distant shore", PAINT, [5,9,21])
add("crane_flat", "a white crane standing in a marsh, long neck, long legs, cattails, large circle moon, water line", FLAT, [4,8])
add("fox_flat", "a red fox standing in woodland, bushy tail, side view, a few tree trunks, fallen leaves, low sun", FLAT, [2,6], 512, 512)
add("fox_paint", "a red fox walking in woodland, side view, birch trunks, ferns, soft light", PAINT, [3,11], 512, 512)
add("marsh_flat", "a marshland landscape with reeds, still water, distant shore and a big moon, no animals", FLAT, [1,5], 640, 512)
add("marsh_paint", "a marshland at dawn with reeds, still water, low hills, a flying bird silhouette", PAINT, [2,6], 640, 512)
only = sys.argv[1:] 
meta = []
for id_, prompt, seed, w, h, steps in jobs:
    t = time.time()
    img = p(prompt, negative_prompt=NEG, num_inference_steps=steps, guidance_scale=1.5, width=w, height=h, generator=torch.Generator().manual_seed(seed)).images[0]
    dt = time.time() - t
    img.save(f"{D}/{id_}.png")
    meta.append(dict(id=id_, file=f"{id_}.png", prompt=prompt, negative_prompt=NEG, seed=seed, steps=steps, guidance=1.5, size=[w,h], seconds=round(dt,1),
        model="stable-diffusion-v1-5/stable-diffusion-v1-5 + latent-consistency/lcm-lora-sdv1-5", licence="CreativeML OpenRAIL-M (commercial use permitted); LCM-LoRA OpenRAIL++-M"))
    json.dump(meta, open(D + "/candidates.json", "w"), indent=1)
    print(id_, round(dt,1), flush=True)
