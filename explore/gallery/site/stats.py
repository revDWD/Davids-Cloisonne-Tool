import json,os
G='/tmp/claude-0/s/847422254891/scratchpad/dct/gallery/'
out={}
for img in ['heron_s7','heron_paint_s5','fox_s6']:
    p=G+f'minimalist/{img}/stats.json'
    if os.path.exists(p):
        for k,v in json.load(open(p)).items():
            out[f'{img}_{k}']=dict(w=v['wires'],m=v['wire_length_m'],c=v['cells'],s=v['smallest_cell_mm2'],f=v['free_walls'],j=v['jars'])
    p=G+f'nouveau/{img}/stats.json'
    if os.path.exists(p):
        for k,v in json.load(open(p)).items():
            h=v['harness']; out[f'{img}_{k}']=dict(w=h['wires'],m=round(h['total_wire_length_mm']/1000,2),c=h['cells'],s=h['smallest_cell_mm2'],f=h['free_walls'],j=v['jars'])
for k,v in json.load(open(G+'japanese/stats.json')).items():
    img,var=k.split('/'); out[f'{img}_{var}']=dict(w=v['wires'],m=v['length_m'],c=v['cells'],s=v['smallest'],f=v['free'],j=v['jars'])
have=set(x[:-4] for x in os.listdir(G+'site/img') if x.endswith('.jpg') and not x.endswith('_wire.jpg') and 'source' not in x)
print('missing stats', have-set(out)); print('missing img', set(out)-have)
for k in out: out[k]['s']=round(out[k]['s'],1)
json.dump({k:out[k] for k in sorted(out) if k in have},open(G+'site/stats.json','w'))
print(json.dumps(out['heron_s7_M1']), json.dumps(out['fox_s6_halo']))
