import numpy as np, json, sys
from PIL import Image
R='/tmp/claude-0/s/847422254891/scratchpad/dct/phase4/'
IDS="flowers_photo flowers_botanical flowers_flat leaves_photo leaves_botanical leaves_flat trees_photo trees_botanical trees_flat branches_photo branches_botanical branches_flat ink_plum vintage_sunflower".split()
W=260
rows=[]
for i in IDS:
    im=Image.open(R+f'testset/{i}/source.png').convert('RGB'); z=np.load(R+f'scenes/{i}/raw_sam.npz')
    tiles=[im]
    for k in ['whole','boxonly']:
        for j in range(3):
            m=z[k][j]; o=np.array(im).copy(); o[m]=(0.4*o[m]+0.6*np.array([255,0,0])).astype(np.uint8); tiles.append(Image.fromarray(o))
    tiles=[t.resize((W,int(t.height*W/t.width))) for t in tiles]
    h=max(t.height for t in tiles); row=Image.new('RGB',(W*7,h),'white')
    for k,t in enumerate(tiles): row.paste(t,(k*W,0))
    rows.append(row)
    print(i,[round(float(x),2) for x in z['whole_iou']],[round(float(x),2) for x in z['boxonly_iou']],[int(z['whole'][j].sum()) for j in range(3)])
for n,(a,b) in enumerate([(0,5),(5,10),(10,14)]):
    rr=rows[a:b]; H=sum(r.height for r in rr); S=Image.new('RGB',(W*7,H),'white'); y=0
    for r in rr: S.paste(r,(0,y)); y+=r.height
    S.save(f'stage_plants/masks{n}.png')
