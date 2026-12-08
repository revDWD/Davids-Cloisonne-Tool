import { describe, expect, it } from "vitest";
import { CARD } from "./card";
import { assemblyGuide, printGuide, type GuideInput } from "./guide";
import type { KitWire } from "./kit";
import type { Review } from "./review";

const review = (over: Partial<Review> = {}): Review => ({ wires: 6, wire_mm: 100, cells: 5, free: 0, issues: [], flagged: new Set(), corners: 0, ...over });
const wire = (n: number, length_mm: number, kind: KitWire["kind"]): KitWire =>
  ({ n, length_mm, kind, at: [1, 1], walls: [], points: [[0, 0], [length_mm, 0]], closed: false, ends: kind === "loop" ? null : [{ to: "free" }, { to: "free" }], folds: 0, small_loop: null, curves: [], gentle: false });

const fixtures = [
  { file: "tolerance_coupon.stl", what: "slot-clearance test print", prebuilt: true, included: true },
  { file: "registration_tray.stl", what: "holds the blank flat and square", prebuilt: true, included: true },
  { file: "transfer_stamp.stl", what: "stamps the pattern onto the blank", prebuilt: false, included: true },
  { file: "frame_mandrels.stl", what: "blocks the frame loops are formed round", prebuilt: false, included: true },
  { file: "frame_jig.stl", what: "optional frame grooves", prebuilt: false, included: true },
  { file: "pin_jig.stl", what: "bending board", prebuilt: false, included: false },
  { file: "press_block.stl", what: "old press block", prebuilt: true, included: false },
];

const base = (over: Partial<GuideInput> = {}): GuideInput => ({
  name: "Test card", date: "2026-12-01",
  wires: [wire(1, 40, "open"), wire(2, 24.4, "loop"), wire(3, 12, "open"), wire(4, 4.8, "open"), wire(5, 3.2, "open"), wire(6, 2.1, "open")],
  review: review(), fixtures, pins: 4, ...over,
});

const stepNumbers = (md: string) => md.split("\n").flatMap((l) => { const m = /^(\d+)\. /.exec(l); return m ? [+m[1]] : []; });
const section = (md: string, head: string) => { const i = md.indexOf(`## ${head}`); const j = md.indexOf("\n## ", i + 1); return md.slice(i, j < 0 ? undefined : j); };

describe("fixtures", () => {
  it("mentions every included file and no excluded one, in both guides", () => {
    for (const text of [assemblyGuide(base()), printGuide(base())]) {
      for (const f of fixtures) {
        if (f.included) expect(text).toContain(f.file);
        else expect(text).not.toContain(f.file);
      }
    }
  });
  it("prints the coupon, the tray, the stamp and the mandrels in that order, then the optional parts", () => {
    const s = printGuide(base({ fixtures: fixtures.map((f) => (f.file === "pin_jig.stl" ? { ...f, included: true } : f)) }));
    const from = s.indexOf("## Print order");
    const order = ["tolerance_coupon.stl", "registration_tray.stl", "transfer_stamp.stl", "frame_mandrels.stl", "frame_jig.stl", "pin_jig.stl"].map((f) => s.indexOf(f, from));
    expect(order.every((i) => i > 0)).toBe(true);
    expect([...order].sort((a, b) => a - b)).toEqual(order);
    expect(s).toContain("Prebuilt");
    expect(s).toContain("Made for this pattern");
    const o = s.slice(from);
    expect(o).toMatch(/Optional: print the frame jig/); expect(o).toMatch(/Optional: print the pin jig/);
  });
  it("has no wire jig, press, spreader or transfer coupon anywhere", () => {
    for (const md of [assemblyGuide(base()), printGuide(base())]) expect(md).not.toMatch(/wire jig|press block|spreader|rubber band|transfer coupon|wire_jig/i);
  });
});

describe("pattern callouts", () => {
  it("counts wires and tweezers-only wires from the input", () => {
    const g = base(), md = assemblyGuide(g);
    expect(md).toContain("6 art wires");
    expect(md).toContain("3 wires are under 5 mm");
    expect(md).toContain("W4, W5, W6");
  });
  it("gives the frame lengths computed from the card", () => {
    const { w, h, r, wire: t, middle_inset: m, window: win } = CARD, o = t / 2, ro = r - o;
    const outer = 2 * (w - 2 * o - 2 * ro) + 2 * (h - 2 * o - 2 * ro) + 2 * Math.PI * ro;
    const md = assemblyGuide(base());
    expect(md).toContain(`${outer.toFixed(1)} mm`);
    expect(md).toContain(`${(2 * (w - 2 * m) + 2 * (h - 2 * m)).toFixed(1)} mm`);
    expect(md).toContain(`${(2 * win.w + 2 * win.h).toFixed(1)} mm`);
  });
  it("shows the free-wire paragraph only when there are free wires", () => {
    expect(assemblyGuide(base()).toLowerCase()).not.toContain("free wire");
    const g = base({ wires: [wire(1, 40, "open"), wire(2, 8, "free")] });
    expect(assemblyGuide(g)).toContain("1 free wire (W2)");
  });
  it("says the number order is only a suggestion and that working section by section is fine", () => {
    const md = assemblyGuide(base());
    expect(md).toContain("suggested order");
    expect(md).toContain("large shapes before the pieces that butt against them");
    expect(md).toContain("Working section by section is fine");
    expect(md).toContain("build_sheet.html");
    expect(md).not.toMatch(/loading order|load the jig|loaded into|load them/i);
  });
  it("is the validated workflow: stamp, glue only the lines you place, tacky, place, section by section", () => {
    const md = assemblyGuide(base());
    const stamp = section(md, "Stamp the pattern onto the blank"), work = section(md, "Form and place the art wires, section by section");
    expect(stamp).toMatch(/registration tray/); expect(stamp).toMatch(/L-shaped fence/);
    expect(work).toMatch(/\*\*only\*\* on the stamped lines you are about to place/);
    expect(work).toMatch(/until the glue is tacky/);
    expect(work.indexOf("tacky")).toBeLessThan(work.indexOf("set it on its stamped line"));
    expect(md).not.toMatch(/turn(ed)? (the whole stack )?over|flip|drop-out|tap the back|jig is mirrored|about half/i);
  });
  it("does not invent ink advice", () => {
    const md = assemblyGuide(base());
    expect(md).toContain("Ink the ridges of the transfer stamp lightly");
    expect(md).toMatch(/no tested advice yet on which ink or how much pressure/);
    expect(md).not.toMatch(/\d+ ?(seconds|s)\b.*ink|ink.*\d+ ?(seconds|minutes)/i);
  });
  it("describes the frame jig as optional, experimental and untested, only when it is in the kit", () => {
    const md = assemblyGuide(base());
    expect(md).toMatch(/Optional and experimental: try seating the loops in the frame jig/);
    expect(md).toContain("Nobody has tried this yet");
    const without = assemblyGuide(base({ fixtures: fixtures.map((f) => (f.file === "frame_jig.stl" ? { ...f, included: false } : f)) }));
    expect(without).not.toMatch(/frame jig|frame_jig/);
  });
  it("lists review issues before cutting wire only when there are some", () => {
    expect(assemblyGuide(base())).not.toContain("before you cut any wire");
    const g = base({ review: review({ issues: [{ kind: "small_cell", at: [3, 4], walls: [], message: "Cell is only 2.0 mm2" }] }) });
    const md = assemblyGuide(g);
    expect(md).toContain("Look at these before you cut any wire");
    expect(md).toContain("Cell is only 2.0 mm2");
  });
});

describe("honesty and form", () => {
  it("has the About box near the top, with what is bench-tested and what is not", () => {
    const md = assemblyGuide(base());
    expect(md.indexOf("About this guide")).toBeGreaterThan(0);
    expect(md.indexOf("About this guide")).toBeLessThan(md.indexOf("## "));
    const box = md.slice(0, md.indexOf("## "));
    const tested = box.slice(box.indexOf("Bench-tested by the owner"), box.indexOf("Not tested yet"));
    const untested = box.slice(box.indexOf("Not tested yet"));
    expect(tested).toMatch(/Stamping the pattern onto the blank, with the blank in the registration tray and the transfer stamp/);
    expect(tested).toMatch(/Gluing only the lines you are working on, waiting until the glue is tacky/);
    expect(tested).toMatch(/Sharp folds form easily/);
    expect(untested).toMatch(/Which glue, and how much/);
    expect(untested).toMatch(/Curing time and filling/);
    expect(untested).toMatch(/frame jig/);
    expect(untested).not.toMatch(/stamping|sharp fold/i);
    expect(tested).not.toMatch(/glue brand|curing|frame jig/i);
  });
  it("mentions post sizes only as a suggestion, and never words a fold as hard", () => {
    const md = assemblyGuide(base());
    expect(md).toMatch(/only a suggestion/);
    expect(md).not.toMatch(/fold[^.\n]*(difficult|hard to|tricky|avoid|problem|awkward)/i);
  });
  it("has no undefined or NaN, and numbers its steps consecutively", () => {
    const variants = [base(), base({ pins: 1 }), base({ wires: [], fixtures: [] }), base({ pins: 0 })];
    for (const g of variants) for (const md of [assemblyGuide(g), printGuide(g)]) {
      expect(md).not.toMatch(/undefined|NaN/);
    }
    for (const g of variants) for (const md of [assemblyGuide(g), printGuide(g)]) {
      const ns = stepNumbers(md);
      expect(ns.length).toBeGreaterThan(0);
      expect(ns).toEqual(ns.map((_, i) => i + 1));
    }
  });
  it("names no franchise", () => {
    expect(assemblyGuide(base()) + printGuide(base())).not.toMatch(/pok[eé]/i);
  });
});
