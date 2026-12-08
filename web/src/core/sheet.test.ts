import { describe, expect, it } from "vitest";
import { demoInk } from "../demo";
import type { Design, EditState, Pt, Wall } from "./graph";
import { curveText, cutList, frameLengths, kitWires, reportText, type KitWire } from "./kit";
import { review } from "./review";
import { derive } from "./session";
import { buildSheet, endsText, foldPoints, LABEL_FS, MAP_SCALE, placeLabels, rectSegDist, wireDrawing } from "./sheet";

/** A hand-made design: walls only (all wires), enough for kitWires / review / buildSheet. */
function fake(walls: { id: string; points: Pt[]; closed?: boolean; free?: boolean }[]): { design: Design; state: EditState } {
  const w: Wall[] = walls.map((x) => {
    let l = 0;
    for (let i = 1; i < x.points.length; i++) l += Math.hypot(x.points[i][0] - x.points[i - 1][0], x.points[i][1] - x.points[i - 1][1]);
    return { id: x.id, a: 1, b: 2, level: 5, closed: !!x.closed, free: !!x.free, length_mm: l, points: x.points };
  });
  const design: Design = {
    schema: "t", kind: "outline", window_mm: [47, 36], default_level: 0, max_level: 5, stroke_px: 2, warnings: [],
    cells: [{ id: 1, color: "#ffffff", area_mm2: 500, centroid: [5, 5] }, { id: 2, color: "#ffffff", area_mm2: 500, centroid: [40, 30] }],
    walls: w, label_map: { width: 47, height: 36, mm_per_px: 1, labels: new Int32Array(47 * 36).fill(1) },
  };
  return { design, state: { level: 0, overrides: new Map(), colors: new Map(), unresolved: 0 } };
}
const ringPts = (cx: number, cy: number, r: number): Pt[] => { const p: Pt[] = []; for (let a = 0; a < 360; a += 15) p.push([cx + r * Math.cos((a * Math.PI) / 180), cy + r * Math.sin((a * Math.PI) / 180)]); p.push(p[0]); return p; };
const box = (cx: number, cy: number, w: number, h: number): Pt[] => [[cx - w / 2, cy - h / 2], [cx + w / 2, cy - h / 2], [cx + w / 2, cy + h / 2], [cx - w / 2, cy + h / 2], [cx - w / 2, cy - h / 2]];

const demo = () => { const { design, state } = derive(demoInk(940, 720), []); return { design, state, wires: kitWires(design, state) }; };

/** Balanced-tag check for what the sheet emits (the style block is removed first). */
function balanced(html: string): boolean {
  const body = html.replace(/<style>[\s\S]*?<\/style>/, "").replace(/<!doctype[^>]*>/i, "");
  const stack: string[] = [];
  for (const m of body.matchAll(/<(\/?)([a-zA-Z][a-zA-Z0-9]*)\b[^>]*?(\/?)>/g)) {
    const [, close, tag, self] = m;
    if (self || tag === "meta") continue;
    if (close) { if (stack.pop() !== tag) return false; } else stack.push(tag);
  }
  return stack.length === 0;
}

describe("suggested order", () => {
  it("puts a through-wire before the stem that ends against it, even when the stem is longer, and loops first", () => {
    const { design, state } = fake([
      { id: "a1", points: [[10, 5], [15, 5]] }, { id: "a2", points: [[15, 5], [20, 5]] },     // through-wire, 10 mm
      { id: "b", points: [[15, 5], [15, 30]] },                                                // stem, 25 mm, ends against it
      { id: "c", points: ringPts(35, 25, 4), closed: true },                                   // a ring, 25 mm
    ]);
    const w = kitWires(design, state);
    expect(w.map((x) => x.kind)).toEqual(["loop", "open", "open"]);
    const stem = w.find((x) => x.length_mm > 20 && !x.closed)!, through = w.find((x) => x.length_mm === 10)!;
    expect(through.n).toBeLessThan(stem.n);
    expect(w[0].closed).toBe(true);                                     // closed loops first within a level
    expect(stem.ends![0]).toEqual({ to: "wire", n: through.n, through: true });
    expect(stem.ends![1]).toEqual({ to: "free" });
    expect(through.ends).toEqual([{ to: "free" }, { to: "free" }]);
  });
  it("breaks a cycle at the longer wire and says a wire is on the frame", () => {
    const { design, state } = fake([
      { id: "p", points: [[0, 10], [10, 10], [10, 0]] }, { id: "q", points: [[5, 20], [10, 20]] },
    ]);
    const w = kitWires(design, state);
    expect(w[0].ends![0]).toEqual({ to: "frame" });
    // two wires that end against each other's sides: the longer one goes first
    const t = fake([{ id: "x", points: [[10, 10], [30, 10], [30, 20]] }, { id: "y", points: [[20, 10], [20, 20], [45, 20]] }]);
    const c = kitWires(t.design, t.state);
    expect(c.map((x) => x.length_mm)).toEqual([35, 30]);
    expect(c[0].ends![0]).toEqual({ to: "wire", n: 2, through: true });
    expect(c[1].ends![1]).toEqual({ to: "wire", n: 1, through: true });
  });
});

describe("small loops", () => {
  const reviewOf = (pts: Pt[]) => { const { design, state } = fake([{ id: "r", points: pts, closed: true }]); return { design, state, rv: review(design, state), wires: kitWires(design, state) }; };
  it("flags a 0.9 mm ring and not a 4 mm ring", () => {
    const small = reviewOf(ringPts(10, 10, 0.45)), big = reviewOf(ringPts(10, 10, 2));
    const sl = small.rv.issues.filter((i) => i.kind === "small_loop");
    expect(sl.length).toBe(1);
    expect(sl[0].message).toMatch(/^Loop only 0\.9 mm across: too small to bend freehand\. Wrap it round a pin or drill shank/);
    expect(big.rv.issues.some((i) => i.kind === "small_loop")).toBe(false);
    expect(small.wires[0].small_loop!.width_mm).toBeCloseTo(0.9, 1);
    expect(big.wires[0].small_loop).toBeNull();
  });
  it("is information only: never flags the wall, and a long thin loop counts by its width", () => {
    const slot = reviewOf(box(20, 15, 10, 1.2));                         // sharp corners, no tight curve, 1.2 mm inside width
    expect(slot.rv.issues.map((i) => i.kind)).toContain("small_loop");
    expect(slot.rv.flagged.has("r")).toBe(false);
    expect(slot.wires[0].small_loop!.width_mm).toBeCloseTo(1.2, 1);
    expect(reviewOf(box(20, 15, 10, 2.4)).rv.issues.some((i) => i.kind === "small_loop")).toBe(false);
  });
  it("is counted on its own line in the kit report, and noted on the build sheet row", () => {
    const { design, state, rv, wires } = reviewOf(ringPts(10, 10, 0.45));
    const text = reportText("t", rv, wires, []);
    expect(text).toMatch(/Small loops[^\n]*\.\.\. 1\n/);
    expect(cutList("t", wires)).toContain("small loop");
    const html = buildSheet("t", "2026-12-01", wires, design, state);
    const row = html.split('<div class="row wire"')[1].split('<div class="row')[0];
    expect(row).toContain("too small to bend freehand");
    expect(html).toContain("small-loop");
    expect(buildSheet("t", "d", reviewOf(ringPts(10, 10, 2)).wires, design, state)).not.toContain('class="note small-loop"');
  });
  it("flags the demo's pupils", () => {
    const { design, state } = demo();
    expect(review(design, state).issues.filter((i) => i.kind === "small_loop").length).toBe(2);
  });
});

describe("build sheet", () => {
  const { design, state, wires } = demo();
  const html = buildSheet("Demo card", "2026-12-01", wires, design, state);
  it("is well-formed, self-contained and free of undefined / NaN", () => {
    expect(balanced(html)).toBe(true);
    expect(html).not.toMatch(/undefined|NaN|Infinity/);
    expect(html).not.toMatch(/<script|<link|<img|src=|href=|url\(/i);
    expect(html.match(/http/g)!.length).toBe(html.match(/xmlns="http:\/\/www\.w3\.org\/2000\/svg"/g)!.length);   // only the SVG namespace
    expect(html).toContain("Print at 100 %");
    expect(html).toContain('width="50mm"');
    expect(html).toContain("Build notes");
  });
  it("has one row per wire, in number order, plus the three frames at the cut-list lengths", () => {
    const ns = [...html.matchAll(/class="row wire" data-n="(\d+)"/g)].map((m) => +m[1]);
    expect(ns).toEqual(wires.map((w) => w.n));
    expect(ns).toEqual(ns.map((_, i) => i + 1));
    expect(html.match(/class="row frame"/g)!.length).toBe(3);
    for (const [, mm] of frameLengths()) expect(html).toContain(`cut ${mm.toFixed(1)} mm`);
    expect(html).toContain("wrap it round the frame mandrel".replace("w", "W"));
    for (const w of wires) expect(html).toContain(`Cut ${w.length_mm.toFixed(1)} mm`);
  });
  it("numbers the map with the wire numbers, clear of each other and of the wires", () => {
    const labs = [...html.matchAll(/<g class="lab" data-n="(\d+)" data-x="([-\d.]+)" data-y="([-\d.]+)" data-w="([\d.]+)" data-h="([\d.]+)">.*?<text[^>]*>(\d+)<\/text>/g)];
    expect(labs.map((m) => +m[1]).sort((a, b) => a - b)).toEqual(wires.map((w) => w.n));
    for (const m of labs) expect(m[1]).toBe(m[6]);
    const boxes = labs.map((m) => ({ n: +m[1], x: +m[2], y: +m[3], w: +m[4], h: +m[5] }));
    for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
      const a = boxes[i], b = boxes[j];
      expect(Math.abs(a.x - b.x) >= (a.w + b.w) / 2 || Math.abs(a.y - b.y) >= (a.h + b.h) / 2).toBe(true);
    }
    expect(LABEL_FS * 1).toBeGreaterThanOrEqual(3);                       // text at least 3 mm when printed
    for (const b of boxes) for (const w of wires) for (let i = 1; i < w.points.length; i++) {
      const a = w.points[i - 1].map((v) => v * MAP_SCALE) as Pt, c = w.points[i].map((v) => v * MAP_SCALE) as Pt;
      expect(rectSegDist(b.x - b.w / 2, b.y - b.h / 2, b.x + b.w / 2, b.y + b.h / 2, a, c)).toBeGreaterThanOrEqual(0.29);
    }
  });
  it("draws each wire at true size: user units are millimetres", () => {
    const w: KitWire = { n: 1, length_mm: 20, kind: "open", at: [0, 0], walls: [], points: [[3, 4], [23, 4]], closed: false, ends: [{ to: "free" }, { to: "free" }], folds: 0, small_loop: null, curves: [], gentle: false };
    const d = wireDrawing(w);
    expect(d.box.x1 - d.box.x0).toBeCloseTo(20, 9);
    expect(d.width).toBeCloseTo(20 + 2 * 3.5, 9);
    expect(d.svg).toContain(`width="${d.width.toFixed(2)}mm"`);
    expect(d.svg).toContain(`viewBox="0 0 ${d.width.toFixed(2)} ${d.height.toFixed(2)}"`);
    for (const m of html.matchAll(/class="wiredraw" width="([\d.]+)mm" height="([\d.]+)mm" viewBox="0 0 ([\d.]+) ([\d.]+)"/g)) { expect(m[1]).toBe(m[3]); expect(m[2]).toBe(m[4]); }
  });
  it("marks folds, direction and the start", () => {
    const w: KitWire = { n: 2, length_mm: 24, kind: "open", at: [0, 0], walls: [], points: [[0, 0], [12, 0], [12, 12]], closed: false, ends: [{ to: "frame" }, { to: "wire", n: 1, through: true }], folds: 1, small_loop: null, curves: [], gentle: false };
    const svg = wireDrawing(w).svg;
    expect(svg.match(/class="fold"/g)!.length).toBe(1);
    expect(svg).toContain('class="arrow"'); expect(svg).toContain('class="start"');
    expect(foldPoints(w.points, false, 1)[0].at[0]).toBeCloseTo(12, 0);
    expect(endsText(w)).toBe("Starts (dot) on the frame. Ends (arrow side) against W1.");
  });
  it("prints one quiet curves line per curved wire, and nothing for a wire with no curves", () => {
    const rows = html.split('<div class="row wire"').slice(1).map((r) => r.split('<div class="row')[0]);
    expect(rows.length).toBe(wires.length);
    wires.forEach((w, i) => {
      const line = /<div class="curves">([^<]*)<\/div>/.exec(rows[i]);
      const want = curveText(w.curves, w.gentle);
      if (want) expect(line?.[1]).toBe(want); else expect(line).toBeNull();
    });
    expect(wires.some((w) => w.curves.length)).toBe(true);
    expect(html).toMatch(/Curves: about [\d. ]+mm( and| across|,)/);
  });
  it("no longer talks about loading a jig or transferring wires", () => {
    expect(html).not.toMatch(/load the jig|loading order|would not transfer|transfer to the card|mirrored/i);
    expect(html).toContain("stamped");
  });
  it("escapes the project name", () => {
    const bad = buildSheet('<script>alert("x")</script> & co', "2026-12-01", wires, design, state);
    expect(bad).not.toContain("<script");
    expect(bad).toContain("&lt;script&gt;");
    expect(balanced(bad)).toBe(true);
  });
  it("places labels beside wires even when crowded", () => {
    const ws = [1, 2, 3, 4, 5].map((n) => ({ n, pts: [[10 + n * 1.5, 10], [10 + n * 1.5, 40]] as Pt[] }));
    const ls = placeLabels(ws, { x0: -9, y0: -9, x1: 100, y1: 60 });
    expect(ls.length).toBe(5);
    for (let i = 0; i < 5; i++) for (let j = i + 1; j < 5; j++)
      expect(Math.abs(ls[i].x - ls[j].x) >= (ls[i].w + ls[j].w) / 2 || Math.abs(ls[i].y - ls[j].y) >= (ls[i].h + ls[j].h) / 2).toBe(true);
  });
});
