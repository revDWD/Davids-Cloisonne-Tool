import { describe, expect, it } from "vitest";
import type { Pt } from "./graph";
import { buildWires, polyLen } from "./wires";
import { designFromWalls, gridDesign } from "./testdesign";

const segKeys = (pts: Pt[]) => { const k: string[] = []; for (let i = 1; i < pts.length; i++) { const a = pts[i - 1].map((v) => v.toFixed(1)).join(","), b = pts[i].map((v) => v.toFixed(1)).join(","); k.push(a < b ? a + "|" + b : b + "|" + a); } return k; };

describe("wires from walls", () => {
  it("a 3 x 3 grid is four straight wires through the X junctions plus the frame, each wall once", () => {
    const { design, state } = gridDesign(3, 3);
    const r = buildWires(design, state);
    const body = r.wires.filter((w) => w.group !== "frame");
    expect(r.wires[0].group).toBe("frame"); expect(r.wires[0].n).toBe(1);
    expect(r.wires[0].length_mm).toBe(1200);
    expect(body.length).toBe(4);
    expect(body.reduce((s, w) => s + w.walls, 0)).toBe(design.walls.length);                 // every wall used, once
    expect(r.wall_total_mm).toBeCloseTo(1200, 6);
    expect(r.wire_total_mm).toBeCloseTo(r.wall_total_mm, 6);                                 // sum of walls, no retracing, no gaps
    const all = body.flatMap((w) => segKeys(w.points));
    expect(new Set(all).size).toBe(all.length);                                              // no segment drawn twice
    for (const w of body) { expect(w.length_mm).toBeCloseTo(300, 6); expect(w.bend).toBe("straight"); expect(w.closed).toBe(false); }
    expect(r.wires.map((w) => w.n)).toEqual(r.wires.map((_, i) => i + 1));
    expect(r.notes).toEqual([]);
  });
  it("a T stops the stem against the through wire", () => {
    const { design, state } = designFromWalls([[[0, 100], [150, 100]], [[150, 100], [300, 100]], [[150, 100], [150, 250]]]);
    const r = buildWires(design, state);
    const body = r.wires.filter((w) => w.group !== "frame");
    expect(body.map((w) => Math.round(w.length_mm)).sort()).toEqual([150, 300]);
  });
  it("never throws on odd topology: a 5-way star, a stub, a degenerate wall, a closed ring, a loop on itself", () => {
    const c: Pt = [150, 150], star: Pt[][] = [0, 1, 2, 3, 4].map((k) => [c, [150 + 40 * Math.cos(k * 1.2566), 150 + 40 * Math.sin(k * 1.2566)] as Pt]);
    const ring: Pt[] = Array.from({ length: 25 }, (_, i) => [50 + 4 * Math.cos((i / 24) * 2 * Math.PI), 50 + 4 * Math.sin((i / 24) * 2 * Math.PI)] as Pt);
    const walls: Pt[][] = [...star, [[190, 150], [191, 150.5]], [[10, 10], [10, 10]], ring, [[200, 200], [210, 200], [210, 210], [200, 200]], [[250, 250]]];
    const { design, state } = designFromWalls(walls, [300, 300], walls.map((_, i) => i === 7));
    const r = buildWires(design, state);
    expect(r.wires.length).toBeGreaterThan(3);
    for (const w of r.wires) { expect(Number.isFinite(w.length_mm)).toBe(true); expect(w.points.length).toBeGreaterThan(1); }
    const ringWire = r.wires.find((w) => w.ring_mm !== null);
    expect(ringWire?.ring_mm).toBeCloseTo(8, 0);
    expect(ringWire?.bend).toMatch(/^ring, about 8\.\d mm across$/);
  });
  it("joins walls under 2 mm to a neighbour and flags pieces under 10 mm", () => {
    const { design, state } = designFromWalls([[[10, 10], [100, 10]], [[100, 10], [101, 10]], [[101, 10], [200, 10]], [[40, 60], [46, 60]]]);
    const r = buildWires(design, state);
    const body = r.wires.filter((w) => w.group !== "frame");
    expect(body.length).toBe(2);
    expect(body.find((w) => w.length_mm > 100)!.length_mm).toBeCloseTo(190, 6);
    const short = body.find((w) => w.short)!;
    expect(short.length_mm).toBeCloseTo(6, 6);
    expect(r.totals.short).toBe(1);
  });
  it("reports sharp tips and radii", () => {
    const tip: Pt[] = [[20, 20], [100, 20], [22, 22]];
    const arc: Pt[] = Array.from({ length: 200 }, (_, i) => { const a = (i / 199) * Math.PI; return [150 + 30 * Math.cos(a), 150 - 30 * Math.sin(a)] as Pt; });
    const r = buildWires(...Object.values(designFromWalls([tip, arc])) as [never, never]);
    const bends = r.wires.filter((w) => w.group !== "frame").map((w) => w.bend);
    expect(bends).toContain("sharp tip");
    expect(bends.some((b) => /^r \d+\.\d mm$/.test(b))).toBe(true);
  });
  it("drops walls that lie on the panel edge: the frame replaces them", () => {
    const { design, state } = designFromWalls([[[0, 0], [300, 0], [300, 300], [0, 300], [0, 0]], [[100, 0], [100, 300]]], [300, 300], [true, false]);
    const r = buildWires(design, state);
    expect(r.wires.length).toBe(2);
    expect(r.notes.join(" ")).toMatch(/panel edge/);
  });
  it("is deterministic", () => {
    const { design, state } = gridDesign(4, 3);
    expect(JSON.stringify(buildWires(design, state))).toBe(JSON.stringify(buildWires(design, state)));
    expect(polyLen([[0, 0], [3, 4]])).toBe(5);
  });
});
