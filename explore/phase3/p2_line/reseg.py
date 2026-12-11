import os, numpy as np, cv2, torch
from PIL import Image
from transformers import SamModel, SamProcessor
torch.set_num_threads(4)
F="/tmp/claude-0/s/847422254891/scratchpad/fail"
proc = SamProcessor.from_pretrained("nielsr/slimsam-77-uniform"); model = SamModel.from_pretrained("nielsr/slimsam-77-uniform").eval()
im=Image.open(F+"/leopard_full.png").convert("RGB")
pos=[[1100,400],[940,260],[1500,450],[1400,700],[1450,560],[820,520],[915,320],[935,365],[905,345]]
neg=[[1100,640],[900,720],[1300,780],[1600,830],[1700,800]]
pts=pos+neg; lab=[1]*len(pos)+[0]*len(neg)
with torch.no_grad():
    inp=proc(images=im,input_boxes=[[[700,150,1830,870]]],input_points=[[pts]],input_labels=[[lab]],return_tensors="pt")
    o=model(**inp,multimask_output=True)
ms=proc.image_processor.post_process_masks(o.pred_masks.cpu(),inp["original_sizes"],inp["reshaped_input_sizes"])[0][0].numpy()
sc=o.iou_scores.cpu().numpy().ravel(); print(sc)
a=np.array(im)
for i in range(3):
    m=ms[i].astype(np.uint8); cv2.imwrite(f"leopard_mask_B{i}.png",m*255)
    ov=(a*0.4+255*0.6).astype(np.uint8); ov[m>0]=a[m>0]
    Image.fromarray(ov[100:900,650:1900]).resize((1000,640)).save(f"leopard_B{i}.png")
