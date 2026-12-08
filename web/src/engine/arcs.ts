// Exact shared boundaries of a label image, traced on the pixel-corner lattice.
// Port of engine/pcengine/arcs.py; keep the two in step.

export type Pt = [number, number];
export interface Arc { a: number; b: number; pts: Pt[]; island: boolean }

/** Arcs between neighbouring labels. Label 0 is added as a border outside the image, so
 *  arcs with a == 0 are the image edge. island = closed loop with no junction on it. */
export function traceArcs(labels: Int32Array, w: number, h: number): Arc[] {
  const W = w + 2, H = h + 2;
  const lab = new Int32Array(W * H);
  for (let y = 0; y < h; y++) lab.set(labels.subarray(y * w, y * w + w), (y + 1) * W + 1);
  const VW = W + 1, nV = VW * (H + 1);
  const nbr = new Int32Array(nV * 4).fill(-1), pa = new Int32Array(nV * 4), pb = new Int32Array(nV * 4);
  const deg = new Uint8Array(nV), used = new Uint8Array(nV * 4);
  const link = (u: number, v: number, a: number, b: number) => {
    if (a > b) { const t = a; a = b; b = t; }
    for (const [s, t] of [[u, v], [v, u]]) {
      const k = s * 4 + deg[s]++;
      nbr[k] = t; pa[k] = a; pb[k] = b;
    }
  };
  for (let y = 0; y < H; y++)
    for (let x = 0; x < W; x++) {
      const l = lab[y * W + x];
      if (x + 1 < W && lab[y * W + x + 1] !== l) link(y * VW + x + 1, (y + 1) * VW + x + 1, l, lab[y * W + x + 1]);
      if (y + 1 < H && lab[(y + 1) * W + x] !== l) link((y + 1) * VW + x, (y + 1) * VW + x + 1, l, lab[(y + 1) * W + x]);
    }
  const isNode = (v: number) => deg[v] !== 2 || pa[v * 4] !== pa[v * 4 + 1] || pb[v * 4] !== pb[v * 4 + 1];
  const mark = (u: number, v: number) => {
    for (let k = 0; k < deg[u]; k++) if (nbr[u * 4 + k] === v) used[u * 4 + k] = 1;
    for (let k = 0; k < deg[v]; k++) if (nbr[v * 4 + k] === u) used[v * 4 + k] = 1;
  };
  const xy = (v: number): Pt => [(v % VW) - 1, Math.floor(v / VW) - 1];      // undo the pad
  const arcs: Arc[] = [];
  const walk = (start: number, slot: number, island: boolean) => {
    const a = pa[slot], b = pb[slot];
    const pts: Pt[] = [xy(start)];
    let prev = start, cur = nbr[slot];
    mark(prev, cur);
    pts.push(xy(cur));
    while (!isNode(cur) && cur !== start) {
      const nx = nbr[cur * 4] !== prev ? nbr[cur * 4] : nbr[cur * 4 + 1];
      mark(cur, nx);
      prev = cur; cur = nx;
      pts.push(xy(cur));
    }
    arcs.push({ a, b, pts, island });
  };
  for (let v = 0; v < nV; v++)
    if (deg[v] && isNode(v)) for (let k = 0; k < deg[v]; k++) if (!used[v * 4 + k]) walk(v, v * 4 + k, false);
  for (let v = 0; v < nV; v++)
    for (let k = 0; k < deg[v]; k++) if (!used[v * 4 + k]) walk(v, v * 4 + k, true);
  return arcs;
}

const same = (p: Pt, q: Pt) => p[0] === q[0] && p[1] === q[1];

/** Ramer-Douglas-Peucker with fixed ends; a closed arc keeps its start and its farthest point. */
export function simplify(pts: Pt[], tol: number): Pt[] {
  if (pts.length < 3) return pts;
  if (same(pts[0], pts[pts.length - 1])) {
    let far = 0, best = -1;
    pts.forEach((p, i) => { const d = (p[0] - pts[0][0]) ** 2 + (p[1] - pts[0][1]) ** 2; if (d > best) { best = d; far = i; } });
    if (far === 0 || far === pts.length - 1) return pts;
    const out = [...simplify(pts.slice(0, far + 1), tol).slice(0, -1), ...simplify(pts.slice(far), tol)];
    return out.length >= 4 ? out : pts;
  }
  const keep = new Uint8Array(pts.length);
  keep[0] = keep[pts.length - 1] = 1;
  const stack: [number, number][] = [[0, pts.length - 1]];
  while (stack.length) {
    const [i, j] = stack.pop()!;
    if (j <= i + 1) continue;
    const dx = pts[j][0] - pts[i][0], dy = pts[j][1] - pts[i][1], n = Math.hypot(dx, dy);
    let k = -1, dmax = tol;
    for (let m = i + 1; m < j; m++) {
      const ex = pts[m][0] - pts[i][0], ey = pts[m][1] - pts[i][1];
      const d = n > 0 ? Math.abs(ex * dy - ey * dx) / n : Math.hypot(ex, ey);
      if (d > dmax) { dmax = d; k = m; }
    }
    if (k >= 0) { keep[k] = 1; stack.push([i, k], [k, j]); }
  }
  return pts.filter((_, i) => keep[i]);
}

/** Corner-cutting smoothing. Ends (junctions) are kept unless the arc is an island. */
export function chaikin(pts: Pt[], rounds = 2, island = false): Pt[] {
  const closed = island && pts.length > 3;
  for (let r = 0; r < rounds && pts.length >= 3; r++) {
    const mid: Pt[] = [];
    for (let i = 0; i + 1 < pts.length; i++) {
      const [ax, ay] = pts[i], [bx, by] = pts[i + 1];
      mid.push([0.75 * ax + 0.25 * bx, 0.75 * ay + 0.25 * by], [0.25 * ax + 0.75 * bx, 0.25 * ay + 0.75 * by]);
    }
    pts = closed ? [...mid, mid[0]] : [pts[0], ...mid, pts[pts.length - 1]];
  }
  return pts;
}

export const length = (pts: Pt[]) => pts.reduce((t, p, i) => (i ? t + Math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]) : 0), 0);
