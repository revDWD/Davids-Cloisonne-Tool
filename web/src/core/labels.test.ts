import { describe, expect, it } from "vitest";
import type { Pt } from "./graph";
import { Occupancy, placeCellLabels, placeWireLabels } from "./labels";

/** A deterministic pseudo-random generator. */
const rng = (seed: number) => () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 2 ** 32);

describe("label placement", () => {
  it("places 800 synthetic wires in under 2 seconds, every wire labelled or given a fallback", () => {
    const r = rng(7), paths: Pt[][] = [];
    for (let i = 0; i < 800; i++) {
      const x = r() * 280 + 10, y = r() * 280 + 10, a = r() * 6.28, len = 30 + r() * 120, bend = (r() - 0.5) * 0.02;
      paths.push(Array.from({ length: Math.ceil(len / 2) }, (_, k) => { const s = k * 2, th = a + bend * s; return [x + s * Math.cos(th), y + s * Math.sin(th)] as Pt; }));
    }
    const t0 = performance.now();
    const occ = new Occupancy(300, 300);
    const out = placeWireLabels(paths, 175 / 300, occ, 8.5);
    const ms = performance.now() - t0;
    expect(out.length).toBe(800);
    expect(ms).toBeLessThan(2000);
    expect(out.filter((l) => l && l.text === "1").length).toBe(1);
  }, 20000);
  it("labels the cells of a grid inside the cells, and small cells with a leader", () => {
    const W = 100, H = 100, lab = new Int32Array(W * H);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) lab[y * W + x] = x < 90 ? 1 : x < 92 ? 2 : 3;   // a 2 mm sliver between two cells
    const occ = new Occupancy(100, 100);
    const res = placeCellLabels({ mapW: W, mapH: H, mmPerPx: 1, labels: lab, groupOf: (b) => b, letters: new Map([[1, "A"], [2, "B"], [3, "C"]]), areas: new Map([[1, 9000], [2, 200], [3, 800]]), scale: 1, pt: 9 }, occ);
    expect(res.labels.get(1)!.leader).toBeNull();
    expect(res.labels.get(2)!.leader).not.toBeNull();
    expect(res.inscribed_mm.get(2)!).toBeLessThan(3);
    expect(res.inscribed_mm.get(1)!).toBeGreaterThan(80);
  });
});
