import os, sys, time, numpy as np, torch, cv2
from PIL import Image
torch.set_num_threads(2)
from transformers import SamModel, SamProcessor, pipeline
R='/tmp/claude-0/s/847422254891/scratchpad/dct/style_minimalist'
def load_sam():
    t=time.time(); m=SamModel.from_pretrained("facebook/sam-vit-base").eval(); p=SamProcessor.from_pretrained("facebook/sam-vit-base"); print("sam load",time.time()-t,flush=True); return m,p
def sam_embed(m,p,img):
    t=time.time(); inp=p(img,return_tensors="pt")
    with torch.no_grad(): emb=m.get_image_embeddings(inp["pixel_values"])
    print("sam encode",time.time()-t,flush=True); return emb,inp
def sam_masks(m,p,img,emb,inp,pts):
    # pts: list of (x,y) in image px; one prompt each; returns masks (N,H,W) bool, scores
    t=time.time(); pts=np.array(pts,float)
    ip=torch.tensor(pts[None,:,None,:],dtype=torch.float32)  # 1,N,1,2
    ip=ip*inp["reshaped_input_sizes"][0].flip(0).float()/inp["original_sizes"][0].flip(0).float()
    lab=torch.ones(1,len(pts),1,dtype=torch.long)
    with torch.no_grad(): out=m(image_embeddings=emb,input_points=ip,input_labels=lab,multimask_output=True)
    ms=p.image_processor.post_process_masks(out.pred_masks,inp["original_sizes"],inp["reshaped_input_sizes"])[0] # N,3,H,W
    sc=out.iou_scores[0]  # N,3
    print("sam decode",len(pts),time.time()-t,flush=True)
    return ms.numpy(),sc.numpy()
def sam_subject(m,p,img,emb,inp,pts):
    ip=torch.tensor(np.array(pts,float)[None,None,:,:],dtype=torch.float32)
    ip=ip*inp["reshaped_input_sizes"][0].flip(0).float()/inp["original_sizes"][0].flip(0).float()
    lab=torch.ones(1,1,len(pts),dtype=torch.long)
    with torch.no_grad(): out=m(image_embeddings=emb,input_points=ip,input_labels=lab,multimask_output=True)
    ms=p.image_processor.post_process_masks(out.pred_masks,inp["original_sizes"],inp["reshaped_input_sizes"])[0][0].numpy()
    sc=out.iou_scores[0,0].numpy(); return ms,sc
