"""Japanese-inspired compositions from a canon dir. Browser-class parts only after the layers exist (numpy/OpenCV/skimage).
usage: japanese.py --canon DIR --out DIR [--variants J3a,J3b,J4a,J4b,J2w] [--size 300]
DIR must contain source.png, layers/subject.png (white=subject), layers/subject_lines.png (bright edges on black; PiDiNet/TEED).
Optional: layers/water.png (not required: the water is composed, not copied).
Output per variant: <out>/<name>_ink.png (black ink on white, square, 2000 px = size mm) + <name>_knobs.json"""
import argparse,json,os,sys
import numpy as np,cv2
from PIL import Image
from scipy import ndimage as ndi
from skimage.morphology import skeletonize
S=2000; LW=5
ap=argparse.ArgumentParser(); ap.add_argument("--canon"); ap.add_argument("--out"); ap.add_argument("--variants",default="J3a,J3b,J4a,J4b,J2w"); ap.add_argument("--size",type=float,default=300.0); ap.add_argument("--seed",type=int,default=7)
A=ap.parse_args() if __name__=="__main__" else None
SIZE=A.size if A else 300.0
K=S/SIZE                        # canvas px per mm
P=lambda x,y:(int(round(x*K)),int(round(y*K)))

# ---------------- subject -----------------
def load_subject(canon):
    m=np.array(Image.open(canon+"/layers/subject.png").convert("L"))>127
    m=ndi.binary_fill_holes(cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((7,7),np.uint8))>0)
    l,n=ndi.label(m); 
    if n>1: a=np.bincount(l.ravel()); a[0]=0; m=l==a.argmax()
    L=np.array(Image.open(canon+"/layers/subject_lines.png").convert("L")).astype(np.float32)/255
    if L.shape!=m.shape: L=cv2.resize(L,(m.shape[1],m.shape[0]))
    if L.mean()>0.5: L=1-L          # tolerate dark-on-white
    return m,L

def subject_parts(m,L,min_leg_mm,height_mm,nkeep=6):
    """returns dict of src-space rasters: body (opened mask), legs (skeleton of thin parts), keys (interior key lines)"""
    ys,xs=np.where(m); y0,y1,x0,x1=ys.min(),ys.max(),xs.min(),xs.max(); H=y1-y0+1
    s=height_mm/H                      # mm per src px
    d=max(3,int(round(min_leg_mm/s))|1)
    body=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(d,d)))>0
    l,n=ndi.label(body)
    if n>1: a=np.bincount(l.ravel()); a[0]=0; body=l==a.argmax()
    thin=m&~cv2.dilate(body.astype(np.uint8),np.ones((3,3),np.uint8)).astype(bool)
    sk=skeletonize(thin); lab,n=ndi.label(sk,structure=np.ones((3,3))); a=np.bincount(lab.ravel(),minlength=n+1); a[0]=0
    legs=np.isin(lab,[i for i in range(1,n+1) if a[i]*s>=12])           # keep thin parts >= 12 mm long (legs, not frayed edge)
    # legs must hang off the body: keep comps touching the dilated body
    inner=cv2.erode(body.astype(np.uint8),np.ones((int(max(5,H*0.03)),)*2,np.uint8))>0
    v=L*inner; vals=v[inner]
    keys=np.zeros_like(m)
    if vals.size:
        t=max(np.percentile(vals,90),0.30)
        b=cv2.morphologyEx((v>t).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
        sk=skeletonize(b>0); lab,n=ndi.label(sk,structure=np.ones((3,3)))
        sc=[(float((v[lab==i]).sum()),i) for i in range(1,n+1) if (lab==i).sum()*s>=0.16*height_mm]
        sc.sort(reverse=True); keys=np.isin(lab,[i for _,i in sc[:nkeep]])
    return dict(body=body,legs=legs,keys=keys,bbox=(x0,y0,x1,y1),s=s)

def place(parts,X,Y,height_mm,flip=False):
    """warp src rasters to canvas; (X,Y) mm = bottom-centre of subject bbox. returns body mask, wires (thin raster)"""
    x0,y0,x1,y1=parts["bbox"]; k=height_mm/(y1-y0+1)*K; f=-1 if flip else 1
    M=np.array([[f*k,0,X*K-f*k*(x0+x1)/2],[0,k,Y*K-k*y1]],np.float32)
    wp=lambda r,th:cv2.warpAffine((r*255).astype(np.uint8),M,(S,S),flags=cv2.INTER_LINEAR)
    body=cv2.GaussianBlur(wp(parts["body"],0).astype(np.float32),(0,0),1.4*K)>127
    thin=lambda r:skeletonize(cv2.GaussianBlur(wp(cv2.dilate(r.astype(np.uint8),np.ones((5,5),np.uint8)),0).astype(np.float32),(0,0),4.5)>90)
    return body,thin(parts["legs"]),thin(parts["keys"])

def contour_wire(mask,eps=2.0):
    o=np.zeros((S,S),np.uint8); c,_=cv2.findContours(mask.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    for q in c:
        if len(q)>80: cv2.polylines(o,[cv2.approxPolyDP(q,eps,True)],True,1,LW)
    return o

def faces_right(m):
    """+1 if the subject's upper part leans right of its body, -1 left, 0 if not directional (head/beak side)"""
    ys,xs=np.where(m); y0,y1=ys.min(),ys.max(); x0,x1=xs.min(),xs.max()
    top=m[y0:y0+int(0.22*(y1-y0))]; ty,tx=np.where(top)
    lean=(tx.mean()-(x0+x1)/2)/(x1-x0+1)
    return 0 if abs(lean)<0.03 else (1 if lean>0 else -1)

# ---------------- motifs -----------------
def blade(c,base,h,lean_deg,bend,w):
    """closed lens-shaped reed blade (curved, pointed both ends)"""
    th=np.radians(lean_deg); bx,by=base; tip=(bx+h*np.sin(th),by-h*np.cos(th))
    mid=((bx+tip[0])/2,(by+tip[1])/2); nx,ny=np.cos(th),np.sin(th)
    ctl=(mid[0]+nx*bend*h,mid[1]+ny*bend*h)
    t=np.linspace(0,1,70); cx=(1-t)**2*bx+2*t*(1-t)*ctl[0]+t*t*tip[0]; cy=(1-t)**2*by+2*t*(1-t)*ctl[1]+t*t*tip[1]
    dx,dy=np.gradient(cx),np.gradient(cy); n=np.hypot(dx,dy)+1e-9; px,py=-dy/n,dx/n
    wt=w/2*np.sin(np.pi*np.clip(t,0,1)**0.8)**0.9
    L=np.stack([cx+px*wt,cy+py*wt],1); R=np.stack([cx-px*wt,cy-py*wt],1)[::-1]
    poly=np.round(np.vstack([L,R])*K).astype(np.int32)
    cv2.fillPoly(c,[poly],0); cv2.polylines(c,[poly],True,1,LW)

def reed_cluster(c,xc,ybase,n,hmin,hmax,spread,rng,lean_out=1.0,wmm=5.5):
    hs=np.sort(rng.uniform(hmin,hmax,n))[::-1]                    # tall first (behind)
    xs=xc+np.linspace(-spread,spread,n)+rng.uniform(-spread*0.12,spread*0.12,n); rng.shuffle(xs)
    for h,x in zip(hs,xs):
        lean=lean_out*np.clip((x-xc)/spread,-1,1)*14+rng.uniform(-4,4)
        blade(c,(x,ybase+rng.uniform(-2,2)),h,lean,rng.choice([-1,1])*rng.uniform(0.05,0.12),wmm*rng.uniform(0.8,1.15))

def ring(c,cx,cy,r_mm,double_mm=0.0):
    cv2.circle(c,P(cx,cy),int(r_mm*K),1,LW)
    if double_mm: cv2.circle(c,P(cx,cy),int((r_mm-double_mm)*K),1,LW)

def flowing_lines(c,y0,y1,n,amp,wl,rng,x0=-10,x1=None,clip=None):
    """n long wave wires across the width (full-width wires; spacing grows downward). returns list of centre ys"""
    x1=SIZE+10 if x1 is None else x1; xs=np.linspace(x0,x1,500); ys=[]
    for i in range(n):
        f=(i+0.5)/n; y=y0+(y1-y0)*f**1.35; a=amp*(0.5+f); ph=rng.uniform(0,6.28)
        yy=y+a*np.sin(2*np.pi*xs/(wl*(0.8+0.5*f))+ph)+0.4*a*np.sin(2*np.pi*xs/(wl*0.43)+ph*1.7)
        pts=np.stack([xs*K,yy*K],1).astype(np.int32); cv2.polylines(c,[pts],False,1,LW); ys.append(y)
    return ys

def wave_edge(x,y,amp,wl,ph=0.0): return y+amp*np.sin(2*np.pi*x/wl+ph)

def seigaiha(c,region,Rmm,rings):
    R=Rmm*K; ys,xs=np.where(region)
    if len(ys)==0: return 0
    t=np.zeros((S,S),np.uint8); n=0; row=0; y=ys.min()-R*0.5
    while y<ys.max()+R:
        x=xs.min()-R+(0 if row%2==0 else R)
        while x<xs.max()+R:
            cv2.circle(t,(int(x),int(y)),int(R)+LW//2,0,-1)
            for r in range(rings): cv2.circle(t,(int(x),int(y)),max(2,int(R*(1-r/rings))),1,LW); n+=1
            x+=2*R
        y+=R*0.5; row+=1
    c|=(t*region).astype(np.uint8); return n

def moon_free(b,cands,r,gap=9):
    """first candidate (mm) whose disc is >= gap mm from the subject; else the farthest"""
    d=ndi.distance_transform_edt(~b)/K; best=None
    for cx,cy in cands:
        dd=d[min(S-1,max(0,int(cy*K))),min(S-1,max(0,int(cx*K)))]-r
        if dd>=gap: return cx,cy
        if best is None or dd>best[0]: best=(dd,cx,cy)
    return best[1],best[2]
def moon(c,cx,cy,r): cv2.circle(c,P(cx,cy),int(r*K),1,LW)
def mist(c,x0,x1,y,hmm,rng):
    """kasumi band: a long closed lens with a gently wavy upper edge"""
    xs=np.linspace(x0,x1,120); t=(xs-x0)/(x1-x0); env=np.sin(np.pi*t)**0.7
    top=y-hmm/2*env+0.6*np.sin(8*t+rng.uniform(0,6)); bot=y+hmm/2*env
    poly=np.round(np.vstack([np.stack([xs,top],1),np.stack([xs,bot],1)[::-1]])*K).astype(np.int32); cv2.polylines(c,[poly],True,1,LW)
def disc(cx,cy,r):
    m=np.zeros((S,S),np.uint8); cv2.circle(m,P(cx,cy),int(r*K),1,-1); return m>0
def band_below(ymin_fn,x_extent=(-10,None)):
    xs=np.arange(S)/K; top=ymin_fn(xs)*K; yy=np.arange(S)[:,None]; return yy>top[None,:]

# ---------------- variants -----------------
def compose(name,canon,seed):
    m,L=load_subject(canon); rng=np.random.default_rng(seed)
    c=np.zeros((S,S),np.uint8); info={}
    W=SIZE
    fr=faces_right(m)
    try: fr={"right":1,"left":-1,"none":0}[json.load(open(canon+"/meta.json"))["faces"]]
    except Exception: pass
    ys_,xs_=np.where(m); aspect=(xs_.max()-xs_.min()+1)/(ys_.max()-ys_.min()+1)
    def subject(Hmm,X,Y,flip=False,nkeep=6,want_right=None,maxw=None):
        if maxw: Hmm=min(Hmm,maxw/aspect)
        if want_right is not None and fr!=0: flip=(fr==1)!=want_right
        p=subject_parts(m,L,2.6,Hmm,nkeep); b,legs,keys=place(p,X,Y,Hmm,flip); return b,legs,keys
    def draw_subject(b,legs,keys,erase_bg=True):
        if erase_bg: c[b]=0
        cc=contour_wire(b); c[:]|=cc
        for r in (legs,keys):
            r2=cv2.dilate(r.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(LW,LW))); c[:]|=r2*(~cv2.erode(b.astype(np.uint8),np.ones((3,3),np.uint8)).astype(bool) | True)
    if name=="J3a":   # sparse, off-centre, moon + flowing water + reed cluster
        Hs=0.60*W; b,legs,keys=subject(Hs,0.30*W,0.735*W,want_right=True,maxw=0.46*W)
        mx,my=moon_free(b,[(0.745*W,0.21*W),(0.66*W,0.14*W),(0.86*W,0.16*W),(0.82*W,0.3*W)],22); moon(c,mx,my,22)
        ys=flowing_lines(c,0.70*W,0.97*W,5,1.8,95,rng)
        c[b]=0
        ripple=np.zeros((S,S),np.uint8); fx,fy=0.33*W,0.735*W
        reed_cluster(c,0.84*W,1.0*W,5,0.30*W,0.52*W,0.09*W,rng,lean_out=0.5,wmm=8)
        draw_subject(b,legs,keys,erase_bg=False)
        info=dict(subject_height_pct=60,subject_x_pct=33,faces="into the open space (right)",moon=True,mist_bands=0,reeds=5,waves="5 flowing lines",)
    elif name=="J3b":   # mirrored, bird looks into open space; mist bands; low reeds at far left
        Hs=0.56*W; b,legs,keys=subject(Hs,0.66*W,0.76*W,want_right=False,maxw=0.46*W)
        mist(c,0.10*W,0.58*W,0.24*W,9,rng); mist(c,0.30*W,0.80*W,0.33*W,7,rng)
        ys=flowing_lines(c,0.73*W,0.96*W,4,1.6,110,rng)
        c[b]=0
        reed_cluster(c,0.14*W,1.0*W,4,0.22*W,0.42*W,0.07*W,rng,lean_out=0.8,wmm=7)
        draw_subject(b,legs,keys,erase_bg=False)
        info=dict(subject_height_pct=56,subject_x_pct=63,faces="into the open space (left)",moon=False,mist_bands=2,reeds=4,waves="4 flowing lines")
    elif name in("J4a","J4b"):
        cx,cy,R=W/2,W/2,0.455*W
        ring(c,cx,cy,R,double_mm=5.0)
        inner=disc(cx,cy,R-4.6)
        Hs=0.56*W; sx=cx-0.045*W; sy=cy+0.265*W
        b,legs,keys=subject(Hs,sx,sy,want_right=True,maxw=0.60*W)
        if name=="J4a":
            chord=lambda xs:cy+0.235*W+4*np.sin(2*np.pi*xs/(0.5*W))
            region=band_below(chord)&inner
            cc=np.zeros((S,S),np.uint8); xs=np.arange(S)/K; pts=np.stack([np.arange(S),chord(xs)*K],1).astype(np.int32); cv2.polylines(cc,[pts],False,1,LW); cc&=inner.astype(np.uint8)
            n=seigaiha(cc,region,11.0,1); c|=cc; info=dict(ring="double",subject_height_pct=56,waves=f"seigaiha chord band R=11 mm 1 ring ({n} scallops)",reeds=0,moon=False)
        else:
            tmp=np.zeros((S,S),np.uint8); flowing_lines(tmp,cy+0.255*W,cy+0.42*W,3,1.5,90,rng); c|=tmp*inner.astype(np.uint8)
            mx,my=moon_free(b,[(cx+0.15*W,cy-0.335*W),(cx+0.25*W,cy-0.26*W),(cx+0.30*W,cy-0.10*W)],16); moon(c,mx,my,16)
            tmp=np.zeros((S,S),np.uint8); reed_cluster(tmp,cx+0.25*W,cy+0.45*W,5,0.26*W,0.42*W,0.07*W,rng,lean_out=0.6,wmm=8)
            c|=tmp*inner.astype(np.uint8); info=dict(ring="double",subject_height_pct=56,waves="4 flowing lines",reeds=4,moon=True)
        c[b]=0; draw_subject(b,legs,keys,erase_bg=False)
    elif name=="J2w":   # contour + wave band across the bottom, reed clusters at both edges
        Hs=0.74*W; b,legs,keys=subject(Hs,0.42*W,0.80*W,want_right=True,maxw=0.66*W)
        edge=lambda xs:0.80*W+3*np.sin(2*np.pi*xs/(0.6*W)+1.0)
        region=band_below(edge); xs=np.arange(S)/K
        cc=np.zeros((S,S),np.uint8); cv2.polylines(cc,[np.stack([np.arange(S),edge(xs)*K],1).astype(np.int32)],False,1,LW)
        n=seigaiha(cc,region,12.0,2); c|=cc
        reed_cluster(c,0.90*W,0.80*W,4,0.2*W,0.4*W,0.05*W,rng,lean_out=-0.3); reed_cluster(c,0.07*W,0.80*W,3,0.15*W,0.3*W,0.04*W,rng,lean_out=0.4)
        c[b]=0; draw_subject(b,legs,keys,erase_bg=False)
        info=dict(subject_height_pct=74,waves=f"seigaiha band R=12 mm 2 rings ({n} circles)",reeds=7,moon=False)
    return c,info

if __name__=="__main__":
    os.makedirs(A.out,exist_ok=True)
    for v in A.variants.split(","):
        c,info=compose(v,A.canon,A.seed)
        Image.fromarray((255-c*255).astype(np.uint8)).save(f"{A.out}/{v}_ink.png"); json.dump(info,open(f"{A.out}/{v}_knobs.json","w")); print(v,info,flush=True)
