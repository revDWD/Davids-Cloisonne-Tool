"""stage 1: SAM masks per picture: whole (box + all clicks) and per-click masks. cached in ../scenes/<id>/raw_*.npz"""
import sys, os, json, time, numpy as np
sys.path.insert(0, '/tmp/claude-0/s/847422254891/scratchpad/dct/phase3/p1_scene')
import models as M
from PIL import Image
R = '/tmp/claude-0/s/847422254891/scratchpad/dct/phase4/'
IDS = "flowers_photo flowers_botanical flowers_flat leaves_photo leaves_botanical leaves_flat trees_photo trees_botanical trees_flat branches_photo branches_botanical branches_flat ink_plum vintage_sunflower".split()
if len(sys.argv) > 1: IDS = sys.argv[1:]
for i in IDS:
    t0 = time.time()
    im = Image.open(R + f'testset/{i}/source.png').convert('RGB'); mk = json.load(open(R + f'testset/{i}/maker.json'))
    os.makedirs(R + f'scenes/{i}', exist_ok=True)
    E = M.sam_embed(im)
    pts = [c['xy'] for c in mk['clicks']]
    W, sc = M.sam_mask(E, box=mk['box'], pos=pts)
    out = dict(whole=W, whole_iou=sc)
    # box only
    B, sb = M.sam_mask(E, box=mk['box']); out['boxonly'] = B; out['boxonly_iou'] = sb
    for c in mk['clicks']:
        m_, s_ = M.sam_mask(E, pos=[c['xy']]); out['pt_' + c['name']] = m_; out['pt_' + c['name'] + '_iou'] = s_
    np.savez_compressed(R + f'scenes/{i}/raw_sam.npz', **out)
    print(i, round(time.time() - t0, 1), [round(float(x), 2) for x in sc], flush=True)
