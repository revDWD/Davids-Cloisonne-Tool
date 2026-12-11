import sys; sys.argv=[sys.argv[0]]+sys.argv[1:]
exec(open('birds.py').read().split("if __name__")[0])
i=sys.argv[1]; st=sys.argv[2]; x0,y0,x1,y1=map(int,sys.argv[3:7])
r=design(i); img=r['img'].copy()
for c in r['res'][st]:
    P=samp(c['bz'],14).astype(np.int32).reshape(-1,1,2)
    cv2.polylines(img,[P],c['closed'],(255,0,0) if c['kind']!='silhouette' else (0,255,0),1,cv2.LINE_AA)
    if not c['closed']:
        for q in (c['bz'][0][0],c['bz'][-1][3]): cv2.circle(img,(int(q[0]),int(q[1])),3,(255,255,0),-1)
cr=img[y0:y1,x0:x1]; s=900/cr.shape[1]
cv2.imwrite('dbg.png',cv2.cvtColor(cv2.resize(cr,None,fx=s,fy=s),cv2.COLOR_RGB2BGR))
print([c['kind'] for c in r['res'][st]])
