// Outline drawing -> design graph, in the browser. Port of engine/pcengine/outline.py.
// Input is an ink mask (1 = line); everything the user draws later is added to that mask
// and this runs again, so there is one mechanism for the original lines and for edits.
import { chaikin, length, simplify, traceArcs, type Pt } from "./arcs";
import { chamfer, label4, nearestFill, thin } from "./raster";
import { smoothPath } from "./smooth";
import { findCrossings } from "../core/checks";
import type { Cell, Design, Wall } from "../core/graph";

export const WINDOW_MM: [number, number] = [47.0, 36.0];      // V1 art window (centre-line of the window frame)
export const MIN_CELL_MM2 = 3.0;                               // ASSUMED (V1): smaller cells cannot be filled (a review warning)
export const DEFAULT_CELL_MM2 = 0.4;                           // where the detail slider starts (owner, 2026-12: start rich, dial down)
export const MIN_WIDTH_MM = 1.1;                               // ASSUMED (V1 min gap): narrower cells cannot be filled
export const STAND_SAGITTA_MM = 0.5;                           // ASSUMED: a free wire bowed less than this will not stand

/** How far a path bows away from the straight line between its ends. */
export function sagitta(p: Pt[]): number {
  const [ax, ay] = p[0], [bx, by] = p[p.length - 1], dx = bx - ax, dy = by - ay, n = Math.hypot(dx, dy);
  let m = 0;
  for (const [x, y] of p) m = Math.max(m, n > 0 ? Math.abs((x - ax) * dy - (y - ay) * dx) / n : Math.hypot(x - ax, y - ay));
  return m;
}

export interface Ink { data: Uint8Array; width: number; height: number; mm_per_px: number }

/** Median line thickness in pixels. */
export function strokeWidth(ink: Ink): number {
  const { data, width: w, height: h } = ink;
  const inv = new Uint8Array(data.length);
  for (let i = 0; i < inv.length; i++) inv[i] = data[i] ? 0 : 1;
  const d = chamfer(inv, w, h), v: number[] = [];
  for (let i = 0; i < data.length; i++) if (data[i]) v.push(d[i]);
  if (!v.length) return 2;
  v.sort((a, b) => a - b);
  return Math.max(2, 2 * v[v.length >> 1]);
}

/** Smoothing for the optional styling pass: stronger low-pass, larger minimum radius, corners
 *  up to a right angle rounded off, and more freedom to leave the drawn line. Experimental. */
export const STYLE_SMOOTH = { sigma_mm: 0.9, min_radius_mm: 1.6, max_shift_mm: 0.8, corner_deg: 100 };

export function interpretOutline(ink: Ink, opts: { simplify_mm?: number; styled?: boolean } = {}): Design {
  const { width: w, height: h, mm_per_px: mm } = ink;
  const tol = (opts.simplify_mm ?? 0.12) / mm;
  // Solid black shapes (a filled eye, a pupil) are areas, not very thick lines: hollow them
  // out, leaving a normal line round the edge, so each becomes a cell of its own.
  const sw = strokeWidth(ink), solid = new Uint8Array(w * h);
  const white = new Uint8Array(w * h);
  for (let i = 0; i < white.length; i++) white[i] = ink.data[i] ? 0 : 1;
  const depth = chamfer(white, w, h), core = new Uint8Array(w * h);
  let anyCore = false;
  // a shape counts as solid only where it is more than four line-widths thick, so a bold
  // outline drawn two or three times heavier than the rest stays a line
  for (let i = 0; i < core.length; i++) if (depth[i] > 2 * sw) { core[i] = 1; anyCore = true; }
  let data = ink.data;
  if (anyCore) {
    const toCore = chamfer(core, w, h);
    data = Uint8Array.from(ink.data);
    for (let i = 0; i < data.length; i++) if (data[i] && toCore[i] <= 1.5 * sw) { data[i] = 0; white[i] = 1; solid[i] = 1; }
  }
  const cc = label4(white, w, h);
  // specks under 0.2 mm2 belong to the line work
  const minPx = 0.2 / (mm * mm), remap = new Int32Array(cc.areas.length);
  let n = 0;
  for (let i = 1; i < cc.areas.length; i++) if (cc.areas[i] >= minPx) remap[i] = ++n;
  if (!n) throw new Error("no enclosed areas found in the drawing");
  const labels = cc.labels;
  for (let i = 0; i < labels.length; i++) labels[i] = remap[labels[i]];
  nearestFill(labels, w, h);

  const area = new Float64Array(n + 1), sx = new Float64Array(n + 1), sy = new Float64Array(n + 1);
  const dark = new Float64Array(n + 1);
  for (let y = 0, i = 0; y < h; y++) for (let x = 0; x < w; x++, i++) { const l = labels[i]; area[l]++; sx[l] += x; sy[l] += y; dark[l] += solid[i]; }
  const cells: Cell[] = [];
  for (let id = 1; id <= n; id++)
    cells.push({ id, color: dark[id] > area[id] / 2 ? "#2b2b2b" : tint(id), area_mm2: area[id] * mm * mm, centroid: [(sx[id] / area[id]) * mm, (sy[id] / area[id]) * mm] });

  const arcs = traceArcs(labels, w, h);
  const walls: Wall[] = [], rough: { pts: Pt[]; island: boolean }[] = [];
  const wallPx = new Uint8Array(w * h);
  const border: Map<number, number>[] = Array.from({ length: n + 1 }, () => new Map());
  for (const arc of arcs) {
    for (const [x, y] of arc.pts) wallPx[Math.min(h - 1, y) * w + Math.min(w - 1, x)] = 1;
    if (arc.a === 0) continue;                                   // the window frame is not an art wall
    const len = length(arc.pts);
    border[arc.a].set(arc.b, (border[arc.a].get(arc.b) ?? 0) + len);
    border[arc.b].set(arc.a, (border[arc.b].get(arc.a) ?? 0) + len);
    // bend-aware smoothing: wobble goes, deliberate corners and the junction ends stay
    // small closed shapes (an eye) are not styled: heavy smoothing would shrink them
    const style = opts.styled && !(arc.island && length(arc.pts) * mm < 20) ? STYLE_SMOOTH : undefined;
    const p = smoothPath(arc.pts.map(([x, y]): Pt => [x * mm, y * mm]), arc.island, style);
    walls.push({ id: `w${walls.length + 1}`, a: arc.a, b: arc.b, level: 0, closed: arc.island, free: false, length_mm: length(p), points: p });
    rough.push(arc);
  }
  // Smoothing moves neighbouring walls independently. If two of them now cross, put those
  // two back to the plain traced line, which cannot cross.
  for (let pass = 0; pass < 3; pass++) {
    const bad = new Set(findCrossings(walls).flatMap((c) => [c.a, c.b]));
    if (!bad.size) break;
    walls.forEach((wl, i) => {
      if (!bad.has(wl.id)) return;
      // first retreat from styling to plain smoothing, then to the traced line
      wl.points = pass === 0 && opts.styled ? smoothPath(rough[i].pts.map(([x, y]): Pt => [x * mm, y * mm]), rough[i].island)
        : chaikin(simplify(rough[i].pts, tol), 2, rough[i].island).map(([x, y]): Pt => [x * mm, y * mm]);
      wl.length_mm = length(wl.points);
    });
  }
  // widest point of each cell: a sliver between two close lines is small however long it is
  const dist = chamfer(wallPx, w, h), width = new Float64Array(n + 1);
  for (let i = 0; i < dist.length; i++) if (dist[i] > width[labels[i]]) width[labels[i]] = dist[i];
  for (let id = 1; id <= n; id++) width[id] *= 2 * mm;
  assignLevels(walls, sizeTree(n, area, width, border, mm), n);

  // free strokes: ink that is not near any wall, thinned to a line
  const default_level = Math.sqrt(DEFAULT_CELL_MM2);
  const r = Math.round(sw * 1.5) + 1;
  const loose = new Uint8Array(w * h);
  for (let i = 0; i < loose.length; i++) loose[i] = data[i] && dist[i] > r ? 1 : 0;
  for (const path of strokes(thin(loose, w, h), w, h)) {
    const p = smoothPath(path.map(([x, y]): Pt => [x * mm, y * mm]), false, opts.styled ? STYLE_SMOOTH : undefined);
    // A line that branches off an outline was cut back from it when the loose ink was
    // separated. Carry each such end on to the wall so it butts against it, as drawn.
    const reach = (r + 4) * mm;
    for (const end of [0, p.length - 1]) {
      let best: Pt | null = null, bd = reach;
      for (const wl of walls) {
        if (wl.free) continue;
        for (let i = 1; i < wl.points.length; i++) {
          const [ax, ay] = wl.points[i - 1], [bx, by] = wl.points[i], dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy;
          const t = l2 ? Math.max(0, Math.min(1, ((p[end][0] - ax) * dx + (p[end][1] - ay) * dy) / l2)) : 0;
          const q: Pt = [ax + t * dx, ay + t * dy], d = Math.hypot(p[end][0] - q[0], p[end][1] - q[1]);
          if (d < bd) { bd = d; best = q; }
        }
      }
      if (best) { if (end === 0) p.unshift(best); else p.push(best); }
    }
    const len = length(p);
    if (len < 1) continue;
    const [mx, my] = path[path.length >> 1];
    const cell = labels[Math.min(h - 1, Math.floor(my)) * w + Math.min(w - 1, Math.floor(mx))];
    // A curved wire stands on its edge; a straight one falls over. Lines that cannot stand
    // start hidden (just below the default level) and come back with the slider or a tap.
    const stands = sagitta(p) >= STAND_SAGITTA_MM && len >= 4;
    const level = stands ? len / 3 : Math.min(len / 3, default_level * 0.99);
    walls.push({ id: `w${walls.length + 1}`, a: cell, b: cell, level, closed: false, free: true, length_mm: len, points: p });
  }

  return {
    schema: "design-graph/0.3", kind: "outline",
    window_mm: [w * mm, h * mm], cells, walls, default_level,
    max_level: Math.max(default_level, ...walls.map((x) => x.level)),
    label_map: { width: w, height: h, mm_per_px: mm, labels },
    stroke_px: sw, warnings: [],
  };
}

/** No colour in an outline: pale tints that tell neighbours apart. */
function tint(id: number): string {
  const hue = ((id * 0.618034) % 1) * 360;
  return `hsl(${hue.toFixed(0)} 55% 86%)`;
}

type Merge = [a: number, b: number, id: number, level: number];

/** Merge the smallest cell into the neighbour with the longest shared border, repeatedly.
 *  level = sqrt(area of the absorbed cell in mm2), kept non-decreasing. */
function sizeTree(n: number, areaPx: Float64Array, widthMm: Float64Array, border: Map<number, number>[], mm: number): Merge[] {
  // "size" of a cell in mm: sqrt(area), or the same measure for the largest circle that fits
  // in it if that is smaller, so a long thin sliver counts as small
  const K = Math.sqrt(Math.PI) / 2;                              // a cell is no bigger than the circle that fits inside it
  const area = new Map<number, number>(), wid = new Map<number, number>(), nb = new Map<number, Map<number, number>>();
  for (let i = 1; i <= n; i++) { area.set(i, areaPx[i] * mm * mm); wid.set(i, widthMm[i]); nb.set(i, new Map(border[i])); }
  const size = (i: number) => Math.min(Math.sqrt(area.get(i)!), K * wid.get(i)!);
  const merges: Merge[] = [];
  let next = n + 1, level = 0;
  while (area.size > 1) {
    let s = -1;
    for (const i of area.keys()) if (nb.get(i)!.size && (s < 0 || size(i) < size(s))) s = i;
    if (s < 0) break;
    let t = -1, best = -1;
    for (const [m, len] of nb.get(s)!) if (len > best) { best = len; t = m; }
    level = Math.max(level, size(s));
    const id = next++, joined = new Map<number, number>();
    for (const k of [s, t]) {
      for (const [m, len] of nb.get(k)!) if (m !== s && m !== t) { joined.set(m, (joined.get(m) ?? 0) + len); nb.get(m)!.delete(k); }
      nb.delete(k);
    }
    area.set(id, area.get(s)! + area.get(t)!); wid.set(id, Math.max(wid.get(s)!, wid.get(t)!));
    area.delete(s); area.delete(t); wid.delete(s); wid.delete(t);
    nb.set(id, joined);
    for (const [m, len] of joined) nb.get(m)!.set(id, len);
    merges.push([s, t, id, level]);
  }
  return merges;
}

/** level of a wall = merge level at which the cells on its two sides become one. */
function assignLevels(walls: Wall[], merges: Merge[], n: number): void {
  const rep = Array.from({ length: n + 1 }, (_, i) => i), leaf = new Map<number, number>();
  const find = (i: number): number => { while (rep[i] !== i) i = rep[i] = rep[rep[i]]; return i; };
  let pending = walls;
  for (const [a, b, id, level] of merges) {
    const la = leaf.get(a) ?? a, lb = leaf.get(b) ?? b;
    leaf.set(id, la);
    rep[find(lb)] = find(la);
    pending = pending.filter((wl) => (find(wl.a) === find(wl.b) ? ((wl.level = level), false) : true));
  }
  const top = merges.length ? merges[merges.length - 1][3] : 0;
  for (const wl of pending) wl.level = top + 1;
}

/** Ordered pixel paths of a 1 px skeleton; branches come out as separate paths. */
export function strokes(skel: Uint8Array, w: number, h: number): Pt[][] {
  const todo = new Set<number>();
  for (let i = 0; i < skel.length; i++) if (skel[i]) todo.add(i);
  const nbrs = (p: number) => {
    const x = p % w, y = (p - x) / w, out: number[] = [];
    for (let dy = -1; dy <= 1; dy++)
      for (let dx = -1; dx <= 1; dx++) {
        if (!dx && !dy) continue;
        const X = x + dx, Y = y + dy;
        if (X >= 0 && Y >= 0 && X < w && Y < h && todo.has(Y * w + X)) out.push(Y * w + X);
      }
    return out;
  };
  const out: Pt[][] = [];
  while (todo.size) {
    let start = -1;
    for (const p of todo) { if (start < 0) start = p; if (nbrs(p).length === 1) { start = p; break; } }
    const path = [start];
    todo.delete(start);
    for (;;) {
      const cur = path[path.length - 1], nb = nbrs(cur);
      if (!nb.length) break;
      const nx = nb.find((p) => Math.abs((p % w) - (cur % w)) + Math.abs(Math.floor(p / w) - Math.floor(cur / w)) === 1) ?? nb[0];
      path.push(nx);
      todo.delete(nx);
    }
    if (path.length >= 4) out.push(path.map((p): Pt => [(p % w) + 0.5, Math.floor(p / w) + 0.5]));
  }
  return out;
}
