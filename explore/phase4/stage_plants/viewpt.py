import numpy as np, json
from PIL import Image
R='/tmp/claude-0/s/847422254891/scratchpad/dct/phase4/'
IDS="flowers_photo flowers_botanical flowers_flat branches_botanical branches_flat vintage_sunflower".split()
W=200
rows=[]
for i in IDS:
    im=Image.open(R+f'testset/{i}/source.png').convert('RGB'); z=np.load(R+f'scenes/{i}/raw_sam.npz'); mk=json.load(open(R+f'testset/{i}/maker.json'))
    tiles=[]
    for c in mk['clicks']:
        if not c['name'].startswith(('flower','fruit')): continue
        x,y=c['xy']; r=int(0.2*max(im.size)); box=(max(x-r,0),max(y-r,0),min(x+r,im.width),min(y+r,im.height))
        for j in range(3):
            m=z['pt_'+c['name']][j]; o=np.array(im).copy(); o[m]=(0.4*o[m]+0.6*np.array([255,0,0])).astype(np.uint8)
            t=Image.fromarray(o).crop(box).resize((W,W)); tiles.append(t)
    rows.append(tiles)
for n,i in enumerate(IDS):
    t=rows[n][:30]; S=Image.new('RGB',(W*9,W*((len(t)+8)//9)),'white')
    for k,x in enumerate(t): S.paste(x,((k%9)*W,(k//9)*W))
    S.save(f'stage_plants/pt_{i}.png')
