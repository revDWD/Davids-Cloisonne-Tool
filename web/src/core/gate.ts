// The tooling gate: may fixtures be generated from the current pattern?
//
// Blocking (no STL until fixed): a crossing, a groove land under HARD_LAND_MM, a wire that crosses the
// window frame, no wires. Warnings: land under WARN_LAND_MM, many points, wire outside the window.
//
// Groove geometry (cad/config.scad): groove width = wire 0.28 + slot_clear 0.25 = 0.53 mm. The LAND is
// the wall left between two grooves = centre-line gap - 0.53. V1's QA (docs/reviews/qa_review_rev2.md)
// found 0.45 mm lands fragile and 0.9 mm reliable, and printed lands under 0.30 mm where the report said
// 0.53, so: hard minimum 0.30 (ASSUMED, from that finding), warning below 0.45 (V1 "fragile").
// Geometry is the unshortened chained wires in window mm (Y down); `at` is in the same space.
import { findCrossings, findPinches, type Line } from "./checks";
import { scadWires, patternData, SCAD_DEFAULTS } from "./scad";
import type { Design, EditState, Pt } from "./graph";

export const GATE = {
  groove_w: SCAD_DEFAULTS.groove_w,  // 0.53 mm
  hard_land_mm: 0.30,                // ASSUMED: below this the wall between grooves does not print. Blocking.
  warn_land_mm: 0.45,                // V1 QA "fragile". Warning.
  reliable_land_mm: 0.9,             // V1 QA "reliable": stats.min_land_mm is reported up to this
  warn_points: 2000,                 // ASSUMED: fixtures_v2.md: CGAL jig 94 s and ~380 MB at 2490 points, 29 s at 328
  snap_mm: 0.3,                      // a wire end this close to the frame is a butt joint (same 0.3 as scad.ts onWindow)
  junction_ignore_mm: 2.0,           // grooves merge where wires meet by design; ignore this far from a junction
  taper_mm: 4.0,                     // ASSUMED: within this of a joint of either wire, closeness is the joint's taper, not a pinch
  off_tol_mm: 0.05,                  // how far outside the window a point may stray before it is reported
};

export interface GateIssue { code: "crossing" | "groove_too_close" | "wire_off_card" | "too_many_points" | "no_wires" | "frame_clash"; blocking: boolean; at?: Pt; walls: string[]; message: string }
export interface GateResult { ok: boolean; issues: GateIssue[]; stats: { wires: number; points: number; min_land_mm: number } }

const mm1 = (v: number) => v.toFixed(1);

/** Move a wire end that lies within snap_mm of the window frame onto it, so it counts as a butt joint. */
function snapEnd(p: Pt, W: number, H: number): Pt {
  const d = [p[0], W - p[0], p[1], H - p[1]], m = Math.min(...d);
  if (m > GATE.snap_mm) return p;
  const k = d.indexOf(m);
  return k === 0 ? [0, p[1]] : k === 1 ? [W, p[1]] : k === 2 ? [p[0], 0] : [p[0], H];
}

export function toolingGate(design: Design, state: EditState): GateResult {
  const [W, H] = design.window_mm, issues: GateIssue[] = [];
  const wires = scadWires(design, state);
  const points = wires.length ? patternData(design, state, "gate").points : 0;
  if (!wires.length) {
    issues.push({ code: "no_wires", blocking: true, walls: [], message: "There are no wires yet. Draw an outline, or turn some lines into wires, before making tooling." });
    return { ok: false, issues, stats: { wires: 0, points: 0, min_land_mm: 0 } };
  }
  const lines: Line[] = wires.map((w, i) => {
    const pts = w.points.map((p): Pt => [p[0], p[1]]);
    if (!w.closed) { pts[0] = snapEnd(pts[0], W, H); pts[pts.length - 1] = snapEnd(pts[pts.length - 1], W, H); }
    return { id: "w" + String(i).padStart(5, "0"), points: pts };
  });
  // A wire that butts against another is cut 0.25 mm short of it for the fixtures (a length
  // stop). For this check that end belongs ON the wire it meets: it is a joint, not a pinch.
  const joints = new Map<string, Pt[]>();                           // where each wire butts against something
  const BUTT = SCAD_DEFAULTS.groove_w;                              // generous: covers the 0.25 mm stop
  lines.forEach((l, i) => {
    if (wires[i].closed) return;
    for (const end of [0, l.points.length - 1]) {
      const e = l.points[end], prev = l.points[end === 0 ? Math.min(2, l.points.length - 1) : Math.max(0, l.points.length - 3)];
      const hl = Math.hypot(e[0] - prev[0], e[1] - prev[1]) || 1, hx = (e[0] - prev[0]) / hl, hy = (e[1] - prev[1]) / hl;   // heading at the end
      let best: Pt | null = null, bd = BUTT;
      for (const o of lines) {
        for (let k = 1; k < o.points.length; k++) {
          if (o === l && Math.abs(k - end) < 3) continue;           // not its own neighbouring segment
          const [ax, ay] = o.points[k - 1], [bx, by] = o.points[k], dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy;
          const t = l2 ? Math.max(0, Math.min(1, ((e[0] - ax) * dx + (e[1] - ay) * dy) / l2)) : 0;
          const q: Pt = [ax + t * dx, ay + t * dy], d = Math.hypot(e[0] - q[0], e[1] - q[1]);
          // a butt joint runs INTO the other wire; a wire lying alongside another does not
          const along = d > 1e-9 ? ((q[0] - e[0]) * hx + (q[1] - e[1]) * hy) / d : 1;
          if (d < bd && along > 0.6) { bd = d; best = q; }
        }
      }
      if (best) { l.points[end] = best; joints.set(l.id, [...(joints.get(l.id) ?? []), best]); }
      else if (e[0] < 1e-6 || e[1] < 1e-6 || e[0] > W - 1e-6 || e[1] > H - 1e-6) joints.set(l.id, [...(joints.get(l.id) ?? []), e]);   // ends on the frame
    }
  });
  const walls = new Map(lines.map((l, i) => [l.id, wires[i].walls]));
  const FRAME = "~frame";
  const frame: Line = { id: FRAME, points: [[0, 0], [W, 0], [W, H], [0, H], [0, 0]] };
  const wallsOf = (a: string, b: string) => [...new Set([...(walls.get(a) ?? []), ...(walls.get(b) ?? [])])];

  // crossings: wire with wire, and a wire through the window frame
  for (const c of findCrossings([...lines, frame])) {
    if (c.a === FRAME || c.b === FRAME)
      issues.push({ code: "frame_clash", blocking: true, at: c.at, walls: wallsOf(c.a, c.b), message: "A wire runs through the window edge here. Pull it back inside the window, or end it on the edge." });
    else if (c.a === c.b)
      issues.push({ code: "crossing", blocking: true, at: c.at, walls: wallsOf(c.a, c.b), message: "A wire crosses itself here. Wire stands on edge and cannot cross: redraw it so it does not." });
    else
      issues.push({ code: "crossing", blocking: true, at: c.at, walls: wallsOf(c.a, c.b), message: "Two wires cross here. Wire stands on edge and cannot cross: remove one, or redraw so they only meet end to end." });
  }

  // grooves too close: land = centre gap - groove width
  const horizon = GATE.groove_w + GATE.reliable_land_mm;
  let minLand = GATE.reliable_land_mm;
  for (const p of findPinches([...lines, frame], horizon, GATE.junction_ignore_mm)) {
    if (p.gap_mm < 1e-6) continue;                                  // a crossing, already reported
    const land = p.gap_mm - GATE.groove_w;
    minLand = Math.min(minLand, land);
    if (land >= GATE.warn_land_mm) continue;
    // Two wires that meet at a shallow angle run close together as they approach the joint; the
    // wall between their grooves tapers to nothing there in any jig. That is not a reason to
    // refuse the tooling, only something to know about.
    const taper = [p.a, p.b].some((id) => (joints.get(id) ?? []).some((e) => Math.hypot(e[0] - p.at[0], e[1] - p.at[1]) < GATE.taper_mm));
    const blocking = land < GATE.hard_land_mm && !taper, frameHit = p.a === FRAME || p.b === FRAME, w = wallsOf(p.a, p.b);
    const gap = mm1(Math.max(land, 0) + GATE.groove_w) ;
    if (frameHit)
      issues.push({ code: "frame_clash", blocking, at: p.at, walls: w, message: blocking
        ? `A wire runs only ${gap} mm from the window edge here without meeting it; the wall between the two grooves (${mm1(Math.max(land, 0))} mm) will not print. Move the wire away from the edge, or extend it so it ends on the edge.`
        : `A wire runs ${gap} mm from the window edge here; the wall between the grooves is thin (${mm1(land)} mm) and may break. Consider moving it away or ending it on the edge.` });
    else
      issues.push({ code: "groove_too_close", blocking, at: p.at, walls: w, message: blocking
        ? `Two grooves are only ${gap} mm apart here; the wall between them will not print. Remove one wire or move them apart.`
        : `Two grooves are ${gap} mm apart here; the wall between them is thin (${mm1(land)} mm) and may break. Consider moving the wires apart.` });
  }

  // wires outside the window (warning)
  const out = (p: Pt) => p[0] < -GATE.off_tol_mm || p[1] < -GATE.off_tol_mm || p[0] > W + GATE.off_tol_mm || p[1] > H + GATE.off_tol_mm;
  lines.forEach((l) => {
    const bad = l.points.find(out);
    // a wire with points both inside and outside leaves through the frame (also when it does so exactly at a vertex,
    // which findCrossings does not report)
    if (bad && l.points.some((p) => !out(p)) && !issues.some((i) => i.code === "frame_clash" && i.walls.some((w) => walls.get(l.id)!.includes(w)) && !i.message.includes("only")))
      issues.push({ code: "frame_clash", blocking: true, at: bad, walls: walls.get(l.id)!, message: "A wire runs through the window edge here. Pull it back inside the window, or end it on the edge." });
    if (bad) issues.push({ code: "wire_off_card", blocking: false, at: bad, walls: walls.get(l.id)!, message: "Part of this wire lies outside the window. It will not be part of the tooling grooves; pull it inside the window." });
  });

  if (points > GATE.warn_points)
    issues.push({ code: "too_many_points", blocking: false, walls: [], message: `This pattern has ${points} points. Making the tooling may take several minutes and a lot of memory; simplifying the drawing (fewer, smoother lines) will make it much faster.` });

  return { ok: !issues.some((i) => i.blocking), issues, stats: { wires: wires.length, points, min_land_mm: Math.round(minLand * 1000) / 1000 } };
}
