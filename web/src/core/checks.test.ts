import { describe, expect, it } from "vitest";
import type { Pt } from "../engine/arcs";
import { findCrossings, findPinches, type Line } from "./checks";

const L = (id: string, ...points: Pt[]): Line => ({ id, points });
const G = 1.1;

describe("findCrossings", () => {
  it("X of two lines gives one crossing at the right point", () => {
    const r = findCrossings([L("b", [0, 10], [10, 0]), L("a", [0, 0], [10, 10])]);
    expect(r).toHaveLength(1);
    expect(r[0].a).toBe("a");
    expect(r[0].b).toBe("b");
    expect(r[0].at[0]).toBeCloseTo(5, 9);
    expect(r[0].at[1]).toBeCloseTo(5, 9);
  });

  it("T with shared end points gives none", () => {
    const lines = [L("a", [0, 0], [10, 0]), L("b", [10, 0], [10, 10])];
    expect(findCrossings(lines)).toEqual([]);
    expect(findPinches(lines, G)).toEqual([]);
  });

  it("three lines sharing one junction give none", () => {
    const lines = [0, 120, 240].map((deg, i) => {
      const r = (deg * Math.PI) / 180;
      return L(`l${i}`, [5, 5], [5 + 10 * Math.cos(r), 5 + 10 * Math.sin(r)]);
    });
    expect(findCrossings(lines)).toEqual([]);
    expect(findPinches(lines, G)).toEqual([]);
  });

  it("butt joint onto a mid-segment point is neither crossing nor pinch", () => {
    for (const off of [0, 1e-7]) {
      const lines = [L("a", [0, 0], [10, 0]), L("b", [5, 5], [5, off])];
      expect(findCrossings(lines)).toEqual([]);
      expect(findPinches(lines, G)).toEqual([]);
    }
  });

  it("overshooting end is a real crossing", () => {
    expect(findCrossings([L("a", [0, 0], [10, 0]), L("b", [5, 5], [5, -0.5])])).toHaveLength(1);
  });

  it("figure-eight self-crossing is found", () => {
    const r = findCrossings([L("eight", [0, 0], [10, 10], [10, 0], [0, 10])]);
    expect(r).toHaveLength(1);
    expect(r[0].a).toBe("eight");
    expect(r[0].b).toBe("eight");
    expect(r[0].at[0]).toBeCloseTo(5, 9);
    expect(r[0].at[1]).toBeCloseTo(5, 9);
  });

  it("collinear overlap is not a crossing; repeated points are harmless", () => {
    expect(findCrossings([L("a", [0, 0], [10, 0]), L("b", [5, 0], [15, 0])])).toEqual([]);
    const r = findCrossings([L("a", [0, 0], [0, 0], [10, 10], [10, 10]), L("b", [0, 10], [0, 10], [10, 0])]);
    expect(r).toHaveLength(1);
    expect(JSON.stringify(r)).not.toContain("null");
  });
});

describe("findPinches", () => {
  it("parallel lines 0.4 mm apart over 10 mm give one pinch", () => {
    const r = findPinches([L("a", [0, 0], [10, 0]), L("b", [0, 0.4], [10, 0.4])], G);
    expect(r).toHaveLength(1);
    expect(r[0].a).toBe("a");
    expect(r[0].b).toBe("b");
    expect(r[0].gap_mm).toBeCloseTo(0.4, 6);
    expect(r[0].length_mm).toBeCloseTo(10, 0);
    expect(r[0].at[1]).toBeCloseTo(0.2, 6);
  });

  it("parallel lines farther apart than the gap give none", () => {
    expect(findPinches([L("a", [0, 0], [10, 0]), L("b", [0, 1.2], [10, 1.2])], G)).toEqual([]);
  });

  it("lines leaving a junction at 20 degrees: ignored near it, reported if they stay close far away", () => {
    const h = (10 * Math.PI) / 180;
    const short = [L("a", [0, 0], [1.5 * Math.cos(h), 1.5 * Math.sin(h)]), L("b", [0, 0], [1.5 * Math.cos(h), -1.5 * Math.sin(h)])];
    expect(findPinches(short, G)).toEqual([]);
    const ex = 2 * Math.cos(h), ey = 2 * Math.sin(h);
    const long = [L("a", [0, 0], [ex, ey], [15, ey]), L("b", [0, 0], [ex, -ey], [15, -ey])];
    const r = findPinches(long, G);
    expect(r).toHaveLength(1);
    expect(r[0].gap_mm).toBeLessThan(G);
    expect(r[0].at[0]).toBeGreaterThan(1.5);
    expect(r[0].length_mm).toBeGreaterThan(10);
  });

  it("hairpin legs 0.5 mm apart are one pinch; a 90 degree bend is none", () => {
    const r = findPinches([L("h", [0, 0], [10, 0], [10, 0.5], [0, 0.5])], G);
    expect(r).toHaveLength(1);
    expect(r[0].a).toBe("h");
    expect(r[0].b).toBe("h");
    expect(r[0].gap_mm).toBeCloseTo(0.5, 6);
    expect(r[0].length_mm).toBeGreaterThan(6);
    expect(findPinches([L("bend", [0, 0], [10, 0], [10, 10])], G)).toEqual([]);
  });

  it("collinear overlap is a pinch with gap 0 (shortened by the junction ignore zones)", () => {
    const r = findPinches([L("a", [0, 0], [20, 0]), L("b", [5, 0], [15, 0])], G);
    expect(r).toHaveLength(1);
    expect(r[0].gap_mm).toBe(0);
    expect(r[0].length_mm).toBeCloseTo(10 - 2 * 1.5 * G, 0);
  });

  it("zero-length segments and repeated points give no NaN", () => {
    const r = findPinches([L("a", [0, 0], [0, 0], [10, 0], [10, 0]), L("b", [3, 0.3], [3, 0.3], [8, 0.3])], G);
    expect(r).toHaveLength(1);
    expect(Number.isFinite(r[0].gap_mm) && Number.isFinite(r[0].length_mm)).toBe(true);
    expect(findPinches([L("p", [1, 1], [1, 1]), L("q", [1, 1])], G)).toEqual([]);
  });
});

function rng(seed: number): () => number {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

describe("random scene", () => {
  const rand = rng(12345);
  const lines: Line[] = [];
  for (let i = 0; i < 300; i++) {
    let x = rand() * 47, y = rand() * 36, h = rand() * Math.PI * 2;
    const pts: Pt[] = [];
    for (let k = 0; k < 60; k++) {
      pts.push([x, y]);
      h += (rand() - 0.5) * 0.5;
      x = Math.min(47, Math.max(0, x + 0.2 * Math.cos(h)));
      y = Math.min(36, Math.max(0, y + 0.2 * Math.sin(h)));
    }
    lines.push({ id: `w${String(i).padStart(3, "0")}`, points: pts });
  }
  const shuffled = lines.slice();
  const r2 = rng(99);
  for (let i = shuffled.length - 1; i > 0; i--) {
    const j = Math.floor(r2() * (i + 1));
    [shuffled[i], shuffled[j]] = [shuffled[j], shuffled[i]];
  }

  it("runs fast and is independent of input order", () => {
    const t0 = performance.now();
    const c = findCrossings(lines);
    const t1 = performance.now();
    const p = findPinches(lines, G);
    const t2 = performance.now();
    console.log(`crossings ${(t1 - t0).toFixed(1)} ms (${c.length}), pinches ${(t2 - t1).toFixed(1)} ms (${p.length})`);
    // Generous runaway-only guard (CI machines vary a lot): catches an accidental O(n^2) blow-up,
    // not ordinary wall-clock jitter. Not a performance benchmark.
    expect(t1 - t0).toBeLessThan(5000);
    expect(t2 - t1).toBeLessThan(5000);
    expect(findCrossings(shuffled)).toEqual(c);
    expect(findPinches(shuffled, G)).toEqual(p);
    const keys = p.map((q) => q.a + "|" + q.b);
    expect([...keys].sort()).toEqual(keys);
  });
});
