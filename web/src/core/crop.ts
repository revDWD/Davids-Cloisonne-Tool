// Crop geometry. One rule for the whole pipeline: the selection is scaled by ONE factor in
// both directions, so nothing is ever stretched. A selection with the art window's shape
// fills the window; any other shape is fitted inside it, centred, with blank margins.

export type Box = [x0: number, y0: number, x1: number, y1: number];     // fractions of the picture

/** Width / height of a box in source pixels. */
export const boxAspect = (b: Box, pw: number, ph: number) => ((b[2] - b[0]) * pw) / ((b[3] - b[1]) * ph);

/** The largest centred box of the given shape covering 90 % of the picture; aspect null = the picture's own shape. */
export function defaultBox(pw: number, ph: number, aspect: number | null): Box {
  if (aspect === null) return [0.05, 0.05, 0.95, 0.95];
  let bw = 0.9, bh = (bw * pw) / aspect / ph;
  if (bh > 0.9) { bh = 0.9; bw = (bh * ph * aspect) / pw; }
  return [(1 - bw) / 2, (1 - bh) / 2, (1 + bw) / 2, (1 + bh) / 2];
}

/** The box dragged from `start` to `p` (both fractions). With an aspect, the box keeps that
 *  shape in source pixels: it is the largest such box inside the dragged rectangle's corner. */
export function dragBox(start: [number, number], p: [number, number], pw: number, ph: number, aspect: number | null): Box {
  let bw = Math.abs(p[0] - start[0]), bh = Math.abs(p[1] - start[1]);
  if (aspect !== null) {
    // follow whichever direction the pointer has gone further, then clamp to the picture
    const byW = (bw * pw) / aspect / ph, byH = (bh * ph * aspect) / pw;
    if (byW >= bh) bh = byW; else bw = byH;
    const roomX = p[0] >= start[0] ? 1 - start[0] : start[0], roomY = p[1] >= start[1] ? 1 - start[1] : start[1];
    const k = Math.min(1, roomX / (bw || 1), roomY / (bh || 1));
    bw *= k; bh *= k;
  }
  const x0 = p[0] >= start[0] ? start[0] : start[0] - bw, y0 = p[1] >= start[1] ? start[1] : start[1] - bh;
  return [x0, y0, x0 + bw, y0 + bh];
}

/** Move a box by a fraction offset, kept inside the picture. */
export function moveBox(b: Box, dx: number, dy: number): Box {
  const w = b[2] - b[0], h = b[3] - b[1];
  const x0 = Math.min(1 - w, Math.max(0, b[0] + dx)), y0 = Math.min(1 - h, Math.max(0, b[1] + dy));
  return [x0, y0, x0 + w, y0 + h];
}

export interface Placement { sx: number; sy: number; sw: number; sh: number; dx: number; dy: number; dw: number; dh: number; scale: number }

/** Where the selection lands in a W x H target: source rectangle (pixels), destination
 *  rectangle (pixels), and the single scale factor used for both axes. */
export function placement(b: Box, pw: number, ph: number, W: number, H: number): Placement {
  const sw = (b[2] - b[0]) * pw, sh = (b[3] - b[1]) * ph;
  const scale = Math.min(W / sw, H / sh), dw = sw * scale, dh = sh * scale;
  return { sx: b[0] * pw, sy: b[1] * ph, sw, sh, dx: (W - dw) / 2, dy: (H - dh) / 2, dw, dh, scale };
}
