import { describe, expect, it } from "vitest";
import { buildSheetPdf, colourPlan, toHex } from "./buildsheet";
import { buildWires } from "./wires";
import { gridDesign } from "./testdesign";
import { PANEL_300 } from "./piece";
describe("colours", () => {
  it("reads the colours the editor holds", () => {
    expect(toHex("#abc")).toBe("#AABBCC");
    expect(toHex("hsl(0 100% 50%)")).toBe("#FF0000");
    expect(toHex("hsl(142 55% 86%)")).toMatch(/^#[0-9A-F]{6}$/);
    expect(toHex("rgb(10, 20, 30)")).toBe("#0A141E");
    expect(toHex("nonsense")).toBe("#808080");
  });
});

describe("the build sheet", () => {
  const { design, state } = gridDesign(3, 3);
  const wires = buildWires(design, state), plan = colourPlan(design, state);
  const res = buildSheetPdf({ name: "grid", title: "grid", date: "2026-12-08", design, state, piece: PANEL_300, wires, plan });
  it("fits every table header and cell inside its column, and uses at least 8 pt text", () => {
    expect(res.overflows).toEqual([]);
    expect(res.min_text_pt).toBeGreaterThanOrEqual(8);
  });
  it("labels every wire on the full wire map", () => { expect(res.unlabelled_wires).toEqual([]); });
});
