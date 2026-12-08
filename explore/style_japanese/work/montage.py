import sys
from PIL import Image
n=sys.argv[1]; O="/tmp/claude-0/s/847422254891/scratchpad/dct/style_japanese/out/"
ims=[Image.open(O+f"{n}_{k}.png").convert("L").resize((500,500)) for k in ["J1","J2","J3","J4"]]
m=Image.open(O+n+"_masks.png").convert("RGB").resize((500,500))
c=Image.new("RGB",(2000,1000),"white")
for i,im in enumerate(ims): c.paste(im.convert("RGB"),((i%3)*500,(i//3)*500)) if i<3 else c.paste(im.convert("RGB"),(0,500))
c.paste(m,(500,500)); c.save(O+n+"_mont.png")
