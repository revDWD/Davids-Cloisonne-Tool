import sys,time; sys.path.insert(0,"/tmp/claude-0/s/847422254891/scratchpad/dct/bench_seg/scripts")
from common import *; from models import *
img=load_rgb(T+"/ill_fox_forest.png")
for repo,v2 in [("nielsr/slimsam-77-uniform",False),("facebook/sam2.1-hiera-tiny",True)]:
    m=SamFam(repo,v2); print(repo,"load",m.load_s)
    print("embed",m.embed(img)); b=m.box([150,150,400,450]); print("box",b.shape,b.sum(),m.last_dec_s)
    ms,sc=m.point((256,300)); print("pt",ms.shape,sc,m.last_dec_s)
