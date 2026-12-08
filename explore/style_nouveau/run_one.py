import sys,json,time
from cands import *
D='/tmp/claude-0/s/847422254891/scratchpad/dct/'
IMG={'ill_iris_fern':dict(f='testset/ill_iris_fern.png',box=(0.15,0.08,0.85,0.97)),
 'ill_owl_branch':dict(f='testset/ill_owl_branch.png',box=(0.2,0.12,0.8,0.8)),
 'hand_oak_leaves':dict(f='testset/hand_oak_leaves.png',box=(0.42,0.52,0.82,0.88),crop=(70,95,1060,1050)),
 'svg_leaf_branch':dict(f='testset/svg_leaf_branch.png',box=(0.36,0.4,0.64,0.64))}
name=sys.argv[1]; which=sys.argv[2] if len(sys.argv)>2 else 'ABCD'
cfg=IMG[name]; im=load(D+cfg['f'],cfg.get('crop'))
t=time.time(); S=subject_mask(im,cfg['box']); ts=time.time()-t
cv2.imwrite(D+f'style_nouveau/ink/{name}_subject.png',(S*255).astype(np.uint8))
cv2.imwrite(D+f'style_nouveau/ink/{name}_src.png',im)
info={'subject_s':round(ts,1)}
for k in which:
    fn=globals()['cand_'+k]
    ink,meta=fn(im,S); meta['s']=round(meta['s'],1)
    cv2.imwrite(D+f'style_nouveau/ink/{name}_{k}.png',255-ink)
    info[k]=meta; print(name,k,meta,flush=True)
json.dump(info,open(D+f'style_nouveau/ink/{name}_gen.json','w'))
