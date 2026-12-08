import time, numpy as np, torch
from PIL import Image
torch.set_num_threads(2)
class SamFam:
    def __init__(s,repo,v2=False):
        t=time.time(); s.v2=v2
        if v2:
            from transformers import Sam2Model,Sam2Processor
            s.proc=Sam2Processor.from_pretrained(repo); s.model=Sam2Model.from_pretrained(repo).eval()
        else:
            from transformers import SamModel,SamProcessor
            s.proc=SamProcessor.from_pretrained(repo); s.model=SamModel.from_pretrained(repo).eval()
        s.load_s=time.time()-t
    @torch.no_grad()
    def embed(s,img):
        t=time.time(); pil=Image.fromarray(img); inp=s.proc(images=pil,return_tensors="pt")
        emb=s.model.get_image_embeddings(inp["pixel_values"])
        s.last_embed_s=time.time()-t; s.emb=emb; s.pil=pil; s.inp0=inp; return s.last_embed_s
    @torch.no_grad()
    def _run(s,mo=False,**kw):
        t=time.time(); inp=s.proc(images=s.pil,return_tensors="pt",**kw); inp.pop("pixel_values")
        if s.v2:
            out=s.model(image_embeddings=s.emb,multimask_output=mo,**{k:v for k,v in inp.items() if k not in("original_sizes","reshaped_input_sizes")})
            ms=s.proc.post_process_masks(out.pred_masks.cpu(),inp["original_sizes"])[0]
        else:
            inp["image_embeddings"]=s.emb
            out=s.model(**{k:v for k,v in inp.items() if k not in("original_sizes","reshaped_input_sizes")},multimask_output=mo)
            ms=s.proc.image_processor.post_process_masks(out.pred_masks.cpu(),inp["original_sizes"],inp["reshaped_input_sizes"])[0]
        s.last_dec_s=time.time()-t
        return ms[0].numpy().astype(bool), out.iou_scores.cpu().numpy().reshape(-1)  # ms[0]: (nmask,H,W)
    def box(s,b):
        m,sc=s._run(False,input_boxes=[[list(map(float,b))]]); return m[0]
    def point(s,p):
        m,sc=s._run(True,input_points=[[[list(map(float,p))]]],input_labels=[[[1]]]); return m,sc
