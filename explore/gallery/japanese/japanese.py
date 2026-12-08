"""Japanese-inspired compositions from a gallery canon dir (SAME masks as every other style; nothing is re-segmented).
usage: japanese.py --canon DIR --out DIR [--variants J3a,J3b,J4a,J2w] [--eye x,y]
Reads: layers/subject.png, layers/subject_lines.png (1 px skeleton), meta.json (faces), layers/horizon.json (kind, y_norm).
Writes per variant <out>/<v>_ink.png (black ink on white, 2000 px square = 300 mm), <v>_knobs.json, and colour-plan layer masks <out>/<v>_layers/*.png
Maker-level settings: faces (meta.json), horizon (horizon.json), --eye (px in the source). Everything else is the program."""
import argparse,json,os,numpy as np,cv2
from PIL import Image
from scipy import ndimage as ndi
from scipy.ndimage import gaussian_filter1d
from skimage.morphology import skeletonize
S=2000; LW=5; W=300.0; K=S/W
P=lambda x,y:(int(round(x*K)),int(round(y*K)))

def load(canon):
    m=np.array(Image.open(canon+"/layers/subject.png").convert("L"))>127
    l=np.array(Image.open(canon+"/layers/subject_lines.png").convert("L"))>127
    meta=json.load(open(canon+"/meta.json")); hz=json.load(open(canon+"/layers/horizon.json"))
    return m,l,meta["faces"],hz,meta["mm_per_px_long_side_300mm"]

class Subject:
    def __init__(s,m,lines,faces,mmpp,eye=None):
        ys,xs=np.where(m); s.m,s.lines,s.faces,s.eye=m,lines,faces,eye
        s.x0,s.x1,s.y0,s.y1=xs.min(),xs.max(),ys.min(),ys.max(); s.mmpp=mmpp
        s.aspect=(s.x1-s.x0+1)/(s.y1-s.y0+1)
    def place(s,Hmm,X,Y,want):                         # want: facing "left"/"right" on the piece; (X,Y)=bottom-centre mm
        flip=(s.faces!=want); k=Hmm/(s.y1-s.y0+1)*K; f=-1 if flip else 1
        M=np.array([[f*k,0,X*K-f*k*(s.x0+s.x1)/2],[0,k,Y*K-k*s.y1]],np.float32)
        s.M=M; s.k=k
        up=cv2.warpAffine(s.m.astype(np.uint8)*255,M,(S,S),flags=cv2.INTER_LINEAR)
        s.mask=cv2.GaussianBlur(up.astype(np.float32),(0,0),0.45*K)>127
        kk=int(2.4*K)|1; s.mask=ndi.binary_fill_holes(cv2.morphologyEx(s.mask.astype(np.uint8),cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(kk,kk)))>0)   # no sliver gaps < 2.4 mm
        # contour: smooth along the path (keeps 3 mm legs; removes the pixel staircase)
        c,_=cv2.findContours(s.mask.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); c=max(c,key=len)[:,0,:].astype(np.float32)
        sg=0.9*K; c=np.stack([gaussian_filter1d(c[:,0],sg,mode="wrap"),gaussian_filter1d(c[:,1],sg,mode="wrap")],1)
        s.contour=cv2.approxPolyDP(c.reshape(-1,1,2).astype(np.float32),1.2,True).astype(np.int32)
        s.height=Hmm; return s
    def wires(s,nlines=2,minlen_mm=18):
        """contour + at most `nlines` long smoothed interior lines (+ eye ring if the maker gave it)"""
        o=np.zeros((S,S),np.uint8); cv2.polylines(o,[s.contour],True,1,LW)
        lab,n=ndi.label(s.lines,structure=np.ones((3,3))); a=np.bincount(lab.ravel(),minlength=n+1); a[0]=0
        keep=[i for i in np.argsort(-a)[:nlines] if a[i]*s.mmpp>=minlen_mm*0.55]
        if keep:
            r=cv2.dilate(np.isin(lab,keep).astype(np.uint8)*255,np.ones((5,5),np.uint8))
            w=cv2.warpAffine(r,s.M,(S,S),flags=cv2.INTER_LINEAR); w=cv2.GaussianBlur(w.astype(np.float32),(0,0),3.0*K)>50
            sk=skeletonize(w&cv2.erode(s.mask.astype(np.uint8),np.ones((9,9),np.uint8)).astype(bool))
            lb,nn=ndi.label(sk,structure=np.ones((3,3))); aa=np.bincount(lb.ravel(),minlength=nn+1); aa[0]=0
            sk=np.isin(lb,[i for i in range(1,nn+1) if aa[i]>=3*K])
            o|=cv2.dilate(sk.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(LW,LW)))
        if s.eye is not None:
            ex,ey=s.M@np.array([s.eye[0],s.eye[1],1.0]); cv2.circle(o,(int(ex),int(ey)),int(2.4*K),1,LW); s.eye_mask=np.zeros((S,S),np.uint8); cv2.circle(s.eye_mask,(int(ex),int(ey)),int(2.4*K),1,-1)
        return o

# ---------- motifs (all coordinates mm) ----------
def blade(c,fillm,base,h,lean_deg,bend,w):
    th=np.radians(lean_deg); bx,by=base; tip=(bx+h*np.sin(th),by-h*np.cos(th)); mid=((bx+tip[0])/2,(by+tip[1])/2)
    nx,ny=np.cos(th),np.sin(th); ctl=(mid[0]+nx*bend*h,mid[1]+ny*bend*h); t=np.linspace(0,0.975,70)
    cx=(1-t)**2*bx+2*t*(1-t)*ctl[0]+t*t*tip[0]; cy=(1-t)**2*by+2*t*(1-t)*ctl[1]+t*t*tip[1]
    dx,dy=np.gradient(cx),np.gradient(cy); n=np.hypot(dx,dy)+1e-9; px,py=-dy/n,dx/n; wt=w/2*np.sin(np.pi*t**0.8)**0.9
    poly=np.round(np.vstack([np.stack([cx+px*wt,cy+py*wt],1),np.stack([cx-px*wt,cy-py*wt],1)[::-1]])*K).astype(np.int32)
    cv2.fillPoly(c,[poly],0); cv2.polylines(c,[poly],True,1,LW); cv2.fillPoly(fillm,[poly],1)
def reed_cluster(c,fillm,xc,yb,n,hmin,hmax,spread,rng,lean_out=0.6,wmm=8):
    """fan of curved lens blades: tallest in the middle, all leaning outward, bending outward (blades do not cross)"""
    xs=np.linspace(-1,1,n)+rng.uniform(-0.08,0.08,n); order=np.argsort(np.abs(xs)); hs=np.sort(rng.uniform(hmin,hmax,n))[::-1]
    for rank,i in enumerate(order):
        x=xc+xs[i]*spread; side=np.sign(xs[i]) or 1
        lean=lean_out*xs[i]*13+rng.uniform(-1.5,1.5)
        blade(c,fillm,(x,yb+rng.uniform(-1,1)),hs[rank],lean,side*rng.uniform(0.04,0.09),wmm*rng.uniform(0.85,1.1))
def mist(c,fillm,x0,x1,y,hmm,rng):
    xs=np.linspace(x0,x1,120); t=(xs-x0)/(x1-x0); env=np.sin(np.pi*t)**0.7
    poly=np.round(np.vstack([np.stack([xs,y-hmm/2*env+0.6*np.sin(8*t+rng.uniform(0,6))],1),np.stack([xs,y+hmm/2*env],1)[::-1]])*K).astype(np.int32)
    cv2.polylines(c,[poly],True,1,LW); cv2.fillPoly(fillm,[poly],1)
def moon(c,fillm,cx,cy,r): cv2.circle(c,P(cx,cy),int(r*K),1,LW); cv2.circle(fillm,P(cx,cy),int(r*K),1,-1)
def moon_free(mask,cands,r,gap=9):
    d=ndi.distance_transform_edt(~mask)/K; best=None
    for cx,cy in cands:
        dd=d[min(S-1,max(0,int(cy*K))),min(S-1,max(0,int(cx*K)))]-r
        if dd>=gap: return cx,cy
        if best is None or dd>best[0]: best=(dd,cx,cy)
    return best[1],best[2]
def flowing(c,y0,y1,n,amp,wl,rng,clip=None):
    """n full-width wave wires, spacing growing downward. returns curves (px y for every px column) incl. the bottom edge"""
    xs=np.linspace(-10,W+10,600); cols=np.arange(S)/K; curves=[]
    for i in range(n):
        f=(i+0.5)/n; y=y0+(y1-y0)*f**1.35; a=amp*(0.5+f); ph=rng.uniform(0,6.28)
        yy=y+a*np.sin(2*np.pi*xs/(wl*(0.8+0.5*f))+ph)+0.4*a*np.sin(2*np.pi*xs/(wl*0.43)+ph*1.7)
        tmp=np.zeros((S,S),np.uint8); cv2.polylines(tmp,[np.stack([xs*K,yy*K],1).astype(np.int32)],False,1,LW)
        c|=tmp if clip is None else tmp*clip.astype(np.uint8)
        curves.append(np.interp(cols,xs,yy)*K)
    return curves
def bands(curves,bottom=None):
    """masks between successive curves; first = above the first curve is NOT included. alternate pale/dark"""
    yy=np.arange(S)[:,None]; out=[]
    for i,cv in enumerate(curves):
        lo=cv[None,:]; hi=(curves[i+1][None,:] if i+1<len(curves) else np.full((1,S),S+1 if bottom is None else bottom))
        out.append((yy>=lo)&(yy<hi))
    return out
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
def edge_curve(y,amp,wl,ph=0.0): xs=np.arange(S)/K; return (y+amp*np.sin(2*np.pi*xs/wl+ph))*K
def below(cv): return np.arange(S)[:,None]>cv[None,:]
def curve_wire(c,cv,clip=None):
    t=np.zeros((S,S),np.uint8); cv2.polylines(t,[np.stack([np.arange(S),cv],1).astype(np.int32)],False,1,LW); c|=t if clip is None else t*clip.astype(np.uint8)

# ---------- variants ----------
def compose(name,subj,hz,seed):
    rng=np.random.default_rng(seed); c=np.zeros((S,S),np.uint8); L={}; info={}
    Z=lambda:np.zeros((S,S),np.uint8)
    def put(Hmm,X,Y,want,maxw):
        Hmm=min(Hmm,maxw/subj.aspect); return subj.place(Hmm,X,Y,want)
    def erase_subject(): c[subj.mask]=0
    def finish():
        c[:]|=subj.wires(); L["subject"]=subj.mask
        if subj.eye is not None: L["eye"]=subj.eye_mask
    if name=="J3a":      # sparse off-centre: subject right, moon + mist top-left, reed cluster bottom-left, 4 flowing wave lines
        put(0.62*W,0.64*W,0.80*W,"left",0.50*W)
        mx,my=moon_free(subj.mask,[(0.20*W,0.20*W),(0.30*W,0.14*W),(0.14*W,0.30*W)],21); moon(c,L.setdefault("moon",Z()),mx,my,21)
        L["mist"]=Z(); mist(c,L["mist"],0.06*W,0.40*W,my+0.15*W,8,rng)
        curves=flowing(c,0.78*W,0.97*W,4,1.7,95,rng); bs=bands(curves)
        L["water_a"]=np.any([b for i,b in enumerate(bs) if i%2==0],0); L["water_b"]=np.any([b for i,b in enumerate(bs) if i%2==1],0)
        L["reeds"]=Z(); reed_cluster(c,L["reeds"],0.17*W,1.0*W,5,0.26*W,0.46*W,0.08*W,rng)
        erase_subject(); finish()
        info=dict(subject_height_mm=round(subj.height),subject_x_pct=64,facing="left (into the open space)",moon=True,mist_bands=1,reeds=5,waves="4 flowing wave lines",ring=False)
    elif name=="J3b":    # smaller subject far right, big ma; two mist bands, ripples at the feet, low reed tuft
        put(0.50*W,0.72*W,0.775*W,"left",0.40*W)
        xl=np.where(subj.mask.any(0))[0].min()/K-10; L["mist"]=Z(); mist(c,L["mist"],0.04*W,min(0.56*W,xl),0.30*W,7,rng); mist(c,L["mist"],0.14*W,min(0.66*W,xl),0.41*W,9,rng)
        curves=flowing(c,0.765*W,0.95*W,3,1.5,120,rng); bs=bands(curves)
        L["water_a"]=np.any([b for i,b in enumerate(bs) if i%2==0],0); L["water_b"]=np.any([b for i,b in enumerate(bs) if i%2==1],0)
        L["reeds"]=Z(); reed_cluster(c,L["reeds"],0.12*W,1.0*W,3,0.18*W,0.34*W,0.045*W,rng)
        erase_subject(); finish()
        info=dict(subject_height_mm=round(subj.height),subject_x_pct=72,facing="left (into the open space)",moon=False,mist_bands=2,reeds=3,waves="3 flowing wave lines",ring=False)
    elif name=="J4a":    # crest: full double ring, subject off-centre inside, moon, seigaiha chord band
        cx=cy=W/2; Rr=0.46*W; cv2.circle(c,P(cx,cy),int(Rr*K),1,LW); cv2.circle(c,P(cx,cy),int((Rr-6)*K),1,LW)
        inner=np.zeros((S,S),np.uint8); cv2.circle(inner,P(cx,cy),int((Rr-6+0.8)*K),1,-1); inner=inner>0
        L["ring_band"]=Z(); rb=Z(); cv2.circle(rb,P(cx,cy),int(Rr*K),1,-1); cv2.circle(rb,P(cx,cy),int((Rr-6)*K),0,-1); L["ring_band"]=rb
        put(0.56*W,cx+0.06*W,cy+0.30*W,"left",0.52*W)
        mx,my=moon_free(subj.mask,[(cx-0.20*W,cy-0.22*W),(cx-0.15*W,cy-0.10*W),(cx+0.22*W,cy-0.25*W)],17); L["moon"]=Z(); moon(c,L["moon"],mx,my,17); c&=1; c[:]=c*1
        chord=edge_curve(cy/W*W+0.27*W,3.5,0.55*W,1.0); region=below(chord)&inner
        t=Z(); curve_wire(t,chord,inner); n=seigaiha(t,region,10.0,1); c|=t
        yy=np.arange(S)[:,None]; stripe=((yy/K)//20)%2==0
        L["water_a"]=region&stripe; L["water_b"]=region&~stripe
        erase_subject(); finish()
        info=dict(subject_height_mm=round(subj.height),subject_x_pct=56,facing="left",moon=True,mist_bands=0,reeds=0,waves=f"seigaiha chord band R=10 mm, 1 ring ({n} scallops)",ring="double, 6 mm band")
    elif name=="J2w":    # contour + wave band: large subject left, seigaiha band across the bottom, reed tufts at both edges
        put(0.72*W,0.50*W,0.80*W,"left",0.62*W)
        edge=edge_curve(0.80*W,3,0.6*W,1.0); region=below(edge)
        t=Z(); curve_wire(t,edge); n=seigaiha(t,region,14.0,1); c|=t
        yy=np.arange(S)[:,None]; stripe=((yy/K)//28)%2==0; L["water_a"]=region&stripe; L["water_b"]=region&~stripe
        L["reeds"]=Z(); reed_cluster(c,L["reeds"],0.94*W,0.80*W,4,0.18*W,0.36*W,0.035*W,rng,lean_out=-0.3,wmm=7); reed_cluster(c,L["reeds"],0.07*W,0.80*W,3,0.14*W,0.26*W,0.035*W,rng,lean_out=0.4,wmm=7)
        erase_subject(); finish()
        info=dict(subject_height_mm=round(subj.height),subject_x_pct=56,facing="left",moon=False,reeds=7,waves=f"seigaiha band R=14 mm, 1 ring ({n} scallops)",ring=False)
    return c,L,info

if __name__=="__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("--canon"); ap.add_argument("--out"); ap.add_argument("--variants",default="J3a,J3b,J4a,J2w")
    ap.add_argument("--eye",default=""); ap.add_argument("--seed",type=int,default=7); A=ap.parse_args()
    os.makedirs(A.out,exist_ok=True); m,l,faces,hz,mmpp=load(A.canon)
    eye=[float(v) for v in A.eye.split(",")] if A.eye else None
    for v in A.variants.split(","):
        c,L,info=compose(v,Subject(m,l,faces,mmpp,eye),hz,A.seed); info["horizon_kind"]=hz["kind"]
        Image.fromarray((255-c*255).astype(np.uint8)).save(f"{A.out}/{v}_ink.png"); json.dump(info,open(f"{A.out}/{v}_knobs.json","w"))
        os.makedirs(f"{A.out}/{v}_layers",exist_ok=True)
        for k,a in L.items(): Image.fromarray((a>0).astype(np.uint8)*255).save(f"{A.out}/{v}_layers/{k}.png")
        print(v,info,flush=True)
