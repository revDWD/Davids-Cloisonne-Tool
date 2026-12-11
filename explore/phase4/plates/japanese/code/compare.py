"""code/compare.png: top row phase-3 hand-tuned plates, bottom row automatic plates (leopard, squirrel, heron, fox)."""
import sys, cv2, numpy as np
P3 = "/tmp/claude-0/s/847422254891/scratchpad/dct/phase3/style_japanese/out/"; HERE = "/tmp/claude-0/s/847422254891/scratchpad/dct/phase4/plates/japanese/"
ids = sys.argv[1:] or ["leopard", "squirrel", "heron", "fox"]; Wd = 520
def load(p, lab):
    im = cv2.imread(p); im = cv2.resize(im, (Wd, Wd), interpolation=cv2.INTER_AREA) if im is not None else np.full((Wd, Wd, 3), 200, np.uint8)
    cv2.putText(im, lab, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2); return im
top = np.hstack([load(P3 + i + "/plate_render.png", "phase3 " + i) for i in ids]); bot = np.hstack([load(HERE + i + "/plate_render.png", "auto " + i) for i in ids])
cv2.imwrite(HERE + "code/compare.png", np.vstack([top, bot]))
