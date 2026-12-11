"""Stage 3: scene.json, meta.json, contact.png (reads stage-1 and stage-2 outputs)."""
import os, sys, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common_ids import *
import numpy as np, cv2
sys.path.insert(0, '/tmp/claude-0/s/847422254891/scratchpad/dct/phase3/p2b_face')
import fc
from fc import samp
QUAL = {
 'owl_flat': ('good', 'clean mask; frontal owl template (two ringed eyes, kite beak, chest scallops) reads as an owl in all three styles'),
 'hawk_flat': ('good', 'clean mask; hooked beak, brow and wing cell read as a perched raptor; silhouette base carries a bit of the branch'),
 'owl_photo': ('good', 'clean mask; three-quarter barn owl reads as an owl; the face disc is the frontal template, only roughly aligned with the turned head'),
 'heron_flat': ('weak', 'clean mask and wading-bird rules ran, but the open-beak closing leaves a wedge notch and the crest plumes read as horns (same as phase 3)'),
 'hawk_photo': ('weak', 'mask good; reads as a raptor; head is small and the beak is partly clipped by the smoothing'),
 'eagle_vintage': ('weak', 'mask includes the rock and the foliage tip at the right; head, beak and wing cell read as an eagle'),
 'owl_vintage': ('weak', 'mask ok but three-quarter head: eyes sit near the outline, rings shrunk, disc and beak overlap the right eye'),
 'owl_photo_2': ('weak', 'camouflaged owl: mask merges the second bird behind the ear tufts and the twigs, ear tufts are mangled; face and chest rules fine'),
 'eagle_photo': ('weak', 'flying: wing bands work, but the head is lost by the mask and the eye click sits off the head'),
 'heron_photo': ('weak', 'mask lacks the crown (dark crest band), eye click was 30 px off the head; reads as a heron body with a long beak, crest plume floats'),
 'heron_photo_2': ('weak', 'flying heron: both wings and the S-neck are lost in the smoothing; head is a nub; wing bands work'),
 'eagle_flat': ('weak', 'mask recovered with background negatives but is lopsided (head merged into the wings); spread-wing bands drawn'),
 'woodcut_wren': ('weak', 'tiny subject, mask ok-ish but the bird is cropped from its flowers; head and tail read, body does not'),
 'heron_vintage': ('failed', 'bird bends head-down into the reeds: mask is a blob with the neck cut, no usable axis for the wing rule'),
 'hawk_vintage': ('failed', 'two hawks on one branch: the mask merges both birds with the branch and foliage'),
 'ink_heron': ('failed', 'faint wash ink: SAM returned the paper blotches, no bird shape'),
 'woodcut_heron': ('failed', 'white heron on pale ground in blue reeds: mask covers only part of the bird; plumes and beak rules land on the wrong shape'),
 'vintage_goshawk': ('failed', 'three birds, one perch, hand-coloured plate: mask merges birds and ground; two of the birds have no beak click'),
 'vintage_cardinal': ('failed', 'bird is well drawn but the mask includes the flowers and branch; crest and tail are fine, body is lost in leaves'),
 'illus_owl_nouveau': ('failed', 'dense decorative owl in a floral border: mask leaks into the ornament, silhouette ragged; face rules still run'),
 'illus_songbird_midcentury': ('failed', 'low-contrast brown bird on cream among oak leaves: mask leaks into the leaves on the left; head and wing rule are right'),
}
RULE_MISFIT = {
 'owl': 'frontal template assumes both eyes on a horizontal-ish line and a disc inside the body; three-quarter views (owl_photo, owl_vintage) misalign the disc',
 'wader': 'dagger-beak closing assumes a thin beak; open-mouth beaks leave a wedge. Crest plumes are a fixed shape (horns). Bent or flying herons have no wing-cell axis',
 'raptor': 'perched wing cell needs a tail click or a clear body axis; flying raptors use chord bands instead, which do not describe feather structure',
 'songbird': 'tiny birds on branches: mask leaks into branches and leaves; the wing cell is the only interior rule',
}
def free_ends(cvs):
    pls = [(c, samp(c['bz'], 10)) for c in cvs]; n = 0
    for c, P in pls:
        if c['closed']: continue
        for q in (P[0], P[-1]):
            if not any(np.min(np.linalg.norm(Q - q, axis=1)) < 3.5 for c2, Q in pls if c2 is not c): n += 1
    return n
def kmeans_cols(img, mask):
    px = img[mask > 0].astype(np.float32); px = px[::max(1, len(px) // 4000)]
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _, lab, cen = cv2.kmeans(px, 3, None, crit, 3, cv2.KMEANS_PP_CENTERS)
    cnt = np.bincount(lab.ravel(), minlength=3); o = np.argsort(-cnt)
    hx = lambda c: '#%02x%02x%02x' % tuple(int(v) for v in c)
    return dict(main=hx(cen[o[0]]), secondary=hx(cen[o[1]]), accent=hx(cen[o[2]]))
def run(i, seglog):
    man = {e['id']: e for e in json.load(open(f'{ROOT}/testset/manifest.json'))}[i]
    mk = json.load(open(f'{ROOT}/testset/{i}/maker.json')); mask = (cv2.imread(f'{ROOT}/scenes/{i}/subject.png', 0) > 127).astype(np.uint8)
    img = cv2.cvtColor(cv2.imread(f'{ROOT}/testset/{i}/source.png'), cv2.COLOR_BGR2RGB); H, W = mask.shape
    run_ = json.load(open(f'{ROOT}/subjects/{i}/_run.json')); sl = seglog[i]
    ys, xs = np.nonzero(mask); box = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
    eyes = [c for c in mk['clicks'] if c['name'].startswith('eye')]; beaks = [c for c in mk['clicks'] if c['name'].startswith('beak')]
    eye = eyes[0]['xy'] if eyes else None; facing = 'viewer' if man['family'] == 'owl' else None
    gaze = None
    if eye and beaks and man['family'] != 'owl':
        v = np.array(beaks[0]['xy'], float) - np.array(eye, float); v /= np.linalg.norm(v) + 1e-9; gaze = [round(float(v[0]), 3), round(float(v[1]), 3)]; facing = 'left' if v[0] < 0 else 'right'
    tail = [c for c in mk['clicks'] if c['name'].startswith('tail')]
    axis = None
    if eye and tail:
        v = np.array(tail[0]['xy'], float) - np.array(eye, float); axis = round(math.degrees(math.atan2(v[1], v[0])), 1)
    cols = kmeans_cols(img, mask)
    feats = []
    for c in mk['clicks']:
        n = c['name']; kind = ('beak' if n.startswith('beak') else 'tail' if n.startswith('tail') else 'ear' if n.startswith('ear') else 'wing' if n.startswith('wing') else 'foot' if n.startswith(('foot', 'talon')) else 'crest' if n.startswith('crest') else None)
        if kind: feats.append(dict(name=kind, mask_or_point=c['xy'], why='maker click: ' + n))
    q, why = QUAL[i]
    scene = dict(id=i, image_px=[W, H], subject=dict(label=man['label'], mask='subject.png', box=box, head=None, eye=eye, facing=facing, gaze=gaze, axis_deg=axis,
        pose={'perched': 'perched', 'flying': 'flying', 'profile': 'standing', 'frontal': 'perched', 'three_quarter': 'perched'}.get(man['attributes']['pose'], 'other'),
        features=feats, texture=dict(kind='feathers', mask=None, count=0, size_px=None), colours=cols),
        support=dict(label='none', mask=None, axis=None, contact=None), secondary=[], setting=[], horizon=dict(y_norm=None, kind='none'), light=dict(kind='none', position=None, colour=None),
        palette=[dict(hex=cols['main'], role='subject', area_frac=round(float(mask.sum() / (W * H)), 3))], depth=None,
        importance=[dict(ref='subject', score=1.0, keep='always', why='the bird'), dict(ref='subject.eye', score=0.97, keep='always', why='identifier'), dict(ref='subject.beak', score=0.9, keep='always', why='identifier')],
        notes=['subject-only scene: support (branch, water) and setting were not built by the bird stage; the style composers set the plate', why],
        maker_inputs=dict(clicks=mk['clicks'], box=mk['box'], labels_prompted=[mk['label']]))
    json.dump(scene, open(f'{ROOT}/scenes/{i}/scene.json', 'w'), indent=1)
    fe = {}
    for st in ('minimalist', 'japanese', 'nouveau'):
        cv_ = [dict(kind=c['kind'], closed=c['closed'], bz=[np.array(b) for b in c['beziers']]) for c in json.load(open(f'{ROOT}/subjects/{i}/{st}.json'))['curves']]
        fe[st] = free_ends(cv_)
    meta = dict(id=i, kind=man['kind'], family=man['family'], label=mk['label'],
        maker_inputs_used=dict(box=mk['box'], label=mk['label'], clicks_used_for_segmentation=sl['clicks'], clicks_all=[c['name'] for c in mk['clicks']]),
        segmentation=dict(route=sl.get('route', 'box+clicks'), sam_score=round(sl['score'], 3), mask_area_frac_of_picture=round(sl['area_frac'], 3), mask_frac_of_box=round(sl['box_frac'], 3)),
        part_of_picture_covered=round(sl['area_frac'], 3), quality=q, quality_reason=why,
        family_rule_misfit=RULE_MISFIT[man['family']], notes=run_['notes'][:8],
        curves={s: run_['stats'][s]['curves'] for s in run_['stats']}, beziers={s: run_['stats'][s]['total_beziers'] for s in run_['stats']},
        free_ends=fe, timings_s=dict(segmentation=round(sl['t'], 1), design_three_styles=round(run_['t'], 1)))
    json.dump(meta, open(f'{ROOT}/subjects/{i}/meta.json', 'w'), indent=1)
    return meta
if __name__ == '__main__':
    seglog = {r['id']: r for r in json.load(open('seg_log.json'))}
    metas = [run(i, seglog) for i in IDS]
    json.dump(metas, open('all_meta.json', 'w'), indent=1)
    rows = []
    for i in IDS:
        im = cv2.imread(f'{ROOT}/subjects/{i}/contact_row.png'); s = 1800 / im.shape[1]; im = cv2.resize(im, None, fx=s, fy=s)
        q = QUAL[i][0]; cv2.putText(im, q, (10, im.shape[0] - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.8, {'good': (0, 140, 0), 'weak': (0, 140, 200), 'failed': (0, 0, 200)}[q], 2)
        rows.append(im)
    # two columns sheet would be huge; write one tall sheet in 3 parts then stack
    cv2.imwrite('contact.png', np.vstack(rows))
    from collections import Counter
    print(Counter(m['quality'] for m in metas)); print({m['id']: m['free_ends'] for m in metas})
