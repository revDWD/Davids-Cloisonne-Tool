import { describe, expect, it } from "vitest";
import { toHex } from "./buildsheet";
describe("colours", () => {
  it("reads the colours the editor holds", () => {
    expect(toHex("#abc")).toBe("#AABBCC");
    expect(toHex("hsl(0 100% 50%)")).toBe("#FF0000");
    expect(toHex("hsl(142 55% 86%)")).toMatch(/^#[0-9A-F]{6}$/);
    expect(toHex("rgb(10, 20, 30)")).toBe("#0A141E");
    expect(toHex("nonsense")).toBe("#808080");
  });
});
