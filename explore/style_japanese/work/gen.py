import sys,time,json,numpy as np,cv2
from PIL import Image
from scipy import ndimage as ndi
from skimage.morphology import skeletonize
S=2000; LW=5          # output ink px, wire px (0.76 mm at 305 mm)
PXMM=S/305.0
D="/tmp/claude-0/s/847422254891/scratchpad/dct/"; W=D+"style_japanese/work/"; OUT=D+"style_japanese/out/"
rng=np.random.default_rng(3)

def load(n):
    if n=="hand_heron_reeds": return np.array(Image.open(W+n+"_in.png").convert("RGB"))
    return np.array(Image.open(D+f"testset/{n}.png").convert("RGB"))
def sq(img,sz=1000):   # work res, keep aspect, long side sz
    h,w=img.shape[:2]; s=sz/max(h,w); return cv2.resize(img,(int(w*s),int(h*s)),interpolation=cv2.INTER_CUBIC if s>1 else cv2.INTER_AREA)

def regions(img,k,minA,seed=0,mask=None):
    """posterise: mean-shift -> kmeans(Lab) -> mode filter -> drop regions < minA px. returns label map"""
    ms=cv2.pyrMeanShiftFiltering(img,8,18)
    lab=cv2.cvtColor(ms,cv2.COLOR_RGB2LAB).astype(np.float32)
    h,w=lab.shape[:2]; X=lab.reshape(-1,3)
    sel=X[::7] if mask is None else X[mask.reshape(-1)>0][::5]
    cv2.setRNGSeed(seed)
    _,_,C=cv2.kmeans(sel,k,None,(cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER,30,0.5),2,cv2.KMEANS_PP_CENTERS)
    L=np.argmin(((X[:,None,:]-C[None])**2).sum(2),1).reshape(h,w).astype(np.uint8)
    L=cv2.medianBlur(L,7)
    for _ in range(2):
        cc=np.zeros((h,w),np.int32); n=0
        for v in range(k):
            m,c=ndi.label(L==v); cc[m>0]=m[m>0]+n; n+=c
        a=np.bincount(cc.ravel(),minlength=n+1); small=a[cc]<minA
        if not small.any(): break
        idx=ndi.distance_transform_edt(small,return_distances=False,return_indices=True)
        L=L[idx[0],idx[1]]
    return L
def bnd(L,valid=None):
    b=np.zeros(L.shape,np.uint8)
    b[:,1:]|=(L[:,1:]!=L[:,:-1]); b[1:,:]|=(L[1:,:]!=L[:-1,:])
    if valid is not None: b&=(valid>0).astype(np.uint8)
    return b
def to_canvas(b01,shape_hw,dil=LW):
    """thin 1px boundary at work res -> S-wide canvas ink (long side S), wire width dil"""
    h,w=b01.shape; s=S/max(h,w)
    up=cv2.resize((b01*255).astype(np.uint8),(int(w*s),int(h*s)),interpolation=cv2.INTER_LINEAR)>20
    up=cv2.dilate(up.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(dil,dil)))
    return up
def canvas():  return np.zeros((S,S),np.uint8)
def put(cv,ink,ox=0,oy=0):
    h,w=ink.shape; cv[oy:oy+h,ox:ox+w]|=ink[:S-oy,:S-ox][:cv.shape[0]-oy,:cv.shape[1]-ox] if False else ink[:max(0,S-oy),:max(0,S-ox)][:h,:w]
def seg_clean(m):
    m=(m>0).astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8)); m=ndi.binary_fill_holes(m).astype(np.uint8)
    l,n=ndi.label(m); 
    if n>1: a=np.bincount(l.ravel()); a[0]=0; m=(l==a.argmax()).astype(np.uint8)
    return cv2.GaussianBlur(m*255.0,(0,0),4)>127
def contour_ink(m,shape,eps=2.0):
    """smoothed closed contour of mask -> 1px line at work res"""
    c,_=cv2.findContours(m.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    o=np.zeros(m.shape,np.uint8)
    for k in c:
        if len(k)>60: cv2.polylines(o,[cv2.approxPolyDP(k,eps,True)],True,1,1)
    return o
def long_strokes(b01,minlen,keep=None,orient=None):
    """skeleton components of boundary ink, keep long ones (reed-like strokes)"""
    sk=skeletonize(cv2.dilate(b01,np.ones((3,3),np.uint8))>0)
    l,n=ndi.label(sk,structure=np.ones((3,3)))
    a=np.bincount(l.ravel(),minlength=n+1); a[0]=0
    ids=[i for i in np.argsort(-a) if a[i]>=minlen]
    if keep: ids=ids[:keep]
    return np.isin(l,ids).astype(np.uint8)
def scallops(mask_s,Rmm,rings,rows_ratio=0.5):
    """seigaiha-like scallops clipped to mask (S x S bool). back-to-front rows; returns S x S ink + counts"""
    R=Rmm*PXMM; ink=np.zeros((S,S),np.uint8); ys,xs=np.where(mask_s)
    if len(ys)==0: return ink,0
    y0,y1,x0,x1=ys.min(),ys.max(),xs.min(),xs.max()
    cvs=np.zeros((S,S),np.uint8); n=0; row=0; y=y0-R
    while y<y1+R:
        off=0 if row%2==0 else R
        x=x0-R+off
        while x<x1+R:
            cv2.circle(cvs,(int(x),int(y)),int(R)+LW//2,0,-1)           # cover what is behind
            for r in range(rings):
                rr=R*(1-r/rings)
                cv2.circle(cvs,(int(x),int(y)),max(2,int(rr)),1,LW); n+=1
            x+=2*R
        y+=R*rows_ratio*2*0.5 if False else R*rows_ratio; row+=1
    return (cvs*mask_s).astype(np.uint8),n
def circle_mask(cx,cy,r):
    m=np.zeros((S,S),np.uint8); cv2.circle(m,(int(cx),int(cy)),int(r),1,-1); return m>0
def place(ink,s,tx,ty):
    """scale a S x S canvas about its centre by s then translate (px)"""
    M=np.array([[s,0,(1-s)*S/2+tx],[0,s,(1-s)*S/2+ty]],np.float32)
    o=cv2.warpAffine(ink*255,M,(S,S),flags=cv2.INTER_AREA)>100
    return cv2.dilate(o.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(3,3)))*1 if s<0.95 else o.astype(np.uint8)
def sav(ink,name): Image.fromarray((255-ink*255).astype(np.uint8)).save(OUT+name+".png")
def up_mask(m,shape):
    h,w=m.shape; s=S/max(h,w); return cv2.resize(m.astype(np.uint8),(int(w*s),int(h*s)),interpolation=cv2.INTER_NEAREST)>0
def pad_sq(a):
    h,w=a.shape[:2]; o=np.zeros((S,S)+a.shape[2:],a.dtype); o[:h,:w]=a; return o

def hough_reeds(edges,allow,minlen,n,sep=22,maxdev=40,bow=0.025):
    """pick long, near-vertical, well-separated straight segments from an edge map; draw as slightly bowed curves (1px)"""
    e=(edges*255).astype(np.uint8)
    L=cv2.HoughLinesP(e,1,np.pi/360,threshold=int(minlen*0.5),minLineLength=minlen,maxLineGap=14)
    out=np.zeros(edges.shape,np.uint8); kept=[]
    if L is None: return out,0
    segs=[]
    for x1,y1,x2,y2 in L.reshape(-1,4):
        ang=np.degrees(np.arctan2(abs(x2-x1),abs(y2-y1)))
        mx,my=int((x1+x2)/2),int((y1+y2)/2)
        if ang>maxdev or not allow[my,mx]: continue
        segs.append((np.hypot(x2-x1,y2-y1),x1,y1,x2,y2))
    segs.sort(reverse=True)
    def dist(px,py,s):
        _,x1,y1,x2,y2=s; dx,dy=x2-x1,y2-y1; t=np.clip(((px-x1)*dx+(py-y1)*dy)/(dx*dx+dy*dy+1e-9),0,1); return np.hypot(px-(x1+t*dx),py-(y1+t*dy))
    for s in segs:
        _,x1,y1,x2,y2=s; mx,my=(x1+x2)/2,(y1+y2)/2
        if any(dist(mx,my,k)<sep or dist(x1,y1,k)<sep*0.6 and dist(x2,y2,k)<sep*0.6 for k in kept): continue
        kept.append(s)
        if len(kept)>=n: break
    for l,x1,y1,x2,y2 in kept:
        nx,ny=-(y2-y1)/l,(x2-x1)/l; sgn=1 if (x1+y1)%2 else -1; cx,cy=(x1+x2)/2+nx*l*bow*sgn,(y1+y2)/2+ny*l*bow*sgn
        t=np.linspace(0,1,40); px=(1-t)**2*x1+2*t*(1-t)*cx+t*t*x2; py=(1-t)**2*y1+2*t*(1-t)*cy+t*t*y2
        cv2.polylines(out,[np.stack([px,py],1).astype(np.int32)],False,1,1)
    return out,len(kept)
