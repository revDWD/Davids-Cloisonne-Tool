"""Automatic Minimalist composer (phase 4).  usage: python -I auto.py <id> [--force] [--fixture NAME] [--out DIR]
Reads the manifest entry, scene.json and the minimalist subject drawing; writes plate_ink.png (3000 px), plate_render.png (1600 px),
plate_wire.png and plate.json into plates/minimalist/<id>/.  No per-picture constants: every value is a rule or a search result.
A missing or unusable input never raises: plate.json gets status "pipeline_failed" and the reason."""
import sys, os, json, time, subprocess, zlib, traceback, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault('OMP_NUM_THREADS', '2')
import numpy as np, cv2
from core import *
from colour import *
from kits import *
import search as S

D = '/tmp/claude-0/s/847422254891/scratchpad/dct'; P4 = D + '/phase4'; P3 = D + '/phase3'
PLATES = P4 + '/plates/minimalist'; PY = D + '/venv/bin/python'; RENDER = D + '/gallery/render'
ALIAS = {'leopard_painting': 'leopard', 'squirrel_photo': 'squirrel', 'heron_flat': 'heron', 'fox_flat': 'fox'}   # phase-3 fallback paths only
N_RAND, N_REF = 110, 6 * 8


def jload(path):
    with open(path) as f: return json.load(f)


# ------------------------------------------------------------------ inputs
def load_inputs(id_, fixture=None):
    src = dict(); notes = []
    if fixture:
        root = f'{HERE}/fixtures/{fixture}'
        entry = jload(root + '/entry.json'); scene = jload(root + '/scene.json'); draw = jload(root + '/minimalist.json')
        meta = jload(root + '/meta.json') if os.path.exists(root + '/meta.json') else {}
        return dict(entry=entry, scene=scene, draw=draw, meta=meta, source=None, notes=['FIXTURE input, not a result'], fixture=True)
    old = ALIAS.get(id_, id_)
    man = P4 + '/testset/manifest.json'; entry = None
    if os.path.exists(man):
        for e in jload(man):
            if e['id'] == id_: entry = e
    if entry is None:
        fb = jload(HERE + '/fixtures/phase3_manifest_stand_in.json')
        for e in fb:
            if e['id'] in (id_, old): entry = e; notes.append('manifest entry from fixtures/phase3_manifest_stand_in.json (stand-in until phase 4 manifest exists)')
    if entry is None: raise Unusable(f'no manifest entry for {id_}')
    sp = f'{P4}/scenes/{id_}/scene.json'
    if not os.path.exists(sp):
        sp = f'{P3}/scenes/{old}/scene.json'; notes.append('scene from phase3 fallback path')
    if not os.path.exists(sp): raise Unusable('scene.json missing')
    dp = f'{P4}/subjects/{id_}/minimalist.json'
    if not os.path.exists(dp):
        dp = f'{P3}/p2b_face/out/{old}_minimalist.json'; notes.append('subject drawing from phase3 fallback path')
    if not os.path.exists(dp): raise Unusable(f'subject drawing missing ({id_}/minimalist.json)')
    mp = f'{P4}/subjects/{id_}/meta.json'; meta = jload(mp) if os.path.exists(mp) else {}
    srcp = f'{P4}/testset/{id_}/source.png'
    if not os.path.exists(srcp): srcp = f'{P3}/scenes/{old}/source.png'
    try: draw = jload(dp)
    except Exception as e: raise Unusable(f'subject drawing unreadable: {e}')
    if not draw.get('curves'): raise Unusable('subject drawing empty: ' + str(meta.get('reason', meta.get('quality_reason', ''))))
    if meta.get('quality') == 'failed': notes.append('subject rated failed by its maker; composed anyway: ' + str(meta.get('reason', meta.get('quality_reason', '')))[:200])
    kind = draw.get('kind') or entry.get('kind')
    if kind and entry.get('kind') and kind != entry['kind']: notes.append(f"kind mismatch: manifest {entry['kind']} vs drawing {kind}; manifest used")
    scene = jload(sp)
    if kind == 'plant':
        ec = enrich_plant_scene(scene, draw, srcp if os.path.exists(srcp) else None)
        if ec: notes.append('plant colours sampled from source under the drawing: ' + json.dumps(ec))
    return dict(entry=entry, scene=scene, draw=draw, meta=meta, source=srcp if os.path.exists(srcp) else None, notes=notes, fixture=False)


def enrich_plant_scene(scene, draw, srcp):
    """Plant scenes arrive with no palette or colours (contract gap). Rule for kind plant: sample the source picture under the
    drawing's own curves: accent-fill curves give the accent, the other filled curves give the subject main colour."""
    if (scene.get('palette') or scene.get('subject', {}).get('colours')) or not srcp: return None
    img = cv2.imread(srcp)
    if img is None: return None
    H, W = img.shape[:2]; groups = {'accent': np.zeros((H, W), np.uint8), 'main': np.zeros((H, W), np.uint8)}
    for c in draw['curves']:
        if not c.get('beziers') or not c.get('closed', True): continue
        g = 'accent' if c.get('fill') == 'accent' else ('main' if c.get('fill') in ('mid', 'dark', 'light', None) and c['kind'] not in ('tepal_line',) else None)
        if g: cv2.fillPoly(groups[g], [np.round(bez_pts(c, 10)).astype(np.int32)], 1)
    out = {}
    for g, m in groups.items():
        m = cv2.erode(m, np.ones((5, 5), np.uint8))
        if m.sum() > 200: out[g] = '#%02X%02X%02X' % tuple(int(v) for v in np.median(img[m > 0], axis=0)[::-1])
    cols = {}
    if 'main' in out: cols['main'] = out['main']
    if 'accent' in out: cols['accent'] = out['accent']
    scene.setdefault('subject', {})['colours'] = cols
    return cols


# ------------------------------------------------------------------ search driver
def run_search(inp, id_):
    entry, scene, draw = inp['entry'], inp['scene'], inp['draw']; kind = entry['kind']
    rng = np.random.default_rng(zlib.crc32(id_.encode()))        # deterministic per id; not a tuning constant
    if kind == 'animal': kit_fn = lambda f: animal_kit(draw, scene, f)
    elif kind == 'plant': kit_fn = lambda f, rot, mir: plant_kit(draw, scene, f, rot, mir)
    else: kit_fn = None
    sup = S.support_kind(entry, scene) if kind == 'animal' else 'none'
    ctx = S.make_ctx(entry, scene, kit_fn, rng, sup)
    if kind == 'animal':
        ctx['support'] = sup; ctx['sign'] = S.facing_sign(scene)
        samp, mut, ev = S.sample_animal, S.mutate_animal, S.eval_animal
    elif kind == 'plant': samp, mut, ev = S.sample_plant, S.mutate_plant, S.eval_plant; ctx['support'] = 'none'
    elif kind == 'landscape':
        ctx['land'] = landscape_items(draw, scene); ctx['frame_px'] = tuple(scene.get('image_px') or (1000, 1000)); ctx['support'] = 'none'
        samp, mut, ev = S.sample_land, S.mutate_land, S.eval_land
    else: raise Unusable(f'unknown kind {kind}')
    res = []
    def run(p):
        try: sc, info, slots, rep, ok = ev(ctx, p)
        except Unusable: raise
        res.append(dict(score=float(sc), p=p, info=info, slots=slots, rep=rep, ok=ok))
    for i in range(N_RAND): run(samp(rng, ctx))
    res.sort(key=lambda r: -r['score'])
    for r in list(res[:6]):
        for j in range(N_REF // 6): run(mut(rng, ctx, r['p']))
    res.sort(key=lambda r: -r['score'])
    return ctx, res


# ------------------------------------------------------------------ final paint and pipeline
def paint_final(ctx, cand, ppm):
    cv = Canvas(ppm); p = cand['p']; kind = ctx['kind']
    if kind == 'animal': S.paint_animal(cv, ctx, p, S.animal_geometry(ctx, p))
    elif kind == 'plant': S.paint_plant(cv, ctx, p, S.plant_geometry(ctx, p))
    else:
        g = S.land_geometry(ctx, p); keep = cand['info']['keep']; assign = {int(k): v for k, v in cand['info']['assign'].items()}
        S.paint_land(cv, ctx, p, g, keep, assign)
    return cv


def write_plan(cv, slots, work):
    os.makedirs(work, exist_ok=True)
    slot_img = np.zeros(cv.lab.shape, np.int16)
    names = sorted(set(slot_of(r) for r in cv.roles)); idx = {n: i for i, n in enumerate(names)}
    lut = np.array([idx[slot_of(r)] for r in cv.roles], np.int16); slot_img = lut[cv.lab]
    small = cv2.resize(slot_img.astype(np.uint8), (1500, 1500), interpolation=cv2.INTER_NEAREST)
    layers = []
    for n in names:
        m = (small == idx[n]).astype(np.uint8) * 255
        if m.sum() == 0: continue
        fn = f'{work}/_mask_{n}.png'; cv2.imwrite(fn, m); layers.append(dict(mask=fn, color=slots[n], min_cover=0.5, area=int((m > 0).sum()), slot=n))
    layers.sort(key=lambda l: -l['area'])
    json.dump(dict(layers=[{k: v for k, v in l.items() if k not in ('area', 'slot')} for l in layers]), open(f'{work}/_plan.json', 'w'), indent=1)
    return {l['slot']: slots[l['slot']] for l in layers}


def sh(cmd, cwd=None, timeout=240):
    r = subprocess.run(cmd, cwd=cwd, shell=True, capture_output=True, text=True, timeout=timeout, env={**os.environ, 'OMP_NUM_THREADS': '2'})
    if r.returncode != 0: raise RuntimeError(f'command failed: {cmd[:90]} :: {r.stderr[-300:]}')
    return r.stdout


def harness(ink_path, work):
    sh(f'npx tsx run.mjs --ink {ink_path} --size 300x300 --level 1.0 --name plate --out {work}/h', cwd=RENDER)
    w = jload(f'{work}/h/plate_wires.json'); h = jload(f'{work}/h/plate.json')
    L = [x['length_mm'] for x in w['wires']]; cells = [c['area_mm2'] for c in w['cells']]
    return dict(cells=len(cells), wires=len(L), wire_metres=round(sum(L) / 1000, 2), short_wires_under_15mm=sum(1 for x in L if x < 15),
                median_wire_mm=round(float(np.median(L)), 1) if L else 0, smallest_cell_mm2=round(min(cells), 1) if cells else 0,
                cells_under_6mm2=sum(1 for c in cells if c < 6), cells_under_20mm2=sum(1 for c in cells if c < 20),
                largest_cell_frac=round(max(cells) / 90000, 3) if cells else 0, warnings=h.get('ingest_warnings'))


def render_cloisonne(work, out, source):
    src = source
    if not src:
        src = f'{work}/_blank.png'; cv2.imwrite(src, np.full((400, 400, 3), 128, np.uint8))
    sh(f'{PY} -I render_cloisonne.py --harness {work}/h/plate --source {src} --out {work}/r --mode palette --palette minimal --overrides {work}/_plan.json --px 1600', cwd=RENDER)
    shutil.copy(f'{work}/r_render.png', f'{out}/plate_render.png'); shutil.copy(f'{work}/r_wire.png', f'{out}/plate_wire.png')


def budget_ok(kind, st, n_colours):
    lo, hi = S.BUDGET[kind]
    return lo <= st['wires'] <= hi and 3 <= n_colours <= 6


def public_params(p):
    return {k: (round(v, 2) if isinstance(v, float) else ([round(x, 2) for x in v] if isinstance(v, list) else v)) for k, v in p.items()}


def run_one(id_, out_dir, fixture=None, force=False):
    t0 = time.time(); os.makedirs(out_dir, exist_ok=True); work = out_dir + '/_work'
    pj = out_dir + '/plate.json'
    if not force and os.path.exists(pj):
        try:
            if jload(pj).get('status') == 'ok': return 'skipped'
        except Exception: pass
    rec = dict(id=id_, style='minimalist', status='pipeline_failed', reason=None, generator='phase4 auto.py (no per-id constants)')
    try:
        inp = load_inputs(id_, fixture); entry = inp['entry']
        rec.update(kind=entry['kind'], family=entry.get('family'), habitat=entry.get('habitat'), label=entry.get('label'), input_notes=inp['notes'],
                   subject_meta_quality=inp['meta'].get('quality'))
        ctx, res = run_search(inp, id_)
        t_search = time.time() - t0
        rec['search'] = dict(samples=len(res), seconds=round(t_search, 1), top=[dict(score=round(r['score'], 3), params=public_params(r['p']), **r['info']) for r in res[:5]],
                             disc_allowed=ctx['disc_allowed'], disc_reason=ctx['disc_reason'], motif_vocabulary=ctx['motif'], support_rule=ctx.get('support'),
                             slot_rule=ctx['slot_info'])
        tried = []; rendered = []
        def render_candidate(cand):
            cv = paint_final(ctx, cand, 10.0); os.makedirs(work, exist_ok=True)
            cv2.imwrite(out_dir + '/plate_ink.png', cv.ink)
            slots = write_plan(cv, cand['slots'], work); st = harness(out_dir + '/plate_ink.png', work)
            return (cand, cv, slots, st, budget_ok(ctx['kind'], st, len(slots)))
        clean = [c for c in res if not ({'floating', 'head_cut', 'subject_cut', 'disc_on_head'} & set(c['info']['flags']))]
        pool = clean[:3] if clean else res[:1]
        if not clean: tried.append(dict(note='every candidate carries a hard flag (floating, head_cut, subject_cut or disc_on_head); best one rendered flagged'))
        chosen = None
        for cand in pool:
            ch = render_candidate(cand); rendered.append(ch)
            tried.append(dict(score=round(cand['score'], 2), wires=ch[3]['wires'], budget_ok=ch[4]))
            if ch[4]: chosen = ch; break
        if chosen is None: chosen = render_candidate(rendered[0][0])       # none met the budget: keep the best-scored one, flagged
        cand, cv, slots, st, ok = chosen
        render_cloisonne(work, out_dir, inp['source'])
        rec.update(status='ok', reason=None, tried=tried, chosen=dict(score=round(cand['score'], 3), params=public_params(cand['p']), **cand['info']),
                   colours=slots, contrast=cand['rep'], contrast_ok=cand['ok'], stats=st, budget=dict(wires_range=list(S.BUDGET[ctx['kind']]), colours=len(slots), ok=ok),
                   hand_tuning='none (every value is a rule or a search result; see REPORT.md)')
        if inp['fixture']: rec['fixture'] = True
    except Unusable as e:
        rec['reason'] = str(e)
    except Exception as e:
        rec['reason'] = f'{type(e).__name__}: {e}'; rec['trace'] = traceback.format_exc()[-900:]
    rec['seconds'] = round(time.time() - t0, 1)
    json.dump(rec, open(pj, 'w'), indent=1)
    return rec['status']


if __name__ == '__main__':
    a = sys.argv[1:]; force = '--force' in a; fx = None; out = None
    if '--fixture' in a: fx = a[a.index('--fixture') + 1]
    if '--out' in a: out = a[a.index('--out') + 1]
    id_ = a[0]; out = out or (f'{HERE}/fixtures_out/{fx}' if fx else f'{PLATES}/{id_}')
    print(id_, run_one(id_, out, fx, force))
