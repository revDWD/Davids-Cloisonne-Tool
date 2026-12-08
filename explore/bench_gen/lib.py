import cv2, numpy as np, os, json, time
ROOT="/tmp/claude-0/s/847422254891/scratchpad/dct"
BG=ROOT+"/bench_gen"
IMGS=["ill_fox_forest","ill_heron_reeds","ill_owl_branch","hand_fox_ferns","photo_deer_clearing","svg_leaf_branch"]
def load(n, side=512):
    im=cv2.imread(f"{ROOT}/testset/{n}.png"); h,w=im.shape[:2]
    s=side/max(h,w); return cv2.resize(im,(round(w*s),round(h*s)),interpolation=cv2.INTER_AREA) if s!=1 else im
def clean_small(b, minpx):
    n,lab,st,_=cv2.connectedComponentsWithStats(b.astype(np.uint8),8)
    keep=np.zeros(n,bool); keep[1:]=st[1:,4]>=minpx
    return keep[lab]
def to_ink(line, out=2000, thick=10, minfrac=1e-5):
    """line: float prob/bool thin-ish map at any res (1=line). -> uint8 ink PNG array (0 ink on 255)."""
    from skimage.morphology import skeletonize
    f=line.astype(np.float32); h,w=f.shape; s=out/max(h,w)
    up=cv2.resize(f,(round(w*s),round(h*s)),interpolation=cv2.INTER_CUBIC)>0.5
    sk=skeletonize(up)
    k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(thick,thick))
    ink=cv2.dilate(sk.astype(np.uint8),k)
    return np.where(ink>0,0,255).astype(np.uint8)
def boundaries(lab):
    b=np.zeros(lab.shape,bool)
    b[:,:-1]|=lab[:,:-1]!=lab[:,1:]; b[:-1,:]|=lab[:-1,:]!=lab[1:,:]
    return b
def save_ink(name, method, arr, secs, extra=None):
    p=f"{BG}/ink/{name}__{method}.png"; cv2.imwrite(p,arr)
    json.dump({"secs":secs,**(extra or {})},open(f"{BG}/ink/{name}__{method}.time.json","w"))
