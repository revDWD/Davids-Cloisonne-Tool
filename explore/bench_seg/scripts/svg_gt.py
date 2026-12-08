import sys; sys.path.insert(0,"/tmp/claude-0/s/847422254891/scratchpad/dct/bench_seg/scripts")
from common import *
import cv2
os.makedirs(D+"/masks/svg_gt",exist_ok=True)
for n in ["logo_leaf_monogram","logo_tree_circle","svg_leaf_branch","svg_waves_mountain"]:
    crisp=load_rgb(D+f"/masks/svg_crisp/{n}.png"); ref=load_rgb(T+f"/{n}.png"); h,w=ref.shape[:2]
    crisp=cv2.resize(crisp,(w,h),interpolation=cv2.INTER_NEAREST)
    key=crisp[...,0].astype(np.int64)*65536+crisp[...,1].astype(np.int64)*256+crisp[...,2]
    lab=np.zeros((h,w),np.int32); k=0; minA=0.0015*h*w
    for c in np.unique(key):
        m=(key==c).astype(np.uint8); nn,l,st,_=cv2.connectedComponentsWithStats(m,connectivity=4)
        for i in range(1,nn):
            if st[i,4]>=minA: k+=1; lab[l==i]=k
    # background = region with most border pixels
    bl=np.concatenate([lab[0],lab[-1],lab[:,0],lab[:,-1]]); bl=bl[bl>0]; bgid=np.bincount(bl).argmax()
    subj=(lab!=bgid)
    np.save(D+f"/masks/svg_gt/{n}_labels.npy",lab); cv2.imwrite(D+f"/masks/svg_gt/{n}_subject.png",subj.astype(np.uint8)*255)
    print(n,"regions",k,"unlabelled(thin/AA) frac",round(float((lab==0).mean()),3),"subject frac",round(float(subj.mean()),3))
    vis=np.zeros((h,w,3),np.uint8); rng=np.random.default_rng(0); cols=rng.integers(40,255,(k+1,3)); vis=cols[lab].astype(np.uint8); vis[lab==0]=0
    cv2.imwrite(D+f"/masks/svg_gt/{n}_labels.png",cv2.cvtColor(vis,cv2.COLOR_RGB2BGR))
