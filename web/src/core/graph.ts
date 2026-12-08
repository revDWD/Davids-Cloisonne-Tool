// The design graph and the editing model. No DOM in this file.
// The wire rule mirrors engine/pcengine/graph.py (the Python reference).

export type Pt = [number, number];
export interface Cell { id: number; color: string; area_mm2: number; centroid: Pt }
export interface Wall {
  id: string; a: number; b: number; level: number;
  closed: boolean; free: boolean; length_mm: number; points: Pt[];
}
export interface Design {
  schema: string;
  kind: "outline" | "colour";
  window_mm: [number, number];
  cells: Cell[];
  walls: Wall[];
  default_level: number;
  max_level: number;
  label_map: { width: number; height: number; mm_per_px: number; labels: Int32Array };
  stroke_px: number;
  warnings: { code: string; message: string }[];
}

/** An edit is data: it can be logged, replayed, undone and stored in the project file.
 *  Edits name places (millimetres in the art window), not ids, because drawing a line
 *  re-derives the design and ids do not survive that. */
export type Op =
  | { op: "set_level"; level: number }
  | { op: "set_wall"; at: Pt; wire: boolean }       // pin the line nearest `at` on or off
  | { op: "reset_wall"; at: Pt }
  | { op: "add_stroke"; points: Pt[] }              // draw a wire: closes a gap, splits a cell, or stands free
  | { op: "merge"; a: Pt; b: Pt }                   // remove every wire between the cells at a and b
  | { op: "set_color"; at: Pt; color: string }
  | { op: "set_style"; on: boolean };           // the optional cloisonné styling pass

const isPt = (p: unknown): p is Pt => Array.isArray(p) && p.length === 2 && p.every((v) => Number.isFinite(v) && Math.abs(v) < 1000);

/** True if `o` is a well-formed op. Project files are untrusted input. */
export function validOp(o: unknown): o is Op {
  const x = o as Record<string, unknown> | null;
  if (!x || typeof x !== "object") return false;
  switch (x.op) {
    case "set_level": return Number.isFinite(x.level);
    case "set_style": return typeof x.on === "boolean";
    case "set_wall": return isPt(x.at) && typeof x.wire === "boolean";
    case "reset_wall": return isPt(x.at);
    case "add_stroke": return Array.isArray(x.points) && x.points.length >= 2 && x.points.length <= 5000 && x.points.every(isPt);
    case "merge": return isPt(x.a) && isPt(x.b);
    case "set_color": return isPt(x.at) && typeof x.color === "string" && /^#[0-9a-f]{6}$/i.test(x.color);
    default: return false;
  }
}

export interface EditState {
  level: number;
  overrides: Map<string, boolean>;
  colors: Map<number, string>;      // base cell id -> user colour
  unresolved: number;               // edits whose place no longer matches anything
}

/** Whether the styling pass is on after these ops. */
export const styledOf = (ops: readonly Op[]): boolean => ops.reduce((v, o) => (o.op === "set_style" ? o.on : v), false);

export const strokesOf = (ops: readonly Op[]): Pt[][] =>
  ops.flatMap((o) => (o.op === "add_stroke" ? [o.points] : []));

function distToWall(w: Wall, p: Pt): number {
  let best = Infinity;
  for (let i = 1; i < w.points.length; i++) {
    const [ax, ay] = w.points[i - 1], [bx, by] = w.points[i];
    const dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy;
    const t = l2 ? Math.max(0, Math.min(1, ((p[0] - ax) * dx + (p[1] - ay) * dy) / l2)) : 0;
    best = Math.min(best, Math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy));
  }
  return best;
}

/** The point half way along a polyline, by length. Never an end point, so it names its wall. */
export function midpoint(pts: Pt[]): Pt {
  let total = 0;
  for (let i = 1; i < pts.length; i++) total += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
  let run = 0;
  for (let i = 1; i < pts.length; i++) {
    const seg = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
    if (run + seg >= total / 2 && seg > 0) {
      const t = (total / 2 - run) / seg;
      return [pts[i - 1][0] + t * (pts[i][0] - pts[i - 1][0]), pts[i - 1][1] + t * (pts[i][1] - pts[i - 1][1])];
    }
    run += seg;
  }
  return pts[0];
}

/** The wall nearest a point, within `reach` mm. */
export function wallAt(design: Design, p: Pt, reach = 1.5): Wall | undefined {
  let best: Wall | undefined, d = reach;
  for (const w of design.walls) { const k = distToWall(w, p); if (k < d) { d = k; best = w; } }
  return best;
}

/** The base cell under a point (0 if outside). */
export function cellAt(design: Design, p: Pt): number {
  const m = design.label_map, x = Math.floor(p[0] / m.mm_per_px), y = Math.floor(p[1] / m.mm_per_px);
  return x < 0 || y < 0 || x >= m.width || y >= m.height ? 0 : m.labels[y * m.width + x];
}

/** Apply the ops to a design. The design must already include every add_stroke
 *  (see session.ts); this resolves the place-based edits against it. */
export function replay(design: Design, ops: readonly Op[]): EditState {
  const s: EditState = { level: design.default_level, overrides: new Map(), colors: new Map(), unresolved: 0 };
  for (const o of ops) {
    if (o.op === "set_level") s.level = o.level;
    else if (o.op === "set_wall" || o.op === "reset_wall") {
      const w = wallAt(design, o.at);
      if (!w) s.unresolved++;
      else if (o.op === "set_wall") s.overrides.set(w.id, o.wire);
      else s.overrides.delete(w.id);
    } else if (o.op === "merge") {
      const g = cellGroups(design, s), ga = g.get(cellAt(design, o.a)), gb = g.get(cellAt(design, o.b));
      let hit = 0;
      if (ga !== undefined && gb !== undefined && ga !== gb)
        for (const w of design.walls) {
          const x = g.get(w.a), y = g.get(w.b);
          if ((x === ga && y === gb) || (x === gb && y === ga)) { s.overrides.set(w.id, false); hit++; }
        }
      if (!hit) s.unresolved++;                                    // not neighbours, or already one cell
    } else if (o.op === "set_color") {
      const c = cellAt(design, o.at);
      if (!c) { s.unresolved++; continue; }
      const g = cellGroups(design, s), gc = g.get(c);
      for (const cell of design.cells) if (g.get(cell.id) === gc) s.colors.set(cell.id, o.color);
    }
  }
  return s;
}

export function isWire(w: Wall, s: EditState): boolean {
  return s.overrides.get(w.id) ?? w.level > s.level;
}

/** base cell id -> group id: cells joined across every wall that is not wire. */
export function cellGroups(design: Design, s: EditState): Map<number, number> {
  const rep = new Map<number, number>(design.cells.map((c) => [c.id, c.id]));
  const find = (i: number): number => {
    let r = i;
    while (rep.get(r)! !== r) r = rep.get(r)!;
    while (rep.get(i)! !== r) { const n = rep.get(i)!; rep.set(i, r); i = n; }
    return r;
  };
  for (const w of design.walls) if (!w.free && !isWire(w, s)) rep.set(find(w.b), find(w.a));
  return new Map(design.cells.map((c) => [c.id, find(c.id)]));
}

export interface Group { id: number; area_mm2: number; color: string; painted: boolean; at: Pt }

/** One entry per colour cell. Colour and marker position come from its largest member,
 *  a user-painted member winning over an unpainted one. */
export function groupInfo(design: Design, groups: Map<number, number>, s: EditState): Map<number, Group> {
  const out = new Map<number, Group>(), lead = new Map<number, number>();
  for (const c of design.cells) {
    const g = groups.get(c.id)!, painted = s.colors.has(c.id);
    const info = out.get(g) ?? { id: g, area_mm2: 0, color: c.color, painted: false, at: c.centroid };
    info.area_mm2 += c.area_mm2;
    const rank = c.area_mm2 + (painted ? 1e9 : 0);
    if (rank > (lead.get(g) ?? -1)) {
      lead.set(g, rank);
      info.color = s.colors.get(c.id) ?? c.color; info.painted = painted; info.at = c.centroid;
    }
    out.set(g, info);
  }
  return out;
}

export interface Wire { walls: string[]; length_mm: number }

/** Chain wire walls into wires. At a junction the two straightest wire ends continue
 *  as one wire (a wire runs through a T; the stem butts against it); an end with no
 *  partner within 60 degrees of straight stops there. */
export function chainWires(design: Design, s: EditState): Wire[] {
  const walls = design.walls.filter((w) => isWire(w, s));
  const rep = new Map<string, string>(walls.map((w) => [w.id, w.id]));
  const find = (i: string): string => { while (rep.get(i)! !== i) i = rep.get(i)!; return i; };
  type End = { wall: string; dir: Pt };
  const ends = new Map<string, End[]>();
  const heading = (pts: Pt[], from: number, step: number): Pt => {
    const p0 = pts[from];
    let i = from + step;
    while (i + step >= 0 && i + step < pts.length && Math.hypot(pts[i][0] - p0[0], pts[i][1] - p0[1]) < 1) i += step;
    const d = Math.hypot(pts[i][0] - p0[0], pts[i][1] - p0[1]) || 1;
    return [(pts[i][0] - p0[0]) / d, (pts[i][1] - p0[1]) / d];
  };
  for (const w of walls) {
    if (w.closed || w.free || w.points.length < 2) continue;
    const n = w.points.length - 1;
    for (const [at, step] of [[0, 1], [n, -1]] as const) {
      const k = w.points[at][0].toFixed(3) + "," + w.points[at][1].toFixed(3);
      ends.set(k, [...(ends.get(k) ?? []), { wall: w.id, dir: heading(w.points, at, step) }]);
    }
  }
  for (const list of ends.values()) {
    const pairs: [number, number, number][] = [];
    for (let i = 0; i < list.length; i++)
      for (let j = i + 1; j < list.length; j++)
        pairs.push([list[i].dir[0] * list[j].dir[0] + list[i].dir[1] * list[j].dir[1], i, j]);   // -1 = straight through
    pairs.sort((x, y) => x[0] - y[0]);
    const taken = new Set<number>();
    for (const [dot, i, j] of pairs) {
      if (taken.has(i) || taken.has(j)) continue;
      if (list.length > 2 && dot > -0.5) break;
      taken.add(i); taken.add(j);
      if (find(list[i].wall) !== find(list[j].wall)) rep.set(find(list[j].wall), find(list[i].wall));
    }
  }
  const out = new Map<string, Wire>();
  for (const w of walls) {
    const r = find(w.id);
    const wire = out.get(r) ?? { walls: [], length_mm: 0 };
    wire.walls.push(w.id); wire.length_mm += w.length_mm;
    out.set(r, wire);
  }
  return [...out.values()];
}

/** The distinct wall levels, ascending: the stops of the detail slider. */
export function levelStops(design: Design): number[] {
  return [...new Set([0, design.default_level, ...design.walls.map((w) => w.level)])].sort((a, b) => a - b);
}

export class History {
  ops: Op[] = [];
  private undone: Op[] = [];
  /** coalesce: this op continues the same slider drag as the previous one. */
  push(o: Op, coalesce = false) {
    const last = this.ops[this.ops.length - 1];
    if (coalesce && o.op === "set_level" && last?.op === "set_level") this.ops[this.ops.length - 1] = o;
    else this.ops.push(o);
    this.undone = [];
  }
  undo() { const o = this.ops.pop(); if (o) this.undone.push(o); return !!o; }
  redo() { const o = this.undone.pop(); if (o) this.ops.push(o); return !!o; }
  reset(ops: Op[]) { this.ops = [...ops]; this.undone = []; }
  get canUndo() { return this.ops.length > 0; }
  get canRedo() { return this.undone.length > 0; }
}
