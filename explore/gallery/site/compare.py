from PIL import Image, ImageDraw, ImageFont
G='/tmp/claude-0/s/847422254891/scratchpad/dct/gallery/site/img/'
rows=[('Source (original test art)',['heron_s7_source']),
 ('Minimalist',['heron_s7_M1','heron_s7_M3','heron_s7_M4']),
 ('Japanese-inspired',['heron_s7_J3a','heron_s7_J3b','heron_s7_J4a']),
 ('Art Nouveau',['heron_s7_halo','heron_s7_poster','heron_s7_vein_leaf'])]
T=420; pad=16; lab=40
try: f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',24)
except: f=ImageFont.load_default()
W=pad+(T+pad)*4; H=pad+(T+lab+pad)*3
im=Image.new('RGB',(W,H),'white'); d=ImageDraw.Draw(im)
# source column spans: put source at left of every row? Put source in column 0, row 0; style rows use columns 1-3
src=Image.open(G+'heron_s7_source.jpg'); src.thumbnail((T,int(T*1.25)))
for r,(name,keys) in enumerate(rows[1:]):
    y=pad+r*(T+lab+pad)
    d.text((pad+T+pad,y+6),name,fill='black',font=f)
    for c,k in enumerate(keys):
        t=Image.open(G+k+'.jpg').resize((T,T)); im.paste(t,(pad+(c+1)*(T+pad),y+lab))
d.text((pad,pad+6),'Source',fill='black',font=f)
im.paste(src,(pad,pad+lab))
im.save('/tmp/claude-0/s/847422254891/scratchpad/dct/gallery/heron_s7_comparison.jpg',quality=88)
print(im.size)
