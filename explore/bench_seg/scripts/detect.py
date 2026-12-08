import sys,time,json; sys.path.insert(0,"/tmp/claude-0/s/847422254891/scratchpad/dct/bench_seg/scripts")
from common import *; import torch; torch.set_num_threads(2)
from PIL import Image
which=sys.argv[1]
meta=json.load(open(D+"/comp/meta.json"))
NAME={"fox":"fox","heron":"heron","stag":"deer","owl":"owl","iris":"flower","butterfly":"butterfly","rabbit":"rabbit","kingfisher":"bird","hedgehog":"hedgehog","squirrel":"squirrel","frog":"frog","parrot":"parrot","heron_photo":"heron","fox_photo":"fox"}
outp=D+f"/out/det_{which}.json"; res={}; 
def polys_to_mask(polys,h,w):
    m=np.zeros((h,w),np.uint8)
    for p in polys:
        for poly in p if isinstance(p[0],(list,tuple)) and isinstance(p[0][0],(list,tuple)) else [p]:
            a=np.array(poly,np.float32).reshape(-1,2); cv2.fillPoly(m,[a.round().astype(np.int32)],1)
    return m.astype(bool)
if which.startswith("dino"):
    from transformers import AutoProcessor, AutoModelForZeroShotObjectDetection
    r="IDEA-Research/grounding-dino-"+which[4:]; t=time.time()
    p=AutoProcessor.from_pretrained(r); m=AutoModelForZeroShotObjectDetection.from_pretrained(r).eval(); res["_load_s"]=time.time()-t
    for mm in meta:
        img=load_rgb(D+f"/comp/img/{mm['id']}.png"); pil=Image.fromarray(img); t=time.time()
        inp=p(images=pil,text=f"a {NAME[mm['subject']]}.",return_tensors="pt")
        with torch.no_grad(): out=m(**inp)
        dt=time.time()-t; best=None
        for th in (0.35,0.25,0.15,0.05):
            r_=p.post_process_grounded_object_detection(out,inp.input_ids,threshold=th,text_threshold=th,target_sizes=[pil.size[::-1]])[0]
            if len(r_["scores"]): i=int(r_["scores"].argmax()); best=dict(box=[float(v) for v in r_["boxes"][i]],score=float(r_["scores"][i]),th=th); break
        res[mm["id"]]=dict(t=dt,**(best or {"box":None})); print(mm["id"],round(dt,1),best,flush=True)
if which in("florence","florenceseg"):
    from transformers import AutoProcessor, Florence2ForConditionalGeneration
    r="florence-community/Florence-2-large"; t=time.time()
    p=AutoProcessor.from_pretrained(r); m=Florence2ForConditionalGeneration.from_pretrained(r).eval(); res["_load_s"]=time.time()-t
    for mm in meta:
        img=load_rgb(D+f"/comp/img/{mm['id']}.png"); pil=Image.fromarray(img); h,w=img.shape[:2]; e={}
        TASKS=[("refseg","<REFERRING_EXPRESSION_SEGMENTATION>",NAME[mm["subject"]])] if which=="florenceseg" else [("ground","<CAPTION_TO_PHRASE_GROUNDING>",NAME[mm["subject"]]),("od","<OD>",""),("refseg","<REFERRING_EXPRESSION_SEGMENTATION>",NAME[mm["subject"]])]
        for key,task,txt in TASKS:
            t=time.time(); inp=p(text=task+txt,images=pil,return_tensors="pt")
            with torch.no_grad(): g=m.generate(**inp,max_new_tokens=(1024 if which=='florenceseg' else 200),num_beams=1,do_sample=False)
            s=p.batch_decode(g,skip_special_tokens=False)[0]; dt=time.time()-t
            try: o=p.post_process_generation(s,task=task,image_size=pil.size)[task]
            except Exception as ex: o=None; e[key+"_err"]=str(ex)[:100]
            e[key+"_t"]=dt
            if o is not None:
                if key in("ground","od") and o.get("bboxes"): e[key]=dict(boxes=o["bboxes"],labels=o["labels"])
                if key=="refseg" and o.get("polygons"):
                    mk=polys_to_mask(o["polygons"][0] if o["polygons"] else [],h,w); cv2.imwrite(D+f"/masks/florence_refseg_{mm['id']}.png",mk.astype(np.uint8)*255)
        res[mm["id"]]=e; print(mm["id"],{k:(round(v,1) if isinstance(v,float) else (v if k.endswith("err") else "ok")) for k,v in e.items()},flush=True)
json.dump(res,open(outp,"w"),indent=1)
