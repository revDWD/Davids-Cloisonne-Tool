import sys; sys.path.insert(0,"/tmp/claude-0/s/847422254891/scratchpad/dct/bench_gen")
from lib import *
T={"hed":100,"pidi":90,"lineart":45,"lineart_anime":35,"teed":128}
for n in IMGS:
    img=load(n)
    for k,t in T.items():
        a=cv2.imread(f"{BG}/maps/{n}__{k}_raw.png",0); a=cv2.resize(a,(img.shape[1],img.shape[0]))
        b=clean_small(a>t,30)
        save_ink(n,k,to_ink(b,thick=8),0,{"note":"time in learned.log"})
