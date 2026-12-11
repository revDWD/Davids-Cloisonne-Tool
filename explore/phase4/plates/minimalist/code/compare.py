"""code/compare.png: phase 3 hand-tuned plate (top) beside the automatic plate (bottom), per id"""
import cv2, numpy as np, sys
D = '/tmp/claude-0/s/847422254891/scratchpad/dct'; H = D + '/phase4/plates/minimalist'
pairs = [('leopard', 'leopard_painting'), ('squirrel', 'squirrel_photo'), ('heron', 'heron_flat'), ('fox', 'fox_flat')]
S = 520; cols = []
for old, new in pairs:
    a = cv2.imread(f'{D}/phase3/style_minimalist/out/{old}/plate_render.png'); b = cv2.imread(f'{H}/{new}/plate_render.png')
    ims = []
    for im, lab in ((a, 'phase 3 hand-tuned: ' + old), (b, 'phase 4 automatic: ' + new)):
        im = cv2.resize(im, (S, S), interpolation=cv2.INTER_AREA) if im is not None else np.full((S, S, 3), 80, np.uint8)
        cv2.putText(im, lab, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 3, cv2.LINE_AA); cv2.putText(im, lab, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 1, cv2.LINE_AA); ims.append(im)
    cols.append(np.vstack(ims))
cv2.imwrite(sys.argv[1] if len(sys.argv) > 1 else 'compare.png', np.hstack(cols))
