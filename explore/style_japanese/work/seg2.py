import numpy as np,torch
from PIL import Image
torch.set_num_threads(2)
from transformers import SamModel, SamProcessor
W="/tmp/claude-0/s/847422254891/scratchpad/dct/style_japanese/work/"
im=Image.open(W+"hand_heron_reeds_in.png").convert("RGB")
proc=SamProcessor.from_pretrained("facebook/sam-vit-base"); sam=SamModel.from_pretrained("facebook/sam-vit-base")
pts=[[[618,448],[368,278],[268,128],[560,330],[138,778],[938,578],[60,300],[560,900]]]; lab=[[1,1,1,1,0,0,0,0]]
inp=proc(im,input_points=pts,input_labels=lab,return_tensors="pt")
with torch.no_grad(): out=sam(**inp)
m=proc.image_processor.post_process_masks(out.pred_masks,inp["original_sizes"],inp["reshaped_input_sizes"])[0][0].numpy()
print(out.iou_scores[0,0])
a0=np.array(im.resize((400,400))).astype(float)
tiles=[]
for k in range(3):
    mk=np.array(Image.fromarray(m[k].astype(np.uint8)*255).resize((400,400)))>0; a=a0.copy(); a[mk]=a[mk]*.5+np.array([255,0,0])*.5; tiles.append(a)
    Image.fromarray(m[k].astype(np.uint8)*255).save(W+f"hand_pt_mask{k}.png")
Image.fromarray(np.hstack(tiles).astype('uint8')).save(W+"hand_pt_vis.png")
