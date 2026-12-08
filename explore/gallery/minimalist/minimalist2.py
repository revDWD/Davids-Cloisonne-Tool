"""Minimalist programs for the gallery (A silhouette, E subject + horizon), canon-layer contract.
usage: minimalist2.py --canon <canon dir> --maker <maker.json> --out <dir> [--only M1,M3]
maker.json: {"eye_px":[[x,y],...]  (source px, the maker taps the eye),  "faces":"left|right" (from meta.json if absent), "horizon_shape":"gentle"}
Reads layers/subject.png and (M2 only) layers/legs.png. No other per-image tuning. Writes ink PNGs + fill plans; the harness and renderer are run by run_gallery.sh."""
import sys,os,json,argparse
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,cv2
from scipy import ndimage as ndi
import minimalist as m
C=2000; MM=300/C; LW=6
m.C=C; m.MM=MM
COL=dict(cream='#F2EBDD',sage='#A9B8A0',blue='#8FA7B8',stone='#C9C5BC',charcoal='#4A4A4A',clay='#C98B6B')
POLY=[[0,.50],[.3,.46],[.6,.53],[1,.48]]     # a gentle maker-set horizon shape
# variant: placement (h = subject height / piece, cx = centre of subject on the side opposite its gaze, base = lowest point of subject)
V={
 'M1':dict(name='Silhouette with eye',h=.78,cx=.5,base=.90,eye=True,legs='cells',horizon=None,fills=dict(sky='cream',subject='charcoal',eye='cream')),
 'M2':dict(name='Body silhouette, legs as two wires, one horizon',h=.80,cx=.56,base=.90,eye=True,legs='wires',horizon=dict(lines=[.90]),fills=dict(sky='cream',subject='clay',eye='cream',ground='blue')),
 'M3':dict(name='Low horizon with a water band',h=.64,cx=.60,base=.82,eye=True,legs='cells',horizon=dict(lines=[.72,.84]),fills=dict(sky='cream',band='blue',subject='charcoal',eye='cream',ground='stone')),
 'M4':dict(name='Small subject on a third, high horizon',h=.52,cx=.64,base=.86,eye=True,legs='cells',horizon=dict(lines=[.40]),fills=dict(sky='cream',subject='charcoal',eye='cream',ground='sage')),
}
def subject_canvas(mask,v,faces,dy=0.0,drop=None):
    H0,W0=mask.shape; ys,xs=np.nonzero(mask); x0,x1,y0,y1=xs.min(),xs.max()+1,ys.min(),ys.max()+1
    scale=v['h']*C/(y1-y0); scale=min(scale,0.70*C/(x1-x0))
    cx=v['cx'] if faces=='left' else 1-v['cx']
    tx=cx*C-scale*(x0+x1)/2; ty=v['base']*C-scale*y1+dy
    M=np.float32([[scale,0,tx],[0,scale,ty]]); return M,scale
def warp(a,M,interp=cv2.INTER_CUBIC): return cv2.warpAffine(a.astype(np.float32),M,(C,C),flags=interp,borderValue=0)
def clean(mf,scale):
    b=(cv2.GaussianBlur(mf,(0,0),max(5.0,1.3*scale))>.5).astype(np.uint8)
    k=lambda r:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1))
    b=cv2.morphologyEx(b,cv2.MORPH_CLOSE,k(int(2.0/MM)))   # fill notches < 4 mm (sand slivers)
    b=cv2.morphologyEx(b,cv2.MORPH_OPEN,k(int(0.7/MM)))    # drop spurs < 1.4 mm
    return b
def leg_wires(legs,body,M,v,horizon_y):
    """legs mask -> (removal mask on canvas, [two leg centre lines top->bottom]). The legs.png comps are bridged at the knees, so the lower 65 % is split to find each leg."""
    from skimage.morphology import skeletonize
    lg=(warp(legs,M,cv2.INTER_NEAREST)>.5); ys,xs=np.nonzero(lg)
    if len(ys)==0: return np.zeros((C,C),np.uint8),[]
    y0,y1=ys.min(),ys.max(); low=lg.copy(); low[:int(y0+0.35*(y1-y0))]=False
    lab,n=ndi.label(low); cand=[]
    for i in range(1,n+1):
        yy,xx=np.nonzero(lab==i); h=yy.max()-yy.min(); w=xx.max()-xx.min()+1
        if h>=3*w and h>60: cand.append((len(xx),i))
    cand.sort(reverse=True); sel=[i for _,i in cand[:2]]; out=[]; cols=np.zeros(C,bool)
    for i in sel:
        yy,xx=np.nonzero(lab==i); cols[max(0,xx.min()-14):xx.max()+15]=True
        # each leg is a straight wire: least-squares line x(y) through the lower leg pixels, extended upward until it meets the body
        fy,fx=np.nonzero(lab==i); co=np.polyfit(fy,fx,1); ytop,ybot=fy.min(),fy.max()
        ys_=np.arange(ytop,ybot+1,4.0); p=np.c_[np.polyval(co,ys_),ys_]
        up=[]; y=ytop
        for _ in range(300):
            y-=3.0; q=np.array([np.polyval(co,y),y])
            if not(0<=q[0]<C and 0<=q[1]<C): break
            up.append(q)
            if body is not None and body[int(q[1]),int(q[0])]: break
        if up: p=np.r_[np.array(up)[::-1],p]
        if horizon_y is not None:       # horizon_y is the drawn horizon curve (x,y points): the leg runs onto it, so the wire is anchored at both ends
            hy=np.interp(p[-1,0],horizon_y[:,0],horizon_y[:,1]); p=np.r_[p,[[p[-1,0]+(co[0]*(hy+3-p[-1,1])),hy+3]]]
        out.append(p)
    rm=(lg&cols[None,:]).astype(np.uint8); rm[:int(y0)]=0
    return cv2.dilate(rm,np.ones((7,7),np.uint8)),out
def program(canon,mk,key,dy=0.0):
    v=V[key]; L=canon+'/layers/'; meta=json.load(open(canon+'/meta.json')); faces=mk.get('faces',meta['faces'])
    mask=m.largest(cv2.imread(L+'subject.png',0)>127); H0,W0=mask.shape
    M,scale=subject_canvas(mask,v,faces,dy)
    legsel=None
    if v['legs']=='wires':
        legs=cv2.imread(L+'legs.png',0)>127
        mf=warp(mask,M); rm,_=leg_wires(legs,None,M,v,None); mf=mf*(1-rm); b=clean(mf,scale); b=m.largest(b>0).astype(np.uint8)
    else:
        b=clean(warp(mask,M),scale); b=(m.largest(b>0)).astype(np.uint8)
    cont=m.contour_of(b.astype(np.float32)); mc=np.zeros((C,C),np.uint8); cv2.fillPoly(mc,[np.round(cont).astype(np.int32).reshape(-1,1,2)],1)
    cv=np.full((C,C),255,np.uint8); hz=v['horizon']; lines=[]
    if hz:
        for y in hz['lines']: lines.append(m.horizon_curve(POLY,y,3.0))
        for p in lines: m.draw(cv,p)
        cv[mc>0]=255
    m.draw(cv,cont,True); notes=[]
    if v['legs']=='wires':
        _,lw=leg_wires(legs,mc,M,v,lines[0])
        for p in lw: m.draw(cv,p); notes.append('leg wire')
    eyes=[]
    if v['eye']:
        for e in mk.get('eye_px',[]):
            q=M@np.array([e[0],e[1],1.]); 
            if 0<=q[0]<C and 0<=q[1]<C and mc[int(q[1]),int(q[0])]: m.eye_ring(cv,q,2.8); eyes.append(q); notes.append('eye')
    # fill masks on the canvas (colour plan for the renderer)
    sky=np.ones((C,C),np.uint8)*255; layers=[dict(mask='sky',color=COL[v['fills']['sky']])]; masks={'sky':sky}
    if hz and len(hz['lines'])==2:
        band=np.zeros((C,C),np.uint8); a,bb=lines; 
        xs=np.arange(C); ya=np.interp(xs,a[:,0],a[:,1]); yb=np.interp(xs,bb[:,0],bb[:,1]); yy=np.arange(C)[:,None]
        band=((yy>ya[None,:])&(yy<yb[None,:])).astype(np.uint8)*255; masks['band']=band; layers.append(dict(mask='band',color=COL[v['fills']['band']]))
    if hz and 'ground' in v['fills'] and len(hz['lines'])>=1:
        lastl=lines[-1]; xs=np.arange(C); yb=np.interp(xs,lastl[:,0],lastl[:,1]); yy=np.arange(C)[:,None]
        masks['ground']=((yy>yb[None,:])).astype(np.uint8)*255; layers.append(dict(mask='ground',color=COL[v['fills']['ground']]))
    masks['subject']=mc*255; layers.append(dict(mask='subject',color=COL[v['fills']['subject']]))
    if eyes:
        em=np.zeros((C,C),np.uint8)
        for q in eyes: cv2.circle(em,(int(q[0]),int(q[1])),int(1.2/MM),255,-1)
        masks['eye']=em; layers.append(dict(mask='eye',color=COL[v['fills']['eye']],min_cover=0.5))
    return cv,masks,layers,notes,faces
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--canon',required=True); ap.add_argument('--maker',required=True); ap.add_argument('--out',required=True); ap.add_argument('--only'); a=ap.parse_args()
    mk=json.load(open(a.maker)); os.makedirs(a.out,exist_ok=True); pi=a.out+'/program_info.json'; info=json.load(open(pi)) if os.path.exists(pi) else {}
    for k in V:
        if a.only and k not in a.only.split(','): continue
        dy_ok=0
        for dy_mm in (0,3,-3,6,-6,10,-10):
            cv,masks,layers,notes,faces=program(a.canon,mk,k,dy_mm/MM)
            if not V[k]['horizon'] or m.smallest_cell_mm2(cv)>=12: dy_ok=dy_mm; break
        cv2.imwrite(f'{a.out}/{k}.png',cv)
        for nme,mm_ in masks.items(): cv2.imwrite(f'{a.out}/{k}_mask_{nme}.png',mm_)
        plan=dict(layers=[dict(mask=f'{a.out}/{k}_mask_{l["mask"]}.png',color=l['color'],min_cover=l.get('min_cover',0.5)) for l in layers])
        json.dump(plan,open(f'{a.out}/{k}_plan.json','w'),indent=1)
        info[k]=dict(name=V[k]['name'],draws=notes,faces=faces,nudge_mm=dy_ok,largest_cell_mm2=round(m.largest_cell_mm2(cv)))
        print(k,info[k],flush=True)
    json.dump(info,open(a.out+'/program_info.json','w'),indent=1)
main()
