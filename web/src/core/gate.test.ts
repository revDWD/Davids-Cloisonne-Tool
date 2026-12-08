import { describe, expect, it } from "vitest";
import { demoInk } from "../demo";
import { GATE, toolingGate } from "./gate";
import type { Design, EditState, Pt, Wall } from "./graph";
import { derive } from "./session";

// hand-built design: only walls and the window size matter to the gate
let n = 0;
const wall = (points: Pt[], closed = false): Wall => ({ id: "w" + n++, a: 1, b: 0, level: 1, closed, free: false, length_mm: 0, points });
const mk = (...walls: Wall[]): { design: Design; state: EditState } => ({
  design: { schema: "t", kind: "outline", window_mm: [47, 36], cells: [], walls, default_level: 0, max_level: 1,
    label_map: { width: 1, height: 1, mm_per_px: 1, labels: new Int32Array(1) }, stroke_px: 3, warnings: [] },
  state: { level: 0, overrides: new Map(), colors: new Map(), unresolved: 0 },
});
const run = (...walls: Wall[]) => { const { design, state } = mk(...walls); return toolingGate(design, state); };
const codes = (r: ReturnType<typeof run>) => r.issues.map((i) => i.code);
const line = (x0: number, y0: number, x1: number, y1: number): Pt[] => Array.from({ length: 21 }, (_, i): Pt => [x0 + ((x1 - x0) * i) / 20, y0 + ((y1 - y0) * i) / 20]);

describe("toolingGate", () => {
  it("passes the demo drawing", () => {
    const { design, state } = derive(demoInk(), []);
    const r = toolingGate(design, state);
    expect(r.issues.filter((i) => i.blocking)).toEqual([]);
    expect(r.ok).toBe(true);
    expect(r.stats.wires).toBeGreaterThan(0);
    expect(r.stats.min_land_mm).toBeGreaterThanOrEqual(GATE.hard_land_mm);
  });

  it("blocks when there are no wires", () => {
    const r = run();
    expect(r.ok).toBe(false);
    expect(codes(r)).toEqual(["no_wires"]);
  });

  it("blocks a crossing", () => {
    const r = run(wall(line(5, 5, 25.3, 25)), wall(line(5, 25, 25, 5.2)));
    expect(r.ok).toBe(false);
    expect(r.issues.find((i) => i.code === "crossing")).toMatchObject({ blocking: true });
  });

  it("blocks grooves with a land under 0.30 mm, warns between 0.30 and 0.45, silent above", () => {
    const land = (l: number) => run(wall(line(10, 10, 30, 10)), wall(line(10, 10 + GATE.groove_w + l, 30, 10 + GATE.groove_w + l)));
    const bad = land(0.2);
    expect(bad.ok).toBe(false);
    const i = bad.issues.find((x) => x.code === "groove_too_close")!;
    expect(i.blocking).toBe(true);
    expect(i.message).toContain("0.7 mm apart");
    expect(i.walls.length).toBe(2);
    expect(bad.stats.min_land_mm).toBeCloseTo(0.2, 1);
    const warn = land(0.4);
    expect(warn.ok).toBe(true);
    expect(warn.issues.find((x) => x.code === "groove_too_close")).toMatchObject({ blocking: false });
    expect(land(0.6).issues).toEqual([]);
    expect(land(0.6).stats.min_land_mm).toBeCloseTo(0.6, 1);
  });

  it("blocks overlapping grooves (parallel wires 0.3 mm apart)", () => {
    expect(run(wall(line(10, 10, 30, 10)), wall(line(10, 10.3, 30, 10.3))).ok).toBe(false);
  });

  it("a wire ending on the window frame is a normal butt joint, even a few tenths short", () => {
    for (const x of [0, 0.1]) {
      const r = run(wall(line(x, 18, 20, 18)), wall(line(20, 18, 20, 30)));
      expect(r.issues).toEqual([]);
    }
    const t = run(wall(line(0, 18, 20, 18)), wall(line(20, 18, 20, 0)));       // also meets the top edge
    expect(t.ok).toBe(true);
  });

  it("blocks a wire running close alongside the frame without meeting it", () => {
    const r = run(wall(line(5, 0.6, 40, 0.6)));
    expect(r.ok).toBe(false);
    expect(r.issues.find((i) => i.code === "frame_clash")).toMatchObject({ blocking: true });
    expect(run(wall(line(5, 1.6, 40, 1.6))).ok).toBe(true);
  });

  it("blocks a wire that runs through the frame, and notes the part outside", () => {
    const r = run(wall(line(-5.3, 18, 20, 18.1)));
    expect(r.ok).toBe(false);
    expect(codes(r)).toContain("frame_clash");
    expect(codes(r)).toContain("wire_off_card");
    expect(r.issues.find((i) => i.code === "wire_off_card")!.blocking).toBe(false);
  });

  it("warns, without blocking, about a very large point count", () => {
    const rows: Wall[] = [];
    for (let r = 0; r < 20; r++) rows.push(wall(Array.from({ length: 110 }, (_, i): Pt => [1 + i * 0.4, 2 + r * 1.6])));
    const res = run(...rows);
    expect(res.stats.points).toBeGreaterThan(GATE.warn_points);
    expect(res.issues.find((i) => i.code === "too_many_points")).toMatchObject({ blocking: false });
    expect(res.ok).toBe(true);
  });

  it("writes plain-language messages", () => {
    const r = run(wall(line(5, 5, 25.3, 25)), wall(line(5, 25, 25, 5.2)), wall(line(10, 33, 30, 33)), wall(line(10, 33.7, 30, 33.7)));
    for (const i of r.issues) expect(i.message).not.toMatch(/pinch|polyline|CGAL|vertex|undefined|NaN/i);
  });
});


import { derive as deriveAll } from "./session";
describe("butt joints are not pinches", () => {
  it("passes the demo with every line a wire (many T junctions)", () => {
    const { design, state } = deriveAll(demoInk(), [{ op: "set_level", level: 0 }]);
    const g = toolingGate(design, state);
    // the demo's mouth really does touch the top of the belly outline (about 19.6, 18.8 mm): that one is genuine
    const far = g.issues.filter((i) => i.code === "groove_too_close" && i.blocking && Math.hypot(i.at![0] - 19.6, i.at![1] - 18.8) > 2);
    expect(far.map((i) => [i.at, i.message])).toEqual([]);
  });
});
