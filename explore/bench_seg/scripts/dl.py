import time
from huggingface_hub import snapshot_download
for r,pat in [("nielsr/slimsam-77-uniform",None),("facebook/sam2.1-hiera-tiny",["*.safetensors","*.json","*.txt"]),("depth-anything/Depth-Anything-V2-Small-hf",None),
 ("onnx-community/BiRefNet_lite-ONNX",["onnx/model_fp16.onnx","*.json"]),("IDEA-Research/grounding-dino-tiny",["*.safetensors","*.json","*.txt"]),
 ("facebook/sam-vit-huge",["*.safetensors","*.json"]),("facebook/sam2.1-hiera-large",["*.safetensors","*.json"]),("IDEA-Research/grounding-dino-base",["*.safetensors","*.json","*.txt"]),
 ("florence-community/Florence-2-large",["*.safetensors","*.json","*.txt"])]:
    t=time.time()
    try:
        snapshot_download(r,allow_patterns=pat); print("ok",r,round(time.time()-t),flush=True)
    except Exception as e: print("FAIL",r,str(e)[:200],flush=True)
