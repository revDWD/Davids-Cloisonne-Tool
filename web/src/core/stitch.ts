// Order the walls of one chained wire into one continuous polyline (used by the manufacturability
// review). Kept from the card app's scad.ts; the build wires in wires.ts do not use it.
import type { Pt, Wall } from "./graph";

export interface ScadWire {
  /** wire polyline in art-window millimetres, one continuous path (closed loops repeat the first point) */
  points: Pt[];
  closed: boolean;
  walls: string[];
}

const key = (p: Pt) => p[0].toFixed(3) + "," + p[1].toFixed(3);

/** Order the walls of one chained wire into one continuous polyline. A chain is a path or a
 *  cycle (each junction end has at most one partner). The join point of two walls is written once. */
export function stitch(walls: Wall[]): ScadWire {
  const ids = walls.map((w) => w.id);
  if (walls.length === 1) {
    const w = walls[0], pts = w.points.map((p) => [p[0], p[1]] as Pt);
    const closed = w.closed || key(pts[0]) === key(pts[pts.length - 1]);
    if (closed && key(pts[0]) !== key(pts[pts.length - 1])) pts.push([pts[0][0], pts[0][1]]);
    return { points: pts, closed: closed && pts.length > 2, walls: ids };
  }
  const ends = new Map<string, number[]>();
  walls.forEach((w, i) => {
    for (const p of [w.points[0], w.points[w.points.length - 1]]) ends.set(key(p), [...(ends.get(key(p)) ?? []), i]);
  });
  const start = walls.findIndex((w) => (ends.get(key(w.points[0])) ?? []).length === 1);
  // open chain: begin at a wall with a loose end, oriented so that loose end comes first
  let first = 0, flip = false;
  if (start >= 0) first = start;
  else {
    const j = walls.findIndex((w) => (ends.get(key(w.points[w.points.length - 1])) ?? []).length === 1);
    if (j >= 0) { first = j; flip = true; }
  }
  const used = new Set<number>([first]);
  const out: Pt[] = (flip ? [...walls[first].points].reverse() : walls[first].points).map((p) => [p[0], p[1]] as Pt);
  for (;;) {
    const tail = key(out[out.length - 1]);
    const next = (ends.get(tail) ?? []).find((i) => !used.has(i));
    if (next === undefined) break;
    used.add(next);
    const w = walls[next];
    const seg = key(w.points[0]) === tail ? w.points : [...w.points].reverse();
    for (let i = 1; i < seg.length; i++) out.push([seg[i][0], seg[i][1]]);
  }
  // anything unreached (should not happen for a chain) is appended as-is rather than lost
  if (used.size < walls.length) throw new Error("wire walls do not form one continuous chain");
  const closed = out.length > 2 && key(out[0]) === key(out[out.length - 1]);
  return { points: out, closed, walls: ids };
}
