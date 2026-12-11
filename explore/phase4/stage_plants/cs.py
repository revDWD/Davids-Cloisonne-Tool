import sys,json
from PIL import Image,ImageDraw
ids="flowers_photo flowers_botanical flowers_flat leaves_photo leaves_botanical leaves_flat trees_photo trees_botanical trees_flat branches_photo branches_botanical branches_flat ink_plum vintage_sunflower".split()
W=330
ims=[]
for i in ids:
    im=Image.open(f'testset/{i}/source.png').convert('RGB'); m=json.load(open(f'testset/{i}/maker.json'))
    d=ImageDraw.Draw(im); s=im.width/W
    if m['box']: d.rectangle(m['box'],outline='red',width=int(3*s))
    for c in m['clicks']:
        x,y=c['xy'];r=6*s; d.ellipse([x-r,y-r,x+r,y+r],outline='blue',width=int(3*s))
    ims.append(im.resize((W,int(im.height*W/im.width))))
sh=Image.new('RGB',(W*5,420*3),'white')
for k,im in enumerate(ims): sh.paste(im,((k%5)*W,(k//5)*420))
sh.save('stage_plants/src.png')
