// Wires for the build. No DOM. Built from the design's wire walls, each wall used exactly once,
// as ordered polylines (docs/FIRST_BUILD.md: the harness once retraced walls and printed wires up to
// 30% too long). It never throws on odd topology: it degrades and records a note.
import { isWire, type Design, type EditState, type Pt } from "./graph";
import { pathMetrics } from "../engine/smooth";

export type WireGroup = "frame" | "horizon/water" | "scenery" | "subject" | "detail";
/** Placement order of the groups: frame, then long scenery and water, then the subject, then details. Numbering follows this, longest first within a group. */
export const GROUP_RANK: Record<WireGroup, number> = { frame: 0, "horizon/water": 1, scenery: 1, subject: 2, detail: 3 };

/** Build-time limits. Every one is a software convention or ASSUMED (nothing is bench-tested). */
export const WIRE_LIMITS = {
  merge_mm: 0.6,         // wall ends closer than this are one junction
  max_dev_deg: 45,       // chain through a junction only if the continuation turns by at most this
  stub_mm: 2,            // walls/wires shorter than this join a neighbour
  stub_reach_mm: 3,      // ... if a neighbour's end lies within this
  short_mm: 10,          // ASSUMED: shorter than this: flagged short; such a piece touching another wire is joined onto it through a fold
  fold_reach_mm: 0.8,    // a short piece's end within this of a wire's end or vertex counts as touching it
  tiny_loop_mm: 8,       // ASSUMED: a closed loop with a perimeter under this (about 2.5 mm across) is too small to bend; the heron eye (15 mm round) is bendable round a small rod
  sharp_mm: 1,           // tightest bend below this: "sharp tip"
  ring_max_len_mm: 40,   // a closed loop shorter than this and roundish is a ring
  cut_pct: 0.10, cut_add_mm: 10,   // ASSUMED cut allowance
  buy_margin: 0.15,                // ASSUMED
  ends_join_mm: 1.6,     // an end within this of another wire counts as joined
};

export interface BuildWire {
  n: number;                      // placement number (the frame is 1)
  id: string;                     // "frame" or "w<k>" in chain order, stable for one design
  group: WireGroup;
  points: Pt[];                   // one continuous path, mm from the panel's top left; a closed loop repeats its first point
  closed: boolean;
  length_mm: number;
  cut_mm: number;
  short: boolean;
  tiny_loop: boolean;             // a closed loop too small to bend (perimeter under tiny_loop_mm, ASSUMED): leave out, fill with the surrounding colour
  ring_mm: number | null;         // a small closed circle: about this many mm across
  min_radius_mm: number | null;   // tightest bend radius; null for a straight wire
  bend: string;                   // "straight", "r 3.4 mm", "sharp tip", "ring, about 4.1 mm across", "4 square corners"
  ends: string;                   // "closed", "2 joined", "1 joined, 1 free", "2 free"
  walls: number;                  // how many walls it was built from
  free_ends: Pt[];                // open wire: ends that touch nothing (dead ends)
  seam: Pt | null;                // closed wire other than the frame: a point where it touches another wire or the frame (suggested butt joint), else null
}

export interface WiresResult {
  wires: BuildWire[];
  notes: string[];
  wall_total_mm: number;          // sum of the wire walls (frame walls on the panel border excluded)
  wire_total_mm: number;          // sum of the wires, without the frame
  frame_mm: number;
  absorbed: { length_mm: number; at: Pt; via: string }[];
  folded: { length_mm: number; at: Pt; via: string }[];   // short pieces (under short_mm) joined onto a neighbour through a fold
  totals: { wires: number; short: number; tiny_loops: number; folded: number; measured_mm: number; cut_mm: number; buy_mm: number };
}

const dist = (a: Pt, b: Pt) => Math.hypot(a[0] - b[0], a[1] - b[1]);
export const polyLen = (p: readonly Pt[]) => { let s = 0; for (let i = 1; i < p.length; i++) s += dist(p[i - 1], p[i]); return s; };

/** Unit direction leaving the start of `p`, measured over about `span` mm of path. */
function tangent(p: readonly Pt[], span = 1.5): Pt {
  let acc = 0, j = 1;
  for (; j < p.length; j++) { acc += dist(p[j - 1], p[j]); if (acc >= span) break; }
  const q = p[Math.min(j, p.length - 1)], d = dist(p[0], q) || 1;
  return [(q[0] - p[0][0]) / d, (q[1] - p[0][1]) / d];
}
const rev = (p: Pt[]) => [...p].reverse();

class DSU {
  p: number[];
  constructor(n: number) { this.p = Array.from({ length: n }, (_, i) => i); }
  find(a: number): number { while (this.p[a] !== a) { this.p[a] = this.p[this.p[a]]; a = this.p[a]; } return a; }
  union(a: number, b: number) { this.p[this.find(a)] = this.find(b); }
}

/** Spatial hash of points for near-neighbour queries. */
class PointGrid<T> {
  private m = new Map<number, { p: Pt; v: T }[]>();
  constructor(private cell: number) {}
  private k(ix: number, iy: number) { return ix * 73856093 + iy * 19349663; }
  add(p: Pt, v: T) {
    const key = this.k(Math.floor(p[0] / this.cell), Math.floor(p[1] / this.cell));
    const l = this.m.get(key); if (l) l.push({ p, v }); else this.m.set(key, [{ p, v }]);
  }
  /** Nearest distance to a stored point within `r` (Infinity if none). `skip` excludes values. */
  nearest(p: Pt, r: number, skip?: (v: T) => boolean): number {
    const ix = Math.floor(p[0] / this.cell), iy = Math.floor(p[1] / this.cell), span = Math.ceil(r / this.cell);
    let best = Infinity;
    for (let x = ix - span; x <= ix + span; x++) for (let y = iy - span; y <= iy + span; y++)
      for (const e of this.m.get(this.k(x, y)) ?? []) { if (skip?.(e.v)) continue; const d = dist(p, e.p); if (d < best) best = d; }
    return best <= r ? best : Infinity;
  }
  near(p: Pt, r: number): { p: Pt; v: T }[] {
    const ix = Math.floor(p[0] / this.cell), iy = Math.floor(p[1] / this.cell), span = Math.ceil(r / this.cell), out: { p: Pt; v: T }[] = [];
    for (let x = ix - span; x <= ix + span; x++) for (let y = iy - span; y <= iy + span; y++)
      for (const e of this.m.get(this.k(x, y)) ?? []) if (dist(p, e.p) <= r) out.push(e);
    return out;
  }
}

function resample(p: readonly Pt[], ds: number): Pt[] {
  const out: Pt[] = [p[0]];
  let carry = 0;
  for (let i = 1; i < p.length; i++) {
    const seg = dist(p[i - 1], p[i]);
    let t = ds - carry;
    while (t <= seg) { const f = t / seg; out.push([p[i - 1][0] + f * (p[i][0] - p[i - 1][0]), p[i - 1][1] + f * (p[i][1] - p[i - 1][1])]); t += ds; }
    carry = seg - (t - ds);
  }
  const last = p[p.length - 1], q = out[out.length - 1];
  if (q[0] !== last[0] || q[1] !== last[1]) out.push(last);
  return out;
}

interface RawChain { pts: Pt[]; walls: number }

/** Chain wall polylines into wires: each wall once, straight through junctions (<= max_dev_deg). */
export function chainPolylines(walls: Pt[][], merge = WIRE_LIMITS.merge_mm, maxDev = WIRE_LIMITS.max_dev_deg): RawChain[] {
  const edges = walls.filter((p) => p.length >= 2 && polyLen(p) > 0).map((p) => p.map((q) => [q[0], q[1]] as Pt));
  const nE = edges.length;
  // junction nodes: cluster wall ends within `merge`
  const ends: Pt[] = [];
  for (const e of edges) ends.push(e[0], e[e.length - 1]);
  const dsu = new DSU(ends.length), grid = new PointGrid<number>(Math.max(merge, 0.5));
  ends.forEach((p, i) => { for (const o of grid.near(p, merge)) dsu.union(i, o.v); grid.add(p, i); });
  const at = new Map<number, number[]>();     // node -> ends (2*edge + (0 start | 1 end))
  ends.forEach((_, i) => { const r = dsu.find(i); (at.get(r) ?? at.set(r, []).get(r)!).push(i); });
  const link = new Map<number, number>();     // end -> the end it continues into
  const tan = (end: number): Pt => { const e = edges[end >> 1]; return tangent((end & 1) === 0 ? e : rev(e)); };
  for (const list of at.values()) {
    if (list.length < 2) continue;
    if (list.length === 2) { link.set(list[0], list[1]); link.set(list[1], list[0]); continue; }
    const cand: [number, number, number][] = [];
    for (let i = 0; i < list.length; i++) for (let j = i + 1; j < list.length; j++) {
      if (list[i] >> 1 === list[j] >> 1) continue;               // a wall's own two ends: never paired at a junction
      const u = tan(list[i]), v = tan(list[j]);
      const ang = (Math.acos(Math.max(-1, Math.min(1, u[0] * v[0] + u[1] * v[1]))) * 180) / Math.PI;
      cand.push([180 - ang, list[i], list[j]]);
    }
    cand.sort((a, b) => a[0] - b[0] || a[1] - b[1] || a[2] - b[2]);
    const used = new Set<number>();
    for (const [dev, a, b] of cand) {
      if (dev > maxDev) break;
      if (used.has(a) || used.has(b)) continue;
      used.add(a); used.add(b); link.set(a, b); link.set(b, a);
    }
  }
  const seen = new Uint8Array(nE), out: RawChain[] = [];
  const walk = (start: number): RawChain => {
    // start is the end we leave from: begin at the other end's tail, i.e. traverse edge from `start` to its opposite end
    const pts: Pt[] = [];
    let walls = 0, cur = start;
    for (;;) {
      const e = cur >> 1;
      if (seen[e]) break;
      seen[e] = 1; walls++;
      const p = (cur & 1) === 0 ? edges[e] : rev(edges[e]);
      if (pts.length && dist(pts[pts.length - 1], p[0]) < 0.01) pts.push(...p.slice(1)); else pts.push(...p);
      const nxt = link.get(cur ^ 1);
      if (nxt === undefined) break;
      cur = nxt;
    }
    return { pts, walls };
  };
  for (let e = 0; e < nE; e++) {                                  // open chains begin at an unlinked end
    if (seen[e]) continue;
    for (const end of [2 * e, 2 * e + 1]) if (!link.has(end)) { out.push(walk(end)); break; }
  }
  for (let e = 0; e < nE; e++) if (!seen[e]) {                    // cycles
    const c = walk(2 * e);
    if (dist(c.pts[0], c.pts[c.pts.length - 1]) > 0.01) c.pts.push([c.pts[0][0], c.pts[0][1]]);
    out.push(c);
  }
  return out;
}

const isClosed = (p: readonly Pt[]) => p.length > 3 && dist(p[0], p[p.length - 1]) < 0.3;

/** Walls under `stub_mm` join a neighbouring wire. Returns the survivors; records what was absorbed. */
function absorbStubs(chains: RawChain[], _notes: string[], absorbed: WiresResult["absorbed"]): RawChain[] {
  const L = WIRE_LIMITS;
  const alive = chains.map(() => true);
  const len = chains.map((c) => polyLen(c.pts));
  const closedIdx = chains.map((c, i) => (len[i] >= L.stub_mm && isClosed(c.pts) ? i : -1)).filter((i) => i >= 0);
  for (let si = 0; si < chains.length; si++) {
    if (len[si] >= L.stub_mm || len[si] === 0) continue;
    const stub = chains[si].pts;
    let best: { score: number; ci: number; oend: 0 | 1; cend: 0 | 1 } | null = null;
    for (const cend of [0, 1] as const) {
      const cp = cend === 0 ? stub : rev(stub);               // cp[0] is the shared end
      const vc = [cp[cp.length - 1][0] - cp[0][0], cp[cp.length - 1][1] - cp[0][1]], nv = Math.hypot(vc[0], vc[1]) || 1;
      for (let ci = 0; ci < chains.length; ci++) {
        if (!alive[ci] || ci === si || polyLen(chains[ci].pts) < L.stub_mm || isClosed(chains[ci].pts)) continue;
        const o = chains[ci].pts;
        for (const oend of [0, 1] as const) {
          const op = oend === 0 ? o : rev(o), dd = dist(op[0], cp[0]);       // op[0] is the end of o
          if (dd > L.stub_reach_mm) continue;
          const u = tangent(op, 2);                                          // u points into o; "out of o" is -u
          const score = -(u[0] * vc[0] + u[1] * vc[1]) / nv - 0.05 * dd;
          if (!best || score > best.score) best = { score, ci, oend, cend };
        }
      }
    }
    if (best && best.score >= 0.2) {
      const o = chains[best.ci].pts, o2 = best.oend === 1 ? o : rev(o), cp = best.cend === 0 ? stub : rev(stub);
      chains[best.ci] = { pts: [...o2, ...(dist(o2[o2.length - 1], cp[0]) < 0.01 ? cp.slice(1) : cp)], walls: chains[best.ci].walls + chains[si].walls };
      alive[si] = false;
      absorbed.push({ length_mm: len[si], at: cp[0], via: "joined to the wire that continues it" });
      continue;
    }
    // a stub hanging off a closed outline: open that outline at the joint and run the stub into it
    let done = false;
    for (const cend of [0, 1] as const) {
      const cp = cend === 0 ? stub : rev(stub);
      for (const oi of closedIdx) {
        if (!alive[oi]) continue;
        const o = chains[oi].pts;
        let k = -1, bd = Infinity;
        for (let i = 0; i < o.length; i++) { const d = dist(o[i], cp[0]); if (d < bd) { bd = d; k = i; } }
        if (bd <= 0.6 && k > 0 && k < o.length - 1) {
          chains[oi] = { pts: [...rev(cp), ...o.slice(k + 1), ...o.slice(1, k + 1)], walls: chains[oi].walls + chains[si].walls };
          alive[si] = false; done = true;
          absorbed.push({ length_mm: len[si], at: cp[0], via: "closed outline opened at the joint" });
          break;
        }
      }
      if (done) break;
    }
    void done;       // a piece left over is reported by buildWires, once it has a wire number
  }
  return chains.filter((_, i) => alive[i]);
}


/** Angle in degrees between the way a path arrives at a joint (`into`, pointing at the joint) and the way it leaves (`out`). 0 = straight on. */
const turn = (into: Pt, out: Pt) => (Math.acos(Math.max(-1, Math.min(1, into[0] * out[0] + into[1] * out[1]))) * 180) / Math.PI;

/**
 * A wire shorter than short_mm that touches another wire is joined onto it, through a fold of any sharpness
 * (the owner's bench finding in the card app: sharp folds are easy). It joins a wire end, or a wire's interior at a junction
 * (the wire is split there and the short piece rides on one half, only if the other half is itself long enough),
 * or it opens a closed outline at the joint. Walls are only rearranged, never dropped or duplicated.
 */
function joinShortPieces(chains: RawChain[], folded: WiresResult["folded"]): RawChain[] {
  const L = WIRE_LIMITS, reach = L.fold_reach_mm, SPLIT_PENALTY = 30;
  const cs: (RawChain | null)[] = chains.slice();
  const lens = () => cs.map((c) => (c ? polyLen(c.pts) : Infinity));
  const closedChain = (c: RawChain) => isClosed(c.pts) && polyLen(c.pts) >= L.tiny_loop_mm;
  for (let guard = 0; guard < 4000; guard++) {
    const ln = lens();
    const order = cs.map((_, i) => i).filter((i) => cs[i] && ln[i] < L.short_mm && ln[i] > 0 && !isClosed(cs[i]!.pts)).sort((a, b) => ln[a] - ln[b] || a - b);
    let applied = false;
    for (const si of order) {
      const S = cs[si]!;
      type Cand = { score: number; make: () => void };
      let best: Cand | null = null;
      const offer = (score: number, make: () => void) => { if (!best || score < best.score - 1e-9) best = { score, make }; };
      for (const cend of [0, 1] as const) {
        const cp = cend === 0 ? S.pts : rev(S.pts);                      // cp[0] is the joint end
        const arrive: Pt = ((u) => [-u[0], -u[1]] as Pt)(tangent(cp, 2));  // heading of S as it arrives at the joint
        const into = rev(cp);                                             // S ending at the joint
        const glue = (tail: Pt[]) => (tail.length && dist(into[into.length - 1], tail[0]) < 0.01 ? [...into, ...tail.slice(1)] : [...into, ...tail]);
        for (let ci = 0; ci < cs.length; ci++) {
          const C = cs[ci];
          if (!C || ci === si) continue;
          const o = C.pts, n = o.length;
          if (closedChain(C)) {
            let k = -1, bd = Infinity;
            for (let i = 0; i < n - 1; i++) { const d = dist(o[i], cp[0]); if (d < bd) { bd = d; k = i; } }
            if (bd > reach) continue;
            const fwd = [...o.slice(k), ...o.slice(1, k + 1)], bwd = [...rev(o).slice(n - 1 - k), ...rev(o).slice(1, n - k)];
            for (const loop of [fwd, bwd]) {
              const out = tangent(loop, 2);
              offer(turn(arrive, out) + 5, () => { cs[ci] = { pts: glue(loop), walls: C.walls + S.walls }; cs[si] = null; folded.push({ length_mm: ln[si], at: cp[0], via: "opened a closed outline at the joint" }); });
            }
            continue;
          }
          if (isClosed(o)) continue;                                       // a tiny loop: never a carrier
          for (const oend of [0, 1] as const) {
            const op = oend === 0 ? o : rev(o);
            if (dist(op[0], cp[0]) > reach) continue;
            const out = tangent(op, 2);
            offer(turn(arrive, out), () => { cs[ci] = { pts: glue(op), walls: C.walls + S.walls }; cs[si] = null; folded.push({ length_mm: ln[si], at: cp[0], via: "joined to a wire end through a fold" }); });
          }
          // the joint is an interior vertex of C: split C there; S rides on one half, the other half stays a wire of its own
          let k = -1, bd = Infinity;
          for (let i = 1; i < n - 1; i++) { const d = dist(o[i], cp[0]); if (d < bd) { bd = d; k = i; } }
          if (k < 0 || bd > reach) continue;
          const a = o.slice(0, k + 1), b = o.slice(k);
          const la = polyLen(a), lb = polyLen(b);
          for (const [carry, rest, lr] of [[rev(a), b, lb], [b, a, la]] as [Pt[], Pt[], number][]) {
            if (lr < L.short_mm) continue;
            const out = tangent(carry, 2);
            offer(turn(arrive, out) + SPLIT_PENALTY, () => {
              const w1 = Math.max(1, Math.round(C.walls / 2));            // walls cannot be split: the half-and-half count is for the table only
              cs[ci] = { pts: glue(carry), walls: S.walls + w1 };
              cs.push({ pts: rest, walls: Math.max(0, C.walls - w1) });
              cs[si] = null; folded.push({ length_mm: ln[si], at: cp[0], via: "joined onto one half of a wire it touches" });
            });
          }
        }
      }
      if (best) { (best as Cand).make(); applied = true; break; }
    }
    if (!applied) break;
  }
  return cs.filter((c): c is RawChain => c !== null);
}

const WALL_ON_BORDER_MM = 0.75;

export interface BuildWiresOpts { panel?: [number, number]; frame?: boolean }

export function buildWires(design: Design, state: EditState, opts: BuildWiresOpts = {}): WiresResult {
  const L = WIRE_LIMITS, [W, H] = opts.panel ?? design.window_mm;
  const notes: string[] = [], absorbed: WiresResult["absorbed"] = [], folded: WiresResult["folded"] = [];
  const onBorder = (p: Pt) => p[0] < WALL_ON_BORDER_MM || p[1] < WALL_ON_BORDER_MM || p[0] > W - WALL_ON_BORDER_MM || p[1] > H - WALL_ON_BORDER_MM;
  const walls: Pt[][] = [];
  let dropped = 0, droppedMm = 0;
  for (const w of design.walls) {
    if (!isWire(w, state) || w.points.length < 2) continue;
    if (opts.frame !== false && w.points.every((q, i) => onBorder(q) && (i === 0 || onBorder([(q[0] + w.points[i - 1][0]) / 2, (q[1] + w.points[i - 1][1]) / 2])))) { dropped++; droppedMm += w.length_mm; continue; }   // the frame wire replaces it
    walls.push(w.points);
  }
  if (dropped && droppedMm >= 0.5) notes.push(`${dropped} wall${dropped > 1 ? "s" : ""} (${droppedMm.toFixed(0)} mm) of the outline ran along the panel edge and ${dropped > 1 ? "were" : "was"} left out, because the frame wire already covers that edge.`);
  const wall_total_mm = walls.reduce((s, p) => s + polyLen(p), 0);
  let chains: RawChain[] = [];
  try { chains = chainPolylines(walls); }
  catch (e) { notes.push(`Chaining failed (${(e as Error).message}); each wall is its own wire.`); chains = walls.map((p) => ({ pts: p, walls: 1 })); }
  try { chains = absorbStubs(chains, notes, absorbed); } catch (e) { notes.push(`Short pieces were left as they are (${(e as Error).message}).`); }
  try { chains = joinShortPieces(chains, folded); } catch (e) { notes.push(`Short pieces were not joined through folds (${(e as Error).message}).`); }

  // ---- classify
  const info = chains.map((c) => {
    const closed = isClosed(c.pts);
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const p of c.pts) { if (p[0] < x0) x0 = p[0]; if (p[0] > x1) x1 = p[0]; if (p[1] < y0) y0 = p[1]; if (p[1] > y1) y1 = p[1]; }
    return { c, closed, bb: [x0, y0, x1, y1] as const, L: polyLen(c.pts), w: x1 - x0, h: y1 - y0 };
  });
  const sc = W / 300;
  const flat = info.map((i) => !i.closed && i.h <= Math.max(6, 0.15 * i.w) && i.w >= 4 * i.h - 1e-9);
  const nonflat = info.map((_, k) => k).filter((k) => !flat[k]);
  const subj = new Set<number>();
  let sbb: number[] | null = null;
  if (nonflat.length) {
    const top = Math.max(...nonflat.map((k) => info[k].L));
    for (const k of nonflat) if (info[k].L >= 0.5 * top && info[k].L > 250 * sc) subj.add(k);
    if (subj.size) { const bs = [...subj].map((k) => info[k].bb); sbb = [Math.min(...bs.map((b) => b[0])) - 2, Math.min(...bs.map((b) => b[1])) - 2, Math.max(...bs.map((b) => b[2])) + 2, Math.max(...bs.map((b) => b[3])) + 2]; }
  }
  const rows = info.map((i, k) => {
    const inside = sbb && i.bb[0] >= sbb[0] && i.bb[1] >= sbb[1] && i.bb[2] <= sbb[2] && i.bb[3] <= sbb[3];
    const group: WireGroup = subj.has(k) ? "subject" : flat[k] ? "horizon/water" : inside || i.L < 40 * sc ? "detail" : "scenery";
    const short = i.L < L.short_mm;
    return { i, group, short, rank: GROUP_RANK[group] };
  });
  rows.sort((a, b) => a.rank - b.rank || b.i.L - a.i.L || a.i.bb[1] - b.i.bb[1] || a.i.bb[0] - b.i.bb[0]);

  // ---- the frame, then the rest
  const wires: BuildWire[] = [];
  const mk = (n: number, id: string, group: WireGroup, pts: Pt[], closed: boolean, walls: number, short: boolean): BuildWire => {
    const length_mm = polyLen(pts);
    let ring: number | null = null, minR: number | null = null, bend = "straight";
    const tiny = group !== "frame" && closed && length_mm < L.tiny_loop_mm;
    if (group === "frame") bend = "4 square corners";
    else {
      if (closed && length_mm < L.ring_max_len_mm) {
        const q = resample(pts, 0.25), cx = q.reduce((s, p) => s + p[0], 0) / q.length, cy = q.reduce((s, p) => s + p[1], 0) / q.length;
        const rr = q.map((p) => Math.hypot(p[0] - cx, p[1] - cy));
        if (Math.max(...rr) / Math.max(Math.min(...rr), 1e-6) < 1.25) ring = (2 * rr.reduce((s, v) => s + v, 0)) / rr.length;
      }
      let m = null as ReturnType<typeof pathMetrics> | null;
      try { m = pathMetrics(pts, closed); } catch { m = null; }
      if (m) minR = m.corners > 0 ? Math.min(m.min_radius_mm, 0.5) : m.min_radius_mm >= 500 ? null : m.min_radius_mm;
      bend = tiny ? "too small to bend" : ring ? `ring, about ${ring.toFixed(1)} mm across` : minR === null ? "straight" : minR < L.sharp_mm ? "sharp tip" : `r ${minR.toFixed(1)} mm`;
    }
    return { n, id, group, points: pts, closed, length_mm, cut_mm: length_mm * (1 + L.cut_pct) + L.cut_add_mm, short, tiny_loop: tiny, ring_mm: ring, min_radius_mm: minR, bend, ends: closed ? "closed" : "", walls, free_ends: [], seam: null };
  };
  if (opts.frame !== false) {
    const fp: Pt[] = [[W / 2, H], [0, H], [0, 0], [W, 0], [W, H], [W / 2, H]];
    wires.push(mk(1, "frame", "frame", fp, true, 0, false));
  }
  rows.forEach((r, k) => wires.push(mk(wires.length + 1, `w${k + 1}`, r.group, r.i.c.pts, r.i.closed, r.i.c.walls, r.short)));

  // ---- which ends meet something (spatial hash of 0.5 mm samples)
  const sample = new PointGrid<number>(2);
  wires.forEach((w, wi) => { if (w.group !== "frame") for (const p of resample(w.points, 0.5)) sample.add(p, wi); });
  wires.forEach((w, wi) => {
    const touches = (e: Pt) => Math.min(e[0], W - e[0], e[1], H - e[1]) <= L.ends_join_mm || sample.nearest(e, L.ends_join_mm, (v) => v === wi) < Infinity;
    if (w.closed) {
      w.ends = "closed";
      if (w.group !== "frame") { const hit = resample(w.points, 0.5).find(touches); if (hit) w.seam = [hit[0], hit[1]]; }
      return;
    }
    // An end may also butt against its own wire further along (a closed outline opened where a short
    // piece was folded onto it): that end is joined too. Samples near the end itself do not count.
    const own = resample(w.points, 0.5), away = Math.ceil((3 * L.ends_join_mm) / 0.5);
    const touchesSelf = (e: Pt, fromStart: boolean) => {
      const pts = fromStart ? own.slice(away) : own.slice(0, Math.max(0, own.length - away));
      return pts.some((q) => Math.hypot(q[0] - e[0], q[1] - e[1]) <= L.ends_join_mm);
    };
    let joined = 0;
    for (const [e, fromStart] of [[w.points[0], true], [w.points[w.points.length - 1], false]] as [Pt, boolean][]) {
      if (touches(e) || touchesSelf(e, fromStart)) joined++; else w.free_ends.push([e[0], e[1]]);
    }
    w.ends = joined === 2 ? "2 joined" : joined === 1 ? "1 joined, 1 free" : "2 free";
  });

  // pieces under stub_mm that found nothing to join: say so with the number and the ends the table shows, so notes and table agree
  for (const w of wires) if (w.group !== "frame" && !w.closed && w.length_mm < L.stub_mm)
    notes.push(`Wire ${w.n} (${w.length_mm.toFixed(1)} mm, at ${w.points[0][0].toFixed(0)}, ${w.points[0][1].toFixed(0)} mm) is under ${L.stub_mm} mm and could not be joined end to end to another wire; it stays its own short piece (ends: ${w.ends}).`);
  const frame_mm = opts.frame !== false ? 2 * (W + H) : 0;
  const wire_total_mm = wires.filter((w) => w.group !== "frame").reduce((s, w) => s + w.length_mm, 0);
  if (wall_total_mm > 0 && Math.abs(wire_total_mm - wall_total_mm) > 0.01 * wall_total_mm + 1) notes.push(`Wire length ${wire_total_mm.toFixed(1)} mm differs from the wall length ${wall_total_mm.toFixed(1)} mm by more than 1%.`);
  const measured = wires.reduce((s, w) => s + w.length_mm, 0), cut = wires.reduce((s, w) => s + w.cut_mm, 0);
  return {
    wires, notes, wall_total_mm, wire_total_mm, frame_mm,
    absorbed, folded,
    totals: { wires: wires.length, short: wires.filter((w) => w.short).length, tiny_loops: wires.filter((w) => w.tiny_loop).length, folded: folded.length, measured_mm: measured, cut_mm: cut, buy_mm: cut * (1 + L.buy_margin) },
  };
}
