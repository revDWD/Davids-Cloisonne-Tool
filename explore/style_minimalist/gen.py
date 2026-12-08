import sys,json,time; sys.path.insert(0,'/tmp/claude-0/s/847422254891/scratchpad/dct/style_minimalist')
from models import *
from scipy import ndimage as ndi
D='/tmp/claude-0/s/847422254891/scratchpad/dct/'
CFG={
 'fox':dict(f='ill_fox_forest.png',subj=[(150,380),(260,330),(270,230),(255,420),(215,150),(320,110)],K=4,thin=1),
 'heron':dict(f='ill_heron_reeds.png',subj=[(230,230),(265,110),(285,62),(232,360),(200,280)],K=3),
 'handfox':dict(f='hand_fox_ferns.png',crop=(75,40,1070,1085),subj=[(520,560),(560,800),(370,330),(830,330),(600,420)],K=2),
 'waves':dict(f='svg_waves_mountain.png',subj=[(500,450),(300,400),(700,420),(150,480),(900,420)],K=4),
}
W=1024; OUT=2000; LW=6
def tolab(x): return x
def draw_poly(canvas,cnt,s,closed=True):
    cv2.polylines(canvas,[(cnt.reshape(-1,2)*s).astype(np.int32)],closed,0,LW,cv2.LINE_AA)
def smooth_mask(m,sig):
    f=cv2.GaussianBlur(m.astype(np.float32),(0,0),sig); return f>0.5
def contours(m,eps,minlen=40):
    c,_=cv2.findContours(m.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    r=[]
    for k in c:
        if cv2.arcLength(k,True)<minlen: continue
        r.append(cv2.approxPolyDP(k,eps,True) if eps>0 else k)
    return r
def subject_mask(m,p,img,emb,inp,pts):
    ms,sc=sam_subject(m,p,img,emb,inp,pts); k=int(np.argmax(sc)); mk=ms[k]
    # union of the two best if both high
    mk=ndi.binary_fill_holes(mk); lab,n=ndi.label(mk)
    if n>1:
        sz=ndi.sum(mk,lab,range(1,n+1)); mk=lab==(1+int(np.argmax(sz)))
    return mk
def new(h,w): return np.full((int(round(h*OUT/W*1.0)),int(round(w*OUT/W))),255,np.uint8)
def run(name):
    c=CFG[name]; img=Image.open(D+'testset/'+c['f']).convert('RGB')
    if 'crop' in c: img=img.crop(c['crop'])
    s=W/max(img.size); img=img.resize((round(img.width*s),round(img.height*s)),Image.LANCZOS)
    if 'crop' in c:
        pass
    h,w=img.height,img.width; sc=OUT/W; T={}
    arr=np.array(img)
    t=time.time(); mm,pp=load_sam(); emb,inp=sam_embed(mm,pp,img); T['sam_encode']=time.time()-t
    pts=c['subj']
    if 'crop' in c: pts=[((x-c['crop'][0])*s,(y-c['crop'][1])*s) for x,y in pts]
    elif name!='waves' and False: pass
    else:
        pts=[(x*img.width/ (512 if name in('fox','heron') else 1000) , y*img.height/(512 if name in('fox','heron') else 700)) for x,y in pts]
    t=time.time(); subj=subject_mask(mm,pp,img,emb,inp,pts); T['sam_subject']=time.time()-t
    cv2.imwrite(f'{R}/ink/{name}_subject.png',subj.astype(np.uint8)*255)
    # ---- A silhouette
    t=time.time(); A=new(h,w); sm=smooth_mask(subj,5)
    for k in contours(sm,3): draw_poly(A,k,sc)
    cv2.imwrite(f'{R}/ink/{name}_A.png',A); T['A']=time.time()-t
    # ---- B tone fields with importance floors
    t=time.time(); sm_=cv2.pyrabDown if False else None
    small=cv2.resize(arr,(w//4,h//4),interpolation=cv2.INTER_AREA); small=cv2.bilateralFilter(small,9,40,9)
    lab=cv2.cvtColor(small,cv2.COLOR_RGB2LAB).reshape(-1,3).astype(np.float32)
    crit=(cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER,30,0.5); cv2.setRNGSeed(1)
    _,lb,cen=cv2.kmeans(lab,c['K'],None,crit,3,cv2.KMEANS_PP_CENTERS)
    L=lb.reshape(small.shape[:2]).astype(np.uint8); L=cv2.resize(L,(w,h),interpolation=cv2.INTER_NEAREST)
    L=cv2.medianBlur(L,31)
    subj_d=cv2.dilate(subj.astype(np.uint8),np.ones((15,15)))>0
    area=w*h
    for it in range(3):
        for lv in range(c['K']):
            comp,n=ndi.label(L==lv)
            for i in range(1,n+1):
                cm=comp==i; a=cm.sum(); inside=(cm&subj_d).sum()>0.5*a
                floor=0.0015 if inside else 0.02
                if a<floor*area:
                    ring=cv2.dilate(cm.astype(np.uint8),np.ones((5,5)))>0; ring&=~cm
                    v=L[ring]; 
                    if len(v): L[cm]=np.bincount(v).argmax()
    L=cv2.medianBlur(L,15)
    e=np.zeros((h,w),bool); e[:,:-1]|=L[:,:-1]!=L[:,1:]; e[:-1,:]|=L[:-1,:]!=L[1:,:]
    e=cv2.resize(e.astype(np.uint8)*255,(int(w*sc),int(h*sc)),interpolation=cv2.INTER_NEAREST)
    e=cv2.dilate(e,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(LW,LW)))
    B=255-e; cv2.imwrite(f'{R}/ink/{name}_B.png',B); T['B']=time.time()-t
    cen_rgb=cv2.cvtColor(cen.reshape(1,-1,3).astype(np.uint8),cv2.COLOR_LAB2RGB).reshape(-1,3)
    json.dump(cen_rgb.tolist(),open(f'{R}/ink/{name}_palette.json','w'))
    # ---- D primitives
    t=time.time(); g=7; gp=[(w*(i+.5)/g,h*(j+.5)/g) for j in range(g) for i in range(g)]
    ms,scs=sam_masks(mm,pp,img,emb,inp,gp); T['sam_grid']=time.time()-t
    t=time.time(); cand=[]
    for i in range(len(gp)):
        mk=ms[i,1]; a=mk.mean()
        if a<0.006 or a>0.35: continue
        if any((mk&q).sum()/((mk|q).sum()+1)>0.6 for q,_ in cand): continue
        ys,xs=np.nonzero(mk); cx,cy=xs.mean()/w,ys.mean()/h
        imp=np.sqrt(a)*np.exp(-(((cx-.5)**2+(cy-.5)**2)/0.25))
        cand.append((mk,imp))
    cand.sort(key=lambda t:-t[1]); cand=cand[:14]
    shapes=[(subj,9.0,'subj')]+[(q,i,'p') for q,i in cand]
    shapes.sort(key=lambda t:-t[0].sum())
    Dm=new(h,w); kinds=[]
    for mk,imp,k in shapes:
        mk=smooth_mask(ndi.binary_fill_holes(mk),4)
        cs=contours(mk,0,60)
        if not cs: continue
        cc=max(cs,key=lambda q:cv2.contourArea(q)); hull=cv2.convexHull(cc); A_=cv2.contourArea(hull); P=cv2.arcLength(hull,True)
        circ=4*np.pi*A_/(P*P+1e-9); sol=cv2.contourArea(cc)/(A_+1e-9)
        if k=='subj':
            shape=('poly',cv2.approxPolyDP(cc,10,True)); kinds.append('silhouette')
        elif circ>0.86 and sol>.85:
            (x,y),r=cv2.minEnclosingCircle(cc); shape=('circle',(x,y,r)); kinds.append('circle')
        else:
            ap=cv2.approxPolyDP(hull,0.05*P,True)
            if len(ap)==3 and sol>.8: shape=('poly',ap); kinds.append('triangle')
            elif len(ap)==4 and sol>.8: shape=('poly',ap); kinds.append('quad')
            elif sol>.8 and len(cc)>=5: shape=('ell',cv2.fitEllipse(cc)); kinds.append('ellipse')
            else: shape=('poly',cv2.approxPolyDP(cc,12,True)); kinds.append('polygon')
        m2=np.zeros(Dm.shape,np.uint8)
        if shape[0]=='circle':
            x,y,r=shape[1]; cv2.circle(m2,(int(x*sc),int(y*sc)),int(r*sc),255,-1); cv2.circle(Dm,(int(x*sc),int(y*sc)),int(r*sc),0,LW,cv2.LINE_AA) if False else None
        elif shape[0]=='ell':
            (x,y),(a,b),ang=shape[1]; cv2.ellipse(m2,((x*sc,y*sc),(a*sc,b*sc),ang),255,-1)
        else:
            cv2.fillPoly(m2,[(shape[1].reshape(-1,2)*sc).astype(np.int32)],255)
        Dm[m2>0]=255
        cs2,_=cv2.findContours(m2,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
        for q in cs2: cv2.polylines(Dm,[q],True,0,LW,cv2.LINE_AA)
    cv2.imwrite(f'{R}/ink/{name}_D.png',Dm); T['D']=time.time()-t; T['D_kinds']=kinds
    del mm,pp,emb; import gc; gc.collect()
    # ---- depth for E
    t=time.time(); dp=pipeline('depth-estimation',model='depth-anything/Depth-Anything-V2-Small-hf',device=-1)
    dm=np.array(dp(img)['depth'],np.float32); dm=cv2.resize(dm,(w,h)); dm=(dm-dm.min())/(dm.max()-dm.min()+1e-6); T['depth']=time.time()-t
    cv2.imwrite(f'{R}/ink/{name}_depth.png',(dm*255).astype(np.uint8))
    t=time.time(); E=new(h,w); 
    far=cv2.GaussianBlur(dm,(0,0),18)<np.percentile(dm,45)
    far&=~cv2.dilate(subj.astype(np.uint8),np.ones((25,25)))>0 if False else far
    far=ndi.binary_opening(far,iterations=8); far=smooth_mask(far,12)
    for k in contours(far,10,250): draw_poly(E,k,sc,False)
    sm2=smooth_mask(subj,9)
    m2=np.zeros(E.shape,np.uint8); cv2.fillPoly(m2,[(k.reshape(-1,2)*sc).astype(np.int32) for k in contours(sm2,8)],255); E[m2>0]=255
    for k in contours(sm2,8): draw_poly(E,k,sc)
    cv2.imwrite(f'{R}/ink/{name}_E.png',E); T['E']=time.time()-t
    json.dump(T,open(f'{R}/ink/{name}_timing.json','w'),indent=1); print(name,T)
run(sys.argv[1])
