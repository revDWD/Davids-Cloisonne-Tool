// Geometric checks on a wire pattern: crossings and pinches.
//
// Conventions
//  - Lines are processed in id order, so output does not depend on input order.
//    Ids are assumed unique. `a <= b` in id order; a === b means a self finding.
//  - Consecutive repeated points and non-finite points are dropped first.
//  - Junctions: an end point of a line that lies within 1e-6 mm of another line
//    (a shared end point, or a butt joint onto a mid-segment) is a junction.
//    It is never a crossing, and pinches are ignored within `ignore_mm` of it.
//  - Pinches are found by sampling line `a` (the lower id of a pair) every
//    <= 0.25 mm and measuring the exact distance to the other line's segments,
//    so lengths are accurate to about one sample step. `at` is the midpoint of
//    the closest pair of points. A crossing region is also a pinch (gap 0);
//    callers wanting only "near misses" can filter pinches with gap_mm === 0.
//  - A crossing exactly through a vertex of the other line is not reported.

import type { Pt } from "../engine/arcs";

export interface Line { id: string; points: Pt[] }
export interface Crossing { a: string; b: string; at: Pt }
export interface Pinch { a: string; b: string; at: Pt; gap_mm: number; length_mm: number }

const TOUCH_TOL = 1e-6;

interface Grid { c: number; gx0: number; gy0: number; nx: number; ny: number; cells: Map<number, number[]> }

interface Scene {
  ids: string[];
  nSeg: number;
  x0: Float64Array; y0: Float64Array; x1: Float64Array; y1: Float64Array;
  len: Float64Array; arc0: Float64Array;
  line: Int32Array; idx: Int32Array;
  lineFirst: Int32Array; lineCount: Int32Array;
  pts: Pt[][];
  grid: Grid;
}

function cmpId(a: string, b: string): number { return a < b ? -1 : a > b ? 1 : 0; }

function buildScene(lines: Line[], cellHint: number): Scene {
  const sorted = lines.slice().sort((p, q) => cmpId(p.id, q.id));
  const pts: Pt[][] = sorted.map((l) => {
    const out: Pt[] = [];
    for (const p of l.points) {
      if (!p || !Number.isFinite(p[0]) || !Number.isFinite(p[1])) continue;
      const last = out[out.length - 1];
      if (last && Math.hypot(p[0] - last[0], p[1] - last[1]) < 1e-9) continue;
      out.push([p[0], p[1]]);
    }
    return out;
  });
  let nSeg = 0;
  for (const p of pts) nSeg += Math.max(0, p.length - 1);
  const x0 = new Float64Array(nSeg), y0 = new Float64Array(nSeg);
  const x1 = new Float64Array(nSeg), y1 = new Float64Array(nSeg);
  const len = new Float64Array(nSeg), arc0 = new Float64Array(nSeg);
  const line = new Int32Array(nSeg), idx = new Int32Array(nSeg);
  const lineFirst = new Int32Array(sorted.length), lineCount = new Int32Array(sorted.length);
  let minx = Infinity, miny = Infinity, maxx = -Infinity, maxy = -Infinity;
  let s = 0;
  for (let li = 0; li < pts.length; li++) {
    const p = pts[li];
    lineFirst[li] = s;
    lineCount[li] = Math.max(0, p.length - 1);
    let arc = 0;
    for (let k = 0; k + 1 < p.length; k++, s++) {
      x0[s] = p[k][0]; y0[s] = p[k][1]; x1[s] = p[k + 1][0]; y1[s] = p[k + 1][1];
      len[s] = Math.hypot(x1[s] - x0[s], y1[s] - y0[s]);
      arc0[s] = arc; arc += len[s];
      line[s] = li; idx[s] = k;
      minx = Math.min(minx, x0[s], x1[s]); maxx = Math.max(maxx, x0[s], x1[s]);
      miny = Math.min(miny, y0[s], y1[s]); maxy = Math.max(maxy, y0[s], y1[s]);
    }
  }
  if (nSeg === 0) { minx = miny = 0; maxx = maxy = 1; }
  const c = Math.max(cellHint, (Math.max(maxx - minx, maxy - miny) + 1) / 1000, 1e-3);
  const gx0 = minx - 1e-9, gy0 = miny - 1e-9;
  const nx = Math.floor((maxx - gx0) / c) + 1, ny = Math.floor((maxy - gy0) / c) + 1;
  const grid: Grid = { c, gx0, gy0, nx, ny, cells: new Map() };
  const eps = 1e-9;
  for (let i = 0; i < nSeg; i++) {
    const sxmin = Math.min(x0[i], x1[i]), sxmax = Math.max(x0[i], x1[i]);
    const cx0 = Math.max(0, Math.floor((sxmin - gx0) / c)), cx1 = Math.min(nx - 1, Math.floor((sxmax - gx0) / c));
    const dx = x1[i] - x0[i];
    for (let cx = cx0; cx <= cx1; cx++) {
      const xa = Math.max(sxmin, gx0 + cx * c), xb = Math.min(sxmax, gx0 + (cx + 1) * c);
      let ya: number, yb: number;
      if (Math.abs(dx) < 1e-12) { ya = y0[i]; yb = y1[i]; } else {
        const sl = (y1[i] - y0[i]) / dx;
        ya = y0[i] + (xa - x0[i]) * sl; yb = y0[i] + (xb - x0[i]) * sl;
      }
      const cy0 = Math.max(0, Math.floor((Math.min(ya, yb) - eps - gy0) / c));
      const cy1 = Math.min(ny - 1, Math.floor((Math.max(ya, yb) + eps - gy0) / c));
      for (let cy = cy0; cy <= cy1; cy++) {
        const key = cx * ny + cy;
        const arr = grid.cells.get(key);
        if (arr) arr.push(i); else grid.cells.set(key, [i]);
      }
    }
  }
  return { ids: sorted.map((l) => l.id), nSeg, x0, y0, x1, y1, len, arc0, line, idx, lineFirst, lineCount, pts, grid };
}

function cmpPt(p: Pt, q: Pt): number { return p[0] - q[0] || p[1] - q[1]; }

/** Proper intersections between two different lines, or between non-adjacent segments of the same line.
 *  Touching at a shared end point (a junction), or an end point lying on the other line, is not a crossing. */
export function findCrossings(lines: Line[]): Crossing[] {
  const sc = buildScene(lines, 2);
  const { x0, y0, x1, y1, len, line, idx } = sc;
  const seen = new Set<number>();
  const found: { la: number; lb: number; at: Pt }[] = [];
  for (const cell of sc.grid.cells.values()) {
    for (let i = 0; i < cell.length; i++) {
      const s = cell[i];
      for (let j = i + 1; j < cell.length; j++) {
        const u = cell[j];
        if (line[s] === line[u] && Math.abs(idx[s] - idx[u]) <= 1) continue;
        if (Math.max(x0[s], x1[s]) < Math.min(x0[u], x1[u]) || Math.max(x0[u], x1[u]) < Math.min(x0[s], x1[s])) continue;
        if (Math.max(y0[s], y1[s]) < Math.min(y0[u], y1[u]) || Math.max(y0[u], y1[u]) < Math.min(y0[s], y1[s])) continue;
        const rx = x1[s] - x0[s], ry = y1[s] - y0[s], sx = x1[u] - x0[u], sy = y1[u] - y0[u];
        const d = rx * sy - ry * sx;
        if (Math.abs(d) <= 1e-12 * len[s] * len[u]) continue;
        const qx = x0[u] - x0[s], qy = y0[u] - y0[s];
        const t = (qx * sy - qy * sx) / d, w = (qx * ry - qy * rx) / d;
        if (!(t > 0 && t < 1 && w > 0 && w < 1)) continue;
        const px = x0[s] + t * rx, py = y0[s] + t * ry;
        if (Math.hypot(px - x0[s], py - y0[s]) < TOUCH_TOL || Math.hypot(px - x1[s], py - y1[s]) < TOUCH_TOL ||
            Math.hypot(px - x0[u], py - y0[u]) < TOUCH_TOL || Math.hypot(px - x1[u], py - y1[u]) < TOUCH_TOL) continue;
        const key = Math.min(s, u) * sc.nSeg + Math.max(s, u);
        if (seen.has(key)) continue;
        seen.add(key);
        found.push({ la: Math.min(line[s], line[u]), lb: Math.max(line[s], line[u]), at: [px, py] });
      }
    }
  }
  found.sort((p, q) => p.la - q.la || p.lb - q.lb || cmpPt(p.at, q.at));
  return found.map((f) => ({ a: sc.ids[f.la], b: sc.ids[f.lb], at: f.at }));
}

/** Map from pair key (la * nLines + lb, la <= lb) to the junction points shared by the pair. */
function findJunctions(sc: Scene): Map<number, Pt[]> {
  const out = new Map<number, Pt[]>();
  const nL = sc.ids.length;
  const { grid, x0, y0, x1, y1, len, line, idx } = sc;
  for (let li = 0; li < nL; li++) {
    const p = sc.pts[li];
    if (p.length < 2) continue;
    for (const first of [true, false]) {
      const e = first ? p[0] : p[p.length - 1];
      const cx0 = Math.max(0, Math.floor((e[0] - TOUCH_TOL - grid.gx0) / grid.c));
      const cx1 = Math.min(grid.nx - 1, Math.floor((e[0] + TOUCH_TOL - grid.gx0) / grid.c));
      const cy0 = Math.max(0, Math.floor((e[1] - TOUCH_TOL - grid.gy0) / grid.c));
      const cy1 = Math.min(grid.ny - 1, Math.floor((e[1] + TOUCH_TOL - grid.gy0) / grid.c));
      for (let cx = cx0; cx <= cx1; cx++) for (let cy = cy0; cy <= cy1; cy++) {
        const cell = grid.cells.get(cx * grid.ny + cy);
        if (!cell) continue;
        for (const s of cell) {
          const m = line[s];
          if (m === li && idx[s] === (first ? 0 : sc.lineCount[li] - 1)) continue;
          const dx = x1[s] - x0[s], dy = y1[s] - y0[s];
          const t = Math.min(1, Math.max(0, ((e[0] - x0[s]) * dx + (e[1] - y0[s]) * dy) / (len[s] * len[s])));
          if (Math.hypot(e[0] - (x0[s] + t * dx), e[1] - (y0[s] + t * dy)) >= TOUCH_TOL) continue;
          const key = Math.min(li, m) * nL + Math.max(li, m);
          const arr = out.get(key);
          if (!arr) out.set(key, [[e[0], e[1]]]);
          else if (!arr.some((q) => Math.hypot(q[0] - e[0], q[1] - e[1]) < 1e-9)) arr.push([e[0], e[1]]);
        }
      }
    }
  }
  return out;
}

interface Run { b: number; start: number; end: number; last: number; d2: number; at: Pt }

/** Places where two lines (or two far-apart parts of one line) run closer than min_gap_mm without meeting. */
export function findPinches(lines: Line[], min_gap_mm: number, ignore_mm?: number): Pinch[] {
  const g = min_gap_mm;
  if (!(g > 0) || !Number.isFinite(g)) return [];
  const ignore = ignore_mm === undefined ? 1.5 * g : ignore_mm;
  const sc = buildScene(lines, Math.max(2 * g, 0.5));
  if (sc.nSeg === 0) return [];
  const { grid, x0, y0, x1, y1, len, arc0, line } = sc;
  const nL = sc.ids.length;
  const junc = findJunctions(sc);
  const g2 = g * g, bend = 4 * g;
  const step = Math.min(Math.max(g / 4, 0.02), 0.25);
  const seen = new Int32Array(sc.nSeg);
  let stamp = 0, counter = 0;
  const out: { la: number; lb: number; s: number; p: Pinch }[] = [];

  const hb: number[] = [], hd: number[] = [], hx: number[] = [], hy: number[] = [];

  for (let la = 0; la < nL; la++) {
    const active = new Map<number, Run>();
    const fin = (r: Run) => {
      out.push({ la, lb: r.b, s: r.start, p: { a: sc.ids[la], b: sc.ids[r.b], at: r.at, gap_mm: Math.sqrt(r.d2), length_mm: r.end - r.start } });
    };
    const first = sc.lineFirst[la], cnt = sc.lineCount[la];
    for (let k = 0; k < cnt; k++) {
      const sg = first + k;
      const n = Math.max(1, Math.ceil(len[sg] / step));
      const last = k === cnt - 1 ? n : n - 1;
      for (let m = 0; m <= last; m++) {
        const f = m / n;
        const px = x0[sg] + f * (x1[sg] - x0[sg]), py = y0[sg] + f * (y1[sg] - y0[sg]);
        const arc = arc0[sg] + f * len[sg];
        counter++; stamp++;
        hb.length = 0; hd.length = 0; hx.length = 0; hy.length = 0;
        const cx0 = Math.max(0, Math.floor((px - g - grid.gx0) / grid.c));
        const cx1 = Math.min(grid.nx - 1, Math.floor((px + g - grid.gx0) / grid.c));
        const cy0 = Math.max(0, Math.floor((py - g - grid.gy0) / grid.c));
        const cy1 = Math.min(grid.ny - 1, Math.floor((py + g - grid.gy0) / grid.c));
        for (let cx = cx0; cx <= cx1; cx++) for (let cy = cy0; cy <= cy1; cy++) {
          const cell = grid.cells.get(cx * grid.ny + cy);
          if (!cell) continue;
          for (let ci = 0; ci < cell.length; ci++) {
            const s = cell[ci];
            if (seen[s] === stamp) continue;
            seen[s] = stamp;
            const lb = line[s];
            if (lb < la) continue;
            if (lb === la && arc0[s] + len[s] < arc + bend) continue;
            const dx = x1[s] - x0[s], dy = y1[s] - y0[s];
            const t = Math.min(1, Math.max(0, ((px - x0[s]) * dx + (py - y0[s]) * dy) / (len[s] * len[s])));
            const qx = x0[s] + t * dx, qy = y0[s] + t * dy;
            const d2 = (px - qx) * (px - qx) + (py - qy) * (py - qy);
            if (d2 >= g2) continue;
            if (lb === la && arc0[s] + t * len[s] - arc < bend) continue;
            const J = junc.get(la * nL + lb);
            if (J && J.some((q) => Math.hypot(px - q[0], py - q[1]) < ignore)) continue;
            const h = hb.indexOf(lb);
            if (h < 0) { hb.push(lb); hd.push(d2); hx.push(qx); hy.push(qy); }
            else if (d2 < hd[h]) { hd[h] = d2; hx[h] = qx; hy[h] = qy; }
          }
        }
        for (let h = 0; h < hb.length; h++) {
          const r = active.get(hb[h]);
          const at: Pt = [(px + hx[h]) / 2, (py + hy[h]) / 2];
          if (!r) active.set(hb[h], { b: hb[h], start: arc, end: arc, last: counter, d2: hd[h], at });
          else {
            r.end = arc; r.last = counter;
            if (hd[h] < r.d2) { r.d2 = hd[h]; r.at = at; }
          }
        }
        for (const [b, r] of active) if (r.last !== counter) { fin(r); active.delete(b); }
      }
    }
    for (const r of active.values()) fin(r);
  }
  out.sort((p, q) => p.la - q.la || p.lb - q.lb || p.s - q.s);
  return out.map((o) => o.p);
}
