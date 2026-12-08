import sys, math, json, time
import numpy as np, cv2
from scipy import ndimage as ndi
from skimage.morphology import skeletonize
cv2.setNumThreads(2)
LW = 4            # ink line width px at 1500 px long side (0.2 mm/px at 305 mm => 0.8 mm)
CANVAS = 1500

def load(path, crop=None):
    im = cv2.imread(path)
    if crop: x0,y0,x1,y1 = crop; im = im[y0:y1, x0:x1]
    h,w = im.shape[:2]; s = CANVAS/max(h,w)
    return cv2.resize(im,(round(w*s),round(h*s)),interpolation=cv2.INTER_CUBIC)

def segment(im, K, min_area, mode_r=9, seed=0):
    """colour regions: kmeans in Lab, mode filter, drop small components. Returns int label image."""
    lab = cv2.cvtColor(cv2.GaussianBlur(im,(0,0),2.0), cv2.COLOR_BGR2LAB).astype(np.float32)
    h,w = lab.shape[:2]
    rng = np.random.default_rng(seed)
    samp = lab.reshape(-1,3)[rng.integers(0,h*w,60000)]
    cv2.setRNGSeed(seed)
    _,_,cent = cv2.kmeans(samp,K,None,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_MAX_ITER,30,0.5),3,cv2.KMEANS_PP_CENTERS)
    d = ((lab[:,:,None,:]-cent[None,None,:,:])**2).sum(-1)
    lb = d.argmin(-1)
    for _ in range(2):
        oh = np.stack([cv2.blur((lb==k).astype(np.float32),(2*mode_r+1,)*2) for k in range(K)],-1)
        lb = oh.argmax(-1)
    return clean(lb.astype(np.int32), min_area), cent

def clean(lb, min_area):
    out = np.zeros_like(lb)-1; n=0
    for k in np.unique(lb):
        cc,m = ndi.label(lb==k)
        for i in range(1,m+1):
            out[cc==i]=n; n+=1
    for _ in range(6):
        areas = np.bincount(out.ravel())
        small = areas[out] < min_area
        if not small.any(): break
        big = ~small
        if not big.any(): break
        idx = ndi.distance_transform_edt(small, return_distances=False, return_indices=True)
        out = np.where(small, out[idx[0],idx[1]], out)
        # relabel contiguous
        out = ndi.label_merge(out) if False else out
    # ensure labels are connected comps again
    res = np.zeros_like(out); n=0
    for k in np.unique(out):
        cc,m = ndi.label(out==k)
        for i in range(1,m+1): res[cc==i]=n; n+=1
    return res

def boundary(lb):
    b = np.zeros(lb.shape, bool)
    b[:,:-1] |= lb[:,:-1]!=lb[:,1:]; b[:-1,:] |= lb[:-1,:]!=lb[1:,:]
    return b

def thick(mask, w):
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(w,w))
    return cv2.dilate(mask.astype(np.uint8),k)>0

# ---------- skeleton tracing into chains
def trace(skel):
    H,W = skel.shape
    sk = skel.astype(np.uint8)
    nb = cv2.filter2D(sk,-1,np.ones((3,3),np.float32),borderType=cv2.BORDER_CONSTANT)-sk
    junc = skel & (nb>=3)
    jl,nj = ndi.label(cv2.dilate(junc.astype(np.uint8),np.ones((3,3),np.uint8))>0 , structure=np.ones((3,3)))
    jl = jl*(cv2.dilate(skel.astype(np.uint8),np.ones((1,1)))>0)
    jcent = ndi.center_of_mass(np.ones_like(jl),jl,range(1,nj+1)) if nj else []
    rest = skel & (jl==0)
    bl,nb_ = ndi.label(rest,structure=np.ones((3,3)))
    objs = ndi.find_objects(bl)
    paths=[]
    for bi,sl in enumerate(objs,1):
        ys,xs = np.nonzero(bl[sl]==bi); ys=ys+sl[0].start; xs=xs+sl[1].start
        pts = set(zip(ys.tolist(),xs.tolist()))
        if len(pts)<4: continue
        def nbrs(p):
            y,x=p; return [(y+dy,x+dx) for dy in(-1,0,1) for dx in(-1,0,1) if (dy or dx) and (y+dy,x+dx) in pts]
        ends=[p for p in pts if len(nbrs(p))==1]
        start = ends[0] if ends else next(iter(pts))
        seen={start}; order=[start]; cur=start
        while True:
            nx=[q for q in nbrs(cur) if q not in seen]
            if not nx: break
            nx.sort(key=lambda q:abs(q[0]-cur[0])+abs(q[1]-cur[1]))
            cur=nx[0]; seen.add(cur); order.append(cur)
        if len(order)<4: continue
        P=np.array([(x,y) for y,x in order],float)
        closed = not ends and np.hypot(*(P[0]-P[-1]))<2.5
        def jat(p):
            y,x=int(p[1]),int(p[0])
            for dy in range(-3,4):
                for dx in range(-3,4):
                    yy,xx=y+dy,x+dx
                    if 0<=yy<H and 0<=xx<W and jl[yy,xx]>0: return int(jl[yy,xx])
            return 0
        paths.append(dict(P=P,j0=0 if closed else jat(P[0]),j1=0 if closed else jat(P[-1]),closed=closed))
    return paths,[(c[1],c[0]) for c in jcent]

def resample(P,step=2.0,closed=False):
    Q=P if not closed else np.vstack([P,P[:1]])
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(Q,axis=0).T))]
    if d[-1]<step: return Q
    t=np.linspace(0,d[-1],max(int(d[-1]/step),2))
    return np.stack([np.interp(t,d,Q[:,0]),np.interp(t,d,Q[:,1])],1)

def chains(paths,jc,pair_dot=-0.6):
    """join paths through junctions where two ends leave most collinearly"""
    for p in paths:
        p['P']=resample(p['P'],2.0,p['closed'])
    ends={}  # junction -> list of (pi,end)
    for i,p in enumerate(paths):
        if p['closed']: continue
        for e,j in ((0,p['j0']),(1,p['j1'])):
            if j: ends.setdefault(j,[]).append((i,e))
    def tang(i,e):
        P=paths[i]['P']; n=min(8,len(P)-1)
        v=(P[n]-P[0]) if e==0 else (P[-1-n]-P[-1])
        return v/(np.hypot(*v)+1e-9)
    link={}
    for j,lst in ends.items():
        cand=[]
        for a in range(len(lst)):
            for b in range(a+1,len(lst)):
                if lst[a][0]==lst[b][0]: continue
                cand.append((float(tang(*lst[a])@tang(*lst[b])),lst[a],lst[b]))
        cand.sort(key=lambda c:c[0]); used=set()
        for d,A,B in cand:
            if d>pair_dot or A in used or B in used: continue
            link[A]=B; link[B]=A; used|={A,B}
    seen=set(); out=[]
    for i,p in enumerate(paths):
        if i in seen: continue
        if p['closed']: seen.add(i); out.append(dict(P=p['P'],closed=True,j0=0,j1=0)); continue
        # walk to one extreme
        cur=(i,0); 
        while cur in link and link[cur][0] not in seen and link[cur][0]!=i:
            nxt=link[cur]; cur=(nxt[0],1-nxt[1])
            if cur[0]==i: break
        # now cur[0] is an extreme; walk the other way collecting
        seq=[];e_in=cur[1]; k=cur[0]; first=True
        P_all=[]
        guard=0
        while guard<5000:
            guard+=1
            seen.add(k)
            P=paths[k]['P']; P=P if e_in==0 else P[::-1]
            P_all.append(P)
            e_out=1-e_in
            if (k,e_out) in link and link[(k,e_out)][0] not in seen:
                nk,ne=link[(k,e_out)]; k,e_in=nk,ne
            else: break
        P=np.vstack(P_all)
        # junction ids at the chain's ends
        j_first=paths[cur[0]]['j0'] if cur[1]==0 else paths[cur[0]]['j1']
        out.append(dict(P=P,closed=False,j0=j_first,j1=(paths[k]['j1'] if e_in==0 else paths[k]['j0'])))
    return out

def gsmooth(P,sigma_px,closed,step=2.0):
    P=resample(P,step,closed)
    if len(P)<5: return P
    s=sigma_px/step
    if closed:
        return np.stack([ndi.gaussian_filter1d(P[:,k],s,mode='wrap') for k in (0,1)],1)
    # pin ends: reflect about end points (odd reflection) so ends stay put
    n=int(3*s)+1; n=min(n,len(P)-1)
    pre=2*P[0]-P[1:n+1][::-1]; post=2*P[-1]-P[-n-1:-1][::-1]
    X=np.vstack([pre,P,post])
    Y=np.stack([ndi.gaussian_filter1d(X[:,k],s,mode='nearest') for k in (0,1)],1)
    return Y[n:n+len(P)]

def dp(P,eps,closed=False):
    c=P.astype(np.float32).reshape(-1,1,2)
    return cv2.approxPolyDP(c,eps,closed).reshape(-1,2).astype(float)

def draw(img,P,w=LW,closed=False):
    pts=(np.round(P*16)).astype(np.int32).reshape(-1,1,2)
    cv2.polylines(img,[pts],closed,255,w,cv2.LINE_8,4)

def ink_to_chains(ink_mask):
    sk=skeletonize(ink_mask)
    paths,jc=trace(sk)
    return chains(paths,jc),jc

def reattach(ch,jc):
    """after smoothing, make chain ends that sat on a junction meet the nearest smoothed chain passing through"""
    pass

def curl(P_end,T,turn,length,k0,k1):
    """log-ish curl: heading rotates with growing curvature; returns polyline starting at P_end heading T"""
    pts=[P_end.copy()]; th=math.atan2(T[1],T[0]); s=0; step=2.0; p=P_end.copy()
    n=int(length/step)
    for i in range(n):
        s+=step; kappa=k0+(k1-k0)*(s/length)**2
        th+=turn*kappa*step
        p=p+step*np.array([math.cos(th),math.sin(th)]); pts.append(p.copy())
    return np.array(pts)

def sbbox(m):
    ys,xs=np.nonzero(m); return xs.min(),ys.min(),xs.max(),ys.max()

def subject_mask(im,box):
    h,w=im.shape[:2]; sm=cv2.resize(im,(w//3,h//3))
    x0,y0,x1,y1=[int(v) for v in (box[0]*w/3,box[1]*h/3,box[2]*w/3,box[3]*h/3)]
    m=np.zeros(sm.shape[:2],np.uint8); bg=np.zeros((1,65)); fg=np.zeros((1,65))
    cv2.grabCut(sm,m,(x0,y0,x1-x0,y1-y0),bg,fg,4,cv2.GC_INIT_WITH_RECT)
    s=((m==1)|(m==3)).astype(np.uint8)
    s=cv2.morphologyEx(s,cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
    cc,n=ndi.label(s)
    if n>1:
        a=np.bincount(cc.ravel())[1:]; s=(cc==(1+a.argmax())).astype(np.uint8)
    s=ndi.binary_fill_holes(s).astype(np.uint8)
    s=cv2.GaussianBlur(s.astype(np.float32),(0,0),3)>0.5
    out=cv2.resize(s.astype(np.uint8),(w,h),interpolation=cv2.INTER_LINEAR)>0
    if out.sum()<0.01*h*w:   # grabcut failed: fall back to the hinted box as an ellipse
        out=np.zeros((h,w),np.uint8); cv2.ellipse(out,(int((box[0]+box[2])*w/2),int((box[1]+box[3])*h/2)),(int((box[2]-box[0])*w/2),int((box[3]-box[1])*h/2)),0,0,360,1,-1); out=out>0
        print('subject: grabcut failed, ellipse fallback')
    return out
