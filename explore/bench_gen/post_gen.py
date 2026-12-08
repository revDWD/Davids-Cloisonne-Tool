import sys; sys.path.insert(0,"/tmp/claude-0/s/847422254891/scratchpad/dct/bench_gen")
from lib import *
import glob
for f in sorted(glob.glob(f"{BG}/gen/*_raw.png")):
    b=os.path.basename(f)[:-8]; n,k=b.split("__")
    if os.path.exists(f"{BG}/ink/{b}.png"): continue
    g=cv2.imread(f,0); g=cv2.GaussianBlur(g,(0,0),0.8)
    line=clean_small(g<115,30)
    save_ink(n,k,to_ink(line,thick=8),0)
    print(b)
