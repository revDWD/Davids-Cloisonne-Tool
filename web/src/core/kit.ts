// Text and drawings for the manufacturing kit. Pure functions; the zip is assembled in main.ts.
import { CARD } from "./card";
import { chainWires, midpoint, type Design, type EditState, type Pt, type Wall } from "./graph";
import { pathMetrics } from "../engine/smooth";
import { stitch } from "./scad";
import { LIMITS, smallLoop, type Review, type SmallLoop } from "./review";

/** What one end of a wire meets. `through`: it ends against the side of a wire (a stem on a through-wire);
 *  otherwise it only touches the end of another wire. */
export type EndMeets = { to: "frame" } | { to: "wire"; n: number; through: boolean } | { to: "free" };

export interface KitWire {
  n: number;                        // identification number; also the suggested order (see kitWires)
  length_mm: number;
  kind: "loop" | "open" | "free";
  at: Pt;                           // where the number is printed on the master pattern
  walls: string[];
  points: Pt[];                     // one continuous path, art-window mm; a closed loop repeats its first point
  closed: boolean;
  ends: [EndMeets, EndMeets] | null;   // start and end of `points`; null for a closed loop
  folds: number;                    // sharp folds (pathMetrics corners)
  small_loop: SmallLoop | null;     // a closed loop too small to bend freehand (information only)
  curves: number[];                 // post diameters (mm, from POST_SIZES), ascending, at most three: see postSizes()
  gentle: boolean;                  // true when the wire has only curves gentler than GENTLE_RADIUS_MM (and some turn): shape by hand
}

/** How close an end must be to something to count as meeting it. */
export const MEET_MM = 0.15;

const segDist = (p: Pt, a: Pt, b: Pt) => {
  const dx = b[0] - a[0], dy = b[1] - a[1], l2 = dx * dx + dy * dy;
  const t = l2 ? Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2)) : 0;
  return Math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy);
};
const pathDist = (p: Pt, pts: Pt[]) => { let d = Infinity; for (let i = 1; i < pts.length; i++) d = Math.min(d, segDist(p, pts[i - 1], pts[i])); return d; };

/** The art wires, numbered in a SUGGESTED order (large shapes before the pieces that butt against them).
 *  The number is mostly a name: it is the same on the cut list, build sheet, guide and drawings. Working
 *  section by section instead is fine. The rule is V1's (cloisonne/geom.py analyse_wires):
 *   1. a wire that ends against the side of another wire (a stem on a through-wire) comes after it,
 *      so the wire it butts against is already in place: level 0 = nothing to wait for, level 1 = ends
 *      against level 0, and so on;
 *   2. within a level, closed loops first, then open wires;
 *   3. within that, longest first (long boundary wires before small interior ones).
 *  Two wires that end against each other in a cycle cannot both go first: the longer one does. */
export function kitWires(design: Design, s: EditState): KitWire[] {
  const byId = new Map<string, Wall>(design.walls.map((w) => [w.id, w]));
  const [WW, WH] = design.window_mm;
  const chains = chainWires(design, s).map((c) => {
    const walls = c.walls.map((id) => byId.get(id)!), st = stitch(walls);
    const longest = walls.reduce((a, b) => (b.length_mm > a.length_mm ? b : a));
    // a chain is a loop if every junction it touches is used twice, i.e. it has no loose end
    const ends = new Map<string, number>();
    for (const wl of walls) if (!wl.closed) for (const p of [wl.points[0], wl.points[wl.points.length - 1]]) { const k = p[0].toFixed(3) + "," + p[1].toFixed(3); ends.set(k, (ends.get(k) ?? 0) + 1); }
    const loop = walls.every((wl) => wl.closed) || [...ends.values()].every((x) => x % 2 === 0);
    return { c, st, kind: walls[0].free ? "free" as const : loop ? "loop" as const : "open" as const, at: midpoint(longest.points) };
  });
  const N = chains.length;
  // what each end of each open chain meets: raw (index-based) first, numbers after the order is known
  type Raw = { to: "frame" } | { to: "wire"; j: number; through: boolean } | { to: "free" };
  const raw: ([Raw, Raw] | null)[] = chains.map((ch, i) => {
    if (ch.st.closed) return null;
    const pts = ch.st.points;
    const meet = (p: Pt): Raw => {
      if (p[0] <= MEET_MM || p[1] <= MEET_MM || p[0] >= WW - MEET_MM || p[1] >= WH - MEET_MM) return { to: "frame" };
      let best: { j: number; through: boolean; d: number } | null = null;
      for (let j = 0; j < N; j++) {
        if (j === i) continue;
        const o = chains[j].st, d = pathDist(p, o.points);
        if (d > MEET_MM) continue;
        const through = o.closed || (Math.hypot(p[0] - o.points[0][0], p[1] - o.points[0][1]) > MEET_MM && Math.hypot(p[0] - o.points[o.points.length - 1][0], p[1] - o.points[o.points.length - 1][1]) > MEET_MM);
        if (!best || (through && !best.through) || (through === best.through && d < best.d)) best = { j, through, d };
      }
      return best ? { to: "wire", j: best.j, through: best.through } : { to: "free" };
    };
    return [meet(pts[0]), meet(pts[pts.length - 1])];
  });
  // suggested-order levels: Kahn layering over "ends against the side of"; a cycle is broken at its longest wire
  const deps = raw.map((r) => new Set((r ?? []).flatMap((e) => (e.to === "wire" && e.through ? [e.j] : []))));
  const reach = (from: number, remaining: Set<number>) => {          // can `from` get back to itself through unplaced wires?
    const seen = new Set<number>(), stack = [...deps[from]].filter((j) => remaining.has(j));
    while (stack.length) { const j = stack.pop()!; if (j === from) return true; if (seen.has(j)) continue; seen.add(j); for (const k of deps[j]) if (remaining.has(k)) stack.push(k); }
    return false;
  };
  const level = new Array<number>(N).fill(0), remaining = new Set<number>(chains.keys());
  for (let lv = 1; remaining.size; lv++) {
    let ready = [...remaining].filter((i) => [...deps[i]].every((j) => !remaining.has(j)));
    if (!ready.length) {
      const cyc = [...remaining].filter((i) => reach(i, remaining));
      ready = [(cyc.length ? cyc : [...remaining]).reduce((a, b) => (chains[b].c.length_mm > chains[a].c.length_mm ? b : a))];
    }
    for (const i of ready) { level[i] = lv; remaining.delete(i); }
  }
  const order = chains.map((_, i) => i).sort((a, b) =>
    level[a] - level[b] || Number(chains[b].st.closed) - Number(chains[a].st.closed) || chains[b].c.length_mm - chains[a].c.length_mm || a - b);
  const num = new Map<number, number>(order.map((i, k) => [i, k + 1]));
  return order.map((i) => {
    const ch = chains[i], r = raw[i];
    const to = (e: Raw): EndMeets => (e.to === "wire" ? { to: "wire", n: num.get(e.j)!, through: e.through } : e);
    return {
      n: num.get(i)!, length_mm: ch.c.length_mm, kind: ch.kind, at: ch.at, walls: ch.c.walls,
      points: ch.st.points, closed: ch.st.closed, ends: r ? [to(r[0]), to(r[1])] as [EndMeets, EndMeets] : null,
      folds: pathMetrics(ch.st.points, ch.st.closed, { min_radius_mm: LIMITS.min_radius_mm }).corners,
      small_loop: smallLoop(ch.st.points, ch.st.closed),
      ...(({ sizes, gentle }) => ({ curves: sizes, gentle }))(postSizes(ch.st.points, ch.st.closed)),
    };
  });
}


// ---------- post sizes (supporting information on the build sheet, not a workflow) ----------
/** Post / drill-shank diameters offered, mm. */
export const POST_SIZES = [1, 1.5, 2, 3, 4, 5, 6, 8, 10, 12, 16, 20];
/** Curves with a centre-line radius above this are "gentle": shaped by hand, no post suggested. */
export const GENTLE_RADIUS_MM = 10;

export interface CurveRun {
  radius_mm: number;      // centre-line radius (median over the run)
  post_mm: number;        // nearest POST_SIZES diameter for the INSIDE radius (centre-line radius minus half the wire thickness)
  length_mm: number;      // arc length of the run
  turn_deg: number;       // heading change over the run
  sign: 1 | -1;           // which way it curves
}

const nearestPost = (centreRadius: number) => {
  const d = 2 * (centreRadius - CARD.wire / 2);
  return POST_SIZES.reduce((best, s) => (Math.abs(s - d) < Math.abs(best - d) ? s : best), POST_SIZES[0]);
};

/** Resample a polyline at an even step. A closed path returns its ring without the repeated first point. */
function evenSamples(pts: Pt[], step: number, closed: boolean): Pt[] {
  let total = 0;
  for (let i = 1; i < pts.length; i++) total += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
  if (total < step * 4) return [];
  const n = Math.round(total / step), ds = total / n, out: Pt[] = [];
  let seg = 1, acc = 0, segLen = Math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]);
  for (let i = 0; i <= n; i++) {
    const s = i * ds;
    while (seg < pts.length - 1 && s > acc + segLen) { acc += segLen; seg++; segLen = Math.hypot(pts[seg][0] - pts[seg - 1][0], pts[seg][1] - pts[seg - 1][1]); }
    const t = segLen ? Math.min(1, Math.max(0, (s - acc) / segLen)) : 0;
    out.push([pts[seg - 1][0] + t * (pts[seg][0] - pts[seg - 1][0]), pts[seg - 1][1] + t * (pts[seg][1] - pts[seg - 1][1])]);
  }
  if (closed) out.pop();
  return out;
}

/** The curved runs of a wire: stretches of roughly constant radius with the same sign of curvature, between
 *  sharp folds and straights. Resample at 0.1 mm; heading from a chord of +-0.5 mm (which is exact on an arc);
 *  curvature = heading change over +-1 mm, smoothed; places where the heading turns more than 45 degrees within
 *  +-0.5 mm are sharp folds and are left out (plus 0.5 mm either side); runs shorter than 1.2 mm of arc or 20 degrees
 *  are ignored. A run is split where the radius moves more than 40 % away from its running mean for 0.5 mm.
 *  Curves gentler than GENTLE_RADIUS_MM are returned too (post_mm is then meaningless): callers filter. */
export function curveRuns(points: Pt[], closed: boolean): CurveRun[] {
  const STEP = 0.1, K = 5, M = 10, SMOOTH = 3;
  const S = evenSamples(points, STEP, closed), N = S.length;
  if (N < 2 * M + 3) return [];
  const idx = (i: number) => (closed ? ((i % N) + N) % N : i);
  const valid = (i: number, r: number) => closed || (i - r >= 0 && i + r < N);
  // heading by chord, unwrapped
  const th = new Array<number>(N).fill(NaN), turn = new Array<number>(N).fill(0);
  for (let i = 0; i < N; i++) {
    if (!valid(i, K)) continue;
    const a = S[idx(i - K)], b = S[idx(i + K)];
    th[i] = Math.atan2(b[1] - a[1], b[0] - a[0]);
  }
  const wrap = (x: number) => { while (x > Math.PI) x -= 2 * Math.PI; while (x < -Math.PI) x += 2 * Math.PI; return x; };
  // turn across the point itself: angle between the chords before and after it
  for (let i = 0; i < N; i++) {
    if (!valid(i, K)) continue;
    const a = S[idx(i - K)], p = S[i], b = S[idx(i + K)];
    const ux = p[0] - a[0], uy = p[1] - a[1], vx = b[0] - p[0], vy = b[1] - p[1], lu = Math.hypot(ux, uy), lv = Math.hypot(vx, vy);
    turn[i] = lu && lv ? Math.acos(Math.max(-1, Math.min(1, (ux * vx + uy * vy) / (lu * lv)))) : 0;
  }
  const fold = new Array<boolean>(N).fill(false);
  const lim = (45 * Math.PI) / 180;
  for (let i = 0; i < N; i++) if (turn[i] > lim) for (let d = -K; d <= K; d++) { const j = closed ? idx(i + d) : i + d; if (j >= 0 && j < N) fold[j] = true; }
  // signed curvature (1/mm, positive = turning left in the drawing's own axes) from heading change over +-M samples
  const kap = new Array<number>(N).fill(0), known = new Array<boolean>(N).fill(false);
  for (let i = 0; i < N; i++) {
    if (!valid(i, K + M)) continue;
    const t0 = th[idx(i - M)], t1 = th[idx(i + M)];
    if (Number.isNaN(t0) || Number.isNaN(t1)) continue;
    // sum of wrapped single-step differences keeps the sign right across +-pi
    let d = 0;
    for (let j = i - M; j < i + M; j++) d += wrap(th[idx(j + 1)] - th[idx(j)]);
    kap[i] = d / (2 * M * STEP); known[i] = true;
  }
  const sm = kap.map((_, i) => { let t = 0, c = 0; for (let d = -SMOOTH; d <= SMOOTH; d++) { const j = closed ? idx(i + d) : i + d; if (j >= 0 && j < N && known[j]) { t += kap[j]; c++; } } return c ? t / c : 0; });
  const cls = (i: number): number => (!known[i] || fold[i] || Math.abs(sm[i]) < 1e-3 ? 0 : Math.sign(sm[i]));   // 0 = straight, fold or unknown
  // runs of one sign (a closed wire is rotated to start at a change, when there is one)
  let start = 0;
  if (closed) { const k = Array.from({ length: N }, (_, i) => i).find((i) => cls(i) !== cls(idx(i - 1))); if (k !== undefined) start = k; }
  const runs: number[][] = []; let cur: number[] = [];
  for (let n = 0; n < N; n++) {
    const i = closed ? (start + n) % N : n, c = cls(i);
    if (c !== 0 && cur.length && cls(cur[cur.length - 1]) !== c) { runs.push(cur); cur = []; }
    if (c !== 0) cur.push(i); else if (cur.length) { runs.push(cur); cur = []; }
  }
  if (cur.length) runs.push(cur);
  const out: CurveRun[] = [];
  const median = (v: number[]) => { const a = [...v].sort((x, y) => x - y); return a[Math.floor(a.length / 2)]; };
  for (const run of runs) {
    const R = run.map((i) => 1 / Math.abs(sm[i]));
    // split where the radius changes by more than 40 % and stays changed for 5 samples
    const groups: number[][] = []; let g: number[] = [], pend: number[] = [], sum = 0;
    for (let q = 0; q < run.length; q++) {
      const r = R[q];
      if (!g.length) { g.push(q); sum = r; continue; }
      const mean = sum / g.length;
      if (r / mean <= 1.4 && r / mean >= 1 / 1.4) { for (const x of pend) { g.push(x); sum += R[x]; } pend = []; g.push(q); sum += r; }
      else { pend.push(q); if (pend.length >= 5) { groups.push(g); g = pend; sum = g.reduce((t, x) => t + R[x], 0); pend = []; } }
    }
    for (const x of pend) g.push(x);
    if (g.length) groups.push(g);
    for (const gr of groups) {
      const len = gr.length * STEP, rad = median(gr.map((q) => R[q])), turnRad = len / rad;
      if (len < 1.2 || turnRad < (20 * Math.PI) / 180) continue;
      out.push({ radius_mm: rad, post_mm: nearestPost(rad), length_mm: len, turn_deg: (turnRad * 180) / Math.PI, sign: sm[run[gr[0]]] > 0 ? 1 : -1 });
    }
  }
  return out;
}

/** Post sizes for one wire: the sizes of its curves tighter than GENTLE_RADIUS_MM, ascending, no repeats, at most
 *  three (the ones with the most arc if there are more). `gentle` is set when the wire has no sized curve but
 *  does bend gently (more than 15 degrees of gentle curve). A straight wire, or one that is only folds, gets nothing. */
export function postSizes(points: Pt[], closed: boolean): { sizes: number[]; gentle: boolean } {
  const runs = curveRuns(points, closed);
  const tight = runs.filter((r) => r.radius_mm <= GENTLE_RADIUS_MM);
  const arc = new Map<number, number>();
  for (const r of tight) arc.set(r.post_mm, (arc.get(r.post_mm) ?? 0) + r.length_mm);
  const sizes = [...arc.entries()].sort((a, b) => b[1] - a[1]).slice(0, 3).map(([s]) => s).sort((a, b) => a - b);
  const gentleTurn = runs.filter((r) => r.radius_mm > GENTLE_RADIUS_MM).reduce((t, r) => t + r.turn_deg, 0);
  return { sizes, gentle: !sizes.length && gentleTurn > 15 };
}

const mmText = (x: number) => String(x);
/** The one quiet line printed under a wire on the build sheet ("" when the wire has no curves). */
export function curveText(sizes: number[], gentle: boolean): string {
  if (!sizes.length) return gentle ? "Gentle curve: shape it by hand." : "";
  const list = sizes.length === 1 ? mmText(sizes[0]) + " mm" : sizes.slice(0, -1).map((s) => mmText(s) + " mm").join(", ") + " and " + mmText(sizes[sizes.length - 1]) + " mm";
  return `Curves: about ${list} across (round a drill shank or post of that size).`;
}

/** The three frame loops: name and centre-line length. Also the source for the build sheet. */
export const frameLengths = () => {
  const { w, h, r, wire, middle_inset: m, window: win } = CARD, o = wire / 2, ro = r - o;
  return [
    ["Outer frame", 2 * (w - 2 * o - 2 * ro) + 2 * (h - 2 * o - 2 * ro) + 2 * Math.PI * ro],
    ["Middle frame", 2 * (w - 2 * m) + 2 * (h - 2 * m)],
    ["Window frame", 2 * win.w + 2 * win.h],
  ] as [string, number][];
};

const pad = (s: string | number, n: number) => String(s).padStart(n);

export function cutList(name: string, wires: KitWire[]): string {
  const frames = frameLengths(), art = wires.reduce((t, w) => t + w.length_mm, 0), fr = frames.reduce((t, f) => t + f[1], 0);
  return [
    `CUT LIST - ${name}`,
    `Wire: flat, ${CARD.wire} mm thick, on edge. Lengths are along the wire centre-line in millimetres.`,
    `They are measured on the drawn pattern. Cut each piece a little long and trim to fit.`,
    ``,
    `FRAMES`,
    ...frames.map(([n, l]) => `  ${n.padEnd(14)} ${pad(l.toFixed(1), 7)} mm   closed loop`),
    ``,
    `ART WIRES, in a suggested order (large shapes before the pieces that butt against them).`,
    `The numbers are the same on master_pattern.svg, template_print.svg, build_sheet.html and in the guides.`,
    `Working section by section instead is fine.`,
    ...wires.map((w) => `  W${String(w.n).padEnd(4)} ${pad(w.length_mm.toFixed(1), 7)} mm   ${w.kind === "loop" ? "closed loop" : w.kind === "free" ? "free wire (touches no other wire)" : "open, butts against other wires"}${w.length_mm < LIMITS.tweezers_mm ? "   tweezers" : ""}${w.small_loop ? "   small loop" : ""}`),
    ``,
    `TOTAL  frames ${fr.toFixed(0)} mm + art ${art.toFixed(0)} mm = ${(fr + art).toFixed(0)} mm of wire, ${wires.length + 3} pieces`,
    ``,
  ].join("\n");
}

export function reportText(name: string, rv: Review, wires: KitWire[], notes: string[]): string {
  const count = (k: string) => rv.issues.filter((i) => i.kind === k).length;
  const lens = wires.map((w) => w.length_mm);
  return [
    `MANUFACTURABILITY REPORT - ${name}`,
    ``,
    `Built by stamping the pattern onto the blank (transfer stamp and registration tray) and placing each wire on its`,
    `stamped line, section by section. See manufacturing/assembly_guide.md.`,
    ``,
    `Art wires ${rv.wires}, total ${rv.wire_mm.toFixed(0)} mm. Cells to fill ${rv.cells}. Free wires ${rv.free}.`,
    `Longest wire ${lens.length ? Math.max(...lens).toFixed(0) : 0} mm, shortest ${lens.length ? Math.min(...lens).toFixed(1) : 0} mm.`,
    ``,
    `CHECKS (limits are assumptions carried over from V1; the owner's bench build did not test them)`,
    `  Cells under ${LIMITS.min_cell_mm2} mm2 (may be too small to fill) ........ ${count("small_cell")}`,
    `  Cells under ${LIMITS.min_width_mm} mm wide (wires very close) ............ ${count("narrow_cell")}`,
    `  Wires under ${LIMITS.tweezers_mm} mm (tweezers) .......................... ${count("short_wire")}`,
    `  Free wires (enclose nothing, touch no other wire) ..... ${count("free_wire")}`,
    `  Wires that separate nothing ........................... ${count("dangling")}`,
    `  Wires that cross ...................................... ${count("crossing")}`,
    `  Curves tighter than ${LIMITS.min_radius_mm} mm radius ...................... ${count("tight_bend")}`,
    `  Small loops, too small to bend freehand (for information only) ... ${count("small_loop")}`,
    `  Sharp folds (for information) ......................... ${rv.corners}`,
    ``,
    `NOT CHECKED IN THIS VERSION`,
    `  Wires closer than the fill limit that do not form a cell, glue amount, curing and filling,`,
    `  assembly effort and time. Look the pattern over before cutting wire.`,
    ``,
    ...(rv.issues.length ? [`DETAIL`, ...rv.issues.map((i) => `  at (${i.at[0].toFixed(1)}, ${i.at[1].toFixed(1)}) mm in the art window: ${i.message}`), ``] : []),
    ...(notes.length ? [`SOURCE NOTES`, ...notes.map((n) => `  ${n}`), ``] : []),
  ].join("\n");
}

/** What each STL in the kit is for (matched on the file name), shown in the README. */
const STL_LINES: [RegExp, string][] = [
  [/transfer_stamp/, "transfer stamp, the key tool: stamps the pattern onto the blank, using the registration tray"],
  [/registration_tray/, "registration tray: holds the blank flat and square for stamping, and later for filling and curing"],
  [/frame_mandrels/, "frame mandrels: three blocks the frame loops are formed round"],
  [/tolerance_coupon/, "tolerance coupon: test print of how narrow a slot your printer makes (matters for the frame jig)"],
  [/frame_jig/, "frame jig, OPTIONAL and untested: a pocket with only the three frame grooves, to seat the frame loops"],
  [/pin_jig/, "pin jig, OPTIONAL forming aid: a bending board with pegs at the bends"],
];

export function kitReadme(name: string, date: string, stl: string[] = [], stlNote = ""): string {
  const known = (f: string) => STL_LINES.find(([re]) => re.test(f))?.[1] ?? "";
  return [
    `${name} - cloisonne manufacturing kit`,
    `Made ${date} with PokeCloisonne.`,
    ``,
    `HOW THE CARD IS BUILT: stamp the pattern onto the blank (transfer stamp and registration tray), glue only the lines`,
    `you are working on, let the glue go tacky, form each wire and place it on its stamped line, section by section.`,
    `The stamped card is your main reference. There is no wire jig for the artwork.`,
    ``,
    `START HERE: manufacturing/assembly_guide.md (the build), manufacturing/print_guide.md (what to print) and`,
    `manufacturing/build_sheet.html (print it at 100 % and keep it at the bench: every wire drawn alone at true size).`,
    ``,
    `previews/preview.png              the pattern with your colours`,
    `previews/master_pattern.svg       the card front in millimetres: blank, three frame wires, numbered art wires`,
    `previews/template_print.svg       the same at true size with a 50 mm check bar: print at 100 %, measure the bar`,
    `manufacturing/build_sheet.html    the bench sheet: wire map, one true-size drawing per wire, post sizes for curves, notes`,
    `manufacturing/cut_list.txt        every wire with its length, in a suggested order`,
    `manufacturing/report.txt          manufacturability checks and what was not checked`,
    `manufacturing/print_guide.md      what to print, in what order, with what settings`,
    `manufacturing/assembly_guide.md   how to build the card, and what has and has not been bench-tested`,
    `manufacturing/pattern_data.scad   the pattern as the fixture files read it (for OpenSCAD users)`,
    ...(stl.length ? [`stl/                              3D-printable fixtures:`, ...stl.map((f) => `  stl/${f.padEnd(26)} ${known(f)}`.trimEnd())] : [`stl/                              NOT INCLUDED in this export`]),
    `manufacturing/*.pokecloisonne.json  the editable project: open it in the app to keep working`,
    ``,
    ...(stlNote ? [stlNote.trim(), ``] : []),
    `BENCH STATUS: the owner has built a card this way and found stamping onto the blank with the registration tooling,`,
    `and gluing, waiting until tacky and placing wires section by section, to work well. Glue brand and amount, curing,`,
    `filling and the frame jig have not been tested. Print the tolerance coupon first.`,
    `Card: ${CARD.w} x ${CARD.h} mm blank, wire ${CARD.wire} mm, art window ${CARD.window.w} x ${CARD.window.h} mm.`,
    ``,
  ].join("\n");
}

/** Numbers and a scale bar to overlay on the card SVG (inserted before </svg>). */
export function annotations(wires: KitWire[], scaleBar: boolean): string {
  const { window: win, h } = CARD;
  const nums = wires.map((w) => `<text x="${(win.x + w.at[0]).toFixed(2)}" y="${(win.y + w.at[1]).toFixed(2)}">${w.n}</text>`).join("");
  const bar = scaleBar ? `<g stroke="#000" stroke-width="0.15" fill="none"><path d="M6.75 ${h - 2}h50M6.75 ${h - 3}v2M56.75 ${h - 3}v2"/></g><text x="31.75" y="${h - 2.6}" font-size="1.6" text-anchor="middle" fill="#000" font-family="sans-serif">50 mm: check with a ruler after printing</text>` : "";
  return `<g id="numbers" font-family="sans-serif" font-size="1.3" font-weight="700" fill="#1a3fb0" text-anchor="middle" dominant-baseline="central" stroke="#fff" stroke-width="0.35" paint-order="stroke">${nums}</g>${bar}`;
}
