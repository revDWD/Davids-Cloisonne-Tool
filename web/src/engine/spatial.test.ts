import { describe, expect, it } from "vitest";
import { SegGrid } from "./spatial";
import type { Pt } from "./arcs";

function rng(seed: number) { let s = seed; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }
function brute(segs: [Pt, Pt][], p: Pt, reach: number): Pt | null {
  let best: Pt | null = null, bd = reach;
  for (const [a, b] of segs) {
    const dx = b[0] - a[0], dy = b[1] - a[1], l2 = dx * dx + dy * dy;
    const t = l2 ? Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2)) : 0;
    const q: Pt = [a[0] + t * dx, a[1] + t * dy], d = Math.hypot(p[0] - q[0], p[1] - q[1]);
    if (d < bd) { bd = d; best = q; }
  }
  return best;
}

describe("SegGrid (free-stroke end snapping)", () => {
  const r = rng(7), segs: [Pt, Pt][] = [];
  for (let i = 0; i < 3000; i++) { const a: Pt = [r() * 300, r() * 300]; segs.push([a, [a[0] + (r() - 0.5) * 6, a[1] + (r() - 0.5) * 6]]); }
  const grid = new SegGrid(2);
  for (const [a, b] of segs) grid.add(a, b);

  it("finds the same nearest point as a full scan", () => {
    for (let i = 0; i < 400; i++) {
      const p: Pt = [r() * 300, r() * 300], reach = 0.5 + r() * 4;
      expect(grid.nearest(p, reach)).toEqual(brute(segs, p, reach));
    }
  });

  it("is near-linear: 20 000 segments x 5 000 queries is fast, and does not scale with the product", () => {
    const big = new SegGrid(2), pts: [Pt, Pt][] = [];
    for (let i = 0; i < 20000; i++) { const a: Pt = [r() * 300, r() * 300]; pts.push([a, [a[0] + 2, a[1] + 1]]); big.add(...pts[i]); }
    const t = performance.now();
    for (let i = 0; i < 5000; i++) big.nearest([r() * 300, r() * 300], 2);
    // a full scan is 1e8 segment tests (seconds); the grid touches a few segments per query
    expect(performance.now() - t).toBeLessThan(500);
  });
});
