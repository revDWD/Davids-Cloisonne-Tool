import { describe, it, expect } from 'vitest';
import type { Pt } from './arcs';
import { smoothPath, pathMetrics } from './smooth';

function segDist(p: Pt, a: Pt, b: Pt): number {
  const dx = b[0] - a[0], dy = b[1] - a[1], l2 = dx * dx + dy * dy;
  const t = l2 > 0 ? Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2)) : 0;
  return Math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy);
}
function distToPoly(p: Pt, poly: Pt[]): number {
  let d = Infinity;
  for (let i = 1; i < poly.length; i++) d = Math.min(d, segDist(p, poly[i - 1], poly[i]));
  return d;
}
const maxDist = (pts: Pt[], poly: Pt[]) => Math.max(...pts.map((p) => distToPoly(p, poly)));
const noNaN = (pts: Pt[]) => pts.every((p) => Number.isFinite(p[0]) && Number.isFinite(p[1]));
// deterministic PRNG
function rng(seed: number) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 2 ** 32); }

describe('smoothPath', () => {
  it('turns a pixel staircase diagonal into a straight line with exact ends', () => {
    const pts: Pt[] = [[0, 0]];
    for (let i = 0; i < 200; i++) { pts.push([(i + 1) * 0.05, i * 0.05]); pts.push([(i + 1) * 0.05, (i + 1) * 0.05]); }
    const end = pts[pts.length - 1];
    const raw = maxDist(pts, [[0, 0], end]);
    const out = smoothPath(pts, false);
    expect(out[0]).toEqual(pts[0]);
    expect(out[out.length - 1]).toEqual(end);
    const d = maxDist(out, [[0, 0], end]);
    expect(raw).toBeGreaterThan(0.015);
    expect(d).toBeLessThan(0.03);
    expect(out.length).toBeLessThan(10);
  });

  it('keeps a noisy circle round', () => {
    const r = rng(7), R = 5, n = 700;
    const pts: Pt[] = [];
    for (let i = 0; i < n; i++) {
      const a = (i / n) * 2 * Math.PI;
      pts.push([R * Math.cos(a) + (r() * 2 - 1) * 0.04, R * Math.sin(a) + (r() * 2 - 1) * 0.04]);
    }
    pts.push([pts[0][0], pts[0][1]]);
    const out = smoothPath(pts, true);
    expect(out[0]).toEqual(out[out.length - 1]);
    expect(out.length).toBeGreaterThanOrEqual(4);
    const dev = Math.max(...out.map((p) => Math.abs(Math.hypot(p[0], p[1]) - R)));
    expect(dev).toBeLessThan(0.1);
    const mo = pathMetrics(out, true), mr = pathMetrics(pts, true);
    expect(mo.corners).toBe(0);
    expect(mo.min_radius_mm).toBeGreaterThan(4);
    expect(mo.min_radius_mm).toBeLessThan(6);
    // raw pixel noise shows up as tighter bends than the smoothed wire has
    expect(mr.min_radius_mm).toBeLessThan(mo.min_radius_mm - 0.5);
    const tr = pathMetrics(pts, true, { min_radius_mm: 3.5 }), to = pathMetrics(out, true, { min_radius_mm: 3.5 });
    expect(tr.tight_mm).toBeGreaterThan(1);
    expect(to.tight_mm).toBe(0);
  });

  it('keeps the four corners of a square sharp', () => {
    const sq: Pt[] = [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]];
    const out = smoothPath(sq, true);
    expect(out[0]).toEqual(out[out.length - 1]);
    for (const c of sq.slice(0, 4)) expect(Math.min(...out.map((p) => Math.hypot(p[0] - c[0], p[1] - c[1])))).toBeLessThan(0.1);
    expect(maxDist(out, sq)).toBeLessThan(0.01);
    expect(pathMetrics(sq, true).corners).toBe(4);
    expect(pathMetrics(out, true).corners).toBe(4);
    expect(pathMetrics(sq, true).length_mm).toBeCloseTo(40, 6);
  });

  it('keeps square corners when the square is a noisy staircase', () => {
    const r = rng(3), pts: Pt[] = [];
    const side = (ax: number, ay: number, bx: number, by: number) => {
      for (let i = 0; i < 200; i++) { const t = i / 200; pts.push([ax + (bx - ax) * t + (r() - 0.5) * 0.04, ay + (by - ay) * t + (r() - 0.5) * 0.04]); }
    };
    side(0, 0, 10, 0); side(10, 0, 10, 10); side(10, 10, 0, 10); side(0, 10, 0, 0);
    pts.push([pts[0][0], pts[0][1]]);
    const out = smoothPath(pts, true);
    for (const c of [[0, 0], [10, 0], [10, 10], [0, 10]]) {
      expect(Math.min(...out.map((p) => Math.hypot(p[0] - c[0], p[1] - c[1])))).toBeLessThan(0.1);
    }
    expect(pathMetrics(out, true).corners).toBe(4);
  });

  it('flattens a sine wiggle', () => {
    const pts: Pt[] = [];
    for (let i = 0; i <= 900; i++) { const x = i * 0.02; pts.push([x, 0.08 * Math.sin((2 * Math.PI * x) / 0.6)]); }
    const out = smoothPath(pts, false);
    expect(out[0]).toEqual(pts[0]);
    expect(out[out.length - 1]).toEqual(pts[pts.length - 1]);
    const amp = Math.max(...out.map((p) => Math.abs(p[1])));
    expect(Math.max(...pts.map((p) => Math.abs(p[1])))).toBeGreaterThan(0.079);
    expect(amp).toBeLessThan(0.03);
  });

  it('leaves a gentle S-curve (3 mm radius) essentially unchanged', () => {
    const pts: Pt[] = [[0, 0]];
    let th = 0, x = 0, y = 0;
    const ds = 0.02, per = Math.round((3 * Math.PI / 3) / ds);
    for (let i = 0; i < 2 * per; i++) {
      th += (i < per ? 1 : -1) * ds / 3;
      x += Math.cos(th) * ds; y += Math.sin(th) * ds;
      pts.push([x, y]);
    }
    const out = smoothPath(pts, false);
    expect(out[0]).toEqual(pts[0]);
    expect(out[out.length - 1]).toEqual(pts[pts.length - 1]);
    expect(maxDist(out, pts)).toBeLessThan(0.05);
    expect(maxDist(pts, out)).toBeLessThan(0.05);
    expect(pathMetrics(out, false).corners).toBe(0);
  });

  it('never strays more than max_shift from the input on a random jagged path', () => {
    const r = rng(42);
    const pts: Pt[] = [[0, 0]];
    for (let i = 0; i < 400; i++) { const p = pts[pts.length - 1]; pts.push([p[0] + 0.05 + r() * 0.1, p[1] + (r() - 0.5) * 0.4]); }
    for (const ms of [0.3, 0.1, 0.05]) {
      const out = smoothPath(pts, false, { max_shift_mm: ms });
      expect(noNaN(out)).toBe(true);
      expect(out[0]).toEqual(pts[0]);
      expect(out[out.length - 1]).toEqual(pts[pts.length - 1]);
      expect(maxDist(out, pts)).toBeLessThanOrEqual(ms);
    }
    const ring: Pt[] = [];
    for (let i = 0; i < 300; i++) { const a = (i / 300) * 2 * Math.PI, q = 2 + r() * 0.6; ring.push([q * Math.cos(a), q * Math.sin(a)]); }
    ring.push([ring[0][0], ring[0][1]]);
    const out = smoothPath(ring, true, { max_shift_mm: 0.2 });
    expect(maxDist(out, ring)).toBeLessThanOrEqual(0.2);
    expect(out[0]).toEqual(out[out.length - 1]);
  });

  it('handles degenerate input', () => {
    for (const closed of [false, true]) {
      for (const inp of [[], [[1, 1]], [[1, 1], [2, 2]], [[3, 3], [3, 3], [3, 3], [3, 3], [3, 3]], [[0, 0], [0, 0], [0.1, 0], [0.1, 0]]] as Pt[][]) {
        const out = smoothPath(inp, closed);
        expect(noNaN(out)).toBe(true);
        expect(out.length).toBe(inp.length);
        const m = pathMetrics(inp, closed);
        expect(Object.values(m).every(Number.isFinite)).toBe(true);
      }
    }
    // repeated points inside a real path
    const pts: Pt[] = [];
    for (let i = 0; i <= 100; i++) { pts.push([i * 0.1, 0]); pts.push([i * 0.1, 0]); }
    const out = smoothPath(pts, false);
    expect(noNaN(out)).toBe(true);
    expect(out[0]).toEqual([0, 0]);
    expect(out[out.length - 1]).toEqual([10, 0]);
  });

  it('is fast on 2000 points', () => {
    const r = rng(1), pts: Pt[] = [];
    for (let i = 0; i < 2000; i++) { const a = (i / 2000) * 2 * Math.PI; pts.push([20 + 10 * Math.cos(a) + (r() - 0.5) * 0.05, 18 + 8 * Math.sin(a) + (r() - 0.5) * 0.05]); }
    pts.push([pts[0][0], pts[0][1]]);
    smoothPath(pts, true);
    const t0 = performance.now();
    for (let i = 0; i < 5; i++) smoothPath(pts, true);
    const per = (performance.now() - t0) / 5;
    expect(per).toBeLessThan(100);
  });
});
