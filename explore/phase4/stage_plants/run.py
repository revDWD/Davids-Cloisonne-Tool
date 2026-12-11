"""driver: python -I run.py [ids]  -> scenes/<id>, subjects/<id>"""
import sys; sys.path.insert(0, "/tmp/claude-0/s/847422254891/scratchpad/dct/phase4/stage_plants")
import sys, time, traceback
from pl2 import *

def render_preview(curves, box, W=700):
    x0, y0, x1, y1 = box; sc = W / (x1 - x0); out = np.full((int((y1 - y0) * sc), W, 3), (246, 243, 236), np.uint8)
    polys = [((samp(c['bz'], 18) - [x0, y0]) * sc).astype(np.int32).reshape(-1, 1, 2) for c in curves]
    for c, P in zip(curves, polys):
        if c.get('fill') and c['closed']: cv2.fillPoly(out, [P], FILL_RGB[c['fill']][::-1], cv2.LINE_AA)
    wire = max(int(round(0.0035 * max(x1 - x0, y1 - y0) * sc)), 2)
    for c, P in zip(curves, polys): cv2.polylines(out, [P], c['closed'], (40, 110, 170), wire if c['kind'] in ('crown', 'leaf', 'petal', 'branch', 'trunk', 'stem') else max(wire - 1, 1), cv2.LINE_AA)
    return out

def write_svg2(path, curves, box, stroke):
    x0, y0, x1, y1 = box
    fills = {k: '#%02x%02x%02x' % v for k, v in FILL_RGB.items()}
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0:.0f} {y0:.0f} {x1-x0:.0f} {y1-y0:.0f}" width="{x1-x0:.0f}" height="{y1-y0:.0f}"><rect x="{x0:.0f}" y="{y0:.0f}" width="{x1-x0:.0f}" height="{y1-y0:.0f}" fill="#f6f3ec"/><g stroke="#2a6ea8" stroke-linecap="round" stroke-linejoin="round" stroke-width="{stroke:.1f}">']
    for c in curves:
        f = fills.get(c.get('fill'), 'none')
        s.append(f'<path data-kind="{c["kind"]}" fill="{f}" fill-opacity="{0.85 if f != "none" else 0}" d="{dl.bez_to_path(c["bz"], c["closed"])}"/>')
    s.append('</g></svg>'); open(path, 'w').write("\n".join(s))

def run(i, rows):
    t0 = time.time(); c = load(i); os.makedirs(R + f'subjects/{i}', exist_ok=True); os.makedirs(R + f'scenes/{i}', exist_ok=True)
    c.P = plant_mask(c)
    ys, xs = np.nonzero(c.P)
    c.mm0 = 180.0 / max(xs.max() - xs.min(), ys.max() - ys.min(), 1)
    nflower = sum(1 for k, v in c.click_list if k.startswith('flower'))
    c.heads = []; c.fruits = []
    if c.fam in ('flower', 'branch'):
        mf = (0.4 if nflower <= 1 else 0.2) if nflower <= 2 else (0.08 if c.fam == 'flower' else 0.03)
        if c.fam == 'branch' and c.ent['attributes']['background'] == 'busy': mf = 0.03
        c.heads = find_heads(c, mf)
        for name, xy in c.click_list:
            if name.startswith('fruit'):
                cm = pick_point_mask(c, name, 0.03)
                if cm is not None:
                    h = measure_head(c, cm['mask'], xy); h['name'] = name; c.fruits.append(h)
        c.rec['heads_found'] = [dict(name=h['name'], R=round(h['R'], 1), peaks=h['peaks'], elong=round(h['elong'], 2)) for h in c.heads]
    Image.fromarray(c.P * 255).save(R + f'scenes/{i}/subject.png')
    builders = dict(flower=build_flower, leaf=build_leaf, tree=build_tree, branch=build_branch)
    res = {}; stats = {}; err = None
    for st in STY:
        try:
            cv_, info = builders[c.fam](c, st)
        except Exception as e:
            traceback.print_exc(); cv_, info = [], {}; err = f'{st}: {type(e).__name__}: {e}'
        cv_ = [x for x in cv_ if x is not None]
        res[st] = cv_; stats[st] = dict(info=info, curves=len(cv_), beziers=sum(len(x['bz']) for x in cv_), kinds={})
        for x in cv_: stats[st]['kinds'][x['kind']] = stats[st]['kinds'].get(x['kind'], 0) + 1
    allpts = np.vstack([samp(x['bz'], 6) for st in res for x in res[st]]) if any(res.values()) else np.array([[0, 0], [10, 10]])
    mm = 180.0 / max(np.ptp(allpts[:, 0]), np.ptp(allpts[:, 1]), 1)
    p = 0.04 * max(np.ptp(allpts[:, 0]), np.ptp(allpts[:, 1]))
    box = (allpts[:, 0].min() - p, allpts[:, 1].min() - p, allpts[:, 0].max() + p, allpts[:, 1].max() + p)
    for st, cv_ in res.items():
        js = [dict(kind=x['kind'], closed=bool(x['closed']), fill=x.get('fill'), beziers=[np.round(b, 2).tolist() for b in x['bz']]) for x in cv_]
        json.dump(dict(subject=c.ent['label'], style=st, kind='plant', family=c.fam, units='source pixels', mm_per_px=round(mm, 4), curves=js), open(R + f'subjects/{i}/{st}.json', 'w'))
        write_svg2(R + f'subjects/{i}/{st}.svg', cv_, box, 0.0035 * max(box[2] - box[0], box[3] - box[1]))
        cv2.imwrite(R + f'subjects/{i}/{st}.png', render_preview(cv_, box))
    meta = dict(id=i, kind='plant', family=c.fam, label=c.ent['label'], maker_inputs_used=dict(box=c.mk['box'], clicks=[k for k, v in c.click_list], label=c.mk['label']),
                segmentation=c.rec['rules'], segmentation_area_frac_of_box=round(area(c.P) / max(1, (c.box[2] - c.box[0]) * (c.box[3] - c.box[1])), 3),
                dropped=c.rec['dropped'], notes=c.rec['notes'], stats=stats, error=err, seconds=round(time.time() - t0, 1), mm_per_px=round(mm, 4))
    json.dump(meta, open(R + f'subjects/{i}/meta.json', 'w'), indent=1, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))
    scene = dict(id=i, image_px=[c.W, c.H], subject=dict(label=c.ent['label'], mask='subject.png', box=c.box, head=None, eye=None, facing='viewer', gaze=None, axis_deg=90, pose='other', features=[], texture=dict(kind='none', mask=None, count=0, size_px=[0, 0, 0]), colours={}),
                 support=dict(label='none'), secondary=[], setting=[], horizon=dict(y_norm=0, kind='none'), light=dict(kind='none'), palette=[], importance=[dict(ref='subject', score=1.0, keep='always', why='plant subject')],
                 notes=c.rec['notes'], maker_inputs=dict(clicks=c.mk['clicks'], box=c.mk['box'], labels_prompted=[c.mk['label']]))
    json.dump(scene, open(R + f'scenes/{i}/scene.json', 'w'), indent=1, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))
    print(i, 'done', round(time.time() - t0, 1), {s: stats[s]['curves'] for s in STY}, err, flush=True)

if __name__ == '__main__':
    ids = sys.argv[1:] or IDS
    for i in ids: run(i, None)
