import sys, json
from PIL import Image, ImageDraw
R='/tmp/claude-0/s/847422254891/scratchpad/dct/phase4/'
IDS="flowers_photo flowers_botanical flowers_flat leaves_photo leaves_botanical leaves_flat trees_photo trees_botanical trees_flat branches_photo branches_botanical branches_flat ink_plum vintage_sunflower".split()
ids=[a for a in sys.argv[2:]] or IDS; out=sys.argv[1]; H=300
tiles=[]
for i in ids:
    row=[Image.open(R+f'testset/{i}/source.png').convert('RGB')]
    for s in ['minimalist','japanese','nouveau']:
        try: row.append(Image.open(R+f'subjects/{i}/{s}.png').convert('RGB'))
        except Exception: row.append(Image.new('RGB',(100,100),'white'))
    row=[r.resize((max(int(r.width*H/r.height),1),H)) for r in row]
    W=sum(r.width for r in row)+10*3; t=Image.new('RGB',(W,H+22),'white'); x=0
    for r in row: t.paste(r,(x,22)); x+=r.width+10
    ImageDraw.Draw(t).text((4,4),i,fill=(200,0,0)); tiles.append(t)
Wm=max(t.width for t in tiles); S=Image.new('RGB',(Wm,sum(t.height for t in tiles)),'white'); y=0
for t in tiles: S.paste(t,(0,y)); y+=t.height
S.save(out)
