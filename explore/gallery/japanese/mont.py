import sys
from PIL import Image
d=sys.argv[1]; vs=sys.argv[2].split(",")
c=Image.new("RGB",(600*len(vs),600),"white")
for i,v in enumerate(vs): c.paste(Image.open(f"{d}/{v}_ink.png").convert("RGB").resize((600,600)),(i*600,0))
c.save(d+"/mont.png")
