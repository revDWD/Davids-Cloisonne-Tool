"""compare.png: sources, phase 3 hand-tuned plates and the automatic plates, side by side."""
import sys, os
from PIL import Image, ImageDraw
D = '/tmp/claude-0/s/847422254891/scratchpad/dct'
HERE = os.path.dirname(os.path.abspath(__file__))
ids = sys.argv[1:] or ['leopard', 'squirrel', 'heron', 'fox']
T = 480
sheet = Image.new('RGB', (T * len(ids), T * 3 + 60), (245, 240, 230)); dr = ImageDraw.Draw(sheet)
for i, id_ in enumerate(ids):
    src = Image.open(f'{D}/phase3/scenes/{id_}/source.png').convert('RGB'); s = min(T / src.width, T / src.height)
    src = src.resize((int(src.width * s), int(src.height * s)))
    sheet.paste(src, (i * T + (T - src.width) // 2, 20 + (T - src.height) // 2)); dr.text((i * T + 6, 4), f'{id_}: source', fill=(40, 30, 30))
    a = Image.open(f'{D}/phase3/style_nouveau/out/{id_}/plate_render.png').convert('RGB').resize((T, T)); sheet.paste(a, (i * T, T + 40))
    dr.text((i * T + 6, T + 24), f'{id_}: phase 3 hand-tuned', fill=(40, 30, 30))
    b = Image.open(f'{HERE}/val/{id_}/plate_render.png').convert('RGB').resize((T, T)); sheet.paste(b, (i * T, 2 * T + 60))
    dr.text((i * T + 6, 2 * T + 44), f'{id_}: automatic', fill=(40, 30, 30))
sheet.save(HERE + '/compare.png')
