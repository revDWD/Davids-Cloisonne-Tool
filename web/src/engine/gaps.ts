// Gap suggestions: a line that stops just short of another line (or of the frame) leaves two
// areas joined. Find line ends, look along their direction, and propose the bridge.
import { thin } from "./raster";
import { strokeWidth, type Ink } from "./outline";
import type { Pt } from "./arcs";

export interface Gap { from: Pt; to: Pt; length_mm: number }     // millimetres

export function suggestGaps(ink: Ink, maxGapMm = 2.5): Gap[] {
  const { data, width: w, height: h, mm_per_px: mm } = ink;
  const sk = thin(data, w, h), reach = maxGapMm / mm;
  const back = Math.round(2 * strokeWidth(ink)) + 4;              // a real line end has this much line behind it
  const on = (x: number, y: number) => (x >= 0 && y >= 0 && x < w && y < h && sk[y * w + x] === 1 ? 1 : 0);
  const RING: Pt[] = [[0, -1], [1, -1], [1, 0], [1, 1], [0, 1], [-1, 1], [-1, 0], [-1, -1]];
  /** Crossing number: 1 at a line end, 2 along a line, 3 or more at a junction. */
  const crossings = (x: number, y: number) => {
    let n = 0;
    for (let k = 0; k < 8; k++) if (!on(x + RING[k][0], y + RING[k][1]) && on(x + RING[(k + 1) % 8][0], y + RING[(k + 1) % 8][1])) n++;
    return n;
  };
  const nbrs = (x: number, y: number) => RING.map(([dx, dy]): Pt => [x + dx, y + dy]).filter(([a, b]) => on(a, b));
  // line ends, with the direction the line was travelling when it stopped
  const ends: { x: number; y: number; ux: number; uy: number }[] = [];
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      if (!sk[y * w + x] || crossings(x, y) !== 1) continue;
      let cx = x, cy = y, steps = 0;
      const seen = new Set([y * w + x]);
      while (steps < back) {                                       // a spur left by thinning meets a junction first
        const nb = nbrs(cx, cy).filter(([a, b]) => !seen.has(b * w + a));
        if (!nb.length || crossings(cx, cy) >= 3) break;
        for (const [a, b] of nb) seen.add(b * w + a);                // skeletons have staircase corners
        [cx, cy] = nb[0]; steps++;
      }
      if (steps < back) continue;
      const d = Math.hypot(x - cx, y - cy);
      ends.push({ x, y, ux: (x - cx) / d, uy: (y - cy) / d });
    }
  const gaps: Gap[] = [];
  const add = (x0: number, y0: number, x1: number, y1: number) => {
    const from: Pt = [(x0 + 0.5) * mm, (y0 + 0.5) * mm], to: Pt = [(x1 + 0.5) * mm, (y1 + 0.5) * mm];
    gaps.push({ from, to, length_mm: Math.hypot(to[0] - from[0], to[1] - from[1]) });
  };
  // 1. two line ends close to each other: join them, whatever way they point
  const paired = new Set<number>();
  for (let i = 0; i < ends.length; i++) {
    if (paired.has(i)) continue;
    let best = -1, bd = reach;
    for (let j = i + 1; j < ends.length; j++) {
      const dx = ends[j].x - ends[i].x, dy = ends[j].y - ends[i].y, d = Math.hypot(dx, dy) || 1;
      // each end must be heading broadly towards the other, not away from it
      const fi = (ends[i].ux * dx + ends[i].uy * dy) / d, fj = -(ends[j].ux * dx + ends[j].uy * dy) / d;
      if (!paired.has(j) && d < bd && fi > 0 && fj > 0) { bd = d; best = j; }
    }
    if (best < 0) continue;
    // only if the straight path between them is clear of ink (otherwise they are two sides of one line)
    const a = ends[i], b = ends[best];
    let clear = 0;
    for (let t = 0.15; t <= 0.85; t += 0.05) if (!data[Math.round(a.y + (b.y - a.y) * t) * w + Math.round(a.x + (b.x - a.x) * t)]) clear++;
    if (clear < 8) continue;
    paired.add(i); paired.add(best);
    add(a.x, a.y, b.x, b.y);
  }
  // 2. a line end that stops just short of another line or of the frame: carry on straight
  ends.forEach((e, i) => {
    if (paired.has(i)) return;
    let left = false;
    for (let t = 1; t <= reach + 4; t += 0.5) {
      const fx = e.x + e.ux * t, fy = e.y + e.uy * t, ix = Math.round(fx), iy = Math.round(fy);
      const hit = ix < 0 || iy < 0 || ix >= w || iy >= h || data[iy * w + ix] === 1;
      if (!hit) { left = true; continue; }
      if (left) add(e.x, e.y, fx + e.ux * 1.5, fy + e.uy * 1.5);
      if (left) break;
    }
  });
  return gaps;
}
