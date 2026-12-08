"""Minimalist interpretations: A (silhouette) and E (subject + horizon).
usage: minimalist.py --canon <dir> --out <dir> [--only A1,E2] [--no-harness]
canon: source.png, layers/subject.png (mask), layers/subject_lines.png (soft edge map, 0..255),
       layers/horizon.json {eye_norm:[x,y]|null, horizon_polyline_norm:[[x,y],...]}  (see README for the final contract)
out:   <variant>.png (ink, black on white 2000 px square = the 300 mm piece), <variant>_harness/, summary.json, sheet.png
Pure OpenCV/NumPy/SciPy/skimage; no model runs here (models make the layers)."""
import sys,os,json,argparse,subprocess,time
import numpy as np,cv2
from scipy import ndimage as ndi
from scipy.ndimage import gaussian_filter1d
from skimage.morphology import skeletonize
C=2000; LW=6; MM=305/C                      # canvas px, wire line px, mm per px
HARNESS='/tmp/claude-0/s/847422254891/scratchpad/dct/harness'
# variant = placement + what is drawn. h: subject height as fraction of canvas; cx: centre x; base: y of subject's lowest point
VARIANTS={
 'A1':dict(h=.74,cx=.50,base=.88,eye=False,body=0,horizon=None,desc='silhouette only, centred'),
 'A2':dict(h=.74,cx=.50,base=.88,eye=True, body=0,horizon=None,desc='silhouette + eye'),
 'A3':dict(h=.74,cx=.50,base=.88,eye=True, body=1,horizon=None,desc='silhouette + eye + one body line'),
 'E1':dict(h=.60,cx=.36,base=.83,eye=True, body=0,horizon=dict(y=.80,bands=1),desc='subject on left third, low horizon at its feet'),
 'E2':dict(h=.52,cx=.64,base=.74,eye=True, body=0,horizon=dict(y=.68,bands=2,gap=.10),desc='subject on right third, horizon + water band'),
 'E3':dict(h=.66,cx=.58,base=.90,eye=True, body=0,horizon=dict(y=.40,bands=1),desc='high horizon behind the subject'),
}
# ---------- geometry helpers
def largest(m):
    m=ndi.binary_fill_holes(m); l,n=ndi.label(m)
    if n>1: m=l==(1+int(np.argmax(ndi.sum(m,l,range(1,n+1)))))
    return m
def resample(p,step):
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; n=max(8,int(d[-1]/step)); t=np.linspace(0,d[-1],n)
    return np.c_[np.interp(t,d,p[:,0]),np.interp(t,d,p[:,1])]
def smooth_closed(p,s_fine,s_coarse):
    """tip-preserving smoothing: coarse smoothing on straight stretches, fine smoothing where the outline turns sharply (beak, ears)."""
    f=np.c_[gaussian_filter1d(p[:,0],s_fine,mode='wrap'),gaussian_filter1d(p[:,1],s_fine,mode='wrap')]
    c=np.c_[gaussian_filter1d(p[:,0],s_coarse,mode='wrap'),gaussian_filter1d(p[:,1],s_coarse,mode='wrap')]
    k=int(round(s_coarse*1.2)); a=np.roll(f,-k,0)-f; b=f-np.roll(f,k,0)
    ang=np.abs(np.arctan2(a[:,0]*b[:,1]-a[:,1]*b[:,0],(a*b).sum(1)))
    w=np.clip((ang-0.5)/0.7,0,1); w=gaussian_filter1d(w,s_fine*1.5,mode='wrap'); w=np.clip(w*1.6,0,1)[:,None]
    return w*f+(1-w)*c
def contour_of(mc):
    cs,_=cv2.findContours((mc>.5).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    c=max(cs,key=cv2.contourArea)[:,0,:].astype(float); c=resample(np.r_[c,c[:1]],2.0)[:-1]
    return smooth_closed(c,6,26)            # 6 pts = 12 px = 1.8 mm fine; 26 pts = 52 px = 8 mm coarse
def draw(cv,pts,closed=False,lw=LW):
    cv2.polylines(cv,[np.round(pts).astype(np.int32).reshape(-1,1,2)],closed,0,lw,cv2.LINE_AA)
def smooth_open(p,sig):
    q=np.c_[gaussian_filter1d(p[:,0],sig,mode='nearest'),gaussian_filter1d(p[:,1],sig,mode='nearest')]; q[0],q[-1]=p[0],p[-1]; return q
# ---------- interior line (one body line): strongest long edge inside the subject, away from the outline
def body_lines(lines,mask_c,k,hpx):
    """lines: edge map on canvas; mask_c: canvas subject mask. returns up to k polylines (canvas px), ends snapped to the outline when close."""
    inner=cv2.erode(mask_c.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(.035*hpx)|1,)*2))>0
    e=lines*inner; thr=max(0.30*e.max(),0.12)
    sk=skeletonize(e>thr); nb=ndi.convolve(sk.astype(int),np.ones((3,3)),mode='constant')-1
    sk2=sk&~((nb>2)&sk); lab,n=ndi.label(sk2,np.ones((3,3))); out=[]
    dist=ndi.distance_transform_edt(mask_c); y_top=np.nonzero(mask_c)[0].min()
    for i in range(1,n+1):
        ys,xs=np.nonzero(lab==i)
        if len(xs)<.16*hpx: continue
        pts=order_path(np.c_[xs,ys].astype(float))
        if pts is None: continue
        L=len(pts); st=e[ys,xs].mean(); depth=np.clip(dist[ys,xs].mean()/(.18*hpx),0,1)
        q=resample(pts,6.0); 
        if len(q)<4: continue
        d=np.diff(q,axis=0); ang=np.unwrap(np.arctan2(d[:,1],d[:,0])); curve=min(1.0,abs(ang[-1]-ang[0])/(np.pi/2))      # a line that bends carries form; a straight one reads as a crease
        top=(pts[:,1].mean()-y_top)/hpx; head=0.25 if top<0.52 else 1.0                                   # lines in the head zone compete with the eye
        out.append((L*st*(.4+.6*depth)*(.6+.8*curve)*head,pts))
    out.sort(key=lambda t:-t[0]); res=[]
    if os.environ.get('MIN_DEBUG'):
        dbg=cv2.cvtColor((255-np.clip(lines*255,0,255)).astype(np.uint8),cv2.COLOR_GRAY2BGR)
        for sc,p in out: cv2.polylines(dbg,[p.astype(np.int32).reshape(-1,1,2)],False,(0,0,255),3); cv2.putText(dbg,f'{sc:.0f}',tuple(p[len(p)//2].astype(int)),0,1,(255,0,0),2)
        cv2.imwrite(os.environ['MIN_DEBUG'],dbg)
    for _,p in out[:k]:
        p=smooth_open(resample(p,4.0),5); ys,xs=np.nonzero(mask_c)
        for end in (0,-1):          # snap an end to the outline if within 10 % of subject height (no stray ends in the cell)
            q=p[end]; bd=cv2.findContours((mask_c>0).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0][0][:,0,:]
            d=np.hypot(*(bd-q).T); j=int(np.argmin(d))
            if d[j]<.06*hpx: p=np.r_[[bd[j]],p] if end==0 else np.r_[p,[bd[j]]]
        res.append(p)
    return res
def order_path(P):
    """order pixels of a skeleton piece by walking from an endpoint"""
    s=set(map(tuple,P.astype(int))); 
    def nbrs(q): return [(q[0]+dx,q[1]+dy) for dx in(-1,0,1) for dy in(-1,0,1) if (dx or dy) and (q[0]+dx,q[1]+dy) in s]
    ends=[q for q in s if len(nbrs(q))==1]
    if not ends: return None
    cur=ends[0]; path=[cur]; seen={cur}
    while True:
        nx=[q for q in nbrs(cur) if q not in seen]
        if not nx: break
        cur=nx[0]; seen.add(cur); path.append(cur)
    return np.array(path,float) if len(path)>10 else None
# ---------- horizon from the maker's polyline: shape = gentle deviation, position set by the composition
def horizon_curve(poly,y,amp_mm=3.0):
    p=np.array(poly,float); p=p[np.argsort(p[:,0])]; dev=p[:,1]-p[:,1].mean(); dev=dev/(np.abs(dev).max()+1e-9)*amp_mm/MM
    xs=np.linspace(-20,C+20,120); ys=np.interp(xs/C,p[:,0],dev)*1.0; ys=gaussian_filter1d(ys,6,mode='nearest')
    return np.c_[xs,y*C+ys]
def eye_ring(cv,pt,r_mm=3.2):
    cv2.circle(cv,(int(pt[0]),int(pt[1])),int(r_mm/MM),0,LW,cv2.LINE_AA)
# ---------- main per-variant composition
def compose(v,mask,lines,eye_n,hor,dy=0.0,body_hint=None):
    H0,W0=mask.shape; ys,xs=np.nonzero(mask); x0,x1,y0,y1=xs.min(),xs.max()+1,ys.min(),ys.max()+1
    scale=v['h']*C/(y1-y0); scale=min(scale,(0.70 if v['cx']==.5 else 0.60)*C/(x1-x0))   # generous side margins
    tx=v['cx']*C-scale*(x0+x1)/2; ty=v['base']*C-scale*y1+dy
    M=np.float32([[scale,0,tx],[0,scale,ty]])
    mf=cv2.warpAffine(mask.astype(np.float32),M,(C,C),flags=cv2.INTER_CUBIC,borderValue=0)
    mf=cv2.GaussianBlur(mf,(0,0),max(5.0,1.3*scale)); b=(mf>.5).astype(np.uint8)
    k=lambda r:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1))
    b=cv2.morphologyEx(b,cv2.MORPH_CLOSE,k(int(2.5/MM)))     # fill notches and hairline gaps narrower than ~5 mm (they would be slivers of sand)
    b=cv2.morphologyEx(b,cv2.MORPH_OPEN,k(int(0.8/MM)))      # drop spurs thinner than ~1.6 mm
    cont=contour_of(b.astype(np.float32))
    mc=np.zeros((C,C),np.uint8); cv2.fillPoly(mc,[np.round(cont).astype(np.int32).reshape(-1,1,2)],1)
    cv=np.full((C,C),255,np.uint8); hpx=float(cont[:,1].max()-cont[:,1].min())
    if v['horizon']:
        hz=v['horizon']
        for b in range(hz['bands']): draw(cv,horizon_curve(hor,hz['y']+b*hz.get('gap',.1),3.0+2.0*b))
        cv[mc>0]=255                           # the subject stands in front: lines end at its edge
    draw(cv,cont,True); extra=[]
    if v['body']:
        if body_hint:     # the maker traced or tapped the line that carries the form: smooth it, no guessing
            p=np.array(body_hint,float)*[W0,H0]; p=np.c_[p,np.ones(len(p))]@M.T; p=smooth_open(resample(p,4.0),4); draw(cv,p); extra.append('body line (maker)')
        else:
            lc=cv2.warpAffine(lines.astype(np.float32)/255.,M,(C,C),flags=cv2.INTER_LINEAR,borderValue=0)
            for p in body_lines(lc,mc,v['body'],hpx): draw(cv,p); extra.append('body line (auto)')
    if v['eye'] and eye_n:
        for en in (eye_n if isinstance(eye_n[0],list) else [eye_n]):
            e=M@np.array([en[0]*W0,en[1]*H0,1.])
            if mc[int(e[1]),int(e[0])]: eye_ring(cv,e); extra.append('eye')
    return cv,extra
def smallest_cell_mm2(ink):
    l,n=ndi.label(ink>128)
    return float(np.min(ndi.sum(np.ones_like(l),l,range(1,n+1)))*MM*MM) if n else 0.0
def largest_cell_mm2(ink):
    l,n=ndi.label(ink>128)          # white regions (cells) separated by the ink lines
    if n==0: return 0
    return float(np.max(ndi.sum(np.ones_like(l),l,range(1,n+1)))*MM*MM)
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--canon',required=True); ap.add_argument('--out',required=True)
    ap.add_argument('--only'); ap.add_argument('--no-harness',action='store_true'); a=ap.parse_args()
    L=a.canon+'/layers/'; mask=largest(cv2.imread(L+'subject.png',0)>127); lines=cv2.imread(L+'subject_lines.png',0)
    meta=json.load(open(L+'horizon.json')); a.out=os.path.abspath(a.out); os.makedirs(a.out,exist_ok=True); summ={}
    for k,v in VARIANTS.items():
        if a.only and k not in a.only.split(','): continue
        t=time.time(); nudge=0
        for dy_mm in (0,3,-3,6,-6,10,-10,15,-15):       # nudge the subject up/down until no accidental sliver cell (< 12 mm2) appears where its feet meet the horizon
            cv,extra=compose(v,mask,lines,meta.get('eye_norm'),meta['horizon_polyline_norm'],dy_mm/MM,meta.get('body_line_norm'))
            if not v['horizon'] or smallest_cell_mm2(cv)>=12: nudge=dy_mm; break
        if v['body'] and not any(e.startswith('body line') for e in extra):
            summ[k]=dict(desc=v['desc'],skipped='no confident interior line in this subject'); print(k,'skipped: no confident interior line'); continue
        ink=f'{a.out}/{k}.png'
        cv2.imwrite(ink,cv); r=dict(desc=v['desc'],draws=['silhouette']+(['horizon']*v['horizon']['bands'] if v['horizon'] else [])+extra,compose_s=round(time.time()-t,2),nudge_mm=nudge,largest_cell_mm2=round(largest_cell_mm2(cv)))
        if not a.no_harness:
            o=f'{a.out}/{k}_harness'; subprocess.run(['npx','tsx','run.mjs','--ink',ink,'--size','305','--out',o],cwd=HARNESS,capture_output=True)
            j=json.load(open(f'{o}/{k}.json')); r.update({q:j.get(q) for q in('cells','wires','total_wire_length_mm','smallest_cell_mm2','median_cell_mm2','cells_under_3mm2','error')})
        summ[k]=r; print(k,json.dumps(r),flush=True)
    json.dump(summ,open(a.out+'/summary.json','w'),indent=1)
if __name__=='__main__': main()
