import os,time
from huggingface_hub import snapshot_download
for repo,pat in [("stable-diffusion-v1-5/stable-diffusion-v1-5",["model_index.json","*/config.json","scheduler/*","tokenizer/*","*/diffusion_pytorch_model.fp16.safetensors","text_encoder/model.fp16.safetensors"]),
 ("lllyasviel/control_v11p_sd15_lineart",["*.json","*fp16*"]),("latent-consistency/lcm-lora-sdv1-5",["*"])]:
    t=time.time()
    try:
        p=snapshot_download(repo,allow_patterns=pat); print(repo,p,round(time.time()-t),flush=True)
        os.system(f"du -shL {p}/* | head -20")
    except Exception as e: print("FAIL",repo,repr(e)[:300],flush=True)
