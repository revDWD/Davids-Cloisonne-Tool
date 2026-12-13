// Manufacturability review of the current pattern. Every limit here is in LIMITS with its
// evidence level; nothing is bench-validated yet (docs/MANUFACTURING.md).
import { chamfer, paintLine } from "../engine/raster";
import { sagitta, STAND_SAGITTA_MM } from "../engine/outline";
import { pathMetrics, type PathMetrics } from "../engine/smooth";
import { findCrossings } from "./checks";
import { stitch } from "./stitch";
import { cellGroups, chainWires, groupInfo, isWire, midpoint, type Design, type EditState, type Pt } from "./graph";

export const LIMITS = {
  min_cell_mm2: 3.0,     // ASSUMED (V1): a smaller cell cannot be filled
  min_width_mm: 1.1,     // ASSUMED (V1 min gap): wires closer than this leave no room to fill
  tweezers_mm: 5.0,      // ASSUMED (V1): a shorter wire is placed with tweezers
  min_radius_mm: 0.8,    // ASSUMED (V1): a smooth curl tighter than this is hard to form. Sharp folds are easy (bench, owner 2026-12) and never reported
  small_loop_mm: 1.6,    // ASSUMED: a closed loop whose inscribed circle is narrower than 2 x min_radius_mm cannot be bent freehand
  small_loop_perimeter_mm: 2 * Math.PI * 0.8,   // ASSUMED: or one shorter than a circle of the minimum bend radius (about 5 mm)
  tight_mm: 0.6,         // length of too-tight bend in one wall before it is worth mentioning
  wire_thick_mm: 0.5,      // ASSUMED (V1, matches the build sheet wire-thickness assumption): a cell narrows by half this much on each side the wire runs
  fill_clearance_mm: 0.3,  // ASSUMED (V1): extra clearance a fill medium (sand grain, applicator tip) needs beyond the wire itself
};

export type IssueKind = "small_cell" | "narrow_cell" | "short_wire" | "free_wire" | "dangling" | "tight_bend" | "crossing" | "small_loop" | "tooling" | "vanished_cell" | "split_cell";
export interface Issue { kind: IssueKind; at: Pt; walls: string[]; message: string }

export interface Review {
  wires: number; wire_mm: number; cells: number; free: number;
  issues: Issue[];
  flagged: Set<string>;           // wall ids to draw as problems
  corners: number;                // deliberate sharp folds across all wires
}

const mid = midpoint;
const metricsMemo = new WeakMap<object, PathMetrics>();
const metrics = (w: { points: Pt[]; closed: boolean }) => {
  let m = metricsMemo.get(w);
  if (!m) { m = pathMetrics(w.points, w.closed, { min_radius_mm: LIMITS.min_radius_mm }); metricsMemo.set(w, m); }
  return m;
};

export interface SmallLoop { width_mm: number; perimeter_mm: number }

/** Width of the widest circle that fits inside a closed path (twice the inscribed radius), measured to the
 *  wire centre-line. Method: sample a grid over the bounding box (step = 1/30 of the narrow side, at least
 *  0.04 mm), keep the point farthest from the boundary, refine around it; stops early once a circle of
 *  `enough` mm diameter fits, since then the loop is not small. */
export function inscribedWidth(pts: Pt[], enough = Infinity): number {
  const ring = pts.length > 1 && pts[0][0] === pts[pts.length - 1][0] && pts[0][1] === pts[pts.length - 1][1] ? pts.slice(0, -1) : pts;
  if (ring.length < 3) return 0;
  const n = ring.length;
  const inside = (x: number, y: number) => {
    let c = false;
    for (let i = 0, j = n - 1; i < n; j = i++) {
      const [xi, yi] = ring[i], [xj, yj] = ring[j];
      if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c;
    }
    return c;
  };
  const dist = (x: number, y: number) => {
    if (!inside(x, y)) return -1;
    let d = Infinity;
    for (let i = 0, j = n - 1; i < n; j = i++) {
      const [ax, ay] = ring[j], dx = ring[i][0] - ax, dy = ring[i][1] - ay, l2 = dx * dx + dy * dy;
      const t = l2 ? Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / l2)) : 0;
      d = Math.min(d, Math.hypot(x - ax - t * dx, y - ay - t * dy));
    }
    return d;
  };
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const [x, y] of ring) { x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); }
  let best = -1, bx = 0, by = 0;
  const tryAt = (x: number, y: number) => { const d = dist(x, y); if (d > best) { best = d; bx = x; by = y; } return 2 * best >= enough; };
  let ax = 0, ay = 0;
  for (const [x, y] of ring) { ax += x; ay += y; }
  if (tryAt(ax / n, ay / n) || tryAt((x0 + x1) / 2, (y0 + y1) / 2)) return 2 * best;
  const step = Math.max(0.04, Math.min(x1 - x0, y1 - y0) / 30);
  for (let x = x0 + step / 2; x < x1; x += step) for (let y = y0 + step / 2; y < y1; y += step) if (tryAt(x, y)) return 2 * best;
  for (let h = step; h > 0.005; h /= 2) for (const [dx, dy] of [[-1, -1], [0, -1], [1, -1], [-1, 0], [1, 0], [-1, 1], [0, 1], [1, 1]]) if (tryAt(bx + (dx * h) / 2, by + (dy * h) / 2)) return 2 * best;
  return Math.max(0, 2 * best);
}

/** The small-loop check (information only): a closed loop whose widest inscribed circle is under
 *  LIMITS.small_loop_mm, or whose perimeter is under LIMITS.small_loop_perimeter_mm. Both ASSUMED. */
export function smallLoop(pts: Pt[], closed: boolean): SmallLoop | null {
  if (!closed || pts.length < 4) return null;
  let perimeter = 0;
  for (let i = 1; i < pts.length; i++) perimeter += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
  const width = inscribedWidth(pts, LIMITS.small_loop_mm);
  return width < LIMITS.small_loop_mm || perimeter < LIMITS.small_loop_perimeter_mm ? { width_mm: width, perimeter_mm: perimeter } : null;
}

/** Maker-language note for a small loop; the build sheet shows the same words. */
export const smallLoopNote = (l: SmallLoop) =>
  `Loop only ${l.width_mm.toFixed(1)} mm across: too small to bend freehand. Wrap it round a pin or drill shank of about that size, or remove it.`;

export function review(design: Design, s: EditState): Review {
  const groups = cellGroups(design, s), info = groupInfo(design, groups, s);
  const walls = design.walls.filter((w) => isWire(w, s));
  const byId = new Map(design.walls.map((w) => [w.id, w]));
  const wires = chainWires(design, s);
  const issues: Issue[] = [];

  // widest point of every cell: distance to the nearest wire or to the window frame
  const { width: W, height: H, mm_per_px: mm, labels } = design.label_map;
  const mask = new Uint8Array(W * H);
  for (let x = 0; x < W; x++) mask[x] = mask[(H - 1) * W + x] = 1;
  for (let y = 0; y < H; y++) mask[y * W] = mask[y * W + W - 1] = 1;
  for (const w of walls) paintLine(mask, W, H, w.points.map(([x, y]): Pt => [x / mm, y / mm]), 0.5);
  const d = chamfer(mask, W, H), widest = new Map<number, number>();
  const groupOf = new Int32Array(W * H).fill(-1);
  for (let i = 0; i < d.length; i++) {
    const g = groups.get(labels[i]);
    if (g === undefined) continue;
    groupOf[i] = g;
    if (d[i] > (widest.get(g) ?? 0)) widest.set(g, d[i]);
  }

  // Inward-offset manufacturability check: shrink every cell by half the wire thickness plus a
  // separate fill clearance (both ASSUMED, see LIMITS.wire_thick_mm and LIMITS.fill_clearance_mm),
  // and flag a cell whose eroded interior vanishes (no fill would stay inside the wires) or splits
  // into more than one pocket (fill could not reach every part of the cell from one pour). The
  // erosion itself reuses the chamfer distance `d` already computed for the narrow-cell check above.
  const erosionPx = (LIMITS.wire_thick_mm / 2 + LIMITS.fill_clearance_mm) / mm;
  const survive = new Uint8Array(W * H);
  for (let i = 0; i < d.length; i++) if (groupOf[i] >= 0 && d[i] >= erosionPx) survive[i] = 1;
  const components = new Map<number, number>(), visited = new Uint8Array(W * H), stack: number[] = [];
  for (let i = 0; i < survive.length; i++) {
    if (!survive[i] || visited[i]) continue;
    const g = groupOf[i];
    stack.length = 0; stack.push(i); visited[i] = 1;
    while (stack.length) {
      const p = stack.pop()!, x = p % W;
      if (x > 0 && survive[p - 1] && !visited[p - 1] && groupOf[p - 1] === g) { visited[p - 1] = 1; stack.push(p - 1); }
      if (x < W - 1 && survive[p + 1] && !visited[p + 1] && groupOf[p + 1] === g) { visited[p + 1] = 1; stack.push(p + 1); }
      if (p >= W && survive[p - W] && !visited[p - W] && groupOf[p - W] === g) { visited[p - W] = 1; stack.push(p - W); }
      if (p < W * (H - 1) && survive[p + W] && !visited[p + W] && groupOf[p + W] === g) { visited[p + W] = 1; stack.push(p + W); }
    }
    components.set(g, (components.get(g) ?? 0) + 1);
  }

  for (const g of info.values()) {
    const width = 2 * (widest.get(g.id) ?? 0) * mm;
    const comps = components.get(g.id) ?? 0;
    if (g.area_mm2 < LIMITS.min_cell_mm2)
      issues.push({ kind: "small_cell", at: g.at, walls: [], message: `Cell of ${g.area_mm2.toFixed(1)} mm² may be too small to fill` });
    else if (width < LIMITS.min_width_mm && comps > 0)
      issues.push({ kind: "narrow_cell", at: g.at, walls: [], message: `Cell only ${width.toFixed(1)} mm wide: the wires either side are very close` });
    if (comps === 0)
      issues.push({ kind: "vanished_cell", at: g.at, walls: [], message: `Cell of ${g.area_mm2.toFixed(1)} mm² would vanish if shrunk inward by half the wire thickness (ASSUMED ${LIMITS.wire_thick_mm} mm) plus fill clearance (ASSUMED ${LIMITS.fill_clearance_mm} mm): no fill would stay inside the wires` });
    else if (comps >= 2)
      issues.push({ kind: "split_cell", at: g.at, walls: [], message: `Cell of ${g.area_mm2.toFixed(1)} mm² would split into ${comps} separate pockets of fill if shrunk inward by half the wire thickness (ASSUMED ${LIMITS.wire_thick_mm} mm) plus fill clearance (ASSUMED ${LIMITS.fill_clearance_mm} mm)` });
  }
  for (const w of wires) {
    const first = byId.get(w.walls[0])!;
    if (!first.free) {
      let st: ReturnType<typeof stitch> | null = null;
      try { st = stitch(w.walls.map((id) => byId.get(id)!)); } catch { /* a chain that does not join up is reported elsewhere */ }
      const sl = st && smallLoop(st.points, st.closed);
      if (sl) issues.push({ kind: "small_loop", at: mid(st!.points), walls: w.walls, message: smallLoopNote(sl) });
    }
    if (first.free)
      issues.push({ kind: "free_wire", at: mid(first.points), walls: w.walls, message: sagitta(first.points) >= STAND_SAGITTA_MM ? `Free wire, ${w.length_mm.toFixed(0)} mm: curved enough to stand, but it encloses nothing` : `Free wire, ${w.length_mm.toFixed(0)} mm: nearly straight, so it will not stand on its own` });
    else if (w.length_mm < LIMITS.tweezers_mm)
      issues.push({ kind: "short_wire", at: mid(first.points), walls: w.walls, message: `Wire of ${w.length_mm.toFixed(1)} mm needs tweezers` });
  }
  for (const c of findCrossings(walls))
    issues.push({ kind: "crossing", at: c.at, walls: [c.a, c.b], message: "Two wires cross here. Wire on edge cannot cross: remove one, or redraw" });
  for (const w of walls) {
    const m = metrics(w);
    if (m.tight_mm >= LIMITS.tight_mm)
      issues.push({ kind: "tight_bend", at: mid(w.points), walls: [w.id], message: `Tight curve: ${m.tight_mm.toFixed(1)} mm of this wire curls tighter than ${LIMITS.min_radius_mm} mm radius (down to ${m.min_radius_mm.toFixed(1)} mm). A sharp fold there is often easier than a tight curl` });
  }
  for (const w of walls)
    if (!w.free && groups.get(w.a) === groups.get(w.b))
      issues.push({ kind: "dangling", at: mid(w.points), walls: [w.id], message: "This wire separates nothing: the cells on both sides are joined elsewhere" });

  return {
    wires: wires.length, wire_mm: wires.reduce((t, w) => t + w.length_mm, 0), cells: info.size,
    free: walls.filter((w) => w.free).length, issues,
    flagged: new Set(issues.flatMap((i) => (i.kind === "free_wire" || i.kind === "small_loop" ? [] : i.walls))),
    corners: walls.reduce((t, w) => t + metrics(w).corners, 0),
  };
}
