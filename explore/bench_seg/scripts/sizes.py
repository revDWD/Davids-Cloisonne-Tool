from huggingface_hub import HfApi
a=HfApi()
for r in ["nielsr/slimsam-77-uniform","Zigeng/SlimSAM-uniform-77","facebook/sam-vit-base","facebook/sam-vit-huge","facebook/sam2.1-hiera-tiny","facebook/sam2.1-hiera-small","facebook/sam2.1-hiera-large","depth-anything/Depth-Anything-V2-Small-hf","ZhengPeng7/BiRefNet_lite","onnx-community/BiRefNet_lite-ONNX","IDEA-Research/grounding-dino-tiny","IDEA-Research/grounding-dino-base","florence-community/Florence-2-large","microsoft/Florence-2-large","Xenova/mobilesam","dhkim2810/MobileSAM","onnx-community/u2netp-ONNX","briaai/RMBG-1.4"]:
    try:
        i=a.model_info(r,files_metadata=True)
        print(r,"| lic:",i.card_data.get("license") if i.card_data else None,"|",[(s.rfilename,round((s.size or 0)/1e6)) for s in i.siblings if (s.size or 0)>5e6])
    except Exception as e: print(r,"ERR",str(e)[:80])
