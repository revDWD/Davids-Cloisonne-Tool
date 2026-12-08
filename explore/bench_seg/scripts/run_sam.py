"""usage: run_sam.py <key>   key in slimsam|sam2tiny|sam2large|samh"""
import sys,time,json,glob; sys.path.insert(0,"/tmp/claude-0/s/847422254891/scratchpad/dct/bench_seg/scripts")
from common import *; from models import *
KEY=sys.argv[1]; REPO={"slimsam":("nielsr/slimsam-77-uniform",False),"sam2tiny":("facebook/sam2.1-hiera-tiny",True),"sam2large":("facebook/sam2.1-hiera-large",True),"samh":("facebook/sam-vit-huge",False)}[KEY]
meta=json.load(open(D+"/comp/meta.json"))
dets={k:json.load(open(D+f"/out/det_{k}.json")) for k in ("dinotiny","dinobase","florence") if os.path.exists(D+f"/out/det_{k}.json")}
imgs=[("comp",mm["id"],D+f"/comp/img/{mm['id']}.png",D+f"/comp/gt/{mm['id']}.png") for mm in meta]
imgs+=[("logo",n,T+f"/{n}.png",D+f"/masks/svg_gt/{n}_subject.png") for n in ("logo_leaf_monogram","logo_tree_circle")]
svgs=["logo_leaf_monogram","logo_tree_circle","svg_leaf_branch","svg_waves_mountain"]
os.makedirs(D+f"/masks/{KEY}",exist_ok=True); rows=[]; out=open(D+f"/out/res_{KEY}.jsonl","a")
M=SamFam(*REPO); load_s=M.load_s; print(KEY,"load",load_s,flush=True)
def save(tag,name,m): cv2.imwrite(D+f"/masks/{KEY}/{tag}__{name}.png",m.astype(np.uint8)*255)
def rec(group,name,prompt,mask,gt,enc,dec,extra=None):
    r=dict(model=KEY,group=group,image=name,prompt=prompt,enc_s=enc,dec_s=dec,load_s=load_s,**metrics(mask,gt)); r.update(extra or {})
    out.write(json.dumps(r)+"\n"); out.flush(); save(prompt,name,mask)
def grid_masks(M,h,w,n=12,bs=16):
    xs=(np.arange(n)+0.5)/n; pts=[(x*w,y*h) for y in xs for x in xs]; cands=[]; t=time.time()
    for i in range(0,len(pts),bs):
        chunk=pts[i:i+bs]
        with torch.no_grad():
            inp=M.proc(images=M.pil,input_points=[[[list(map(float,p))] for p in chunk]],input_labels=[[[1]]*len(chunk)],return_tensors="pt"); inp.pop("pixel_values")
            if M.v2:
                o=M.model(image_embeddings=M.emb,multimask_output=True,**{k:v for k,v in inp.items() if k not in("original_sizes","reshaped_input_sizes")})
                lg=M.proc.post_process_masks(o.pred_masks.cpu(),inp["original_sizes"],binarize=False)[0]
            else:
                inp["image_embeddings"]=M.emb
                o=M.model(**{k:v for k,v in inp.items() if k not in("original_sizes","reshaped_input_sizes")},multimask_output=True)
                lg=M.proc.image_processor.post_process_masks(o.pred_masks.cpu(),inp["original_sizes"],inp["reshaped_input_sizes"],binarize=False)[0]
        sc=o.iou_scores.cpu().numpy().reshape(len(chunk),-1); lg=lg.numpy()  # (P,3,H,W)
        for pi in range(len(chunk)):
            for k in range(lg.shape[1]):
                l=lg[pi,k]; a=(l>0); s=a.sum()
                if s<0.002*h*w: continue
                stab=(l>1).sum()/max(1,(l>-1).sum())
                if sc[pi,k]<0.80 or stab<0.9: continue
                cands.append((float(sc[pi,k]),float(stab),a))
    cands.sort(key=lambda c:-c[0]*c[1]); kept=[]
    for c in cands:
        a=cv2.resize(c[2].astype(np.uint8),(128,128),interpolation=cv2.INTER_AREA)>0
        if all(((a&k[3]).sum()/max(1,(a|k[3]).sum()))<0.7 for k in kept): kept.append((c[0],c[1],c[2],a))
    return kept,time.time()-t,len(cands)
def pick_subject(kept,h,w):
    best=None;bs=-1
    for sc,st,a,_ in kept:
        fr=a.mean()
        if fr<0.02 or fr>0.7: continue
        ys,xs=np.where(a); touch=(ys.min()==0)+(ys.max()==h-1)+(xs.min()==0)+(xs.max()==w-1)
        d=np.hypot((xs.mean()-w/2)/w,(ys.mean()-h/2)/h); s=sc*st*(1-min(d,0.7))*(0.25 if touch>=2 else 1)*np.sqrt(fr)
        if s>bs: bs=s;best=a
    return best if best is not None else np.zeros((h,w),bool)
for group,name,ip,gp in imgs+[("svgonly",n,T+f"/{n}.png",None) for n in svgs if n not in ("logo_leaf_monogram","logo_tree_circle")]:
    img=load_rgb(ip); h,w=img.shape[:2]; gt=(cv2.imread(gp,0)>127) if gp else None
    enc=M.embed(img); print(name,"embed",round(enc,1),flush=True)
    if gt is not None:
        b=gt_box(gt); m=M.box(b); rec(group,name,"box",m,gt,enc,M.last_dec_s)
        pt=centroid_click(gt); ms,sc=M.point(pt); top=int(sc.argmax()); d1=M.last_dec_s
        rec(group,name,"click",ms[top],gt,enc,d1,dict(pt=pt))
        rec(group,name,"click_large",ms[int(np.argmax([x.sum() for x in ms]))],gt,enc,d1)
        io=[iou(x,gt) for x in ms]; k=int(np.argmax(io)); rec(group,name,"click_oracle3",ms[k],gt,enc,d1)
        # off-centre click: a typical user click, not at the most-interior point -> 25th pct inner point
        dt=cv2.distanceTransform(gt.astype(np.uint8),cv2.DIST_L2,5); ys,xs=np.where(dt>np.percentile(dt[gt],50)*0.9); rs=np.random.default_rng(5).integers(len(xs)); pt2=(int(xs[rs]),int(ys[rs]))
        ms,sc=M.point(pt2); rec(group,name,"click_rand",ms[int(sc.argmax())],gt,enc,M.last_dec_s,dict(pt=pt2))
        if group=="comp":
            for dk,dd in dets.items():
                if dk=="florence":
                    e=dd.get(name,{}); bxs=e.get("ground",{}).get("boxes") if e else None
                    if bxs: bb=bxs[0]; m=M.box(bb); rec(group,name,"text_florence_ground",m,gt,enc,M.last_dec_s,dict(box_iou=box_iou(bb,gt_box(gt,0)),det_s=e["ground_t"]))
                    else: rec(group,name,"text_florence_ground",np.zeros_like(gt),gt,enc,0,dict(box_iou=0))
                else:
                    e=dd.get(name,{}); bb=e.get("box") if e else None
                    if bb: m=M.box(bb); rec(group,name,"text_"+dk,m,gt,enc,M.last_dec_s,dict(box_iou=box_iou(bb,gt_box(gt,0)),det_s=e["t"]))
                    else: rec(group,name,"text_"+dk,np.zeros_like(gt),gt,enc,0,dict(box_iou=0))
    kept,tg,nc=grid_masks(M,h,w)
    if gt is not None:
        rec(group,name,"auto_subject",pick_subject(kept,h,w),gt,enc,tg,dict(n_masks=len(kept)))
    if name in svgs:
        lab=np.load(D+f"/masks/svg_gt/{name}_labels.npy"); ids=[i for i in np.unique(lab) if i>0]
        best=[]
        for i in ids:
            g=lab==i; best.append(max([iou(k[2],g) for k in kept] or [0]))
        best=np.array(best)
        out.write(json.dumps(dict(model=KEY,group="partition",image=name,prompt="auto_grid",n_true=len(ids),n_masks=len(kept),mean_best_iou=float(best.mean()),frac_ge07=float((best>=0.7).mean()),frac_ge05=float((best>=0.5).mean()),enc_s=enc,dec_s=tg,load_s=load_s))+"\n"); out.flush()
        # overlay of kept masks
        ov=img.copy(); rng=np.random.default_rng(1)
        for k in kept: ov[k[2]]=(0.5*ov[k[2]]+0.5*rng.integers(0,255,3)).astype(np.uint8)
        cv2.imwrite(D+f"/masks/{KEY}/auto_overlay__{name}.png",cv2.cvtColor(ov,cv2.COLOR_RGB2BGR))
print("done",KEY)
