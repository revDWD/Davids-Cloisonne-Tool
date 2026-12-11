import sys,os
sys.argv=['x']; exec(open('seg.py').read().split("if __name__")[0])
for i in ['ink_heron','woodcut_heron','vintage_goshawk','vintage_cardinal','eagle_flat','illus_songbird_midcentury','hawk_vintage','heron_vintage','owl_photo']:
    d=f'{ROOT}/testset/{i}'; mk=json.load(open(d+'/maker.json')); im=Image.open(d+'/source.png').convert('RGB')
    pos=[c['xy'] for c in mk['clicks'] if not c['name'].startswith(NOT_BIRD)]; box=mk['box']
    E=models.sam_embed(im); ms,sc=models.sam_mask(E,box=box,pos=pos); bx=(box[2]-box[0])*(box[3]-box[1])
    print(i,[(round(float(s),2),round(m.sum()/bx,2),sum(m[int(p[1]),int(p[0])] for p in pos),len(pos)) for m,s in zip(ms,sc)])
    ms2,sc2=models.sam_mask(E,box=box); print('  boxonly',[(round(float(s),2),round(m.sum()/bx,2),sum(m[int(p[1]),int(p[0])] for p in pos)) for m,s in zip(ms2,sc2)])
