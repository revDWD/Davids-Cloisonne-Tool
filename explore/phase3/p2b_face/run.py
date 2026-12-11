import sys; sys.path.insert(0, '.')
from common import *
import importlib
OUT = '/tmp/claude-0/s/847422254891/scratchpad/dct/phase3/p2b_face/out'; PREV = '/tmp/claude-0/s/847422254891/scratchpad/dct/phase3/p2_line/out'
SUBJ = dl.load_subjects()
def run_squirrel():
    import sq; s = SUBJ['squirrel']; mask0 = s['mask']; S = math.sqrt(mask0.sum()); ys, xs = np.nonzero(mask0); mm = 180.0 / max(xs.max() - xs.min(), ys.max() - ys.min())
    mask = sq.edit_mask(mask0); res = {}
    for st in ('minimalist', 'japanese', 'nouveau'):
        sil = dl.design_silhouette(mask, st, S)
        cv = [curve('silhouette', sil['bz'], True)]
        cv += sq.build(st, mask, S, mm, sil)
        cv += structural(st, mask, S, sil, sq.ANCH['eye'], 85, mm, dict(minimalist=1, japanese=2, nouveau=3), avoid=[(sq.ANCH['eye'], 110)], use_echo=True)
        res[st] = cv
    return finish('squirrel', res, mask0, s['img'], S, mm, OUT, PREV, head_box=(900, 580, 1140, 800))

def run_leopard():
    import leo; s = SUBJ['leopard']; mask = s['mask']; S = math.sqrt(mask.sum()); ys, xs = np.nonzero(mask); mm = 180.0 / max(xs.max() - xs.min(), ys.max() - ys.min())
    mask0 = mask; mask = leo.edit_mask(mask0)
    G = leo.head_frame(); axis = leo.tail_axis(mask, leo.ANCH['tail_base'], leo.ANCH['tail_tip'])
    ax_img = np.zeros(mask.shape, np.uint8); cv2.polylines(ax_img, [axis.astype(np.int32).reshape(-1, 1, 2)], False, 1, 1)
    dA = cv2.distanceTransform(1 - ax_img, cv2.DIST_L2, 5)
    t0 = unit(axis[8] - axis[0]); yy, xx = np.mgrid[0:mask.shape[0], 0:mask.shape[1]]
    tail_zone = (((xx - axis[0][0]) * t0[0] + (yy - axis[0][1]) * t0[1] > 0) & (dA < 100) & (mask > 0)).astype(np.uint8)
    res = {}
    for st in ('minimalist', 'japanese', 'nouveau'):
        rng = np.random.default_rng({'minimalist': 11, 'japanese': 12, 'nouveau': 13}[st])
        sil = dl.design_silhouette(mask, st, S)
        cv = [curve('silhouette', sil['bz'], True)]
        face = leo.cat_face(st, mask, S, mm); cv += face
        cv += structural(st, mask, S, sil, G(0, 1.35), 140, mm, dict(minimalist=0, japanese=1, nouveau=1), avoid=[(tuple(G(0, 1.5)), 260)], use_echo=False)
        cv += leo.tail_rings(mask, S, mm, st, axis)
        keep = np.vstack([samp(c['bz'], 10) for c in face])
        ros, sol = leo.place_marks(mask, S, mm, st, rng, G, keep, tail_zone)
        flow = unit(np.array([1.0, 0.0]))
        for (x, y, R, _) in ros:
            ang = rng.normal(0, 0.25); cv += leo.rosette(np.array([x, y], float), R, ang, st, rng, mm=mm)
        for (x, y, R, _) in sol: cv.append(leo.spot(np.array([x, y], float), R, rng.normal(0, 0.4), rng))
        res[st] = cv; print(st, 'rosettes', len(ros), 'solid', len(sol), 'R mm', round(min([r[2] for r in ros] or [0]) * mm, 1), round(max([r[2] for r in ros] or [0]) * mm, 1))
    return finish('leopard', res, mask0, s['img'], S, mm, OUT, PREV, head_box=(820, 120, 1120, 430), wire_rel=0.0030)


def run_fox():
    import fox; s = SUBJ['fox']; mask0 = s['mask']; S = math.sqrt(mask0.sum()); ys, xs = np.nonzero(mask0); mm = 180.0 / max(xs.max() - xs.min(), ys.max() - ys.min())
    mask = fox.edit_mask(mask0); res = {}
    for st in ('minimalist', 'japanese', 'nouveau'):
        sil = dl.design_silhouette(mask, st, S)
        cv = [curve('silhouette', sil['bz'], True)] + fox.build(st, mask, s['img'], S, mm, sil)
        cv += structural(st, mask, S, sil, fox.ANCH['eye'], 60, mm, dict(minimalist=0, japanese=1, nouveau=2), avoid=[(fox.ANCH['eye'], 80)], use_echo=True)
        res[st] = cv
    return finish('fox', res, mask0, s['img'], S, mm, OUT, PREV, head_box=(190, 225, 330, 345))


def run_heron():
    import heron; s = SUBJ['heron']; mask0 = s['mask']; S = math.sqrt(mask0.sum()); ys, xs = np.nonzero(mask0); mm = 180.0 / max(xs.max() - xs.min(), ys.max() - ys.min())
    res = {}
    for st in ('minimalist', 'japanese', 'nouveau'):
        mask = heron.edit_mask(mask0, st)
        sil = dl.design_silhouette(mask, st, S)
        cv = [curve('silhouette', sil['bz'], True)] + heron.build(st, mask, S, mm, sil)
        cv += structural(st, mask, S, sil, heron.ANCH['eye'], 60, mm, dict(minimalist=1, japanese=2, nouveau=2), avoid=[(heron.ANCH['eye'], 120)], use_echo=True)
        res[st] = cv
    return finish('heron', res, mask0, s['img'], S, mm, OUT, PREV, head_box=(30, 0, 340, 200), extra_box=(30, 0, 340, 60))

if __name__ == '__main__':
    import json
    allst = {}
    for nm in (sys.argv[1:] or ['squirrel']): allst[nm] = globals()['run_' + nm]()[0]; print(nm, {k: v['total_beziers'] for k, v in allst[nm].items()})
