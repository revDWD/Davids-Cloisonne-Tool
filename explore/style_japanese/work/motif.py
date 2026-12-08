import sys; sys.path.insert(0,"/tmp/claude-0/s/847422254891/scratchpad/dct/style_japanese/work")
from gen import *
m=np.zeros((S,S),bool); m[800:800+394,700:700+656]=True
for R in (5,7,10,14):
    for rg in (1,2,3):
        ink,n=scallops(m,R,rg); ink=ink.copy(); ink[:,:]&=1; sav(ink,f"motif_R{R}_r{rg}")
