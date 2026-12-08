// pattern_data.scad: the file V1's OpenSCAD fixtures (cad/*.scad) read. No DOM, pure function.
//
// Contract (V1 cloisonne/cad.py pattern_scad, AGENTS rule 6: format and frame order are fixed):
//   pattern_name  string                     label on the jig underside, echo
//   pat_card_w/h  mm                         asserted equal to config.scad card_w/card_h (63.5 x 88.9)
//   frame_rects   [[x,y,w,h,r] x3]           CENTRE-LINE rectangles, order [outer, middle, window]
//   wires         [[[x,y],..], ..]           centre-line polylines, mm, front view, Y UP from the
//                                            card's lower-left corner; closed loops repeat the first point
//   pins          [[x,y], ..]                forming-pin centres (pin_jig only), inside of each bend
// V2 coordinates are millimetres, Y DOWN from the card's top-left; wires live in the art window.
import { CARD } from "./card";
import { chainWires, type Design, type EditState, type Pt, type Wall } from "./graph";

/** V1 defaults (model.py PatternParams / WireSpec) that the generator needs. */
export const SCAD_DEFAULTS = {
  butt_gap: 0.25,       // butted ends stop this far short of what they meet
  min_spacing: 0.3,     // V1 enforce_spacing: no two consecutive points closer than this
  pin_d: 2.0,           // pin_jig.scad pin_d (printed pin diameter; the press-in hole is 1.6)
  pin_spacing: 2.6,     // min centre distance between pins: pin_d + 0.6 clearance (V1 value)
  max_pins: 60, pin_offset_cap: 2.0,
  // forming-pin rule for smooth curves; every value below is ASSUMED (no bench evidence), tune on a real jig
  pin_step: 0.25,       // resampling step, mm
  bend_deg: 15,         // turn over a window of one pin diameter that counts as "bending" (radius under ~7.6 mm)
  min_bend_deg: 30,     // a bend turning less than this in total gets no pin
  pin_turn_deg: 50,     // one pin per this much turn on a long curve (a circle gets 7)
  pin_local_arc: 6.0,   // mm of the same wire either side of a pin that counts as "the bend it forms" (3 pin diameters)
  groove_w: 0.53,       // cad/config.scad slot_w = wire 0.28 + slot_clear 0.25: a pin must not overlap another groove
  max_points: 1200,     // V1 point budget (a warning there, not an error)
};

export interface ScadWire {
  /** wire polyline in V2 art-window millimetres, one continuous path (closed loops repeat the first point) */
  points: Pt[];
  closed: boolean;
  walls: string[];
}

const key = (p: Pt) => p[0].toFixed(3) + "," + p[1].toFixed(3);
const round = (v: number, d: number) => Math.round(v * 10 ** d) / 10 ** d + 0;
/** Shortest decimal text, at most `nd` decimals, never "-0" (V1 fnum). */
export function fnum(v: number, nd = 2): string {
  const s = v.toFixed(nd).replace(/0+$/, "").replace(/\.$/, "");
  return s === "-0" || s === "" ? "0" : s;
}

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

/** Art wires as continuous polylines (V2 art-window mm), one per chainWires entry. */
export function scadWires(design: Design, s: EditState): ScadWire[] {
  const byId = new Map(design.walls.map((w) => [w.id, w]));
  return chainWires(design, s).map((c) => stitch(c.walls.map((id) => byId.get(id)!)));
}

/** Drop interior points closer than `min` to the last kept one (V1 enforce_spacing). */
function thin(pts: Pt[], min: number): Pt[] {
  const closed = pts.length > 2 && pts[0][0] === pts[pts.length - 1][0] && pts[0][1] === pts[pts.length - 1][1];
  const out: Pt[] = [pts[0]];
  for (let i = 1; i < pts.length - 1; i++) if (Math.hypot(pts[i][0] - out[out.length - 1][0], pts[i][1] - out[out.length - 1][1]) >= min) out.push(pts[i]);
  const last = pts[pts.length - 1];
  while (out.length > 1 && Math.hypot(last[0] - out[out.length - 1][0], last[1] - out[out.length - 1][1]) < min && !closed) out.pop();
  out.push(last);
  return out;
}

/** Shorten end `atEnd` of a polyline by `gap` along the wire (walks back over short segments). */
function shortenEnd(pts: Pt[], atEnd: boolean, gap: number): Pt[] {
  const p = atEnd ? [...pts].reverse() : [...pts];     // p[0] is the end to shorten
  let left = gap, i = 0;
  while (i + 1 < p.length - 1) {
    const d = Math.hypot(p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1]);
    if (d > left) break;
    left -= d; i++;
  }
  const a = p[i], b = p[Math.min(i + 1, p.length - 1)], d = Math.hypot(b[0] - a[0], b[1] - a[1]);
  if (d < 1e-9 || d <= left) return pts;               // too short to shorten safely: leave as is
  const t = left / d, np: Pt = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
  const r = [np, ...p.slice(i + 1)];
  return atEnd ? r.reverse() : r;
}

/** Forming pins for smooth curves. A pin is a peg the maker bends the wire round, so it belongs on the
 *  INSIDE of each bend, touching the wire. Rule (replaces V1's "vertex turning > 35 deg", which finds almost
 *  nothing on V2's finely sampled curves):
 *   1. resample each wire evenly (~0.25 mm); heading = direction of a short chord;
 *   2. turn over a window of one pin diameter = heading(s + W/2) - heading(s - W/2), signed;
 *   3. a BEND is a run of samples whose windowed turn exceeds bend_deg with one sign (an S-curve is two bends);
 *      its total turn T is the heading change across the run;
 *   4. bends turning less than min_bend_deg get no pin; others get n = round(T / pin_turn_deg) pins at equal
 *      turn fractions (one per ~50 deg), but never more than fit on the inner arc at pin_spacing, and at
 *      least one (a sharp fold gets one pin at the fold);
 *   5. the pin centre is on the bend's inward bisector at the distance where it just touches the wire:
 *      pin radius + half the wire thickness (tangent to both legs of a fold, radial on a circle);
 *   6. dropped: pins outside the card, closer than pin_spacing to another pin, or closer than
 *      pin radius + half the groove width to any OTHER wire, to a far-away part of the same wire, or to
 *      the frame rectangles (their grooves). Tighter bends are placed first.
 *  Constants are SCAD_DEFAULTS. Input and output: card mm (orientation-agnostic: Y up or down both work). */
export function findPins(wires: Pt[][], card: [number, number], D = SCAD_DEFAULTS, wireT = CARD.wire, frames: number[][] = []): Pt[] {
  const R = D.pin_d / 2, off = R + wireT / 2, W = D.pin_d, thr = (D.bend_deg * Math.PI) / 180, minT = (D.min_bend_deg * Math.PI) / 180;
  const need = R + D.groove_w / 2, ang = (D.pin_turn_deg * Math.PI) / 180;
  const segD = (p: Pt, a: Pt, b: Pt) => {
    const dx = b[0] - a[0], dy = b[1] - a[1], l2 = dx * dx + dy * dy;
    const t = l2 ? Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2)) : 0;
    return Math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy);
  };
  const isClosed = (w: Pt[]) => w.length > 2 && w[0][0] === w[w.length - 1][0] && w[0][1] === w[w.length - 1][1];
  const obstacles: { id: number; pts: Pt[] }[] = wires.map((w, i) => ({ id: i, pts: w }));
  frames.forEach((f, i) => obstacles.push({ id: -1 - i, pts: [[f[0], f[1]], [f[0] + f[2], f[1]], [f[0] + f[2], f[1] + f[3]], [f[0], f[1] + f[3]], [f[0], f[1]]] }));
  const far = (c: Pt, skip: number) => {
    let m = Infinity;
    for (const o of obstacles) if (o.id !== skip) for (let i = 1; i < o.pts.length; i++) m = Math.min(m, segD(c, o.pts[i - 1], o.pts[i]));
    return m;
  };
  const cands: { c: Pt; prio: number }[] = [];
  wires.forEach((wire, wi) => {
    const closed = isClosed(wire);
    let len = 0;
    for (let i = 1; i < wire.length; i++) len += Math.hypot(wire[i][0] - wire[i - 1][0], wire[i][1] - wire[i - 1][1]);
    if (len < W) return;
    // 1. even resample
    const N = closed ? Math.max(8, Math.round(len / D.pin_step)) : Math.max(2, Math.ceil(len / D.pin_step) + 1);
    const ds = closed ? len / N : len / (N - 1), S: Pt[] = [];
    let seg = 1, acc = 0, segLen = Math.hypot(wire[1][0] - wire[0][0], wire[1][1] - wire[0][1]);
    for (let i = 0; i < N; i++) {
      const s = i * ds;
      while (seg < wire.length - 1 && s > acc + segLen) { acc += segLen; seg++; segLen = Math.hypot(wire[seg][0] - wire[seg - 1][0], wire[seg][1] - wire[seg - 1][1]); }
      const t = segLen ? Math.min(1, Math.max(0, (s - acc) / segLen)) : 0;
      S.push([wire[seg - 1][0] + t * (wire[seg][0] - wire[seg - 1][0]), wire[seg - 1][1] + t * (wire[seg][1] - wire[seg - 1][1])]);
    }
    const h = Math.max(2, Math.round(W / 2 / ds)), b = Math.max(1, Math.round(0.5 / ds));
    const at = (i: number): Pt => (closed ? S[((i % N) + N) % N] : S[Math.min(N - 1, Math.max(0, i))]);
    // 2. unwrapped heading; closed loops get 4 periods (index -N .. 3N-1) so windows may wrap
    const lo = closed ? -N : 0, hi = closed ? 3 * N : N, ext: number[] = [];
    let prev = 0;
    for (let i = lo; i < hi; i++) {
      const p = at(i - b), q = at(i + b);
      let a = Math.atan2(q[1] - p[1], q[0] - p[0]);
      if (i > lo) a += Math.round((prev - a) / (2 * Math.PI)) * 2 * Math.PI;
      ext.push(a); prev = a;
    }
    const th = (i: number) => ext[Math.min(hi - 1, Math.max(lo, i)) - lo];
    const sg = (i: number) => { const w = th(i + h) - th(i - h); return Math.abs(w) < thr ? 0 : Math.sign(w); };
    // 3. runs of one sign
    const runs: { a: number; b: number }[] = [];
    let start = 0, count = N;
    if (closed) {
      const k = Array.from({ length: N }, (_, i) => i).find((i) => sg(i) !== sg(i - 1));
      if (k === undefined) { if (sg(0) !== 0) runs.push({ a: 0, b: N - 1 }); count = 0; } else start = k;
    }
    for (let i = start, a = -1; i < start + count + 1; i++) {
      const s = i < start + count ? sg(i) : 0;
      if (s !== 0 && (a < 0 || s !== sg(a))) { if (a >= 0) runs.push({ a, b: i - 1 }); a = i; }
      else if (s === 0 && a >= 0) { runs.push({ a, b: i - 1 }); a = -1; }
    }
    for (const r of runs) {
      const whole = closed && count === 0;
      const T = whole ? th(N) - th(0) : th(r.b + h) - th(r.a - h);
      if (Math.abs(T) < minT) continue;
      // 4. how many pins
      const Lb = whole ? len : (r.b - r.a + 1) * ds, Rm = Lb / Math.abs(T), Ri = Math.max(Rm - off, 0);
      const nmax = Math.max(1, Math.floor((Ri * Math.abs(T)) / D.pin_spacing));
      const n = Math.min(nmax, Math.max(1, Math.round(Math.abs(T) / ang)));
      const th0 = whole ? th(0) : th(r.a - h), sgn = Math.sign(T);
      for (let j = 0; j < n; j++) {
        const target = th0 + (T * (j + 0.5)) / n;
        let k = r.a - (whole ? 0 : h);
        const kEnd = r.b + (whole ? 0 : h);
        while (k < kEnd && sgn * (th(k) - target) < 0) k++;
        // 5. inward bisector, slide until it touches the wire
        const P = at(k), p0 = at(k - h), p1 = at(k + h);
        const u: Pt = [P[0] - p0[0], P[1] - p0[1]], v: Pt = [p1[0] - P[0], p1[1] - P[1]];
        const lu = Math.hypot(u[0], u[1]) || 1, lv = Math.hypot(v[0], v[1]) || 1;
        let ins: Pt = [v[0] / lv - u[0] / lu, v[1] / lv - u[1] / lu];
        const il = Math.hypot(ins[0], ins[1]);
        if (il < 1e-6) continue;
        ins = [ins[0] / il, ins[1] / il];
        const local = (c: Pt, wantLocal: boolean) => {          // distance to this wire's near / far parts
          let m = Infinity;
          for (let i = 0; i + 1 < N + (closed ? 1 : 0); i++) {
            let da = Math.abs((i + 0.5) - k) * ds;
            if (closed) da = Math.min(da, len - da);
            if ((da <= D.pin_local_arc) === wantLocal) m = Math.min(m, segD(c, S[i], S[(i + 1) % N]));
          }
          return m;
        };
        const at_d = (d: number): Pt => [P[0] + ins[0] * d, P[1] + ins[1] * d];
        const cap = D.pin_offset_cap * off;
        let lo2 = 0, hi2 = cap;
        if (local(at_d(cap), true) >= off) { for (let it = 0; it < 24; it++) { const mid = (lo2 + hi2) / 2; if (local(at_d(mid), true) >= off) hi2 = mid; else lo2 = mid; } } else hi2 = cap;
        const c = at_d(hi2);
        // 6. rejects
        if (!(c[0] >= R && c[0] <= card[0] - R && c[1] >= R && c[1] <= card[1] - R)) continue;
        if (local(c, false) < need || far(c, wi) < need) continue;
        cands.push({ c, prio: Rm + j * 1e-3 + wi * 1e-6 });
      }
    }
  });
  cands.sort((x, y) => x.prio - y.prio);
  const pins: Pt[] = [];
  for (const { c } of cands) {
    if (pins.length >= D.max_pins) break;
    if (pins.every((q) => Math.hypot(c[0] - q[0], c[1] - q[1]) >= D.pin_spacing)) pins.push(c);
  }
  pins.sort((a, b) => b[1] - a[1] || a[0] - b[0]);
  return pins.map((c): Pt => [round(c[0], 2), round(c[1], 2)]);
}

export interface PatternData {
  name: string;
  frames: number[][];     // [outer, middle, window], card mm, Y up
  wires: Pt[][];          // card mm, Y up, butted ends already shortened
  pins: Pt[];
  points: number;
}

export interface PatternOptions {
  /** Only the three frame rectangles: `wires` and `pins` come out empty. The frame jig is built from this. */
  framesOnly?: boolean;
}

/** Everything pattern_data.scad holds, as numbers (Y up, V1 convention). */
export function patternData(design: Design, state: EditState, name: string, opts: PatternOptions = {}): PatternData {
  const { w, h, r, wire, middle_inset: m, window: win } = CARD, o = wire / 2, D = SCAD_DEFAULTS;
  const sx = win.w / design.window_mm[0], sy = win.h / design.window_mm[1];
  const toCard = (p: Pt): Pt => [win.x + p[0] * sx, h - (win.y + p[1] * sy)];
  const frames = [
    [o, o, w - 2 * o, h - 2 * o, r - o],
    [m, m, w - 2 * m, h - 2 * m, 0],
    [win.x, h - win.y - win.h, win.w, win.h, 0],
  ].map((f) => f.map((v) => round(v, 4)));
  const safeName = name.replace(/[^A-Za-z0-9 _.-]/g, "").replace(/--/g, "-") || "pattern";
  if (opts.framesOnly) return { name: safeName, frames, wires: [], pins: [], points: 0 };
  const raw = scadWires(design, state);
  // where does a chain end meet something? another wall end in the art, or the window frame
  const endCount = new Map<string, number>();
  for (const wl of design.walls) {
    if (!state.overrides.get(wl.id) && !(wl.level > state.level)) continue;
    if (wl.closed) continue;
    for (const p of [wl.points[0], wl.points[wl.points.length - 1]]) endCount.set(key(p), (endCount.get(key(p)) ?? 0) + 1);
  }
  const onWindow = (p: Pt) => p[0] < 0.3 || p[1] < 0.3 || design.window_mm[0] - p[0] < 0.3 || design.window_mm[1] - p[1] < 0.3;
  const wires: Pt[][] = [];
  for (const sw of raw) {
    let pts = sw.points;
    if (!sw.closed && pts.length >= 2) {
      const butts = (p: Pt) => (endCount.get(key(p)) ?? 0) > 1 || onWindow(p);
      if (butts(pts[0])) pts = shortenEnd(pts, false, D.butt_gap);
      if (butts(pts[pts.length - 1])) pts = shortenEnd(pts, true, D.butt_gap);
    }
    let cp = pts.map((p) => toCard(p)).map((p): Pt => [round(p[0], 2), round(p[1], 2)]);
    cp = thin(cp, D.min_spacing);
    if (cp.length >= 2 && Math.hypot(cp[1][0] - cp[0][0], cp[1][1] - cp[0][1]) > 0) wires.push(cp);
  }
  wires.sort((a, b) => Math.max(...b.map((p) => p[1])) - Math.max(...a.map((p) => p[1])) || Math.min(...a.map((p) => p[0])) - Math.min(...b.map((p) => p[0])));
  return { name: safeName, frames, wires, pins: findPins(wires, [w, h], SCAD_DEFAULTS, wire, frames), points: wires.reduce((t, x) => t + x.length, 0) };
}

/** The text of pattern_data.scad for this pattern (`{ framesOnly: true }`: the frames and nothing else). */
export function patternDataScad(design: Design, state: EditState, name: string, opts: PatternOptions = {}): string {
  const d = patternData(design, state, name, opts), pt = (p: Pt) => `[${fnum(p[0])},${fnum(p[1])}]`;
  const { w, h } = CARD;
  return [
    "// Cloisonne Master Pattern data - generated by PokeCloisonne V2, do not edit by hand",
    `pattern_name = "${d.name}";`,
    `pat_card_w = ${fnum(w, 3)}; pat_card_h = ${fnum(h, 3)};          // must equal card_w/card_h in config.scad`,
    "// rectangular frame loops, centre-line geometry: [x, y, w, h, corner_r]",
    "// roles, in this order: outer (perimeter), middle (inset), window (rect)",
    `frame_rects = [ ${d.frames.map((f) => "[" + f.map((v) => fnum(v, 3)).join(",") + "]").join(", ")} ];`,
    "// art wires: centre-line polylines, mm, front view, Y up from the card's lower-left. Closed loops repeat the first point.",
    `// Ends that butt a frame or another wire stop ${fnum(SCAD_DEFAULTS.butt_gap)} mm short of it (groove acts as a length stop).`,
    d.wires.length ? "wires = [\n" + d.wires.map((wr) => "  [" + wr.map(pt).join(",") + "]").join(",\n") + "\n];" : "wires = [];",
    "// suggested forming-pin centres for the pin jig (already offset to the inside of each bend)",
    `pins = [ ${d.pins.map(pt).join(", ")} ];`,
    "",
  ].join("\n");
}
