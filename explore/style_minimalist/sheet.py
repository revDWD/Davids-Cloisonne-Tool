import json,sys
from PIL import Image,ImageDraw,ImageFont
D='/tmp/claude-0/s/847422254891/scratchpad/dct/'; R=D+'style_minimalist/'
SRC={'fox':'testset/ill_fox_forest.png','heron':'testset/ill_heron_reeds.png','handfox':'testset/hand_fox_ferns.png','waves':'testset/svg_waves_mountain.png'}
LAB={'A':'A silhouette','B':'B tone fields','D':'D geometric shapes','E':'E subject + far line'}
f=ImageFont.load_default(size=18)
for n in SRC:
    tiles=[('source',Image.open(D+SRC[n]).convert('RGB'),'')]
    for c in 'ABDE':
        base=f'{R}out/{n}_{c}/{n}_{c}'
        try: j=json.load(open(base+'.json')); im=Image.open(base+'_preview.png').convert('RGB')
        except Exception as e: tiles.append((LAB[c],Image.new('RGB',(400,400),'white'),'no pattern'));continue
        if 'error' in j: tiles.append((LAB[c],Image.new('RGB',(400,400),'white'),str(j['error'])[:40]));continue
        tiles.append((LAB[c],im,f"{j['cells']} cells, {j['wires']} wires, {j['total_wire_length_mm']:.0f} mm wire, {j['cells_under_3mm2']} <3mm2"))
    S=520; sheet=Image.new('RGB',(S*3,(S+50)*2),'white'); d=ImageDraw.Draw(sheet)
    for i,(t,im,s) in enumerate(tiles):
        im.thumbnail((S-10,S-10)); x=(i%3)*S; y=(i//3)*(S+50)
        sheet.paste(im,(x+5,y+45)); d.text((x+8,y+4),t,fill='black',font=f); d.text((x+8,y+24),s,fill=(60,60,60),font=ImageFont.load_default(size=14))
    sheet.save(f'{R}sheets/{n}.png'); print(n)
