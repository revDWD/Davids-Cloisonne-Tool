import sys,json,cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
n=sys.argv[1]; T=500; f=ImageFont.load_default(size=15)
st=json.load(open(f'out/{n}/stats.json')); tiles=[(Image.open(f'canon/{n}/source.png').convert('RGB'),'source')]
for k,v in st.items():
    h=v['harness']; tiles.append((Image.open(f'out/{n}/{k}/pattern_preview.png').convert('RGB'),f"{k}: {h['wires']} wires, {h['total_wire_length_mm']/1000:.1f} m, min cell {h['smallest_cell_mm2']} mm2, <3mm2: {h['cells_under_3mm2']}"))
sh=Image.new('RGB',(5*T,T+24),'white'); d=ImageDraw.Draw(sh)
for i,(im,c) in enumerate(tiles):
    im.thumbnail((T-4,T-4)); sh.paste(im,(i*T+2,24)); d.text((i*T+4,3),c,fill='black',font=f)
sh.save(f'out/{n}/sheet.png')
