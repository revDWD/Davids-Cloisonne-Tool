"""build ink masks (subject outline + threshold ink inside subject, background collapsed) and run harness. usage: pipeline.py id mask_tag:path ..."""
import sys,subprocess,json; sys.path.insert(0,"/tmp/claude-0/s/847422254891/scratchpad/dct/bench_seg/scripts")
from common import *
H="/tmp/claude-0/s/847422254891/scratchpad/dct/harness"
def ink_from(img_path,mask,stroke=12):
    # baseline threshold ink at 2000 px (same as the app: gray, blur, Otsu on the upsampled image)
    img=cv2.imread(img_path); g=cv2.cvtColor(cv2.resize(img,(2000,2000),interpolation=cv2.INTER_CUBIC),cv2.COLOR_BGR2GRAY); g=cv2.GaussianBlur(g,(0,0),2)
    _,b=cv2.threshold(g,0,255,cv2.THRESH_BINARY_INV+cv2.THRESH_OTSU); ink0=b>0
    m=cv2.resize(mask.astype(np.uint8)*255,(2000,2000),interpolation=cv2.INTER_CUBIC)>127
    k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(stroke,stroke)); edge=cv2.dilate(m.astype(np.uint8),k)-cv2.erode(m.astype(np.uint8),k)
    inner=ink0&cv2.erode(m.astype(np.uint8),k).astype(bool)
    return (edge>0)|inner, ink0
if __name__=="__main__":
    name=sys.argv[1]; ip=D+f"/comp/img/{name}.png"; os.makedirs(D+"/out/pipe",exist_ok=True)
    for spec in sys.argv[2:]:
        tag,mp=spec.split(":"); mask=cv2.imread(mp,0)>127
        ink,ink0=ink_from(ip,mask)
        cv2.imwrite(D+f"/out/pipe/{name}__{tag}_ink.png",np.where(ink,0,255).astype(np.uint8))
        if tag==sys.argv[2].split(":")[0]: cv2.imwrite(D+f"/out/pipe/{name}__baseline_ink.png",np.where(ink0,0,255).astype(np.uint8))
    tags=["baseline"]+[s.split(":")[0] for s in sys.argv[2:]]
    for t in tags:
        subprocess.run(["npx","tsx","run.mjs","--ink",D+f"/out/pipe/{name}__{t}_ink.png","--size","305","--out",D+"/out/pipe/h","--name",f"{name}__{t}"],cwd=H,capture_output=True)
