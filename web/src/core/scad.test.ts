import { describe, expect, it } from "vitest";
import { demoInk } from "../demo";
import { CARD } from "./card";
import { chainWires } from "./graph";
import { findPins, patternData, patternDataScad, scadWires, SCAD_DEFAULTS } from "./scad";
import type { Pt } from "./graph";
import { derive } from "./session";

const { design, state } = derive(demoInk(), []);
const text = patternDataScad(design, state, "demo");
const num = (re: RegExp) => { const m = re.exec(text); if (!m) throw new Error("missing " + re); return m; };

describe("pattern_data.scad", () => {
  it("has every variable V1's fixtures read", () => {
    for (const v of ["pattern_name", "pat_card_w", "pat_card_h", "frame_rects", "wires", "pins"]) expect(text).toMatch(new RegExp(`(^|; )${v} =`, "m"));
    expect(text).toContain('pattern_name = "demo";');
    expect(text).toContain("pat_card_w = 63.5; pat_card_h = 88.9;");
  });

  it("frames equal V1's demo values for the default card", () => {
    expect(num(/^frame_rects = (.*);$/m)[1]).toBe("[ [0.14,0.14,63.22,88.62,3.035], [3.861,3.861,55.778,81.178,0], [8.25,44.9,47,36,0] ]");
  });

  it("framesOnly: the same frames, no wires and no pins, in both the numbers and the text", () => {
    const full = patternData(design, state, "demo"), fr = patternData(design, state, "demo", { framesOnly: true });
    expect(fr.frames).toEqual(full.frames);
    expect(fr.wires).toEqual([]); expect(fr.pins).toEqual([]); expect(fr.points).toBe(0);
    expect(fr.name).toBe(full.name);
    expect(full.wires.length).toBeGreaterThan(0);
    const t = patternDataScad(design, state, "demo", { framesOnly: true });
    expect(t).toMatch(/^wires = \[\];$/m);
    expect(t).toMatch(/^pins = \[ *\];$/m);
    expect(t).toMatch(/^frame_rects = (.*);$/m);
    expect(/^frame_rects = (.*);$/m.exec(t)![1]).toBe(num(/^frame_rects = (.*);$/m)[1]);
    expect(t).toContain('pattern_name = "demo";'); expect(t).toContain("pat_card_w = 63.5; pat_card_h = 88.9;");
    expect(patternDataScad(design, state, "demo")).toBe(text);        // the default is unchanged
  });

  it("converts Y-down window coordinates to Y-up card coordinates", () => {
    const d = patternData(design, state, "demo");
    // pick a wire-bearing wall that is not shortened: closed loops keep every point
    const loop = scadWires(design, state).find((w) => w.closed)!;
    const p = loop.points[0], sx = CARD.window.w / design.window_mm[0], sy = CARD.window.h / design.window_mm[1];
    const want: [number, number] = [Math.round((CARD.window.x + p[0] * sx) * 100) / 100, Math.round((CARD.h - (CARD.window.y + p[1] * sy)) * 100) / 100];
    expect(d.wires.some((w) => w.some((q) => Math.abs(q[0] - want[0]) < 0.011 && Math.abs(q[1] - want[1]) < 0.011))).toBe(true);
    // the window's top-left corner (0,0) is card (8.25, 88.9 - 8.0)
    expect(CARD.window.x).toBe(8.25);
    expect(CARD.h - CARD.window.y).toBeCloseTo(80.9, 6);
    // every art point lies inside the window rectangle (frames[2]) plus rounding
    const [wx, wy, ww, wh] = d.frames[2];
    for (const w of d.wires) for (const [x, y] of w) { expect(x).toBeGreaterThanOrEqual(wx - 0.01); expect(x).toBeLessThanOrEqual(wx + ww + 0.01); expect(y).toBeGreaterThanOrEqual(wy - 0.01); expect(y).toBeLessThanOrEqual(wy + wh + 0.01); }
  });

  it("writes one polyline per chained wire", () => {
    const n = chainWires(design, state).length;
    expect(scadWires(design, state).length).toBe(n);
    const body = /^wires = \[\n([\s\S]*?)\n\];$/m.exec(text)![1];
    expect(body.split("\n").length).toBe(patternData(design, state, "demo").wires.length);
    expect(patternData(design, state, "demo").wires.length).toBe(n);
  });

  it("every chained polyline is continuous and covers every wall exactly", () => {
    const byId = new Map(design.walls.map((w) => [w.id, w]));
    for (const sw of scadWires(design, state)) {
      // each wall's points appear, in order or reversed, as a contiguous run of the polyline
      let at = 0;
      const flat = sw.points.map((p) => p.join(","));
      const pieces = sw.walls.map((id) => byId.get(id)!.points.map((p) => p.join(",")));
      let covered = 0;
      for (const run of pieces) {
        const fwd = flat.join("|").includes(run.join("|")), rev = flat.join("|").includes([...run].reverse().join("|"));
        expect(fwd || rev || sw.closed).toBe(true);
        covered += run.length - 1;
      }
      at += covered;
      expect(sw.points.length - 1).toBeGreaterThanOrEqual(1);
      expect(sw.points.length - 1).toBe(covered);               // joins counted once
      for (let i = 1; i < sw.points.length; i++) expect(sw.points[i]).not.toEqual(sw.points[i - 1]);
      if (sw.closed) expect(sw.points[0]).toEqual(sw.points[sw.points.length - 1]);
      expect(at).toBeGreaterThan(0);
    }
  });

  it("has no NaN, keeps point spacing, and bounds pins", () => {
    expect(text).not.toMatch(/NaN|Infinity|undefined/);
    const d = patternData(design, state, "demo");
    for (const w of d.wires) for (let i = 1; i < w.length - 1; i++) expect(Math.hypot(w[i][0] - w[i - 1][0], w[i][1] - w[i - 1][1])).toBeGreaterThanOrEqual(SCAD_DEFAULTS.min_spacing - 0.011);
    expect(d.pins.length).toBeLessThanOrEqual(SCAD_DEFAULTS.max_pins);
  });

  it("sanitises the name", () => {
    expect(patternDataScad(design, state, 'a"b/c')).toContain('pattern_name = "abc";');
  });

  it("demo pattern gets a plausible number of pins", () => {
    const d = patternData(design, state, "demo");
    expect(d.pins.length).toBeGreaterThanOrEqual(8);
    expect(d.pins.length).toBeLessThanOrEqual(SCAD_DEFAULTS.max_pins);
  });

  it("writes the demo pattern for the CAD feasibility run", async () => {
    const dir: string | undefined = (globalThis as any).process?.env?.SCAD_OUT;   // no @types/node in this project
    if (!dir) return;
    const { mkdirSync, writeFileSync } = await import(/* @vite-ignore */ "node:" + "fs");
    mkdirSync(dir, { recursive: true });
    writeFileSync(dir + "/pattern_data.scad", text);
    const d = patternData(design, state, "demo");
    const all = { ...state, level: -Infinity };      // every wall a wire: free stroke, T junctions, small pupils
    writeFileSync(dir + "/pattern_all.scad", patternDataScad(design, all, "demoall"));
    writeFileSync(dir + "/pattern_all_stats.json", JSON.stringify({ wires: patternData(design, all, "x").wires.length, points: patternData(design, all, "x").points, pins: patternData(design, all, "x").pins.length, chain: chainWires(design, all).length }));
    writeFileSync(dir + "/pattern_stats.json", JSON.stringify({ wires: d.wires.length, points: d.points, pins: d.pins.length, chain: chainWires(design, state).length, walls: design.walls.length }));
  });
});

describe("findPins on smooth curves", () => {
  const card: [number, number] = [63.5, 88.9], off = SCAD_DEFAULTS.pin_d / 2 + CARD.wire / 2;
  const arc = (cx: number, cy: number, r: number, a0: number, a1: number, n = 180): Pt[] =>
    Array.from({ length: n + 1 }, (_, i) => { const a = ((a0 + ((a1 - a0) * i) / n) * Math.PI) / 180; return [cx + r * Math.cos(a), cy + r * Math.sin(a)] as Pt; });
  const segD = (p: Pt, a: Pt, b: Pt) => {
    const dx = b[0] - a[0], dy = b[1] - a[1], l2 = dx * dx + dy * dy, t = l2 ? Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2)) : 0;
    return Math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy);
  };
  const dist = (p: Pt, w: Pt[]) => Math.min(...w.slice(1).map((q, i) => segD(p, w[i], q)));

  it("a circle of radius 5 gets 6-9 pins, inside, at pin radius + half wire from the wire", () => {
    const c = arc(30, 40, 5, 0, 360);
    const pins = findPins([c], card);
    expect(pins.length).toBeGreaterThanOrEqual(6);
    expect(pins.length).toBeLessThanOrEqual(9);
    for (const p of pins) {
      expect(Math.hypot(p[0] - 30, p[1] - 40)).toBeCloseTo(5 - off, 1);
      expect(dist(p, c)).toBeCloseTo(off, 1);
    }
  });

  it("a square gets one pin inside each corner, tangent to both legs", () => {
    const sq: Pt[] = [[20, 20], [30, 20], [30, 30], [20, 30], [20, 20]];
    const pins = findPins([sq], card);
    expect(pins.length).toBe(4);
    const want = [[20 + off, 20 + off], [30 - off, 20 + off], [30 - off, 30 - off], [20 + off, 30 - off]];
    for (const w of want) expect(pins.some((p) => Math.hypot(p[0] - w[0], p[1] - w[1]) < 0.1)).toBe(true);
  });

  it("an S-curve gets pins on alternating sides", () => {
    const s = [...arc(30, 40, 5, 90, -90), ...arc(30, 30, 5, 90, 270).slice(1)];   // right-hand bulge, then left-hand
    const pins = findPins([s], card);
    const side = (p: Pt) => (p[0] > 30 ? "R" : "L");
    // first arc bulges right (wire at x up to 35): pins on its inside are at x < wire; second bulges left
    const top = pins.filter((p) => p[1] > 35), bot = pins.filter((p) => p[1] < 35);
    expect(top.length).toBeGreaterThanOrEqual(2);
    expect(bot.length).toBeGreaterThanOrEqual(2);
    expect(new Set(top.map(side)).size).toBe(1);
    expect(new Set(bot.map(side)).size).toBe(1);
    expect(side(top[0])).not.toBe(side(bot[0]));
  });

  it("a straight wire gets none", () => {
    expect(findPins([[[10, 10], [30, 10], [50, 10]]], card)).toEqual([]);
    expect(findPins([Array.from({ length: 200 }, (_, i): Pt => [10 + i * 0.2, 10 + i * 0.001])], card)).toEqual([]);
  });

  it("two wires 1.5 mm apart: no pin inside the other's groove", () => {
    const a = arc(30, 40, 5, 0, 180), b = arc(30, 40, 6.5, 0, 180);
    const pins = findPins([a, b], card);
    expect(pins.length).toBeGreaterThan(0);
    const need = SCAD_DEFAULTS.pin_d / 2 + SCAD_DEFAULTS.groove_w / 2;
    for (const p of pins) { expect(dist(p, a)).toBeGreaterThanOrEqual(Math.min(need, off) - 0.02); for (const w of [a, b]) expect(dist(p, w)).toBeGreaterThanOrEqual(off - 0.02); }
    // the outer wire's inside pins would sit 0.36 mm from the inner wire: all dropped
    for (const p of pins) expect(Math.hypot(p[0] - 30, p[1] - 40)).toBeLessThan(5.5);
    // pins never touch each other
    for (const p of pins) for (const q of pins) if (p !== q) expect(Math.hypot(p[0] - q[0], p[1] - q[1])).toBeGreaterThanOrEqual(SCAD_DEFAULTS.pin_spacing - 0.01);
  });

  it("drops pins outside the card", () => {
    expect(findPins([arc(1.5, 40, 5, 0, 360)], card).every((p) => p[0] >= 1)).toBe(true);
    expect(findPins([arc(30, 40, 5, 0, 360)], [20, 20]).length).toBe(0);
  });
});
