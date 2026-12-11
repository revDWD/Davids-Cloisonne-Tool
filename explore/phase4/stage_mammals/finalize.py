import sys; sys.path.insert(0,"/tmp/claude-0/s/847422254891/scratchpad/dct/phase4/stage_mammals")
from design2 import *
Q = {
 'deer_flat':('good','reads as a stag at a glance; designed antlers, ear, eye; clean flat-art mask'),
 'bear_flat':('good','bear read from bulk, round ear with inner cell, shoulder arc; clean mask'),
 'fox_flat':('good','clean mask, canid face template works (eye, nose, ears); tail lost in the source mask'),
 'squirrel_photo':('good','rodent: tufted ears, eye, tail mass; phase-3-like result, no face beyond eye'),
 'deer_photo':('weak','body and head read; antlers designed from segmentation extent only (thin, twig-like); no cells found; face tiny'),
 'elk_photo':('weak','reads as a deer-like animal; antlers drawn as a thin comb; muzzle cut off in mask; cream body cell dropped by crossing filter'),
 'moose_photo':('failed','dark animal in forest; mask leaks branches into the neck; no antlers (cow), long-leg silhouette survives but moose cues (dewlap, muzzle) absent'),
 'fox_photo':('weak','mask includes the road shadow, fringe along the belly; tail lost; head and ear read'),
 'wolf_photo':('weak','frontal head with body: ears and eyes read as canid, body is a blob; muzzle cell crude'),
 'bear_photo':('weak','bulk and small face read as bear; ear circle misplaced; legs and hump weak'),
 'bear_photo_2':('failed','frontal foreshortened bear is an oval blob; chin leaked from mask; face tiny'),
 'deer_vintage':('weak','head read; designed antlers are straight sticks (not the printed rack); flat cut edge at head top'),
 'elk_vintage':('failed','segmenter took antlers only, head and neck missing; designed antlers merged with traced fragments'),
 'moose_vintage':('weak','legs and body read; palms still partly traced (opening cannot split palm from neck); antler design did not replace them'),
 'fox_vintage':('failed','busy scene, mask lost tail and mixes roots; blob silhouette'),
 'wolf_vintage':('failed','pale animal on pale scene: mask is background scribble'),
 'bear_vintage':('weak','mask roughly right but legs merge; shoulder arc and bulk give a bear-ish read; low contrast card'),
 'deer_painting':('failed','loose sketch, antlers faint, mask leaks onto the canvas and loses the antlers; lying pose unreadable'),
 'leopard_painting':('weak','spot pattern works (designed marks, three densities) but mask lost head front and forelegs'),
 'elk_flat':('failed','mask leaks mountain/sky behind the elk; silhouette is a blob'),
 'moose_flat':('weak','body and head read; both palms lost (profile grouping treats the two antler clicks as one antler)'),
 'wolf_flat':('weak','head-only frontal art: ears and eyes designed, lower face cut off in mask, muzzle cell floating below'),
 'illus_bear_river':('weak','bear read (round ear, shoulder arc, nose) but fish, water and paws merge in the silhouette'),
 'deer_photo_2':('failed','two bucks merged in one mask (clicks mixed); scrub texture; both antler sets drawn on one head'),
}
FACING={1:'right',-1:'left'}
timesall={}
for i in IDS:
    t0=time.time(); d=design(i); box,_=write_out(i,d); h=d['h']; man=d['man']; mk=d['mk']
    seg=json.load(open(f'{ROOT}/scenes/{i}/seg_info.json'))
    sd=f'{ROOT}/scenes/{i}'; cv2.imwrite(sd+'/subject.png',d['mask']*255)
    ys,xs=np.nonzero(d['mask']); H,W=d['mask'].shape
    scene=dict(id=i,image_px=[W,H],subject=dict(label=mk['label'],mask='subject.png',box=[int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())],
        head=dict(centre=[float(v) for v in h.centre],radius=float(h.R)),eye=[float(v) for v in h.E],facing='viewer' if h.frontal else FACING[h.face],
        pose=man['attributes']['pose'],family=man['family'],texture=dict(kind='spots' if d['spotted'] else 'fur')),
        notes=d['notes'],maker_inputs=dict(box=mk['box'],clicks=mk['clicks'],labels_prompted=[mk['label']]),segmentation=seg)
    json.dump(scene,open(sd+'/scene.json','w'),indent=1)
    q,why=Q[i]
    used=[k for k in sorted(set(c['name'] for c in mk['clicks']))]
    meta=dict(id=i,kind='animal',family=man['family'],label=mk['label'],maker_inputs_used=dict(box=True,clicks=used,
        clicks_not_used_by_rules=[n for n in used if not n.startswith(('eye','nose','ear_tip','antler_tip','paw_front'))]),
        segmentation_route=seg['route'],segmentation_secs=round(seg['secs'],1),design_secs=round(d['secs'],1),
        picture_covered=round(float(d['mask'].sum())/(W*H),3),quality=q,quality_reason=why,notes=d['notes'],
        family_rule_not_fitting=[],stats=d['stats'])
    json.dump(meta,open(f'{ROOT}/subjects/{i}/meta.json','w'),indent=1)
    timesall[i]=(seg['secs'],d['secs'])
json.dump(timesall,open('times.json','w'))
sys.path.insert(0,'.')
import contact; contact.sheet(IDS[:12],'contact_a.png',w=420); contact.sheet(IDS[12:],'contact_b.png',w=420)
import cv2 as c2
a=c2.imread('contact_a.png'); b=c2.imread('contact_b.png'); w=max(a.shape[1],b.shape[1])
pad=lambda x: c2.copyMakeBorder(x,0,0,0,w-x.shape[1],c2.BORDER_CONSTANT,value=(255,255,255))
c2.imwrite('contact.png',np.vstack([pad(a),pad(b)]))
