"""Stage 1: SlimSAM subject masks (box + few points) -> canon/<id>/layers/subject_raw.png + prompts json."""
import os, json, sys, numpy as np, cv2, torch
torch.set_num_threads(2)
from PIL import Image
from transformers import SamModel, SamProcessor
G = os.path.dirname(os.path.abspath(__file__))
INP = {
 "heron_s7": dict(src="heron_flat_s7", faces="left", box=[50,30,485,582], pos=[[80,100],[327,500],[372,480]], neg=[]),
 "heron_paint_s5": dict(src="heron_paint_s5", faces="left", box=[85,25,485,590], pos=[[130,110],[262,480],[420,420]], neg=[]),
 "fox_s6": dict(src="fox_flat_s6", faces="right", box=[75,235,312,475], pos=[[100,430],[225,265],[270,252]], neg=[]),
}
proc = SamProcessor.from_pretrained("nielsr/slimsam-77-uniform"); model = SamModel.from_pretrained("nielsr/slimsam-77-uniform").eval()
for k, p in INP.items():
    d = f"{G}/canon/{k}"; os.makedirs(d + "/layers", exist_ok=True)
    im = Image.open(f"{G}/candidates/{p['src']}.png").convert("RGB"); im.save(d + "/source.png")
    pts = p["pos"] + p["neg"]; lab = [1]*len(p["pos"]) + [0]*len(p["neg"])
    with torch.no_grad():
        inp = proc(images=im, input_boxes=[[p["box"]]], input_points=[[pts]], input_labels=[[lab]], return_tensors="pt")
        o = model(**inp, multimask_output=True)
    ms = proc.image_processor.post_process_masks(o.pred_masks.cpu(), inp["original_sizes"], inp["reshaped_input_sizes"])[0][0].numpy()
    sc = o.iou_scores.cpu().numpy().ravel(); print(k, sc, ms.sum((1,2)))
    for i in range(3): cv2.imwrite(f"{d}/layers/_sam{i}.png", ms[i].astype(np.uint8)*255)
    json.dump(dict(p, iou=sc.tolist()), open(d + "/_prompts.json", "w"))
