import numpy as np,torch
from PIL import Image
torch.set_num_threads(2)
from transformers import SamModel, SamProcessor
D="/tmp/claude-0/s/847422254891/scratchpad/dct/"
proc=SamProcessor.from_pretrained("facebook/sam-vit-base"); sam=SamModel.from_pretrained("facebook/sam-vit-base")
for n,pts in [("ill_heron_reeds",[[330,400],[400,330],[300,450]]),("ill_lake_pines",[[360,340],[300,360],[440,380]])]:
    im=Image.open(D+f"testset/{n}.png").convert("RGB")
    inp=proc(im,input_points=[[pts]],input_labels=[[[1]*len(pts)]],return_tensors="pt")
    with torch.no_grad(): out=sam(**inp)
    m=proc.image_processor.post_process_masks(out.pred_masks,inp["original_sizes"],inp["reshaped_input_sizes"])[0][0].numpy()
    sc=out.iou_scores[0,0].numpy(); print(n,sc,[m[k].mean() for k in range(3)])
    k={"ill_heron_reeds":2,"ill_lake_pines":1}[n]; Image.fromarray(m[k].astype(np.uint8)*255).save(D+f"style_japanese/work/{n}_water.png")
