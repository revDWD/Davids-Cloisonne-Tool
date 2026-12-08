// Wire-bending smoother: turns a traced pixel-boundary polyline (mm) into something a
// person can bend. Deliberate corners are kept sharp, everything else is low-passed,
// bend radii are floored, and no output vertex strays further than max_shift_mm from
// the input polyline. Open paths keep their two end points exactly.
import { simplify, type Pt } from './arcs';

export interface SmoothOptions {
  sigma_mm?: number;
  min_radius_mm?: number;
  max_shift_mm?: number;
  corner_deg?: number;
}
export interface PathMetrics { length_mm: number; corners: number; min_radius_mm: number; tight_mm: number }

const STEP = 0.1;            // resample spacing (mm)
const CORNER_SPAN = 1.0;     // mm either side used to judge a corner
const RADIUS_SCALE = 0.5;    // mm, scale at which metric radius is measured
const SIMPLIFY_TOL = 0.005;  // mm
const MAX_RADIUS = 1000;     // reported for straight paths
const EPS = 1e-9;

/** Drop consecutive duplicates; for closed paths make sure the ring repeats its first point. */
function clean(pts: Pt[], closed: boolean): Pt[] {
  const c: Pt[] = [];
  for (const p of pts) {
    if (!Number.isFinite(p[0]) || !Number.isFinite(p[1])) continue;
    const q = c[c.length - 1];
    if (!q || Math.hypot(p[0] - q[0], p[1] - q[1]) > EPS) c.push([p[0], p[1]]);
  }
  if (closed && c.length > 1) {
    const a = c[0], b = c[c.length - 1];
    if (Math.hypot(a[0] - b[0], a[1] - b[1]) > EPS) c.push([a[0], a[1]]);
    else c[c.length - 1] = [a[0], a[1]];
  }
  return c;
}

function polyLength(c: Pt[]): number {
  let t = 0;
  for (let i = 1; i < c.length; i++) t += Math.hypot(c[i][0] - c[i - 1][0], c[i][1] - c[i - 1][1]);
  return t;
}

interface Samples { x: Float64Array; y: Float64Array; N: number; step: number; L: number }

/** Resample by arc length. Closed: N distinct samples (ring). Open: N samples incl. exact end points. */
function resample(c: Pt[], closed: boolean, h: number): Samples {
  const m = c.length;
  const cum = new Float64Array(m);
  for (let i = 1; i < m; i++) cum[i] = cum[i - 1] + Math.hypot(c[i][0] - c[i - 1][0], c[i][1] - c[i - 1][1]);
  const L = cum[m - 1];
  const n = Math.max(closed ? 4 : 2, Math.round(L / h));
  const step = L / n;
  const N = closed ? n : n + 1;
  const x = new Float64Array(N), y = new Float64Array(N);
  let j = 0;
  for (let i = 0; i < N; i++) {
    if (!closed && i === N - 1) { x[i] = c[m - 1][0]; y[i] = c[m - 1][1]; break; }
    const s = i * step;
    while (j < m - 2 && cum[j + 1] < s) j++;
    const sl = cum[j + 1] - cum[j];
    const t = sl > 0 ? Math.min(1, Math.max(0, (s - cum[j]) / sl)) : 0;
    x[i] = c[j][0] + t * (c[j + 1][0] - c[j][0]);
    y[i] = c[j][1] + t * (c[j + 1][1] - c[j][1]);
  }
  return { x, y, N, step, L };
}

interface Corners { peaks: number[]; flagged: Uint8Array }

/** Deliberate corners: turn between the paths ~1 mm before and ~1 mm after exceeds the threshold. */
function detectCorners(x: Float64Array, y: Float64Array, N: number, closed: boolean, step: number, cornerDeg: number): Corners {
  const flagged = new Uint8Array(N);
  const k = Math.max(1, Math.round(CORNER_SPAN / step));
  if (closed ? N <= 2 * k + 1 : N < 2 * Math.ceil(k / 2) + 3) return { peaks: [], flagged };
  const thr = (cornerDeg * Math.PI) / 180;
  const turn = new Float64Array(N);
  const kmin = Math.ceil(k / 2);
  for (let i = 0; i < N; i++) {
    let a: number, b: number;
    if (closed) { a = (i - k + N * 4) % N; b = (i + k) % N; }
    else {
      const ke = Math.min(k, i, N - 1 - i);
      if (ke < kmin) continue;
      a = i - ke; b = i + ke;
    }
    const ax = x[i] - x[a], ay = y[i] - y[a], bx = x[b] - x[i], by = y[b] - y[i];
    const la = Math.hypot(ax, ay), lb = Math.hypot(bx, by);
    if (la < EPS || lb < EPS) continue;
    const cs = Math.max(-1, Math.min(1, (ax * bx + ay * by) / (la * lb)));
    turn[i] = Math.acos(cs);
    if (turn[i] > thr) flagged[i] = 1;
  }
  const peaks: number[] = [];
  let s0 = 0;
  if (closed) {
    s0 = -1;
    for (let i = 0; i < N; i++) if (!flagged[i]) { s0 = i; break; }
    if (s0 < 0) { // everything flagged: keep one corner at the sharpest place
      let bi = 0;
      for (let i = 1; i < N; i++) if (turn[i] > turn[bi]) bi = i;
      return { peaks: [bi], flagged };
    }
  }
  let cluster: number[] = [];
  const flush = () => {
    if (!cluster.length) return;
    let mx = -1;
    for (const i of cluster) mx = Math.max(mx, turn[i]);
    const ties = cluster.filter((i) => turn[i] >= mx - 1e-9);
    peaks.push(ties[Math.floor(ties.length / 2)]);
    cluster = [];
  };
  for (let t = 0; t < N; t++) {
    const i = closed ? (s0 + t) % N : t;
    if (flagged[i]) cluster.push(i); else flush();
  }
  flush();
  peaks.sort((a, b) => a - b);
  return { peaks, flagged };
}

/** Circumradius of samples i-k, i, i+k (Infinity when straight). */
function radiusAt(px: ArrayLike<number>, py: ArrayLike<number>, i: number, k: number, m: number, cyc: boolean): number {
  let a: number, b: number;
  if (cyc) { a = (((i - k) % m) + m) % m; b = (i + k) % m; }
  else {
    const ke = Math.min(k, i, m - 1 - i);
    if (ke < 2) return Infinity;
    a = i - ke; b = i + ke;
  }
  const x0 = px[a], y0 = py[a], x1 = px[i], y1 = py[i], x2 = px[b], y2 = py[b];
  const area2 = Math.abs((x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0));
  if (area2 < 1e-12) return Infinity;
  const r = (Math.hypot(x1 - x0, y1 - y0) * Math.hypot(x2 - x1, y2 - y1) * Math.hypot(x2 - x0, y2 - y0)) / (2 * area2);
  return Number.isFinite(r) ? r : Infinity;
}

/** Gaussian low-pass in place. Open pieces use point reflection at the ends, so ends stay fixed and nothing shrinks. */
function gaussPiece(px: Float64Array, py: Float64Array, m: number, cyc: boolean, sig: number): void {
  let R = Math.ceil(3 * sig);
  R = cyc ? Math.min(R, Math.floor((m - 1) / 2)) : Math.min(R, m - 1);
  if (R < 1 || (!cyc && m < 3)) return;
  const w = new Float64Array(R + 1);
  let tot = 0;
  for (let j = 0; j <= R; j++) { w[j] = Math.exp((-j * j) / (2 * sig * sig)); tot += j ? 2 * w[j] : w[j]; }
  for (let j = 0; j <= R; j++) w[j] /= tot;
  const nx = new Float64Array(m), ny = new Float64Array(m);
  const last = m - 1;
  for (let i = 0; i < m; i++) {
    if (!cyc && (i === 0 || i === last)) { nx[i] = px[i]; ny[i] = py[i]; continue; }
    let sx = 0, sy = 0;
    for (let j = -R; j <= R; j++) {
      const idx = i + j;
      let vx: number, vy: number;
      if (cyc) { const q = ((idx % m) + m) % m; vx = px[q]; vy = py[q]; }
      else if (idx < 0) { vx = 2 * px[0] - px[-idx]; vy = 2 * py[0] - py[-idx]; }
      else if (idx > last) { const q = 2 * last - idx; vx = 2 * px[last] - px[q]; vy = 2 * py[last] - py[q]; }
      else { vx = px[idx]; vy = py[idx]; }
      const ww = w[Math.abs(j)];
      sx += ww * vx; sy += ww * vy;
    }
    nx[i] = sx; ny[i] = sy;
  }
  px.set(nx); py.set(ny);
}

/** Locally smooth wherever the radius is below the floor, until it is not (or passes run out). */
function relaxPiece(px: Float64Array, py: Float64Array, m: number, cyc: boolean, k: number, minR: number): void {
  if (m < 5) return;
  for (let pass = 0; pass < 80; pass++) {
    const mask = new Uint8Array(m);
    let any = false;
    for (let i = 0; i < m; i++) {
      if (!cyc && (i === 0 || i === m - 1)) continue;
      if (radiusAt(px, py, i, k, m, cyc) < minR) {
        any = true;
        for (let d = -k; d <= k; d++) {
          const q = cyc ? (((i + d) % m) + m) % m : i + d;
          if (q >= (cyc ? 0 : 1) && q <= (cyc ? m - 1 : m - 2)) mask[q] = 1;
        }
      }
    }
    if (!any) return;
    const nx = Float64Array.from(px), ny = Float64Array.from(py);
    for (let i = 0; i < m; i++) {
      if (!mask[i]) continue;
      let a = i - k, b = i + k;
      if (cyc) { a = ((a % m) + m) % m; b %= m; } else { a = Math.max(0, a); b = Math.min(m - 1, b); }
      nx[i] = (px[a] + 2 * px[i] + px[b]) / 4;
      ny[i] = (py[a] + 2 * py[i] + py[b]) / 4;
    }
    px.set(nx); py.set(ny);
  }
}

export function smoothPath(pts: Pt[], closed: boolean, opts: SmoothOptions = {}): Pt[] {
  const sigma = opts.sigma_mm ?? 0.35;
  const minR = opts.min_radius_mm ?? 0.8;
  const maxShift = opts.max_shift_mm ?? 0.3;
  const cornerDeg = opts.corner_deg ?? 55;
  const unchanged = () => pts.map((p) => [p[0], p[1]] as Pt);

  if (pts.length < 3) return unchanged();
  const c = clean(pts, closed);
  if (c.length < (closed ? 4 : 3) || polyLength(c) < 0.5) return unchanged();

  const m = c.length;
  const cum = new Float64Array(m);
  for (let i = 1; i < m; i++) cum[i] = cum[i - 1] + Math.hypot(c[i][0] - c[i - 1][0], c[i][1] - c[i - 1][1]);
  const S = resample(c, closed, STEP);
  const { N, step } = S;
  const x = S.x, y = S.y;

  // --- corners (snapped to the nearest input vertex) ---
  const det = detectCorners(x, y, N, closed, step, cornerDeg);
  const corners = det.peaks.filter((i) => closed || (i > 0 && i < N - 1));
  for (const i of corners) {
    let bd = Infinity, bv = -1;
    for (let v = 0; v < m; v++) {
      const d = Math.hypot(c[v][0] - x[i], c[v][1] - y[i]);
      if (d < bd) { bd = d; bv = v; }
    }
    if (bv >= 0 && bd <= step) { x[i] = c[bv][0]; y[i] = c[bv][1]; }
  }

  // --- smooth the pieces between fixed points ---
  const ox = Float64Array.from(x), oy = Float64Array.from(y);
  const sig = Math.max(0.01, sigma / step);
  const kr = 3;
  const pieces: [number, number, number][] = []; // [start index, length m (incl. both ends), unused]
  const smoothSub = (start: number, len: number, cyc: boolean) => {
    const px = new Float64Array(len), py = new Float64Array(len);
    for (let t = 0; t < len; t++) { const q = (start + t) % N; px[t] = x[q]; py[t] = y[q]; }
    if (sigma > 0) gaussPiece(px, py, len, cyc, sig);
    if (minR > 0) relaxPiece(px, py, len, cyc, kr, minR);
    const lo = cyc ? 0 : 1, hi = cyc ? len : len - 1;
    for (let t = lo; t < hi; t++) { const q = (start + t) % N; ox[q] = px[t]; oy[q] = py[t]; }
  };
  const wholeRing = closed && corners.length === 0;
  if (wholeRing) smoothSub(0, N, true);
  else if (!closed) {
    const fx = [0, ...corners, N - 1];
    for (let j = 0; j + 1 < fx.length; j++) { pieces.push([fx[j], fx[j + 1] - fx[j] + 1, 0]); smoothSub(fx[j], fx[j + 1] - fx[j] + 1, false); }
  } else {
    for (let j = 0; j < corners.length; j++) {
      const a = corners[j], b = corners[(j + 1) % corners.length];
      const len = ((b - a + N) % N || N) + 1;
      pieces.push([a, len, 0]);
      smoothSub(a, len, false);
    }
  }

  // --- hard guarantee: stay within maxShift of the input polyline ---
  const nseg = m - 1;
  const segLen = (j: number) => cum[j + 1] - cum[j];
  const segDist = (px: number, py: number, j: number) => {
    const ax = c[j][0], ay = c[j][1], dx = c[j + 1][0] - ax, dy = c[j + 1][1] - ay;
    const l2 = dx * dx + dy * dy;
    const t = l2 > 0 ? Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / l2)) : 0;
    return Math.hypot(px - (ax + t * dx), py - (ay + t * dy));
  };
  const devAt = (px: number, py: number, s: number) => {
    let lo = 0, hi = nseg - 1;
    while (lo < hi) { const mid = (lo + hi + 1) >> 1; if (cum[mid] <= s) lo = mid; else hi = mid - 1; }
    const jc = lo, W = 1.0 + maxShift;
    let best = segDist(px, py, jc);
    let cnt = 1, acc = s - cum[jc], j = jc;
    while (cnt < nseg) { // backward
      j--; if (j < 0) { if (!closed) break; j = nseg - 1; }
      if (acc > W) break;
      best = Math.min(best, segDist(px, py, j)); acc += segLen(j); cnt++;
    }
    acc = cum[jc + 1] - s; j = jc;
    while (cnt < nseg) { // forward
      j++; if (j >= nseg) { if (!closed) break; j = 0; }
      if (acc > W) break;
      best = Math.min(best, segDist(px, py, j)); acc += segLen(j); cnt++;
    }
    return best;
  };
  const lim = maxShift * 0.999;
  for (let i = 0; i < N; i++) {
    if (ox[i] === x[i] && oy[i] === y[i]) continue;
    const s = Math.min(S.L, i * step);
    if (devAt(ox[i], oy[i], s) <= lim) continue;
    const dx = ox[i] - x[i], dy = oy[i] - y[i];
    let t = 1, ok = false;
    for (let it = 0; it < 8; it++) {
      t *= 0.6;
      if (devAt(x[i] + t * dx, y[i] + t * dy, s) <= lim) { ok = true; break; }
    }
    if (!ok) t = 0;
    ox[i] = x[i] + t * dx; oy[i] = y[i] + t * dy;
  }

  // --- compact output (pieces simplified separately so corners survive) ---
  const take = (start: number, len: number): Pt[] => {
    const a: Pt[] = [];
    for (let t = 0; t < len; t++) { const q = (start + t) % N; a.push([ox[q], oy[q]]); }
    return a;
  };
  let out: Pt[];
  if (wholeRing) {
    out = simplify(take(0, N + 1), SIMPLIFY_TOL);
  } else {
    out = [];
    pieces.forEach(([start, len], j) => {
      const sp = simplify(take(start, len), SIMPLIFY_TOL);
      out.push(...(j ? sp.slice(1) : sp));
    });
    if (closed) {
      const f = out[0];
      out[out.length - 1] = [f[0], f[1]];
    }
  }
  if (out.length < (closed ? 4 : 2)) out = take(0, closed ? N : N).concat(closed ? [[ox[0], oy[0]] as Pt] : []);
  if (!closed) { out[0] = [c[0][0], c[0][1]]; out[out.length - 1] = [c[m - 1][0], c[m - 1][1]]; }
  else { out[0] = [out[0][0], out[0][1]]; out[out.length - 1] = [out[0][0], out[0][1]]; }
  return out;
}

export function pathMetrics(pts: Pt[], closed: boolean, opts: { min_radius_mm?: number; corner_deg?: number } = {}): PathMetrics {
  const minR = opts.min_radius_mm ?? 0.8;
  const cornerDeg = opts.corner_deg ?? 55;
  const c = clean(pts, closed);
  const length_mm = c.length > 1 ? polyLength(c) : 0;
  const none: PathMetrics = { length_mm, corners: 0, min_radius_mm: MAX_RADIUS, tight_mm: 0 };
  if (pts.length < 3 || c.length < (closed ? 4 : 3) || length_mm < 0.5) return none;

  const S = resample(c, closed, STEP / 2);
  const { N, step, x, y } = S;
  const det = detectCorners(x, y, N, closed, step, cornerDeg);
  const peaks = closed ? det.peaks : det.peaks.filter((i) => i > 0 && i < N - 1);
  const kr = Math.max(2, Math.round(RADIUS_SCALE / step));
  const excl = new Uint8Array(N);
  for (let i = 0; i < N; i++) if (det.flagged[i]) excl[i] = 1;
  for (const p of peaks) {
    for (let d = -kr; d <= kr; d++) {
      const q = closed ? (((p + d) % N) + N) % N : p + d;
      if (q >= 0 && q < N) excl[q] = 1;
    }
  }
  // light low-pass so pixel noise and polygon facets do not dominate the 0.5 mm radius estimate
  const sx = Float64Array.from(x), sy = Float64Array.from(y);
  gaussPiece(sx, sy, N, closed, 0.25 / step);
  // signed curvature at the 0.5 mm scale, averaged over +-0.15 mm so alternating pixel noise cancels
  const kap = new Float64Array(N);
  for (let i = 0; i < N; i++) {
    let a: number, b: number;
    if (closed) { a = (((i - kr) % N) + N) % N; b = (i + kr) % N; }
    else { if (i < kr || i > N - 1 - kr) continue; a = i - kr; b = i + kr; }
    const cr = (sx[i] - sx[a]) * (sy[b] - sy[a]) - (sy[i] - sy[a]) * (sx[b] - sx[a]);
    const d = Math.hypot(sx[i] - sx[a], sy[i] - sy[a]) * Math.hypot(sx[b] - sx[i], sy[b] - sy[i]) * Math.hypot(sx[b] - sx[a], sy[b] - sy[a]);
    kap[i] = d > EPS ? (2 * cr) / d : 0;
  }
  const w = Math.max(1, Math.round(0.15 / step));
  let minRad = MAX_RADIUS, tight = 0;
  for (let i = 0; i < N; i++) {
    if (excl[i]) continue;
    if (!closed && (i < kr + w || i > N - 1 - kr - w)) continue;
    let sum = 0;
    for (let j = -w; j <= w; j++) sum += kap[closed ? (((i + j) % N) + N) % N : i + j];
    const k = Math.abs(sum / (2 * w + 1));
    const r = k > 1 / MAX_RADIUS ? 1 / k : MAX_RADIUS;
    if (r < minRad) minRad = r;
    if (r < minR) tight += step;
  }
  return { length_mm, corners: peaks.length, min_radius_mm: Math.min(minRad, MAX_RADIUS), tight_mm: tight };
}
