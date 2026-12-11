import json, os, sys
import numpy as np
from PIL import Image, ImageDraw
BASE = '/tmp/claude-0/s/847422254891/scratchpad/dct/phase3'
HERE = BASE + '/style_nouveau'
HT = {
 'leopard': ['frame: arch (round-top) chosen by hand-coded rule table (horizontal subject in a square panel; arch from the leopard worked example)',
             'halo centre (150,138) r90 and subject scale (172 mm wide, centre 150,142) fixed by hand; branch waypoints and spiral centre (236,205) placed by hand relative to the belly line',
             'far eye dropped by a coordinate rule (it sits on the outline); rosette exclusion circle round the head; rosette rows = iso-distance rows at 7.5/18.5/29.5/40.5/51.5 mm',
             'antelope silhouette outline drawn by hand (32 points), five copies, all facing left; frieze y 233-268',
             'left sprig waypoints by hand (fills the empty lower-left field)'],
 'squirrel': ['frame: arch of branch (brown band) by rule; halo centre (150,150) r74 and subject scale (156 mm, centre 150,157) by hand',
              'tail = part of the silhouette above the line through the drawing\'s first "cut" curve (geometric rule, constants by hand); fur band depths 10.5/19/27.5 mm',
              'chest cell closed by hand-chosen polygon points below the chest curve; body fur ring limited to x > 122 mm to keep the head clean',
              'log waypoints and moss scallop amplitude by hand; palette hex values chosen by hand to keep the halo 25+ L* from the copper'],
 'heron': ['frame: arch; halo centre (150,154) r86, crown of 11 petals over the upper half only, by hand',
           'subject height 168 mm; wing boundary line (139,111)->(155,121), beak box (x<123, y<94), leg rule (y>188 and half-thickness < 6.5 mm) all hand constants read from the drawing',
           'feather lattice axis (0.30, 0.954), cell 13 x 7.2 mm, staggered rows: by hand',
           'reed clump angles/lengths, cattail positions, lotus positions by hand; water line y 243'],
 'fox': ['frame: oval 120 x 128 by hand (compact subject); head halo r38 centred 2 mm below/right of the eye click; subject centred (133,152) by hand',
         'legs = silhouette below y 180 and right of x 142; tail tip = disc at (80,223) r17; fur bands limited to thick parts (half-thickness > 13 mm) and x < 172',
         'vine waypoints and spiral centre (92,66) placed by hand to fill the empty field behind the fox',
         'grass blade row y 266, 16 blades, lengths by a sine rule'],
}
rows = []
for id_ in ['leopard', 'squirrel', 'heron', 'fox']:
    for var in ['', 'b']:
        d = f'{HERE}/out/{id_}' + ('/' + var if var else '')
        if not os.path.exists(d + '/h/plate.json'):
            continue
        st = json.load(open(d + '/h/plate.json'))
        wj = json.load(open(d + '/h/plate_wires.json'))
        dec = json.load(open(d + '/decisions.json'))
        lens = [w['length_mm'] for w in wj['wires']]
        areas = [c['area_mm2'] for c in wj['cells']]
        out = dict(id=id_, variant=var or 'a (primary)', style='art nouveau', panel_mm=[300, 300],
                   harness=dict(cells=st['cells'], wires=st['wires'], wire_metres=round(st['total_wire_length_mm'] / 1000, 2),
                                smallest_cell_mm2=st['smallest_cell_mm2'], median_cell_mm2=st['median_cell_mm2'], cells_under_3mm2=st['cells_under_3mm2'],
                                short_wires_under_8mm=int(sum(l < 8 for l in lens)), short_wires_under_4mm=int(sum(l < 4 for l in lens)),
                                largest_cell_mm2=round(max(areas), 0), largest_cell_frac_of_panel=round(max(areas) / 90000, 3), harness_level_mm=1.5),
                   decisions=dict(inventions=dec['inventions'], kept=dec['kept'], dropped=dec['dropped'], rosettes=dec.get('rosettes'), spots=dec.get('spots')),
                   colours_used=dec['colours_used'], n_colours=len(dec['colours_used']),
                   hand_tuning=HT[id_] + (['variant b: subject 192 mm wide, halo r98 (larger subject, 12-segment ring)'] if var else []),
                   notes=['all numbers measured in software (shared harness, level 1.5 mm); nothing bench tested',
                          'wires counted by the harness include chain pieces split at junctions'])
        json.dump(out, open(d + '/plate.json', 'w'), indent=1)
        rows.append((id_, var, out['harness']))
        print(id_, var, out['harness'], out['n_colours'])
# sheet
ids = ['leopard', 'squirrel', 'heron', 'fox']
T = 520
sheet = Image.new('RGB', (T * 4, T * 2 + 40), (245, 240, 230))
dr = ImageDraw.Draw(sheet)
for i, id_ in enumerate(ids):
    src = Image.open(f'{BASE}/scenes/{id_}/source.png').convert('RGB')
    s = min(T / src.width, T / src.height)
    src = src.resize((int(src.width * s), int(src.height * s)))
    sheet.paste(src, (i * T + (T - src.width) // 2, 30 + (T - src.height) // 2))
    r = Image.open(f'{HERE}/out/{id_}/plate_render.png').convert('RGB').resize((T, T))
    sheet.paste(r, (i * T, T + 40))
    dr.text((i * T + 6, 8), f'{id_}: source', fill=(40, 30, 30))
    dr.text((i * T + 6, T + 24), f'{id_}: Art Nouveau', fill=(40, 30, 30))
os.makedirs(HERE + '/out', exist_ok=True)
sheet.save(HERE + '/out/sheet.png')
