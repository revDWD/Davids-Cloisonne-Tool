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
  it("never overlaps two wire labels, in a crowd of short wires, and puts the frame label at the frame start", () => {
    const r = rng(11), paths: Pt[][] = [[[150, 300], [0, 300], [0, 0], [300, 0], [300, 300], [150, 300]]];
    for (let i = 0; i < 70; i++) {                                    // reeds: short near-parallel strokes close together
      const x = 100 + r() * 60, y = 180 + r() * 100, len = 8 + r() * 40;
      paths.push(Array.from({ length: Math.ceil(len) }, (_, k) => [x + 0.05 * k * (r() - 0.5) + k * 0.05, y - k] as Pt));
    }
    for (const scale of [175 / 300, 0.6, 2.4]) {
      const occ = new Occupancy(300, 300), out = placeWireLabels(paths, scale, occ, 8.5, 1.4, { start: new Set([0]) });
      const boxes = out.filter((l): l is NonNullable<typeof l> => !!l);
      expect(boxes.length).toBeGreaterThan(60);
      for (let a = 0; a < boxes.length; a++) for (let b = a + 1; b < boxes.length; b++) {
        const p = boxes[a], q = boxes[b];
        const ox = Math.abs(p.x - q.x) < (p.w + q.w) / 2, oy = Math.abs(p.y - q.y) < (p.h + q.h) / 2;
        expect(ox && oy, `labels ${p.text} and ${q.text} overlap at scale ${scale}`).toBe(false);
      }
      expect(out[0]!.text).toBe("1 start");
      expect(Math.hypot(out[0]!.anchor[0] - 150, out[0]!.anchor[1] - 300)).toBeLessThan(0.01);
    }
  });
});
