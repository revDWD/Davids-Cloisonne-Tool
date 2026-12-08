import json, sys
from PIL import Image, ImageDraw, ImageFont
G='/tmp/claude-0/s/847422254891/scratchpad/dct/gallery/'
items = {}
def add(key, render, wire=None):
    items[key]=(G+render, G+wire if wire else None)
for img in ['heron_s7','heron_paint_s5','fox_s6']:
    for v in ['M1','M2','M3','M4']:
        p=f'minimalist/{img}/{v}_render.png'
        import os
        if os.path.exists(G+p): add(f'{img}_{v}', p, f'minimalist/{img}/{v}_wire.png')
    for v in ['J3a','J3b','J4a','J2w']:
        p=f'japanese/{img}/{v}_render.png'
        if os.path.exists(G+p): add(f'{img}_{v}', p, f'japanese/{img}/{v}_wire.png')
    for v in ['halo','poster','organic_frame','vein_leaf']:
        p=f'nouveau/{img}/{v}/render_render.png'
        if os.path.exists(G+p): add(f'{img}_{v}', p, f'nouveau/{img}/{v}/render_wire.png')
    s=Image.open(G+f'canon/{img}/source.png').convert('RGB'); s.thumbnail((720,720)); s.save(G+f'site/img/{img}_source.jpg',quality=86)
for k,(r,w) in items.items():
    im=Image.open(r).convert('RGB').resize((720,720),Image.LANCZOS); im.save(G+f'site/img/{k}.jpg',quality=86)
    if w:
        im=Image.open(w).convert('RGB').resize((720,720),Image.LANCZOS); im.save(G+f'site/img/{k}_wire.jpg',quality=84)
print(len(items)); print(sorted(items))
