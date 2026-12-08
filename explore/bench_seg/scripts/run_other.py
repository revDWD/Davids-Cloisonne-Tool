"""usage: run_other.py nomodel|depth|birefnet"""
import sys,time,json,glob; sys.path.insert(0,"/tmp/claude-0/s/847422254891/scratchpad/dct/bench_seg/scripts")
from common import *; import torch; torch.set_num_threads(2)
from PIL import Image
KEY=sys.argv[1]
meta=json.load(open(D+"/comp/meta.json"))
imgs=[("comp",mm["id"],D+f"/comp/img/{mm['id']}.png",D+f"/comp/gt/{mm['id']}.png") for mm in meta]
imgs+=[("logo",n,T+f"/{n}.png",D+f"/masks/svg_gt/{n}_subject.png") for n in ("logo_leaf_monogram","logo_tree_circle")]
os.makedirs(D+f"/masks/{KEY}",exist_ok=True); out=open(D+f"/out/res_{KEY}.jsonl","a"); load_s=0
def rec(group,name,prompt,mask,gt,dt,extra=None):
    r=dict(model=KEY,group=group,image=name,prompt=prompt,enc_s=dt,dec_s=0,load_s=load_s,**metrics(mask,gt)); r.update(extra or {})
    out.write(json.dumps(r)+"\n"); out.flush(); cv2.imwrite(D+f"/masks/{KEY}/{prompt}__{name}.png",mask.astype(np.uint8)*255)
if KEY=="depth":
    from transformers import AutoImageProcessor, AutoModelForDepthEstimation
    t=time.time(); r="depth-anything/Depth-Anything-V2-Small-hf"; P=AutoImageProcessor.from_pretrained(r); Mo=AutoModelForDepthEstimation.from_pretrained(r).eval(); load_s=time.time()-t
if KEY=="birefnet":
    import onnxruntime as ort
    f=glob.glob(D+"/../hf_cache/hub/models--onnx-community--BiRefNet_lite-ONNX/snapshots/*/onnx/model.onnx")[0]
    so=ort.SessionOptions(); so.intra_op_num_threads=2; so.log_severity_level=3; so.enable_mem_pattern=False; so.enable_cpu_mem_arena=False
    t=time.time(); S=ort.InferenceSession(f,so,providers=["CPUExecutionProvider"]); load_s=time.time()-t
for group,name,ip,gp in imgs:
    img=load_rgb(ip); h,w=img.shape[:2]; gt=cv2.imread(gp,0)>127
    if KEY=="nomodel":
        t=time.time(); rec(group,name,"otsu",m_otsu(img),gt,time.time()-t)
        b=gt_box(gt,0.04); t=time.time(); rec(group,name,"grabcut_box",m_grabcut_box(img,b),gt,time.time()-t)
        t=time.time(); rec(group,name,"kmeans_lab",m_kmeans(img),gt,time.time()-t)
        t=time.time(); rec(group,name,"saliency_sr",m_saliency(img),gt,time.time()-t)
    if KEY=="depth":
        t=time.time(); inp=P(images=Image.fromarray(img),return_tensors="pt")
        with torch.no_grad(): d=Mo(**inp).predicted_depth[0].numpy()
        dt=time.time()-t; d=cv2.resize(d,(w,h),interpolation=cv2.INTER_CUBIC); d8=((d-d.min())/(d.max()-d.min()+1e-9)*255).astype(np.uint8)
        _,b=cv2.threshold(d8,0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU); rec(group,name,"auto_otsu_depth",largest_central(b>0),gt,dt)
        cv2.imwrite(D+f"/masks/depth/map__{name}.png",d8)
    if KEY=="birefnet":
        x=cv2.resize(img,(1024,1024)).astype(np.float32)/255; x=((x-[0.485,0.456,0.406])/[0.229,0.224,0.225]).transpose(2,0,1)[None].astype(np.float32)
        t=time.time(); o=S.run(None,{"input_image":x})[0][0,0]; dt=time.time()-t
        a=1/(1+np.exp(-o.astype(np.float32))); a=cv2.resize(a,(w,h),interpolation=cv2.INTER_LINEAR)
        rec(group,name,"auto_salient",a>0.5,gt,dt); cv2.imwrite(D+f"/masks/birefnet/alpha__{name}.png",(a*255).astype(np.uint8))
    print(KEY,name,flush=True)
if KEY=="nomodel":  # partition baseline: k-means colour CCs on SVG art
    svgs=["logo_leaf_monogram","logo_tree_circle","svg_leaf_branch","svg_waves_mountain"]
    for n in svgs:
        img=load_rgb(T+f"/{n}.png"); h,w=img.shape[:2]; lab=np.load(D+f"/masks/svg_gt/{n}_labels.npy"); ids=[i for i in np.unique(lab) if i>0]
        for k in (8,16):
            t=time.time(); Z=cv2.cvtColor(img,cv2.COLOR_RGB2LAB).reshape(-1,3).astype(np.float32); cv2.setRNGSeed(1)
            _,l,_=cv2.kmeans(Z,k,None,(cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER,20,0.5),2,cv2.KMEANS_PP_CENTERS); l=l.reshape(h,w)
            comps=[]
            for c in range(k):
                nn,cl,st,_=cv2.connectedComponentsWithStats((l==c).astype(np.uint8),connectivity=4)
                comps+=[cl==i for i in range(1,nn) if st[i,4]>=0.0015*h*w]
            best=np.array([max([iou(c,lab==i) for c in comps] or [0]) for i in ids])
            out.write(json.dumps(dict(model="nomodel",group="partition",image=n,prompt=f"kmeans{k}_cc",n_true=len(ids),n_masks=len(comps),mean_best_iou=float(best.mean()),frac_ge07=float((best>=0.7).mean()),frac_ge05=float((best>=0.5).mean()),enc_s=time.time()-t,dec_s=0,load_s=0))+"\n"); out.flush()
