from nv import *

def anchor(c,jc):
    P=c['P']
    if c['j0']: P=np.vstack([np.array(jc[c['j0']-1])[None],P])
    if c['j1']: P=np.vstack([P,np.array(jc[c['j1']-1])[None]])
    return P

def rect_frame(img,inset,gap):
    h,w=img.shape
    for k in (inset,inset+gap):
        cv2.rectangle(img,(k,k),(w-1-k,h-1-k),255,LW)
    m=np.zeros_like(img); cv2.rectangle(m,(inset+gap,inset+gap),(w-1-inset-gap,h-1-inset-gap),255,-1)
    return m>0

def band(img,P,gap=8,line=LW):
    """heavy lead: dark strip of width gap between two wires, built as ring around centre line"""
    t=np.zeros_like(img); draw(t,P,gap+2*line)
    u=np.zeros_like(img); draw(u,P,gap)
    img[(t>0)&(u==0)]=255
    return u>0

def cand_A(im,S):
    t0=time.time(); H,W=S.shape
    lb,_=segment(im,9,3500,11)
    ch,jc=ink_to_chains(thick(boundary(lb),3))
    sdist=ndi.distance_transform_edt(~(boundary(S)))
    ink=np.zeros((H,W),np.uint8); cores=np.zeros((H,W),np.uint8)
    lens=sorted([len(c['P'])*2 for c in ch],reverse=True)
    thr=lens[min(5,len(lens)-1)] if lens else 1e9
    nheavy=0
    for c in ch:
        P=dp(anchor(c,jc),5.0,c['closed'])
        P=np.clip(P,0,[W-1,H-1])
        on=np.mean(sdist[P[:,1].astype(int),P[:,0].astype(int)]<8)
        L=len(c['P'])*2
        if len(P)>1 and (on>0.7 or L>=thr) and L>60:
            core=band(ink,resample(P,2,c['closed']),8); cores|=core.astype(np.uint8); nheavy+=1
        else: draw(ink,P,LW,c['closed'])
    inner=rect_frame(ink,20,16)
    ink[~inner & ~(thick(np.zeros((H,W)),1))]=ink[~inner]  # keep frame lines drawn above
    # clip art to inside frame
    fr=np.zeros_like(ink); rect_frame(fr,20,16)
    ink=np.where(inner|(fr>0),ink,0).astype(np.uint8)
    return ink,dict(chains=len(ch),band_chains=nheavy,s=time.time()-t0)

def spiral(c,r0,gap,turns,sign,rot=0):
    th=np.linspace(0,2*math.pi*turns,int(turns*60))
    r=r0+gap*th/(2*math.pi)
    return np.stack([c[0]+r*np.cos(sign*th+rot),c[1]+r*np.sin(sign*th+rot)],1)

def cand_B(im,S):
    t0=time.time(); H,W=S.shape
    cy,cx=ndi.center_of_mass(S); ys,xs=np.nonzero(S)
    x0,y0,x1,y1=xs.min(),ys.min(),xs.max(),ys.max()
    # arch window
    inset=70; band_w=44
    arch=np.zeros((H,W),np.uint8)
    def archpts(k):
        l,r,t,b=k,W-1-k,k,H-1-k; R=(r-l)/2; cxm=(l+r)/2
        a=np.linspace(math.pi,2*math.pi,80)
        top=np.stack([cxm+R*np.cos(a),t+R+R*np.sin(a)],1)
        return np.vstack([[l,b],top,[r,b]]),(l,r,t,b,R)
    Po,_=archpts(inset); Pi,(l,r,t,b,R)=archpts(inset+band_w)
    inner=np.zeros((H,W),np.uint8); cv2.fillPoly(inner,[np.round(Pi).astype(np.int32)],1)
    # halo
    hr=0.52*max(x1-x0,(y1-y0))*0.9; hy=y0+0.30*(y1-y0); hx=(x0+x1)/2
    hr=min(hr,0.40*(r-l))
    yy,xx=np.mgrid[:H,:W]; rr=np.hypot(xx-hx,yy-hy)
    # variable contour band around subject
    sd=ndi.distance_transform_edt(~S)
    ang=np.arctan2(yy-cy,xx-cx)
    dvar=16+11*np.sin(2*ang+1.0)+6*np.sin(5*ang)
    outer=sd<=dvar
    # coarse background and detailed subject
    lbb,_=segment(im,5,40000,15); lbs,_=segment(im,9,2500,9)
    lab=np.where(S,lbs+1000,lbb)
    lab=np.where(outer&~S,-5,lab)           # band cell
    ink=np.zeros((H,W),np.uint8)
    bd=boundary(lab); bd&=~(rr<hr+8)|S|outer       # no coarse bg lines inside halo
    ch,jc=ink_to_chains(thick(bd,3))
    for c in ch:
        P=gsmooth(anchor(c,jc),6,c['closed']); draw(ink,P,LW,c['closed'])
    # halo rings and petals
    for rad in (hr,hr*0.78):
        cv2.circle(ink,(int(hx*1),int(hy)),int(rad),255,LW)
    for a in np.linspace(0,2*math.pi,16,endpoint=False):
        p=lambda rad:(int(hx+rad*math.cos(a)),int(hy+rad*math.sin(a)))
        cv2.line(ink,p(hr*0.78),p(hr),255,LW)
    # keep halo ink away from subject band
    ink[(S|outer)&(rr<hr+10)&(np.hypot(*[0,0])==0)&(ink>0)&~boundary(lab)&~thick(boundary(lab),LW)]=0
    # contour lines of band: both edges
    ink[thick(boundary(lab),LW)&(S|outer)]=255
    # spandrel tendrils (outside arch)
    out=np.zeros((H,W),np.uint8)
    for sgn,cxs in ((1,l-inset*0.0),(-1,r)):
        c=(l+0.28*(r-l)*0 + (0.12*W if sgn==1 else W-0.12*W), 0.14*H)
        sp=spiral(c,10,22,2.6,sgn,rot=0 if sgn==1 else math.pi)
        draw(out,sp,LW)
        # stem from spiral outer end to the arch rim along S curve
        e=sp[-1]; tgt=(l+0.05*(r-l) if sgn==1 else r-0.05*(r-l), t+R*0.9)
        ctrl=np.array([e,e+np.array([0,60*1.0]),np.array(tgt)-np.array([0,70]),tgt])
        tt=np.linspace(0,1,40)[:,None]
        bez=(1-tt)**3*ctrl[0]+3*(1-tt)**2*tt*ctrl[1]+3*(1-tt)*tt**2*ctrl[2]+tt**3*ctrl[3]
        draw(out,bez,LW)
    outside=np.ones((H,W),bool); outside[inner>0]=False
    ink=np.where(inner>0,ink,0).astype(np.uint8)
    ink[(out>0)&(np.array(cv2.fillPoly(np.zeros((H,W),np.uint8),[np.round(Po).astype(np.int32)],1))==0)]=255
    draw(ink,Po,LW); draw(ink,Pi,LW)
    # rim tendril: small rim scallops on the band between the two arch lines
    return ink,dict(chains=len(ch),s=time.time()-t0)

def leaf_veins(mask,ink,spacing=24,ang=38,margin=0):
    """midrib along longest skeleton path and side veins to the edge; drawn into ink"""
    sk=skeletonize(mask)
    ys,xs=np.nonzero(sk)
    if len(xs)<30: return 0
    pts={(y,x) for y,x in zip(ys,xs)}
    def bfs(s):
        from collections import deque
        d={s:0}; q=deque([s]); par={s:None}; last=s
        while q:
            p=q.popleft(); last=p
            for dy in(-1,0,1):
                for dx in(-1,0,1):
                    n=(p[0]+dy,p[1]+dx)
                    if n in pts and n not in d: d[n]=d[p]+1; par[n]=p; q.append(n)
        return last,par
    a,_=bfs(next(iter(pts))); b,par=bfs(a)
    path=[]; p=b
    while p is not None: path.append((p[1],p[0])); p=par[p]
    P=np.array(path[::-1],float)
    if len(P)<40: return 0
    P=gsmooth(P,8,False)
    # extend the midrib to leaf tip/base
    for end,tg in ((0,P[0]-P[min(6,len(P)-1)]),(1,P[-1]-P[-1-min(6,len(P)-1)])):
        tg=tg/(np.hypot(*tg)+1e-9); p=(P[0] if end==0 else P[-1]).copy()
        ext=[]
        for _ in range(40):
            p=p+tg*2
            yi,xi=int(p[1]),int(p[0])
            if not(0<=yi<mask.shape[0] and 0<=xi<mask.shape[1]) or not mask[yi,xi]: break
            ext.append(p.copy())
        if ext: P=np.vstack([ext[::-1],P]) if end==0 else np.vstack([P,ext])
    draw(ink,P,LW)
    n=1; H,W=mask.shape
    for i in range(int(spacing/2)+4,len(P)-int(spacing/2),int(spacing/2)):
        t=P[min(i+3,len(P)-1)]-P[max(i-3,0)]; t=t/(np.hypot(*t)+1e-9)
        # taper: veins lean toward the tip
        for sgn in (1,-1):
            a=math.radians(ang)*sgn; d=np.array([t[0]*math.cos(a)-t[1]*math.sin(a),t[0]*math.sin(a)+t[1]*math.cos(a)])
            p=P[i].copy(); seg=[p.copy()]
            for _ in range(400):
                p=p+d*2; yi,xi=int(p[1]),int(p[0])
                if not(0<=yi<H and 0<=xi<W) or not mask[yi,xi]: break
                seg.append(p.copy())
            if len(seg)>8: draw(ink,np.array(seg),LW); n+=1
    return n

def cand_C(im,S):
    t0=time.time(); H,W=S.shape
    lb,cent=segment(im,8,1200,9)
    border=np.concatenate([lb[0],lb[-1],lb[:,0],lb[:,-1]])
    bgl=np.bincount(border).argmax()
    # bg cluster: all regions of the same Lab colour as the main border region
    areas=np.bincount(lb.ravel())
    # estimate region colours
    lab=cv2.cvtColor(cv2.GaussianBlur(im,(0,0),2.0),cv2.COLOR_BGR2LAB).astype(np.float32)
    cols=np.array([lab[lb==i].mean(0) for i in range(len(areas))])
    isbg=np.linalg.norm(cols-cols[bgl],axis=1)<22
    lab2=np.where(isbg[lb],-1,lb)
    ink=np.zeros((H,W),np.uint8)
    ch,jc=ink_to_chains(thick(boundary(lab2),3))
    for c in ch:
        if len(c['P'])*2<50: continue
        P=gsmooth(anchor(c,jc),7,c['closed']); draw(ink,P,LW,c['closed'])
    nv=0
    for i in range(len(areas)):
        if isbg[i] or not(5000<areas[i]<150000): continue
        m=(lb==i)
        cnt,_=cv2.findContours(m.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
        if not cnt: continue
        (cx,cy),(w_,h_),_a=cv2.minAreaRect(max(cnt,key=cv2.contourArea))
        if max(w_,h_)/max(1,min(w_,h_))<2.0 or min(w_,h_)<50: continue
        nv+=leaf_veins(ndi.binary_erosion(m,iterations=3),ink,spacing=28)
    # organic cartouche (superellipse, wobbling) clips the whole piece
    yy,xx=np.mgrid[:H,:W]; u=(xx-W/2)/(W/2-30); v=(yy-H/2)/(H/2-30)
    a=np.arctan2(v,u); n=2.6; wob=1+0.045*np.sin(3*a+0.7)+0.03*np.sin(5*a+2)
    f=(np.abs(u)**n+np.abs(v)**n)**(1/n)/wob
    inside=f<=1
    th=np.linspace(0,2*math.pi,400)
    # border polyline from level set
    cont,_=cv2.findContours(inside.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    ink=np.where(inside,ink,0).astype(np.uint8)
    cv2.polylines(ink,[max(cont,key=cv2.contourArea)],True,255,LW)
    return ink,dict(chains=len(ch),veined_strokes=nv,s=time.time()-t0)

def cand_D(im,S):
    t0=time.time(); H,W=S.shape
    lb,_=segment(im,8,700,7)
    ch,jc=ink_to_chains(thick(boundary(lb),3))
    # keep: smoothed chains (sigma ~ 3 mm), tendrils at free ends
    sm=[]
    for c in ch:
        if len(c['P'])*2<45: continue
        P=anchor(c,jc); Q=gsmooth(P,15,c['closed'])
        sm.append((c,Q))
    ink=np.zeros((H,W),np.uint8)
    for c,Q in sm: draw(ink,Q,LW,c['closed'])
    occ=thick(ink>0,1)
    near=ndi.distance_transform_edt(~(ink>0))
    n=0
    order=sorted(range(len(sm)),key=lambda i:-len(sm[i][1]))
    for oi in order:
        c,Q=sm[oi]
        if len(Q)<60: continue
        step=130                         # samples (=260 px) between tendril roots
        for i in range(40,len(Q)-30,step):
            if n>=60: break
            Tp=Q[min(i+6,len(Q)-1)]-Q[i-6]; T=Tp/(np.hypot(*Tp)+1e-9)
            best=None
            for side in (1,-1):
                for off in (35,50):
                    a=math.radians(off)*side
                    T2=np.array([T[0]*math.cos(a)-T[1]*math.sin(a),T[0]*math.sin(a)+T[1]*math.cos(a)])
                    for L in (190,150,110,80):
                        cu=curl(Q[i],T2,-side,L,0.002,0.075)
                        ok=True
                        for p in cu[14:]:
                            xi,yi=int(p[0]),int(p[1])
                            if not(30<=xi<W-30 and 30<=yi<H-30) or near[yi,xi]<9: ok=False;break
                        if ok and (best is None or L>best[0]): best=(L,cu)
                        if ok: break
            if best:
                draw(ink,best[1],LW); n+=1
                near=np.minimum(near,ndi.distance_transform_edt(~(ink>0)))
    return ink,dict(chains=len(ch),tendrils=n,s=time.time()-t0)
