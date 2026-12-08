import time,numpy as np,torch
from PIL import Image
torch.set_num_threads(2)
from transformers import pipeline, SamModel, SamProcessor
D="/tmp/claude-0/s/847422254891/scratchpad/dct/"; W=D+"style_japanese/work/"
imgs={}
imgs["ill_heron_reeds"]=Image.open(D+"testset/ill_heron_reeds.png").convert("RGB")
imgs["hand_heron_reeds"]=Image.open(D+"testset/hand_heron_reeds.png").convert("RGB").crop((62,22,1082,1055))
for n,i in imgs.items(): i.save(W+n+"_in.png")
boxes={"ill_heron_reeds":[137,39,372,457],"hand_heron_reeds":[118,78,808,1030]}  # ill: DETR 'bird' box (0.81); hand: DETR found nothing, hand box
t=time.time()
proc=SamProcessor.from_pretrained("facebook/sam-vit-base"); sam=SamModel.from_pretrained("facebook/sam-vit-base"); print("sam load",time.time()-t,flush=True)
for n,im in imgs.items():
    t=time.time()
    inp=proc(im,input_boxes=[[boxes[n]]],return_tensors="pt")
    with torch.no_grad(): out=sam(**inp)
    m=proc.image_processor.post_process_masks(out.pred_masks,inp["original_sizes"],inp["reshaped_input_sizes"])[0][0]
    sc=out.iou_scores[0,0].numpy(); k=int(sc.argmax())
    mask=m[k].numpy().astype(np.uint8)*255
    Image.fromarray(mask).save(W+n+"_mask.png"); print(n,"sam",time.time()-t,sc,boxes[n],mask.mean()/255,flush=True)
