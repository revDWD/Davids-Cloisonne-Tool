import os, json, time, numpy as np, cv2
D="/tmp/claude-0/s/847422254891/scratchpad/dct/bench_seg"
T="/tmp/claude-0/s/847422254891/scratchpad/dct/testset"
def load_rgb(p): return cv2.cvtColor(cv2.imread(p),cv2.COLOR_BGR2RGB)
def bnd(m):
    m=m.astype(np.uint8); return (m-cv2.erode(m,np.ones((3,3),np.uint8))).astype(bool)
def iou(a,b):
    a=a.astype(bool);b=b.astype(bool); u=(a|b).sum(); return float((a&b).sum()/u) if u else 1.0
def bf(pred,gt,tol):
    bp,bg=bnd(pred),bnd(gt)
    if bp.sum()==0 or bg.sum()==0: return 0.0
    dg=cv2.distanceTransform((~bg).astype(np.uint8),cv2.DIST_L2,3); dp=cv2.distanceTransform((~bp).astype(np.uint8),cv2.DIST_L2,3)
    P=(dg[bp]<=tol).mean(); R=(dp[bg]<=tol).mean()
    return float(2*P*R/(P+R)) if P+R>0 else 0.0
def metrics(pred,gt):
    h,w=gt.shape; diag=(h*h+w*w)**.5
    return dict(iou=iou(pred,gt),bf2=bf(pred,gt,2.0),bf1pct=bf(pred,gt,0.01*diag))
def largest_central(m,prefer_center=True):
    m=m.astype(np.uint8); n,l,st,cen=cv2.connectedComponentsWithStats(m)
    if n<=1: return m.astype(bool)
    h,w=m.shape; best=None;bs=-1
    for i in range(1,n):
        c=cen[i]; d=np.hypot((c[0]-w/2)/w,(c[1]-h/2)/h)
        s=st[i,4]*(1-min(d,0.7)) if prefer_center else st[i,4]
        if s>bs: bs=s;best=i
    out=(l==best); return fill_holes(out)
def fill_holes(m):
    ff=m.astype(np.uint8).copy(); h,w=ff.shape; mk=np.zeros((h+2,w+2),np.uint8)
    f2=ff.copy(); cv2.floodFill(f2,mk,(0,0),2); return (f2!=2)
# ---- no-model methods
def m_otsu(img):
    g=cv2.cvtColor(img,cv2.COLOR_RGB2GRAY); g=cv2.GaussianBlur(g,(0,0),1.5)
    _,b=cv2.threshold(g,0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU); b=b>0
    c=[b,~b]; # pick polarity with less border contact
    def bc(x): return np.concatenate([x[0],x[-1],x[:,0],x[:,-1]]).mean()
    b=c[0] if bc(c[0])<bc(c[1]) else c[1]
    return largest_central(b)
def m_grabcut_box(img,box):
    x0,y0,x1,y1=[int(v) for v in box]; h,w=img.shape[:2]
    m=np.zeros((h,w),np.uint8); bgm=np.zeros((1,65));fgm=np.zeros((1,65))
    cv2.grabCut(cv2.cvtColor(img,cv2.COLOR_RGB2BGR),m,(x0,y0,x1-x0,y1-y0),bgm,fgm,5,cv2.GC_INIT_WITH_RECT)
    return largest_central(((m==1)|(m==3)))
def m_kmeans(img,k=6):
    lab=cv2.cvtColor(cv2.GaussianBlur(img,(0,0),2),cv2.COLOR_RGB2LAB).reshape(-1,3).astype(np.float32)
    cv2.setRNGSeed(1)
    _,lbl,_=cv2.kmeans(lab,k,None,(cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER,20,0.5),2,cv2.KMEANS_PP_CENTERS)
    lbl=lbl.reshape(img.shape[:2]); h,w=lbl.shape; best=None;bs=-1
    for c in range(k):
        mm=(lbl==c).astype(np.uint8); n,l,st,cen=cv2.connectedComponentsWithStats(mm)
        for i in range(1,n):
            if st[i,4]<0.01*h*w: continue
            x,y,ww,hh,a=st[i]; touch=(x==0)+(y==0)+(x+ww==w)+(y+hh==h)
            d=np.hypot((cen[i][0]-w/2)/w,(cen[i][1]-h/2)/h)
            s=a*(1-min(d,0.7))*(0.3 if touch>=2 else 1.0)
            if s>bs: bs=s;best=(l==i)
    return fill_holes(best)
def spectral_residual(img):
    g=cv2.cvtColor(img,cv2.COLOR_RGB2GRAY).astype(np.float32); g=cv2.resize(g,(128,128),interpolation=cv2.INTER_AREA)
    f=np.fft.fft2(g); A=np.abs(f); P=np.angle(f); L=np.log(A+1e-8)
    R=L-cv2.blur(L,(3,3)); s=np.abs(np.fft.ifft2(np.exp(R+1j*P)))**2
    s=cv2.GaussianBlur(s,(0,0),3); s=(s-s.min())/(s.max()-s.min()+1e-9); return s
def m_saliency(img):
    s=spectral_residual(img); h,w=img.shape[:2]; s=cv2.resize(s,(w,h),interpolation=cv2.INTER_CUBIC)
    s8=(np.clip(s,0,1)*255).astype(np.uint8); _,b=cv2.threshold(s8,0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)
    return largest_central(b>0)
def centroid_click(gt):
    d=cv2.distanceTransform(gt.astype(np.uint8),cv2.DIST_L2,5); y,x=np.unravel_index(np.argmax(d),d.shape); return (int(x),int(y))
def gt_box(gt,pad=0.04):
    ys,xs=np.where(gt); h,w=gt.shape; bw=xs.max()-xs.min(); bh=ys.max()-ys.min()
    return [max(0,xs.min()-pad*bw),max(0,ys.min()-pad*bh),min(w-1,xs.max()+pad*bw),min(h-1,ys.max()+pad*bh)]

def box_iou(a,b):
    ix=max(0,min(a[2],b[2])-max(a[0],b[0])); iy=max(0,min(a[3],b[3])-max(a[1],b[1])); i=ix*iy
    u=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-i; return float(i/u) if u>0 else 0.0
