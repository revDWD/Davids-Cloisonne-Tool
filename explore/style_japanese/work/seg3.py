import numpy as np,torch
from PIL import Image
torch.set_num_threads(2)
from transformers import SamModel, SamProcessor
D="/tmp/claude-0/s/847422254891/scratchpad/dct/"
im=Image.open(D+"testset/ill_lake_pines.png").convert("RGB")
proc=SamProcessor.from_pretrained("facebook/sam-vit-base"); sam=SamModel.from_pretrained("facebook/sam-vit-base")
inp=proc(im,input_boxes=[[[130,250,280,512]]],return_tensors="pt")
with torch.no_grad(): out=sam(**inp)
m=proc.image_processor.post_process_masks(out.pred_masks,inp["original_sizes"],inp["reshaped_input_sizes"])[0][0].numpy()
k=int(out.iou_scores[0,0].argmax()); print(out.iou_scores); Image.fromarray(m[k].astype(np.uint8)*255).save(D+"style_japanese/work/lake_mask.png")
