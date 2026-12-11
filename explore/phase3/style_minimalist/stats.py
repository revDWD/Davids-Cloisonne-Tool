import sys, json
N = sys.argv[1]; O = f'/tmp/claude-0/s/847422254891/scratchpad/dct/phase3/style_minimalist/out/{N}'
h = json.load(open(f'{O}/h/plate.json')); w = json.load(open(f'{O}/h/plate_wires.json'))
L = [x['length_mm'] for x in w['wires']]
cells = [c['area_mm2'] for c in w['cells']]
dec = json.load(open(f'{O}/decisions.json'))
st = dict(cells=len(cells), wires=len(L), wire_metres=round(sum(L) / 1000, 2), short_wires_under_15mm=sum(1 for x in L if x < 15),
          median_wire_mm=round(sorted(L)[len(L) // 2], 1), smallest_cell_mm2=round(min(cells), 1), cells_under_20mm2=sum(1 for c in cells if c < 20),
          largest_cell_frac=round(max(cells) / 90000, 3), warnings=h.get('ingest_warnings'))
json.dump(dict(stats=st, decisions=dec), open(f'{O}/plate.json', 'w'), indent=1)
print(N, st)
