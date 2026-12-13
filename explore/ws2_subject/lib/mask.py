"""mask.py - classical substitute for the SAM/SlimSAM segmentation phase 4 used.
No ML segmentation model is available in this environment (no torch/transformers/SAM install,
no cached HF weights - see REPORT.md "blocker"). box_grabcut() stands in: OpenCV GrabCut seeded
with the maker's box (the same box a maker.json box would feed to SAM) plus a shrunk "probable
foreground" core and widened "probable background" ring derived from the same box, no per-image
tuning. This is explicitly a stand-in for segmentation, not a segmentation-workstream contribution;
subject-drawing quality (explore/ws2_subject/lib/families.py) is this workstream's actual scope.
"""
import cv2
import numpy as np
from scipy import ndimage as ndi


def box_grabcut(img_bgr, box, iters=6):
    """img_bgr: HxWx3 uint8. box: [x0,y0,x1,y1] maker box in image pixels.
    Returns a uint8 0/1 mask, largest connected foreground component, holes filled."""
    h, w = img_bgr.shape[:2]
    x0, y0, x1, y1 = box
    x0 = max(int(x0), 0); y0 = max(int(y0), 0); x1 = min(int(x1), w - 1); y1 = min(int(y1), h - 1)
    gc_mask = np.full((h, w), cv2.GC_BGD, np.uint8)
    gc_mask[y0:y1, x0:x1] = cv2.GC_PR_BGD
    bw, bh = x1 - x0, y1 - y0
    mx, my = int(0.12 * bw), int(0.12 * bh)  # shrink-to-core margin: a rule, not a per-image number
    cx0, cy0, cx1, cy1 = x0 + mx, y0 + my, x1 - mx, y1 - my
    if cx1 > cx0 and cy1 > cy0:
        gc_mask[cy0:cy1, cx0:cx1] = cv2.GC_PR_FGD
    bgdModel = np.zeros((1, 65), np.float64)
    fgdModel = np.zeros((1, 65), np.float64)
    cv2.grabCut(img_bgr, gc_mask, None, bgdModel, fgdModel, iters, cv2.GC_INIT_WITH_MASK)
    fg = np.where((gc_mask == cv2.GC_FGD) | (gc_mask == cv2.GC_PR_FGD), 1, 0).astype(np.uint8)
    # keep the largest component, fill holes: a generic cleanup rule, same for every picture
    n, lbl = cv2.connectedComponents(fg)
    if n > 1:
        sizes = [(lbl == i).sum() for i in range(1, n)]
        if sizes:
            biggest = 1 + int(np.argmax(sizes))
            fg = (lbl == biggest).astype(np.uint8)
    fg = ndi.binary_fill_holes(fg).astype(np.uint8)
    return fg
