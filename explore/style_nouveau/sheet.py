import sys,json
from PIL import Image,ImageDraw,ImageFont
D='/tmp/claude-0/s/847422254891/scratchpad/dct/style_nouveau/'
name=sys.argv[1]; T=520
names={'A':'A Leaded window','B':'B Poster','C':'C Jewel','D':'D Whiplash'}
f=ImageFont.load_default(size=15)
tiles=[]
src=Image.open(D+f'ink/{name}_src.png').convert('RGB'); tiles.append((src,'source (original test image)'))
for k in 'ABCD':
    try:
        j=json.load(open(D+f'out/{name}_{k}/{name}_{k}.json')); im=Image.open(D+f'out/{name}_{k}/{name}_{k}_preview.png').convert('RGB')
        cap=f"{names[k]}: {j.get('cells')} cells, {j.get('wires')} wires, {j.get('total_wire_length_mm',0)/1000:.1f} m wire"
    except Exception as e: im=Image.new('RGB',(T,T),'white'); cap=names[k]+': failed'
    tiles.append((im,cap))
sh=Image.new('RGB',(3*T,2*(T+24)),'white'); d=ImageDraw.Draw(sh)
for i,(im,cap) in enumerate(tiles):
    im=im.copy(); im.thumbnail((T-4,T-4)); x=(i%3)*T; y=(i//3)*(T+24)
    sh.paste(im,(x+2,y+24)); d.text((x+4,y+3),cap,fill='black',font=f)
sh.save(D+f'sheets/{name}.png')
