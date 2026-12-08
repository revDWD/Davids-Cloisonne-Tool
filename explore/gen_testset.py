"""Generate the T2I part of the DCT test set (sd-turbo, CPU). Run with HF_HOME=dct/hf_cache."""
import json, time, os, sys, torch, numpy as np, cv2
from diffusers import AutoPipelineForText2Image
from PIL import Image
D = os.path.dirname(os.path.abspath(__file__)) + "/testset"
os.makedirs(D + "/raw", exist_ok=True)
MODEL = "stabilityai/sd-turbo"; STEPS = 2; RES = 512
p = AutoPipelineForText2Image.from_pretrained(MODEL, torch_dtype=torch.float32, variant="fp16")
p.set_progress_bar_config(disable=True)
jobs = [
 ("ill_fox_forest","illustration","a red fox sitting in a forest, flat colour illustration, bold shapes, vector style, simple, clean outlines", 11),
 ("ill_heron_reeds","illustration","a heron standing among reeds at a pond, painterly illustration, watercolour, soft colours", 22),
 ("ill_iris_fern","illustration","botanical illustration of an iris flower and ferns, flat colours, bold dark outlines, art nouveau poster", 33),
 ("ill_lake_pines","illustration","a mountain lake surrounded by pine trees, flat colour landscape illustration, simple shapes, stylised", 44),
 ("ill_owl_branch","illustration","an owl perched on a branch with leaves, storybook illustration, gouache, bold shapes", 55),
 ("photo_deer_clearing","photograph","photo of a deer in a forest clearing, natural light, 35mm photograph", 101),
 ("photo_waterfall_ferns","photograph","photo of a small waterfall among ferns and mossy rocks, photograph", 102),
 ("photo_meadow_birch","photograph","photo of a wildflower meadow with birch trees at sunrise, photograph", 103),
 ("hand_heron_reeds","hand_drawing","pen and ink line drawing of a heron among reeds, black ink on white paper, no shading, clean line art", 201),
 ("hand_oak_leaves","hand_drawing","pencil sketch of an oak branch with leaves and acorns, line drawing on white paper", 202),
 ("hand_fox_ferns","hand_drawing","pen line drawing of a fox curled up among ferns, black ink on white paper, line art", 203),
]
meta = []
for id_, cls, prompt, seed in jobs:
    t = time.time()
    img = p(prompt, num_inference_steps=STEPS, guidance_scale=0.0, height=RES, width=RES, generator=torch.Generator().manual_seed(seed)).images[0]
    dt = time.time() - t
    img.save(f"{D}/raw/{id_}.png")
    meta.append(dict(id=id_, cls=cls, prompt=prompt, seed=seed, model=MODEL, steps=STEPS, res=RES, seconds=round(dt, 1)))
    print(id_, round(dt, 1), flush=True)
json.dump(meta, open(D + "/raw/t2i_meta.json", "w"), indent=1)
