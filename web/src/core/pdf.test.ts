import { describe, expect, it } from "vitest";
import { PdfDoc, PT_PER_MM, textWidthMm } from "./pdf";
import { parsePdf, same } from "./testpdf";

describe("pdf writer", () => {
  it("writes a valid file: header, xref offsets, trailer, page sizes in points", () => {
    const d = new PdfDoc("t");
    const p = d.addPage(300, 200);
    p.line(0, 0, 300, 200, { w: 0.3 });
    p.path([[10, 10], [50, 10], [50, 50]], { closed: true, fill: "#ff0000", stroke: true });
    p.rect(1, 1, 20, 20, { stroke: "#000000" }); p.circle(100, 100, 5, { stroke: "#000000" });
    p.text(10, 100, "Hello (world) \xb2", { pt: 10, bold: true });
    d.addPage(100, 100).text(5, 5, "second");
    const { boxes, n } = parsePdf(d.build());
    expect(n).toBeGreaterThan(8);
    expect(boxes.length).toBe(2);
    expect(boxes[0][0]).toBeCloseTo(300 * PT_PER_MM, 2);
    expect(boxes[1][1]).toBeCloseTo(100 * PT_PER_MM, 2);
  });
  it("is deterministic and carries a JPEG as DCTDecode", () => {
    const jpg = new Uint8Array([0xff, 0xd8, 0xff, 0xc0, 0, 17, 8, 0, 4, 0, 6, 3, 1, 0x22, 0, 2, 0x11, 1, 3, 0x11, 1, 0xff, 0xd9]);
    const mk = () => { const d = new PdfDoc("t"); d.addPage(50, 50).image(jpg, 5, 5, 20, 10); return d.build(); };
    const a = mk(), b = mk();
    expect(same(a, b)).toBe(true);
    const t = parsePdf(a).text;
    expect(t).toContain("/Filter /DCTDecode"); expect(t).toContain("/Width 6 /Height 4");
  });
  it("measures Helvetica text", () => {
    expect(textWidthMm("Hello", 10)).toBeCloseTo(((722 + 556 + 222 + 222 + 556) * 10) / 1000 / PT_PER_MM, 6);
    expect(textWidthMm("W", 10, true)).toBeGreaterThan(textWidthMm("i", 10, true));
  });
});
