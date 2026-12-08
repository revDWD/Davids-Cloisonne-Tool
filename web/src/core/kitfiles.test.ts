import { unzlibSync } from "fflate";
import { describe, expect, it } from "vitest";
import { dctKit, KIT_FILES } from "./kitfiles";
import { fullsizePdf, registrationMarks, tileLayout, tilesPdf, MARK_R, MIN_EDGE_MM, SUPER_B, TILE_PAD_MM, OVERLAP_MM, LETTER } from "./fullsize";
import { buildWires } from "./wires";
import { PT_PER_MM } from "./pdf";
import { gridDesign } from "./testdesign";
import { PANEL_300 } from "./piece";
import { parsePdf, same, sha256 } from "./testpdf";

const latin = (b: Uint8Array) => new TextDecoder("latin1").decode(b);
/** Decompress every page content stream. */
function contents(pdf: Uint8Array): string[] {
  const s = latin(pdf), out: string[] = [];
  for (const m of s.matchAll(/\/Length (\d+) \/Filter \/FlateDecode >>\nstream\n/g)) {
    const start = m.index! + m[0].length;
    out.push(latin(unzlibSync(pdf.subarray(start, start + Number(m[1])))));
  }
  return out;
}

describe("the kit", () => {
  const { design, state } = gridDesign(3, 3);
  const files = dctKit({ name: "grid", date: "2026-12-08", design, state, piece: PANEL_300 });
  it("produces exactly the six files, and valid PDFs", () => {
    expect(Object.keys(files)).toEqual([...KIT_FILES]);
    for (const f of ["pattern_fullsize.pdf", "pattern_letter_tiles.pdf", "build_sheet.pdf"]) parsePdf(files[f]);
    expect(latin(files["pattern.svg"])).toContain('width="300mm"');
  });
  it("golden: file list and a SHA-256 of each file", async () => {
    const summary = Object.fromEntries(await Promise.all(Object.entries(files).map(async ([k, v]) => [k, await sha256(v)] as const)));
    expect(summary).toMatchSnapshot();
  });
  it("package.json labels the evidence on every number", () => {
    const pkg = JSON.parse(latin(files["package.json"]));
    expect(pkg.totals.wire_measured_mm.evidence).toBe("measured in software");
    expect(pkg.totals.wire_cut_mm.evidence).toBe("ASSUMED");
    expect(pkg.assumptions.fill_depth_mm).toEqual({ value: 1.5, unit: "mm", evidence: "ASSUMED" });
    expect(pkg.wires.length).toBe(5);
    expect(pkg.jars.length).toBe(3);
  });
  it("same inputs, same bytes", () => {
    const again = dctKit({ name: "grid", date: "2026-12-08", design, state, piece: PANEL_300 });
    for (const k of KIT_FILES) expect(same(again[k], files[k])).toBe(true);
  });
  it("build sheet text is never under 8 pt", async () => {
    const { buildSheetPdf, colourPlan } = await import("./buildsheet");
    const wires = buildWires(design, state);
    expect(buildSheetPdf({ name: "g", title: "g", date: "d", design, state, piece: PANEL_300, wires, plan: colourPlan(design, state) }).min_text_pt).toBeGreaterThanOrEqual(8);
  });
});

describe("the full-size pattern", () => {
  const { design, state } = gridDesign(3, 3), wr = buildWires(design, state), info = { name: "grid", title: "grid", panel: [300, 300] as [number, number], wires: wr.wires };
  it("is one 13 x 19 in page and the frame is exactly 300 mm = 850.39 pt", () => {
    const pdf = fullsizePdf(info), { boxes } = parsePdf(pdf);
    expect(boxes.length).toBe(1);
    expect(boxes[0][0]).toBeCloseTo(13 * 72, 1); expect(boxes[0][1]).toBeCloseTo(19 * 72, 1);
    const stream = contents(pdf)[0];
    const path = /(?:^|\n)((?:-?[\d.]+ -?[\d.]+ [ml] ?){6}s)/.exec(stream)![1];       // the frame: the first closed path, 6 points
    const xs = [...path.matchAll(/(-?[\d.]+) (-?[\d.]+) [ml]/g)].map((m) => [Number(m[1]), Number(m[2])]);
    expect(Math.max(...xs.map((p) => p[0])) - Math.min(...xs.map((p) => p[0]))).toBeCloseTo(850.39, 1);
    expect(Math.max(...xs.map((p) => p[1])) - Math.min(...xs.map((p) => p[1]))).toBeCloseTo(850.39, 1);
    expect(300 * PT_PER_MM).toBeCloseTo(850.39, 2);
    expect(stream).toContain("0.85 w");                                               // 0.3 mm line
    expect(latin(pdf)).toContain("/PrintScaling /None");
  });
  it("puts crosses only outside the frame and at least 12 mm from the page edge", () => {
    const fx = (SUPER_B[0] - 300) / 2;
    for (const [x, y] of registrationMarks([300, 300], null)) {
      expect(x < 0 || x > 300 || y < 0 || y > 300).toBe(true);
      expect(Math.min(x, 300 - x) <= 0 || Math.min(y, 300 - y) <= 0).toBe(true);
      expect(fx + x - MARK_R).toBeGreaterThanOrEqual(MIN_EDGE_MM - 1e-9); expect(SUPER_B[0] - (fx + x + MARK_R)).toBeGreaterThanOrEqual(MIN_EDGE_MM - 1e-9);
    }
  });
  it("tiles overlap 15 mm, sit 12 mm or more from the page edge, and their marks are outside the frame", () => {
    const lay = tileLayout([300, 300]);
    expect(lay.cols * lay.rows).toBe(4);
    expect(lay.tiles[0].x1 - lay.tiles[1].x0).toBeCloseTo(OVERLAP_MM, 9);
    expect(lay.tiles[0].y1 - lay.tiles[2].y0).toBeCloseTo(OVERLAP_MM, 9);
    expect(lay.tiles[0].x0).toBeCloseTo(-TILE_PAD_MM, 9);
    expect(lay.tiles[3].x1).toBeCloseTo(300 + TILE_PAD_MM, 9);
    expect(lay.tw).toBeLessThanOrEqual(lay.printable[0] + 1e-9); expect(lay.th).toBeLessThanOrEqual(lay.printable[1] + 1e-9);
    expect((LETTER[0] - lay.printable[0]) / 2).toBeGreaterThanOrEqual(MIN_EDGE_MM);
    const { pdf, marks } = tilesPdf(info), { boxes } = parsePdf(pdf);
    expect(boxes.length).toBe(5);                                                      // assembly page + 4 tiles
    expect(marks.length).toBeGreaterThan(8);
    for (const m of marks) expect(m.x < 0 || m.x > 300 || m.y < 0 || m.y > 300).toBe(true);
    for (const s of lay.seamX) expect(lay.tiles.some((t) => s > t.x1 - OVERLAP_MM && s < t.x1)).toBe(true);
    for (const c of contents(pdf)) expect(c.length).toBeGreaterThan(100);
  });
});
