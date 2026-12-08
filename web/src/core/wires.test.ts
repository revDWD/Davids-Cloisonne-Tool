import { describe, expect, it } from "vitest";
import type { Pt } from "./graph";
import { buildWires, polyLen, GROUP_RANK } from "./wires";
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

describe("short pieces, tiny loops, order", () => {
  const body = (r: ReturnType<typeof buildWires>) => r.wires.filter((w) => w.group !== "frame");
  it("a short piece meeting a wire end at a sharp angle is joined onto it through a fold; every wall is still used once", () => {
    // two long wires meet in a straight line at (100,100); a 6 mm piece leaves the junction at a sharp 30 degrees from the way back
    const walls: Pt[][] = [[[10, 100], [100, 100]], [[100, 100], [190, 100]], [[100, 100], [100 - 5.2, 103]]];
    const r = buildWires(...Object.values(designFromWalls(walls)) as [never, never]);
    // the stem touches the interior of the through wire (T-like): it rides on one half only if the other half is long
    expect(body(r).filter((w) => w.short).length).toBe(0);
    expect(body(r).reduce((s, w) => s + w.walls, 0)).toBe(3);
    expect(r.totals.folded).toBe(1);
    expect(r.wire_total_mm).toBeCloseTo(r.wall_total_mm, 0);
  });
  it("a short piece at the end of a wire turns back on it through a fold of any sharpness", () => {
    const walls: Pt[][] = [[[10, 100], [100, 100]], [[100, 100], [96, 97.5]]];
    const r = buildWires(...Object.values(designFromWalls(walls)) as [never, never]);
    expect(body(r).length).toBe(1);
    expect(body(r)[0].length_mm).toBeCloseTo(90 + Math.hypot(4, 2.5), 3);
  });
  it("a closed loop under 8 mm round is flagged too small to bend; a bigger ring is not", () => {
    const circle = (cx: number, r: number): Pt[] => Array.from({ length: 41 }, (_, i) => [cx + r * Math.cos((i / 40) * 2 * Math.PI), 100 + r * Math.sin((i / 40) * 2 * Math.PI)] as Pt);
    const r = buildWires(...Object.values(designFromWalls([circle(50, 0.7), circle(100, 3)], [300, 300], [true, true])) as [never, never]);
    const [tiny, big] = body(r).sort((a, b) => a.length_mm - b.length_mm);
    expect(tiny.tiny_loop).toBe(true); expect(tiny.bend).toBe("too small to bend");
    expect(big.tiny_loop).toBe(false); expect(big.ring_mm).toBeGreaterThan(5);
    expect(r.totals.tiny_loops).toBe(1);
  });
  it("numbers wires by placement group (frame, scenery and water, subject, detail), longest first within a group", () => {
    const wavy = (y: number, len: number): Pt[] => Array.from({ length: 30 }, (_, i) => [20 + (len * i) / 29, y + 2 * Math.sin(i / 3)] as Pt);
    const subject: Pt[] = Array.from({ length: 200 }, (_, i) => { const a = (i / 199) * 2 * Math.PI; return [150 + 60 * Math.cos(a), 150 + 60 * Math.sin(a) * 1.3] as Pt; });
    const walls: Pt[][] = [wavy(250, 100), wavy(270, 250), subject, [[140, 140], [150, 145], [158, 140], [165, 152]]];
    const r = buildWires(...Object.values(designFromWalls(walls)) as [never, never]);
    const ranks = r.wires.map((w) => GROUP_RANK[w.group]);
    expect(ranks).toEqual([...ranks].sort((a, b) => a - b));
    expect(r.wires.map((w) => w.group)).toContain("subject");
    for (const g of new Set(r.wires.map((w) => w.group))) { const ls = r.wires.filter((w) => w.group === g).map((w) => w.length_mm); expect(ls).toEqual([...ls].sort((a, b) => b - a)); }
  });
  it("a leftover short piece is reported by wire number, consistent with the table's ends", () => {
    const r = buildWires(...Object.values(designFromWalls([[[10, 10], [200, 10]], [[40, 80], [41, 80.5]]])) as [never, never]);
    const w = body(r).find((x) => x.length_mm < 2)!;
    const note = r.notes.find((n) => n.includes(`Wire ${w.n} `))!;
    expect(note).toContain(`ends: ${w.ends}`);
  });
  it("an end that butts against its own wire further along counts as joined, not free", () => {
    const lasso: Pt[] = [[20, 75], [50, 75], [50, 50], [100, 50], [100, 100], [50, 100], [50, 76.2]];
    const r = buildWires(...Object.values(designFromWalls([lasso])) as [never, never]);
    const w = body(r).find((x) => x.length_mm > 100)!;
    expect(w.ends).toBe("1 joined, 1 free");
    expect(w.free_ends).toHaveLength(1);
    expect(w.free_ends[0][0]).toBeCloseTo(20, 0);
  });
});
