"""usage: make_sheet.py <canon_id> M1,M2,..  -> <id>/stats.json and <id>_sheet.png"""
import sys,json,os
from PIL import Image,ImageDraw,ImageFont
G='/tmp/claude-0/s/847422254891/scratchpad/dct/gallery/'; ID=sys.argv[1]; ks=sys.argv[2].split(','); O=G+'minimalist/'+ID+'/'
info=json.load(open(O+'program_info.json')); st={}; tiles=[('source (canon)',['faces '+json.load(open(G+'canon/'+ID+'/meta.json'))['faces']],Image.open(G+'canon/'+ID+'/source.png').convert('RGB'))]
for k in ks:
    h=json.load(open(f'{O}h_{k}/{k}.json')); w=json.load(open(f'{O}h_{k}/{k}_wires.json')); p=json.load(open(f'{O}{k}_plan.json'))['stats']
    r=dict(name=info[k]['name'],cells=h['cells'],wires=h['wires'],wire_length_m=round(h['total_wire_length_mm']/1000,2),smallest_cell_mm2=h['smallest_cell_mm2'],cells_under_3mm2=h['cells_under_3mm2'],
           free_walls=sum(1 for q in w['walls'] if q['free']),largest_cell_mm2=max(c['area_mm2'] for c in w['cells']),jars=p['palette'],draws=info[k]['draws'],nudge_mm=info[k]['nudge_mm'])
    st[k]=r; im=Image.open(f'{O}{k}_render.png').convert('RGB')
    tiles.append((f"{k}: {r['name']}",[f"{r['wires']} wires, {r['wire_length_m']} m, {r['cells']} cells, {r['jars']} jars",f"smallest cell {r['smallest_cell_mm2']} mm2 ({r['cells_under_3mm2']} < 3), free walls {r['free_walls']}, largest cell {round(r['largest_cell_mm2']/100)} cm2"],im))
json.dump(st,open(O+'stats.json','w'),indent=1)
S=520; cols=3; rows=(len(tiles)+cols-1)//cols; f=ImageFont.load_default(size=15); f2=ImageFont.load_default(size=13)
sh=Image.new('RGB',(cols*S,rows*(S+64)),'white'); d=ImageDraw.Draw(sh)
for i,(t,ls,im) in enumerate(tiles):
    im.thumbnail((S-8,S-8)); x=(i%cols)*S; y=(i//cols)*(S+64); sh.paste(im,(x+4,y+60)); d.text((x+6,y+4),t,fill='black',font=f)
    for j,l in enumerate(ls): d.text((x+6,y+24+j*16),l,fill=(70,70,70),font=f2)
sh.save(G+f'minimalist/{ID}_sheet.png'); print(json.dumps(st,indent=1))
