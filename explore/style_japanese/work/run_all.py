import sys; sys.path.insert(0,"/tmp/claude-0/s/847422254891/scratchpad/dct/style_japanese/work")
import sys,time,json
from gen import *
timings={}
def colour_mask(img,seed,thr,sz=1000):
    ms=cv2.cvtColor(cv2.pyrMeanShiftFiltering(img,8,18),cv2.COLOR_RGB2LAB).astype(np.float32)
    d=np.sqrt(((ms-ms[seed[1],seed[0]])**2).sum(2)); m=(d<thr).astype(np.uint8)
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((5,5),np.uint8)); l,_=ndi.label(m); m=(l==l[seed[1],seed[0]]); 
    return ndi.binary_fill_holes(cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((15,15),np.uint8))>0)

def prep(name):
    img=load(name); kind="line" if name.startswith(("hand","svg")) else "colour"
    if name=="svg_waves_mountain": img=img[:,150:850]
    img=sq(img,1000); h,w=img.shape[:2]
    if name in("ill_heron_reeds","hand_heron_reeds"):
        mk=Image.open(W+(name+"_mask.png" if name.startswith("ill") else "hand_pt_mask2.png")).convert("L").resize((w,h)); sub=seg_clean(np.array(mk))
    elif name=="ill_lake_pines": sub=np.array(Image.open(W+"lake_mask.png").convert("L").resize((w,h)))>0; sub=seg_clean(sub)
    elif name=="svg_waves_mountain": sub=colour_mask(img,(500,720),22)   # mountain body (blue-grey)
    water=None
    if name in("ill_heron_reeds","ill_lake_pines"):
        wm=np.array(Image.open(W+name+"_water.png").convert("L").resize((w,h)))>0; wm=cv2.morphologyEx(wm.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((25,25),np.uint8))>0; water=(cv2.GaussianBlur(ndi.binary_fill_holes(wm).astype(np.float32),(0,0),12)>0.5)&~sub
    elif name=="svg_waves_mountain": water=np.zeros((h,w),bool); water[int(np.where(sub)[0].max())+6:,:]=True
    else: water=np.zeros((h,w),bool); water[int(h*0.80):,:]=True; water&=~sub
    return img,kind,sub,water

def line_ink(img):
    g=cv2.cvtColor(img,cv2.COLOR_RGB2GRAY).astype(np.float32); bgm=cv2.GaussianBlur(g,(0,0),40)
    r=g/(bgm+1); b=(r<0.62).astype(np.uint8); b=cv2.medianBlur(b*255,3)>0
    sk=skeletonize(cv2.morphologyEx(b.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))>0)
    return sk.astype(np.uint8)
def comp_filter(sk,minlen):
    l,n=ndi.label(sk,structure=np.ones((3,3))); a=np.bincount(l.ravel(),minlength=n+1); a[0]=0
    return (a[l]>=minlen).astype(np.uint8)

def detail(img,kind,k,minA,mask=None,minlen=40,_cache={}):
    if kind=="line":
        key=("line",id(img))
        if key not in _cache: _cache[key]=line_ink(img)
        sk=comp_filter(_cache[key],minlen)
        return sk*(mask>0) if mask is not None else sk
    L=regions(img,k,minA,mask=mask)
    return bnd(L,mask)

def candidates(name):
    img,kind,sub,water=prep(name); h,w=img.shape[:2]; res={}; t0=time.time()
    subu=up_mask(sub,None); wu=pad_sq(up_mask(water,None)); subu=pad_sq(subu)
    subE=cv2.erode(sub.astype(np.uint8),np.ones((11,11),np.uint8))
    ctr=lambda eps=2.0: contour_ink(sub,None,eps)
    bgm=(~sub)&(~water)
    def cv_(b,dil=LW): return pad_sq(to_canvas(b.astype(np.uint8),(h,w),dil))
    # reed-like long strokes outside subject and water
    fine_bg=detail(img,kind,10,100,mask=cv2.dilate(bgm.astype(np.uint8),np.ones((9,9),np.uint8))&~sub.astype(np.uint8)&1 if kind=="colour" else bgm,minlen=40)
    # --- J1 fine and full
    t=time.time()
    sub_in=detail(img,kind,14 if kind=="colour" else 0,40,mask=subE,minlen=25)
    bg6=detail(img,kind,6,500,mask=bgm.astype(np.uint8),minlen=120)
    j1=cv_(sub_in|bg6|ctr(1.5)); res["J1"]=(j1,time.time()-t)
    # --- J2 contour + pattern
    t=time.time()
    sub_k=detail(img,kind,3 if kind=="colour" else 0,2500,mask=subE,minlen=140)
    allow=bgm&~cv2.dilate(water.astype(np.uint8),np.ones((15,15),np.uint8)).astype(bool)
    nosub=(~cv2.dilate(sub.astype(np.uint8),np.ones((19,19),np.uint8)).astype(bool)).astype(np.uint8)
    reeds,nre=hough_reeds(fine_bg,allow,110,18); reeds&=nosub
    wav,nsc=scallops(wu,7.0,2)
    j2=cv_(sub_k|reeds|ctr(3.0),dil=LW)|wav; res["J2"]=(j2,time.time()-t,nsc)
    # --- J3 sparse and open: fewer lines, shifted/scaled
    t=time.time()
    sub_s=detail(img,kind,3 if kind=="colour" else 0,4000,mask=subE,minlen=220)
    reeds3,_=hough_reeds(fine_bg,allow,160,7,sep=45); reeds3&=nosub
    base=cv_(sub_s|reeds3|ctr(4.0))
    ys,xs=np.where(subu); cx,cy=xs.mean(),ys.mean()
    s=0.78; tx=0.36*S-(s*(cx-S/2)+S/2); ty=0.55*S-(s*(cy-S/2)+S/2)
    j3=place(base,s,tx,ty); res["J3"]=(j3,time.time()-t)
    # --- J4 mon frame
    t=time.time()
    core=cv_(sub_s|ctr(3.0))
    x0,x1,y0,y1=xs.min(),xs.max(),ys.min(),ys.max(); sc=min(0.72*S/(x1-x0),0.72*S/(y1-y0),1.0)
    tx=-(sc*((x0+x1)/2-S/2))-0; ty=-(sc*((y0+y1)/2-S/2))
    cm=circle_mask(S/2,S/2,0.44*S)
    ring=np.zeros((S,S),np.uint8); cv2.circle(ring,(S//2,S//2),int(0.455*S),1,LW); cv2.circle(ring,(S//2,S//2),int(0.44*S)-18,1,LW)
    inner=place(core,sc,tx,ty)*cm.astype(np.uint8)
    low=circle_mask(S/2,S/2,0.40*S)&(np.arange(S)[:,None]>0.74*S)
    subpl=place(pad_sq(subu.astype(np.uint8)),sc,tx,ty)>0
    low&=~cv2.dilate(subpl.astype(np.uint8),np.ones((15,15),np.uint8)).astype(bool)
    wav4,n4=scallops(low,8.0,1)
    j4=ring|inner|wav4; res["J4"]=(j4,time.time()-t,n4)
    return res,time.time()-t0,img,sub,water,kind

if __name__=="__main__":
    for name in sys.argv[1:]:
        res,tt,img,sub,water,kind=candidates(name)
        Image.fromarray((np.dstack([sub*255,water*255,np.zeros_like(sub,dtype=np.uint8)])).astype(np.uint8)).save(OUT+name+"_masks.png")
        info={}
        for k,v in res.items(): sav(v[0],f"{name}_{k}"); info[k]={"gen_s":round(v[1],2),**({"motif_arcs_circles":v[2]} if len(v)>2 else {})}
        info["total_s"]=round(tt,2); json.dump(info,open(OUT+name+"_gen.json","w")); print(name,info,flush=True)
