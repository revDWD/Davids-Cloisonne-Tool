"""usage: sheet.py <out_dir> -> <out_dir>/sheet.png : source + each variant's harness preview, labelled with counts"""
import sys,json,os,cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
o=sys.argv[1]; s=json.load(open(o+'/summary.json')); S=380
tiles=[]
for k,r in s.items():
    if 'skipped' in r: continue
    p=f'{o}/{k}_harness/{k}_preview.png'; im=Image.open(p).convert('RGB') if os.path.exists(p) else Image.open(f'{o}/{k}.png').convert('RGB')
    tiles.append((f"{k}: {r['desc']}",f"{r.get('cells')} cells, {r.get('wires')} wires, {r.get('total_wire_length_mm')} mm, small {r.get('smallest_cell_mm2')} mm2, large {r['largest_cell_mm2']} mm2",im))
cols=3; rows=(len(tiles)+cols-1)//cols; f=ImageFont.load_default(size=13)
sh=Image.new('RGB',(cols*S,rows*(S+36)),'white'); d=ImageDraw.Draw(sh)
for i,(a,b,im) in enumerate(tiles):
    im.thumbnail((S-6,S-6)); x=(i%cols)*S; y=(i//cols)*(S+36); sh.paste(im,(x+3,y+36)); d.text((x+4,y+2),a,fill='black',font=f); d.text((x+4,y+18),b,fill=(70,70,70),font=f)
sh.save(o+'/sheet.png')
