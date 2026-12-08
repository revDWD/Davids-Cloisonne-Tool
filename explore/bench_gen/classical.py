import sys; sys.path.insert(0,"/tmp/claude-0/s/847422254891/scratchpad/dct/bench_gen")
from lib import *
import cv2, numpy as np, time
from skimage.segmentation import slic, felzenszwalb
from skimage import graph, color
cv2.setNumThreads(2)
def merge_small(lab, minpx):
    lab=lab.copy()
    for _ in range(3):
        for l in np.unique(lab):
            m=(lab==l).astype(np.uint8)
            n,cc,st,_=cv2.connectedComponentsWithStats(m,4)
            for i in range(1,n):
                if st[i,4]<minpx:
                    comp=(cc==i); ring=cv2.dilate(comp.astype(np.uint8),np.ones((3,3),np.uint8),iterations=2)>0
                    ring&=~comp; v=lab[ring]; v=v[v!=l]
                    if v.size: lab[comp]=np.bincount(v).argmax()
    return lab
def kmeans_lab(img,k,smooth=True):
    if smooth: img=cv2.bilateralFilter(img,9,40,9); img=cv2.bilateralFilter(img,9,40,9)
    lab=cv2.cvtColor(img,cv2.COLOR_BGR2LAB).reshape(-1,3).astype(np.float32)
    cv2.setRNGSeed(1)
    _,l,_=cv2.kmeans(lab,k,None,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_MAX_ITER,30,0.5),2,cv2.KMEANS_PP_CENTERS)
    l=l.reshape(img.shape[:2]).astype(np.uint8)
    l=cv2.medianBlur(l,5)
    return merge_small(l,120)
def gray(img): return cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)
def m_adapt(img):
    g=cv2.GaussianBlur(gray(img),(0,0),1.2)
    b=cv2.adaptiveThreshold(g,255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY_INV,25,8)>0
    return clean_small(b,25)
def m_canny(img):
    g=cv2.bilateralFilter(gray(img),7,50,7); e=cv2.Canny(g,40,110)
    e=cv2.morphologyEx(e,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))>0
    return clean_small(e,30)
def m_km(k): return lambda img: boundaries(kmeans_lab(img,k))
def m_slic(img):
    rgb=cv2.cvtColor(img,cv2.COLOR_BGR2RGB)
    sp=slic(rgb,n_segments=600,compactness=12,start_label=0)
    rag=graph.rag_mean_color(rgb,sp)
    lab=graph.cut_threshold(sp,rag,22)
    return boundaries(merge_small(lab.astype(np.int32).astype(np.uint16) if lab.max()<65535 else lab,120).astype(np.int32))
def m_felz(img):
    rgb=cv2.cvtColor(cv2.GaussianBlur(img,(0,0),1.0),cv2.COLOR_BGR2RGB)
    lab=felzenszwalb(rgb,scale=250,sigma=0.8,min_size=150)
    return boundaries(lab)
def m_ms(img):
    s=cv2.pyrMeanShiftFiltering(img,12,28); return boundaries(kmeans_lab(s,8,smooth=False))
M={"adapt":m_adapt,"canny":m_canny,"km4":m_km(4),"km8":m_km(8),"km12":m_km(12),"slic":m_slic,"felz":m_felz,"ms8":m_ms}
if __name__=="__main__":
    for n in IMGS:
        img=load(n)
        for k,f in M.items():
            t=time.time()
            if k=="slic":
                try: line=f(img)
                except Exception as e: print("slic fail",e); continue
            else: line=f(img)
            ink=to_ink(line,thick=8 if k in("adapt","canny") else 10)
            save_ink(n,k,ink,time.time()-t); print(n,k,round(time.time()-t,2),flush=True)
