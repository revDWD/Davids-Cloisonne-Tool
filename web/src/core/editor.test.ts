import { describe, expect, it } from "vitest";
import { simplify, chaikin, traceArcs, type Pt } from "../engine/arcs";
import { suggestGaps } from "../engine/gaps";
import { interpretOutline, type Ink } from "../engine/outline";
import { paintLine } from "../engine/raster";
import { cellAt, cellGroups, chainWires, History, isWire, midpoint, replay, wallAt, type Op } from "./graph";
import { review } from "./review";
import { derive, deserialize, serialize } from "./session";

// original test drawing: a body with two eyes and a belly, a wing whose outline has a gap,
// and a mouth line that encloses nothing. 600 x 460 px = 47 x 36 mm.
const W = 600, H = 460, MM = 47 / W;
function ring(d: Uint8Array, cx: number, cy: number, r: number, from = 0, to = 360) {
  const pts: Pt[] = [];
  for (let a = from; a <= to; a += 2) pts.push([cx + r * Math.cos((a * Math.PI) / 180), cy + r * Math.sin((a * Math.PI) / 180)]);
  paintLine(d, W, H, pts, 2);
}
function drawing(): Ink {
  const d = new Uint8Array(W * H);
  ring(d, 250, 240, 150);                    // body
  ring(d, 250, 300, 70);                     // belly
  ring(d, 200, 170, 24); ring(d, 300, 170, 24);   // eyes, about 11 mm2 each
  ring(d, 500, 120, 60, 12, 348);            // wing: open on the right by 24 degrees (about 2 mm)
  paintLine(d, W, H, [[215, 215], [285, 215]], 2);   // mouth
  return { data: d, width: W, height: H, mm_per_px: MM };
}

describe("arcs", () => {
  it("keeps loops through a junction attached, and never flattens a loop", () => {
    const lab = new Int32Array(400).fill(1);
    for (let y = 5; y < 10; y++) for (let x = 5; x < 10; x++) lab[y * 20 + x] = 2;
    for (let y = 10; y < 15; y++) for (let x = 10; x < 15; x++) lab[y * 20 + x] = 3;
    const inner = traceArcs(lab, 20, 20).filter((a) => a.a !== 0);
    expect(inner.length).toBe(2);
    for (const a of inner) {
      expect(a.island).toBe(false);
      const s = chaikin(simplify(a.pts, 0.3), 2, a.island);
      expect(s[0]).toEqual([10, 10]); expect(s[s.length - 1]).toEqual([10, 10]);
      expect(simplify(a.pts, 50).length).toBeGreaterThanOrEqual(4);
    }
    const border = traceArcs(lab, 20, 20).filter((a) => a.a === 0);
    expect(border.reduce((t, a) => t + a.pts.length - 1, 0)).toBe(80);
  });
});

describe("outline engine", () => {
  const ink = drawing(), d = interpretOutline(ink);
  it("finds the enclosed areas and the free stroke", () => {
    // the wing leaks into the background through its gap: background, body, belly, two eyes
    expect(d.cells.length).toBe(5);
    const areas = d.cells.map((c) => c.area_mm2).sort((a, b) => a - b);
    expect(areas[0]).toBeGreaterThan(8); expect(areas[1]).toBeLessThan(14);
    const free = d.walls.filter((w) => w.free);
    expect(free.length).toBe(2);                                  // the mouth, and the open wing outline
    expect(free.every((w) => w.a === w.b)).toBe(true);
  });
  it("turns a solid black shape into a cell of its own", () => {
    const d2 = Uint8Array.from(ink.data);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if ((x - 250) ** 2 + (y - 120) ** 2 < 20 * 20) d2[y * W + x] = 1;   // a filled dot on the body
    const r = interpretOutline({ ...ink, data: d2 });
    expect(r.cells.length).toBe(6);
    const dot = r.cells.find((c) => c.color === "#2b2b2b")!;
    expect(dot.area_mm2).toBeGreaterThan(5); expect(dot.area_mm2).toBeLessThan(9);
  });
  it("keeps a bold outline as a line", () => {
    const d2 = new Uint8Array(W * H);
    const box = (x0: number, y0: number, x1: number, y1: number, r: number) => paintLine(d2, W, H, [[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]], r);
    box(100, 80, 500, 380, 4);                                    // 8 px contour
    paintLine(d2, W, H, [[300, 80], [300, 380]], 1); paintLine(d2, W, H, [[100, 180], [500, 180]], 1); paintLine(d2, W, H, [[100, 280], [500, 280]], 1);
    const r = interpretOutline({ ...ink, data: d2 });
    expect(r.cells.length).toBe(7);                               // six panes and the outside
    expect(r.cells.some((c) => c.color === "#2b2b2b")).toBe(false);
  });
  it("merges an eye into the face, not the background, as detail drops", () => {
    const s = replay(d, [{ op: "set_level", level: 4 }]);         // hides cells under 16 mm2
    const g = cellGroups(d, s);
    const eye = cellAt(d, [200 * MM, 170 * MM]), body = cellAt(d, [250 * MM, 120 * MM]), bg = cellAt(d, [20 * MM, 20 * MM]);
    expect(g.get(eye)).toBe(g.get(body));
    expect(g.get(body)).not.toBe(g.get(bg));
  });
  it("suggests the gap, and drawing across it makes the wing a cell", () => {
    const gaps = suggestGaps(ink);
    expect(gaps.length).toBe(1);
    expect(gaps[0].length_mm).toBeGreaterThan(1.2); expect(gaps[0].length_mm).toBeLessThan(2.6);
    const ops: Op[] = [{ op: "add_stroke", points: [gaps[0].from, gaps[0].to] }];
    const after = derive(ink, ops);
    expect(after.design.cells.length).toBe(6);
    expect(suggestGaps(after.ink).length).toBe(0);
    // a line that stops short of another line is bridged straight ahead
    const tee = new Uint8Array(W * H);
    paintLine(tee, W, H, [[100, 100], [100, 400]], 2); paintLine(tee, W, H, [[300, 250], [118, 250]], 2);
    const g2 = suggestGaps({ data: tee, width: W, height: H, mm_per_px: MM });
    expect(g2.filter((g) => g.length_mm < 2.5 && Math.abs(g.to[0] - 100 * MM) < 0.6).length).toBe(1);
    expect(derive(ink, []).design.cells.length).toBe(5);          // undo is just a shorter op list
  });
});

describe("editing", () => {
  const ink = drawing();
  it("pins by place, merges cells, paints, and survives a later stroke", () => {
    const { design } = derive(ink, []);
    const onBelly: Pt = [250 * MM, 230 * MM];                      // top of the belly ring
    let ops: Op[] = [{ op: "set_wall", at: onBelly, wire: false }];
    let { design: d1, state } = derive(ink, ops);
    const belly = cellAt(d1, [250 * MM, 300 * MM]), body = cellAt(d1, [250 * MM, 120 * MM]);
    expect(cellGroups(d1, state).get(belly)).toBe(cellGroups(d1, state).get(body));
    ops = [...ops, { op: "add_stroke", points: [[540 * MM, 90 * MM], [560 * MM, 150 * MM]] }, { op: "set_level", level: 0 }];
    ({ design: d1, state } = derive(ink, ops));
    expect(state.unresolved).toBe(0);                             // the pin still finds its line after re-deriving
    expect(d1.walls.filter((w) => !isWire(w, state) && !w.free).length).toBe(1);
    const m: Op[] = [{ op: "merge", a: [200 * MM, 170 * MM], b: [250 * MM, 120 * MM] }, { op: "set_color", at: [250 * MM, 120 * MM], color: "#ff0000" }];
    const r = derive(ink, m), g = cellGroups(r.design, r.state);
    expect(g.get(cellAt(r.design, [200 * MM, 170 * MM]))).toBe(g.get(cellAt(r.design, [250 * MM, 120 * MM])));
    expect(r.state.colors.size).toBe(2);                          // body and the merged eye
    // merging cells that are not neighbours, or a cell with itself, does nothing and says so
    const far = derive(ink, [{ op: "merge", a: [200 * MM, 170 * MM], b: [300 * MM, 170 * MM] }, { op: "merge", a: [250 * MM, 120 * MM], b: [250 * MM, 125 * MM] }]);
    expect(far.state.unresolved).toBe(2); expect(far.state.overrides.size).toBe(0);
    // every wall can be picked by its own midpoint, straight two-point walls included
    for (const w of design.walls) expect(wallAt(design, midpoint(w.points))?.id).toBe(w.id);
  });
  it("chains a ring into one wire and reviews the pattern", () => {
    const { design, state } = derive(ink, []);
    const wires = chainWires(design, state);
    expect(wires.filter((w) => w.length_mm > 60).length).toBe(1);  // the body outline is one wire
    const rv = review(design, state);
    // the straight mouth cannot stand and starts hidden; the curved open wing outline stays
    expect(rv.cells).toBe(5); expect(rv.free).toBe(1);
    expect(rv.issues.filter((i) => i.kind === "free_wire").length).toBe(1);
    expect(review(design, replay(design, [{ op: "set_level", level: 0 }])).free).toBe(2);
    expect(rv.issues.some((i) => i.kind === "small_cell")).toBe(false);
    const few = review(design, replay(design, [{ op: "set_level", level: 4 }]));   // eyes absorbed
    expect(few.cells).toBe(3);
  });
  it("styling rounds corners without changing the cells, and is one undoable op", () => {
    const d = new Uint8Array(W * H);
    paintLine(d, W, H, [[150, 100], [450, 100], [450, 350], [150, 350], [150, 100]], 2);      // a box
    paintLine(d, W, H, [[150, 220], [220, 180], [290, 260], [360, 180], [450, 220]], 2);      // a zigzag across it
    const box: Ink = { data: d, width: W, height: H, mm_per_px: MM };
    const plain = derive(box, []), styled = derive(box, [{ op: "set_style", on: true }]);
    expect(styled.design.cells.length).toBe(plain.design.cells.length);
    expect(review(styled.design, styled.state).corners).toBeLessThan(review(plain.design, plain.state).corners);
    expect(review(styled.design, styled.state).issues.some((i) => i.kind === "crossing")).toBe(false);
    for (const w of styled.design.walls.filter((x) => !x.closed)) {                           // junctions did not move
      const ends = [w.points[0], w.points[w.points.length - 1]];
      for (const e of ends) expect(plain.design.walls.some((p) => p.points.some((q) => Math.hypot(q[0] - e[0], q[1] - e[1]) < 1e-9))).toBe(true);
    }
    expect(derive(box, [{ op: "set_style", on: true }, { op: "set_style", on: false }]).design.walls[0].points).toEqual(plain.design.walls[0].points);
  });
  it("flags a sliver between two close wires", () => {
    const d = new Uint8Array(W * H);
    ring(d, 300, 230, 150);
    paintLine(d, W, H, [[150, 200], [450, 200]], 2); paintLine(d, W, H, [[150, 212], [450, 212]], 2);   // 0.6 mm apart
    const one: Ink = { data: d, width: W, height: H, mm_per_px: MM };
    const { design, state } = derive(one, [{ op: "set_level", level: 0 }]);
    expect(review(design, state).issues.some((i) => i.kind === "narrow_cell")).toBe(true);
    // ...and a little way down the slider the sliver is merged away, although its area is 13 mm2:
    // it counts as no bigger than the circle that fits inside it
    const def = derive(one, [{ op: "set_level", level: 0.9 }]);
    expect(review(def.design, def.state).issues.some((i) => i.kind === "narrow_cell")).toBe(false);
    expect(review(def.design, def.state).cells).toBe(review(design, state).cells - 1);
  });
  it("round-trips a project file and keeps history honest", () => {
    const ops: Op[] = [{ op: "set_level", level: 2 }];
    const p = deserialize(serialize({ format: "pokecloisonne-project/0.3", name: "t", ink, ops }));
    expect(p.ink.data).toEqual(ink.data); expect(p.ops).toEqual(ops);
    expect(() => deserialize('{"format":"x"}')).toThrow();
    const raw = JSON.parse(serialize({ format: "pokecloisonne-project/0.3", name: "t", ink, ops }));
    for (const bad of [[null], [{ op: "set_wall" }], [{ op: "add_stroke", points: [[0, 0]] }], [{ op: "merge", a: [1, 1] }], [{ op: "add_stroke", points: [[0, 0], [1e12, 0]] }], [{ op: "set_color", at: [1, 1], color: "url(x)" }]])
      expect(() => deserialize(JSON.stringify({ ...raw, ops: bad }))).toThrow();
    expect(() => deserialize(JSON.stringify({ ...raw, ink: { ...raw.ink, mm_per_px: 0 } }))).toThrow();
    // a drawing that cannot be interpreted does not poison the cache for the one that can
    const allInk: Ink = { data: new Uint8Array(W * H).fill(1), width: W, height: H, mm_per_px: MM };
    expect(() => derive(allInk, [])).toThrow();
    expect(derive(ink, [{ op: "add_stroke", points: [[1, 1], [3, 1]] }]).design.cells.length).toBe(5);
    const h = new History();
    h.push({ op: "set_level", level: 1 }); h.push({ op: "set_level", level: 2 }, true); h.push({ op: "merge", a: [1, 1], b: [2, 2] });
    expect(h.ops.length).toBe(2);
    h.undo(); expect(h.canRedo).toBe(true); h.reset([]); expect(h.canRedo).toBe(false);
    h.push({ op: "set_level", level: 1 }); h.push({ op: "set_level", level: 2 }); expect(h.ops.length).toBe(2);   // separate uses
    h.push({ op: "set_level", level: 3 }, true); expect(h.ops.length).toBe(2);                                       // one drag
  });
});

import { boxAspect, defaultBox, dragBox, moveBox, placement } from "./crop";
import { demoInk } from "../demo";
import { curveRuns, curveText, cutList, kitReadme, kitWires, postSizes, reportText } from "./kit";
import { assemblyGuide, printGuide } from "./guide";
import { buildSheet } from "./sheet";

describe("crop geometry", () => {
  const PW = 1224, PH = 1584, A = 47 / 36;
  it("keeps a locked box at the art window's shape, whichever way it is dragged", () => {
    for (const [s, p] of [[[0.2, 0.2], [0.8, 0.5]], [[0.8, 0.5], [0.2, 0.2]], [[0.2, 0.2], [0.25, 0.9]], [[0.5, 0.95], [0.9, 0.99]], [[0.1, 0.5], [0.9, 0.1]]] as [[number, number], [number, number]][]) {
      const b = dragBox(s, p, PW, PH, A);
      expect(boxAspect(b, PW, PH)).toBeCloseTo(A, 6);
      expect(Math.min(...b)).toBeGreaterThanOrEqual(-1e-9); expect(Math.max(...b)).toBeLessThanOrEqual(1 + 1e-9);
    }
    expect(boxAspect(defaultBox(PW, PH, A), PW, PH)).toBeCloseTo(A, 6);
    expect(boxAspect(moveBox(defaultBox(PW, PH, A), 0.5, -0.5), PW, PH)).toBeCloseTo(A, 6);
  });
  it("never stretches: one scale for both axes, centred in the window", () => {
    const locked = placement(dragBox([0.2, 0.2], [0.8, 0.5], PW, PH, A), PW, PH, 940, 720);
    expect(locked.dw).toBeCloseTo(940, 6); expect(locked.dh).toBeCloseTo(720, 6);
    const wide = placement([0.19, 0.175, 0.81, 0.515], PW, PH, 940, 720);      // a card's own art frame, about 1.41 : 1
    expect(wide.dw / wide.sw).toBeCloseTo(wide.dh / wide.sh, 9);
    expect(wide.dw).toBeCloseTo(940, 6); expect(wide.dh).toBeLessThan(720);
    expect(wide.dy).toBeCloseTo((720 - wide.dh) / 2, 9);
    const tall = placement([0.3, 0.1, 0.5, 0.9], PW, PH, 940, 720);
    expect(tall.dh).toBeCloseTo(720, 6); expect(tall.dx).toBeGreaterThan(0);
  });
});

describe("kit", () => {
  it("numbers the wires in suggested order and lists every piece", () => {
    const { design, state } = derive(drawing(), []);
    const wires = kitWires(design, state);
    expect(wires.map((w) => w.n)).toEqual(wires.map((_, i) => i + 1));
    expect(wires[0].kind).toBe("loop");                               // the body outline: a closed loop, nothing to wait for, longest
    expect(wires[0].closed).toBe(true);
    expect(wires.filter((w) => w.kind === "free").length).toBe(1);
    for (const w of wires) { expect(w.points.length).toBeGreaterThan(1); expect(w.closed).toBe(w.kind === "loop"); expect(w.ends === null).toBe(w.closed); }
    const text = cutList("t", wires);
    expect(text).toContain("Outer frame"); expect(text.match(/^  W\d+/gm)!.length).toBe(wires.length);
    expect(text.match(/^  W(\d+)/gm)!.map((l) => +l.slice(3))).toEqual(wires.map((w) => w.n));     // listed in number order
    expect(text).toMatch(/Window frame\s+166\.0 mm/);
    expect(reportText("t", review(design, state), wires, [])).toContain("Free wires (enclose nothing, touch no other wire) ..... 1");
  });
  it("never has a wire end against a later-numbered wire, except in a cycle", () => {
    for (const ops of [[], [{ op: "set_level", level: 0 } as const]]) {
      const { design, state } = derive(demoInk(940, 720), [...ops]);
      const wires = kitWires(design, state), byN = new Map(wires.map((w) => [w.n, w]));
      expect(wires.length).toBeGreaterThan(5);
      const through = (w: (typeof wires)[number]) => (w.ends ?? []).flatMap((e) => (e.to === "wire" && e.through ? [e.n] : []));
      const reaches = (from: number, to: number, seen = new Set<number>()): boolean => through(byN.get(from)!).some((m) => m === to || (!seen.has(m) && seen.add(m) && reaches(m, to, seen)));
      let ends = 0;
      for (const w of wires) for (const e of w.ends ?? []) {
        if (e.to !== "wire") continue;
        ends++;
        expect(byN.has(e.n)).toBe(true);                                  // can only butt against a wire that exists
        expect(e.n).not.toBe(w.n);
        if (e.n > w.n) {                                                  // a later wire: only if it also ends against this one (a cycle) or just touches ends
          const back = byN.get(e.n)!.ends!.some((x) => x.to === "wire" && x.n === w.n) || reaches(e.n, w.n);
          expect(back).toBe(true);
        }
        if (e.through && e.n > w.n) expect(reaches(e.n, w.n)).toBe(true);
      }
      expect(ends).toBeGreaterThan(0);
    }
  });
  it("cut list and report describe the new method: a suggested order, no jig loading", () => {
    const { design, state } = derive(drawing(), []);
    const wires = kitWires(design, state);
    const text = cutList("t", wires), rep = reportText("t", review(design, state), wires, []);
    expect(text).toContain("suggested order"); expect(text).toMatch(/section by section/);
    const d = derive(demoInk(940, 720), []);
    expect(cutList("t", kitWires(d.design, d.state))).toMatch(/ {3}tweezers/);       // the tweezers flag stays
    for (const t of [text, rep, kitReadme("t", "2026-12-03", ["transfer_stamp.stl", "frame_jig.stl"])]) expect(t).not.toMatch(/loading order|load them into|loaded into the jig|load the jig|flip|press block|spreader.*in this kit/i);
    expect(rep).toContain("stamping the pattern onto the blank");
  });
  it("the README lists the new tools and says what is and is not tested", () => {
    const r = kitReadme("t", "2026-12-03", ["transfer_stamp.stl", "registration_tray.stl", "frame_mandrels.stl", "frame_jig.stl", "pin_jig.stl", "tolerance_coupon.stl"]);
    for (const w of ["transfer stamp", "registration tray", "frame mandrels", "frame jig", "pin jig", "tolerance coupon", "OPTIONAL", "BENCH STATUS"]) expect(r.toLowerCase()).toContain(w.toLowerCase());
    expect(r).not.toMatch(/wire_jig/);
    expect(r).toContain("There is no wire jig for the artwork");
  });
  it("never words a sharp fold as a problem", () => {
    const { design, state } = derive(demoInk(940, 720), []);
    const wires = kitWires(design, state);
    const g = { name: "t", date: "d", wires, review: review(design, state), fixtures: [{ file: "pin_jig.stl", what: "x", prebuilt: false, included: true }, { file: "frame_jig.stl", what: "x", prebuilt: false, included: true }], pins: 3 };
    const all = [assemblyGuide(g), printGuide(g), buildSheet("t", "d", wires, design, state), cutList("t", wires), reportText("t", g.review, wires, []), kitReadme("t", "d", ["pin_jig.stl"])].join("\n");
    expect(all).not.toMatch(/fold[^.\n]*(difficult|hard to|tricky|avoid|problem|trouble|tight|awkward)|(difficult|hard to|tricky|avoid|problem|trouble|awkward)[^.\n]*fold/i);
    expect(all).toMatch(/sharp fold/i);
  });
});

// ---- post sizes: curved runs of a wire, nearest post diameter for the inside radius ----
describe("curve runs and post sizes", () => {
  const circle = (r: number, n = 360): Pt[] => { const p: Pt[] = []; for (let i = 0; i < n; i++) { const a = (2 * Math.PI * i) / n; p.push([20 + r * Math.cos(a), 20 + r * Math.sin(a)]); } p.push(p[0]); return p; };
  /** integrate a path: list of [arc length mm, curvature 1/mm] pieces, starting at (0,0) heading +x */
  const path = (pieces: [number, number][], ds = 0.05): Pt[] => {
    let x = 0, y = 0, h = 0; const out: Pt[] = [[x, y]];
    for (const [L, k] of pieces) for (let s = 0; s < L; s += ds) { h += k * ds; x += Math.cos(h) * ds; y += Math.sin(h) * ds; out.push([x, y]); }
    return out;
  };
  it("a circle of known radius is one run at that radius, and its post is the nearest size to the INSIDE diameter", () => {
    for (const [r, post] of [[5, 10], [2.14, 4], [8, 16], [1.64, 3]] as [number, number][]) {
      const runs = curveRuns(circle(r), true);
      expect(runs.length).toBe(1);
      expect(runs[0].radius_mm).toBeGreaterThan(r * 0.95); expect(runs[0].radius_mm).toBeLessThan(r * 1.05);
      expect(runs[0].turn_deg).toBeGreaterThan(300);
      expect(postSizes(circle(r), true)).toEqual({ sizes: [post], gentle: false });
    }
  });
  it("a gentle circle (radius over 10 mm) gets no post size, only the by-hand note", () => {
    expect(postSizes(circle(15), true)).toEqual({ sizes: [], gentle: true });
    expect(curveText([], true)).toBe("Gentle curve: shape it by hand.");
  });
  it("an S-curve of a 3 mm and an 8 mm arc gives two sizes, tighter first", () => {
    const s = path([[(120 * Math.PI) / 180 * 3, 1 / 3], [(60 * Math.PI) / 180 * 8, -1 / 8], [4, 0]]);
    const runs = curveRuns(s, false);
    expect(runs.length).toBe(2);
    expect(runs[0].sign).toBe(-runs[1].sign as 1 | -1);
    expect(postSizes(s, false)).toEqual({ sizes: [6, 16], gentle: false });
    expect(curveText([6, 16], false)).toBe("Curves: about 6 mm and 16 mm across (round a drill shank or post of that size).");
  });
  it("a square, a straight wire and a zig-zag have curves of none: sharp folds are not curves", () => {
    const sq: Pt[] = [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]];
    expect(postSizes(sq, true)).toEqual({ sizes: [], gentle: false });
    expect(postSizes([[0, 0], [30, 0]], false)).toEqual({ sizes: [], gentle: false });
    expect(postSizes([[0, 0], [8, 0], [8, 8], [16, 8], [16, 0]], false)).toEqual({ sizes: [], gentle: false });
    expect(curveText([], false)).toBe("");
  });
  it("a curve between two sharp folds is found, and the folds are not counted as curve", () => {
    const p = path([[8, 0], [Math.PI * 3, 1 / 3], [8, 0]]);          // a half circle of 3 mm radius between straights
    const q: Pt[] = [...p, [p[p.length - 1][0], p[p.length - 1][1] + 0]];
    const r = postSizes(q, false);
    expect(r.sizes).toEqual([6]);
  });
  it("lists at most three sizes, the ones with the most arc, ascending", () => {
    const p = path([[3, 0], [(90 * Math.PI) / 180 * 2, 1 / 2], [3, 0], [(90 * Math.PI) / 180 * 4, -1 / 4], [3, 0], [(90 * Math.PI) / 180 * 6, 1 / 6], [3, 0], [(90 * Math.PI) / 180 * 9, -1 / 9], [3, 0]]);
    const r = postSizes(p, false);
    expect(r.sizes.length).toBeLessThanOrEqual(3);
    expect([...r.sizes].sort((a, b) => a - b)).toEqual(r.sizes);
    expect(r.sizes).not.toContain(4);          // the 2 mm arc has the least arc of the four
  });
  it("KitWire carries the sizes", () => {
    const { design, state } = derive(demoInk(940, 720), []);
    const wires = kitWires(design, state);
    for (const w of wires) expect(w.curves).toEqual(postSizes(w.points, w.closed).sizes);
    expect(wires.some((w) => w.curves.length > 0)).toBe(true);
    expect(wires.some((w) => w.curves.length === 0)).toBe(true);
  });
});
