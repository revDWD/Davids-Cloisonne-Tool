import sys,json
from PIL import Image,ImageDraw,ImageFont
c=sys.argv[1]; T=520; f=ImageFont.load_default(size=15)
st=json.load(open(f'{c}/stats.json')); src=Image.open(f'../canon/{c}/source.png').convert('RGB')
tiles=[(src,f'source ({c}, canon layers shared by all styles)')]
for k,v in st.items():
    h=v['harness']; tiles.append((Image.open(f'{c}/{k}/render_render.png').convert('RGB'),
      f"{k}: {h['wires']} wires, {h['total_wire_length_mm']/1000:.1f} m, min cell {h['smallest_cell_mm2']} mm2, <3mm2: {h['cells_under_3mm2']}, free {h['free_walls']}, jars {v.get('jars')}"))
sh=Image.new('RGB',(3*T,2*(T+22)),'white'); d=ImageDraw.Draw(sh)
for i,(im,cap) in enumerate(tiles):
    im=im.copy(); im.thumbnail((T-4,T-4)); x=(i%3)*T; y=(i//3)*(T+22); sh.paste(im,(x+2,y+22)); d.text((x+4,3+y),cap,fill='black',font=f)
sh.save(f'{c}_sheet.png')
