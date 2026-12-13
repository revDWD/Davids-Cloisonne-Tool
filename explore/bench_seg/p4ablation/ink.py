"""Mask -> ink conversion, ported from explore/bench_seg/scripts/pipeline.py (the formula
behind docs/research/dct_bench_segmentation.md section 6: "subject outline (12 px at
2000 px) + threshold ink inside the subject, background empty"). Operates at the source
image's own resolution (phase4 testset pictures are already long-side 1200-2000 px, not
forced to a square 2000x2000 like the original bench_seg synthetic set) and scales the
outline stroke proportionally, so maker.json prompts recorded in source pixels stay valid
and the ink is not distorted.
"""
import cv2
import numpy as np

REFERENCE_LONG_SIDE = 2000.0
REFERENCE_STROKE_PX = 12


def ink_from_mask(image_rgb, mask):
    """image_rgb: HxWx3 uint8. mask: HxW bool (the subject). Returns a HxW bool array,
    True = ink (drawn line), matching the node harness's --ink convention (dark pixels)."""
    h, w = image_rgb.shape[:2]
    long_side = max(h, w)
    stroke = max(3, round(REFERENCE_STROKE_PX * long_side / REFERENCE_LONG_SIDE))

    gray = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2GRAY)
    gray = cv2.GaussianBlur(gray, (0, 0), 2)
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    baseline_ink = thresh > 0

    m8 = mask.astype(np.uint8)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (stroke, stroke))
    dil, ero = cv2.dilate(m8, k), cv2.erode(m8, k)
    edge = (dil - ero) > 0
    inner = baseline_ink & ero.astype(bool)
    ink = edge | inner
    return ink, baseline_ink, stroke


def write_ink_png(path, ink):
    """ink: HxW bool, True = ink. Writes a grayscale PNG: ink pixels black (0), background
    white (255) — what explore/harness/run.mjs's --ink mode expects (luminance < 150 counts
    as ink)."""
    out = np.where(ink, 0, 255).astype(np.uint8)
    cv2.imwrite(path, out)
