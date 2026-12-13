import { describe, expect, it } from "vitest";
import { simplify, chaikin, traceArcs, type Pt } from "../engine/arcs";
import { suggestGaps } from "../engine/gaps";
import { interpretOutline, type Ink } from "../engine/outline";
import { paintLine } from "../engine/raster";
import { cellAt, cellGroups, chainWires, History, isWire, midpoint, replay, wallAt, type Design, type Op, type Wall } from "./graph";
import { review } from "./review";
import { derive, deserialize, MAX_INK_PX, PROJECT_FORMAT, serialize } from "./session";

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
    expect(review(design, state).issues.some((i) => i.kind === "vanished_cell")).toBe(true);
    // ...and a little way down the slider the sliver is merged away, although its area is 13 mm2:
    // it counts as no bigger than the circle that fits inside it
    const def = derive(one, [{ op: "set_level", level: 0.9 }]);
    expect(review(def.design, def.state).issues.some((i) => i.kind === "vanished_cell")).toBe(false);
    expect(review(def.design, def.state).cells).toBe(review(design, state).cells - 1);
  });
  // Inward-offset manufacturability check (review.ts): a hand-built single-cell design at
  // mm_per_px = 0.1 so LIMITS.wire_thick_mm/2 + LIMITS.fill_clearance_mm (0.55 mm) is a clean
  // 5.5 px erosion, well above the ~1 px wire paint band, letting the three cases below be sized
  // in px without rounding noise. Walls use a = 2 (the cell), b = 999 (not a real cell), so they
  // are never read as "dangling" (the two sides are never the same group).
  function erosionDesign(segmentsPx: [number, number, number, number][], insidePx: (x: number, y: number) => boolean, areaPx: number): { design: Design; state: ReturnType<typeof replay> } {
    const EW = 200, EH = 100, EMM = 0.1;
    const labels = new Int32Array(EW * EH);
    for (let y = 0; y < EH; y++) for (let x = 0; x < EW; x++) if (insidePx(x, y)) labels[y * EW + x] = 2;
    const walls: Wall[] = segmentsPx.map(([x0, y0, x1, y1], i): Wall => {
      const p0: Pt = [x0 * EMM, y0 * EMM], p1: Pt = [x1 * EMM, y1 * EMM];
      return { id: `e${i}`, a: 2, b: 999, level: 1, closed: false, free: false, length_mm: Math.hypot(p1[0] - p0[0], p1[1] - p0[1]), points: [p0, p1] };
    });
    const design: Design = {
      schema: "test", kind: "outline", window_mm: [EW * EMM, EH * EMM],
      cells: [{ id: 2, color: "#ffffff", area_mm2: areaPx * EMM * EMM, centroid: [(EW * EMM) / 2, (EH * EMM) / 2] }],
      walls, default_level: 0, max_level: 1,
      label_map: { width: EW, height: EH, mm_per_px: EMM, labels }, stroke_px: 2, warnings: [],
    };
    return { design, state: replay(design, []) };
  }
  it("keeps a cell whose eroded interior still has room for fill", () => {
    const { design, state } = erosionDesign(
      [[20, 20, 50, 20], [50, 20, 50, 80], [50, 80, 20, 80], [20, 80, 20, 20]],   // 30 x 60 px rectangle
      (x, y) => x >= 20 && x < 50 && y >= 20 && y < 80,
      30 * 60,
    );
    const issues = review(design, state).issues.map((i) => i.kind);
    expect(issues).not.toContain("vanished_cell");
    expect(issues).not.toContain("split_cell");
  });
  it("flags a cell that would vanish if shrunk inward by the wire thickness and fill clearance", () => {
    const { design, state } = erosionDesign(
      [[20, 47, 180, 47], [180, 47, 180, 53], [180, 53, 20, 53], [20, 53, 20, 47]],   // 160 x 6 px strip
      (x, y) => x >= 20 && x < 180 && y >= 47 && y < 53,
      160 * 6,
    );
    const issues = review(design, state).issues.map((i) => i.kind);
    expect(issues).toContain("vanished_cell");
    expect(issues).not.toContain("narrow_cell");
    expect(issues).not.toContain("split_cell");
  });
  it("flags a cell that would split into two pockets of fill, even though it survives as a whole", () => {
    const { design, state } = erosionDesign(
      [
        [20, 20, 50, 20], [50, 20, 50, 47], [50, 47, 150, 47], [150, 47, 150, 20], [150, 20, 180, 20], [180, 20, 180, 80],
        [180, 80, 150, 80], [150, 80, 150, 53], [150, 53, 50, 53], [50, 53, 50, 80], [50, 80, 20, 80], [20, 80, 20, 20],
      ],   // dumbbell: two 30 x 60 px bulbs joined by a 100 x 6 px waist
      (x, y) => (x >= 20 && x < 50 && y >= 20 && y < 80) || (x >= 150 && x < 180 && y >= 20 && y < 80) || (x >= 50 && x < 150 && y >= 47 && y < 53),
      30 * 60 * 2 + 100 * 6,
    );
    const issues = review(design, state).issues.map((i) => i.kind);
    expect(issues).toContain("split_cell");
    expect(issues).not.toContain("vanished_cell");
  });

  it("accepts a 300 mm project (up to 40 Mpx) and still refuses bigger or malformed ones", () => {
    const file = (w: number, h: number, runs: unknown[]) => JSON.stringify({ format: PROJECT_FORMAT, name: "big", ink: { width: w, height: h, mm_per_px: 0.1, runs }, ops: [] });
    expect(MAX_INK_PX).toBe(40e6);
    const ok = deserialize(file(3000, 3000, [9e6]));                           // 300 mm at 10 px/mm
    expect(ok.ink.data.length).toBe(9e6);
    expect(deserialize(file(6100, 6100, [6100 * 6100])).ink.width).toBe(6100);   // 305 mm at 20 px/mm, 37 Mpx
    expect(() => deserialize(file(7000, 7000, [49e6]))).toThrow("incomplete");   // 49 Mpx
    expect(() => deserialize(file(3000, 3000, [8e6]))).toThrow("damaged");       // runs do not fill the ink
  });
  it("round-trips a project file and keeps history honest", () => {
    const ops: Op[] = [{ op: "set_level", level: 2 }];
    const p = deserialize(serialize({ format: PROJECT_FORMAT, name: "t", ink, ops }));
    expect(p.ink.data).toEqual(ink.data); expect(p.ops).toEqual(ops);
    expect(() => deserialize('{"format":"x"}')).toThrow();
    const raw = JSON.parse(serialize({ format: PROJECT_FORMAT, name: "t", ink, ops }));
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
