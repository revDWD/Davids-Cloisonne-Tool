import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ls import *
import ls
ONLY = sys.argv[1:] or IDS
GOLD = (24, 96, 160)

def raster(curves, s, w_, h_):
    idx = np.full((h_, w_), -1, np.int32)
    for k, c in enumerate(curves):
        P = np.round(dl.sample_beziers([np.asarray(b, float) * s for b in c["bz"]], 18)).astype(np.int32)
        m = np.zeros((h_, w_), np.uint8); cv2.fillPoly(m, [P], 1); idx[m > 0] = k
    return idx

def colourise(curves, sw, s):
    h_, w_ = sw.shape[:2]; idx = raster(curves, s, w_, h_); cols = []
    for k, c in enumerate(curves):
        m = idx == k
        cols.append(sw[m].mean(0) if m.sum() > 20 else np.array([128, 128, 128.]))
    return cols, idx

def render(curves, cols, s, w_, h_, out_w=700):
    k = out_w / w_; img = np.full((int(h_ * k), out_w, 3), 255, np.uint8)
    polys = [np.round(dl.sample_beziers([np.asarray(b, float) * s * k for b in c["bz"]], 18)).astype(np.int32) for c in curves]
    for c, P, col in zip(curves, polys, cols): cv2.fillPoly(img, [P], tuple(int(v) for v in col), cv2.LINE_AA)
    for c, P in zip(curves, polys): cv2.polylines(img, [P], True, GOLD, 2 if c['kind'] != 'layer' else 2, cv2.LINE_AA)
    return img

def svg(path, curves, cols, W, H):
    s_ = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}"><g stroke="#a06a1c" stroke-width="{max(W,H)*0.003:.1f}" stroke-linejoin="round">']
    for c, col in zip(curves, cols):
        s_.append(f'<path data-kind="{c["kind"]}" data-fill="{c["fill"]}" fill="{hexc(col)}" d="{dl.bez_to_path(c["bz"], True)}"/>')
    s_.append('</g></svg>'); open(path, 'w').write('\n'.join(s_))

meta_all = {}
for i in ONLY:
    r = build(i); src = r['src']; H, W = src.shape[:2]; s = r['s']; sw = r['sw']; h_, w_ = sw.shape[:2]
    od = f'{R}/subjects/{i}'; sd = f'{R}/scenes/{i}'; os.makedirs(od, exist_ok=True); os.makedirs(sd, exist_ok=True)
    mm = 200.0 / max(W, H); pngs = {}; stats = {}
    for st, d in r['res'].items():
        cv_ = d['curves']; cols, idx = colourise(cv_, sw, s)
        for c, col in zip(cv_, cols): c['mean_colour'] = hexc(col)
        js = [dict(kind=c['kind'], closed=c['closed'], fill=c['fill'], role=c.get('role'), mean_colour=c['mean_colour'], beziers=[np.round(b, 2).tolist() for b in c['bz']]) for c in cv_]
        json.dump(dict(subject=r['mk']['label'], style=st, kind='landscape', family='landscape', units='source pixels', mm_per_px=mm, image_px=[W, H], curves=js), open(f'{od}/{st}.json', 'w'))
        svg(f'{od}/{st}.svg', cv_, cols, W, H); im = render(cv_, cols, s, w_, h_); cv2.imwrite(f'{od}/{st}.png', im); pngs[st] = im
        stats[st] = dict(layers=sum(1 for c in cv_ if c['kind'] == 'layer'), accents=[c['kind'] for c in cv_ if c['kind'] != 'layer'], beziers=sum(len(c['bz']) for c in cv_), fills=[c['fill'] for c in cv_ if c['kind'] == 'layer'])
        if st == 'japanese': vis = idx; vcols = cols; vcv = cv_
    # scene.json: visible-region masks of the japanese stack
    setting = []; imp = []
    for k, c in enumerate(vcv):
        if c['kind'] == 'layer':
            m = cv2.resize(((vis == k) * 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST); fn = f'setting_{k}_{c["fill"]}.png'; cv2.imwrite(f'{sd}/{fn}', m)
            ys_ = np.nonzero((vis == k).any(1))[0]
            setting.append(dict(label=c['fill'], mask=fn, role='backdrop' if c['fill'] == 'sky' else ('ground' if c['fill'] == 'near' else 'field'), depth=float({'sky': 1.0, 'far': 0.8, 'middle': 0.5, 'water': 0.4, 'near': 0.1}.get(c['fill'], .5)), area_frac=round(float((vis == k).mean()), 4), colour=c['mean_colour']))
    acc = [dict(kind=a['kind'], why=a['why']) for a in r['acc']] + [dict(kind='trunk', why=t['why'], width_px=t['width']) for t in r['trunks']]
    scene = dict(id=i, image_px=[W, H], kind='landscape',
                 subject=dict(label=r['mk']['label'], mask=None, box=None, focal=r['focal'], note='landscape: the subject is a stack of layers plus accents; see setting[] and accents[]'),
                 setting=setting, accents=acc, depth='depth.png',
                 horizon=dict(y_norm=r['clicks'].get('horizon', [0, 0.5 * H])[1] / H if 'horizon' in r['clicks'] else None, kind='water' if r['water'] is not None else 'land'),
                 light=dict(kind=next((a['kind'] for a in r['acc'] if a['kind'] in ('sun', 'moon')), 'none'), position=next((a['centre'] for a in r['acc'] if a['kind'] in ('sun', 'moon')), None)),
                 importance=[dict(ref='focal', score=1.0, keep='always', why=r['focal'])], notes=r['notes'] + r['rules'],
                 maker_inputs=dict(clicks=r['mk']['clicks'], box=r['mk']['box'], labels_prompted=[r['mk']['label']]))
    json.dump(scene, open(f'{sd}/scene.json', 'w'), indent=1)
    meta = dict(id=i, kind='landscape', family='landscape', maker_inputs_used=dict(label=r['mk']['label'], box=r['mk']['box'], clicks=[c['name'] for c in r['mk']['clicks']]),
                route='DepthAnything-V2-small depth (cached, scenes/<id>/depth.png) + position score -> 1-D k-means bands -> nested top-edge curves; no SAM', natural_bands=r['Knat'],
                focal=r['focal'], rules=r['rules'], notes=r['notes'], styles=stats, covered_frac=1.0, seconds=round(r['secs'], 1), quality=None, quality_reason=None, family_rule_misfits=[])
    json.dump(meta, open(f'{od}/meta.json', 'w'), indent=1)
    # contact row
    th = 330; ims = [cv2.resize(src, (int(W * th / H), th))] + [cv2.resize(pngs[k], (int(pngs[k].shape[1] * th / pngs[k].shape[0]), th)) for k in ('minimalist', 'japanese', 'nouveau')]
    row = np.hstack([cv2.copyMakeBorder(x, 0, 0, 0, 6, cv2.BORDER_CONSTANT, value=(255, 255, 255)) for x in ims])
    cv2.putText(row, i, (5, 20), 0, 0.6, (0, 0, 255), 2); cv2.imwrite(f'{R}/stage_landscapes/row_{i}.png', row)
    print(i, round(r['secs'], 1), 's', r['focal'], {k: (v['layers'], v['accents']) for k, v in stats.items()}, r['notes'], flush=True)
