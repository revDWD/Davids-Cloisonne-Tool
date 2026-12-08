// A small vector PDF writer. No DOM, no dependencies beyond fflate (stream compression).
// Pages are sized in millimetres; drawing calls use millimetres with the origin at the TOP LEFT and y down.
// Text is Helvetica or Helvetica-Bold (standard 14 fonts, not embedded). One JPEG per call may be embedded.
// Output is deterministic: no dates, no random ids.
import { zlibSync } from "fflate";

export const PT_PER_MM = 72 / 25.4;

// Helvetica advance widths for ASCII 32..126, per 1000 em (Adobe AFM).
const W_REG = [278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 278, 278, 584, 584, 584, 556, 1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556, 333, 556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334, 260, 334, 584];
const W_BOLD = [278, 333, 474, 556, 556, 889, 722, 238, 333, 333, 389, 584, 278, 333, 278, 278, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 333, 333, 584, 584, 584, 611, 975, 722, 722, 722, 722, 667, 611, 778, 722, 278, 556, 722, 611, 833, 722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 333, 278, 333, 584, 556, 333, 556, 611, 556, 611, 556, 333, 611, 611, 278, 278, 556, 278, 889, 611, 611, 611, 611, 389, 556, 333, 611, 556, 778, 556, 556, 500, 389, 280, 389, 584];
const LATIN1_W: Record<number, number> = { 0xb0: 400, 0xb2: 333, 0xd7: 584, 0xb1: 584, 0xb7: 278, 0xa0: 278 };

/** Text as the single bytes a WinAnsi font expects: Latin-1 passes through, everything else becomes "?". */
function latin1(s: string): string {
  let o = "";
  for (const ch of s) {
    const c = ch.codePointAt(0)!;
    o += c === 0x2013 || c === 0x2014 ? "-" : c === 0x2019 || c === 0x2018 ? "'" : c === 0x201c || c === 0x201d ? '"' : c < 256 ? ch : "?";
  }
  return o;
}

/** Width of `s` in millimetres at `pt` points. */
export function textWidthMm(s: string, pt: number, bold = false): number {
  const t = bold ? W_BOLD : W_REG;
  let w = 0;
  for (const ch of latin1(s)) { const c = ch.charCodeAt(0); w += c >= 32 && c < 127 ? t[c - 32] : LATIN1_W[c] ?? 556; }
  return (w * pt) / 1000 / PT_PER_MM;
}

/** Word-wrap `s` to `widthMm`. */
export function wrapText(s: string, widthMm: number, pt: number, bold = false): string[] {
  const out: string[] = [];
  let cur = "";
  for (const wd of s.split(/\s+/).filter(Boolean)) {
    const t = cur ? cur + " " + wd : wd;
    if (!cur || textWidthMm(t, pt, bold) <= widthMm) cur = t;
    else { out.push(cur); cur = wd; }
  }
  if (cur) out.push(cur);
  return out;
}

export interface StrokeOpts { w?: number; col?: string; cap?: 0 | 1 | 2; join?: 0 | 1 | 2; dash?: number[] }
export interface PathOpts extends StrokeOpts { fill?: string; stroke?: boolean; closed?: boolean }
export interface TextOpts { pt?: number; bold?: boolean; col?: string; anchor?: "l" | "c" | "r" }

const n3 = (v: number) => { const s = v.toFixed(3).replace(/0+$/, "").replace(/\.$/, ""); return s === "-0" || s === "" ? "0" : s; };
function rgb(hex: string): string {
  const h = /^#?[0-9a-fA-F]{3}$|^#?[0-9a-fA-F]{6}$/.test(hex) ? hex.replace("#", "") : "000000";
  const v = h.length === 3 ? h.split("").map((c) => c + c).join("") : h.padEnd(6, "0");
  return [0, 2, 4].map((i) => n3(parseInt(v.slice(i, i + 2), 16) / 255)).join(" ");
}
const esc = (s: string) => latin1(s).replace(/[\\()]/g, (c) => "\\" + c);

interface ImageRef { name: string; jpeg: Uint8Array; w: number; h: number; comps: number }

/** Width, height and component count from a JPEG's start-of-frame marker. */
export function jpegInfo(b: Uint8Array): { w: number; h: number; comps: number } {
  if (b[0] !== 0xff || b[1] !== 0xd8) throw new Error("not a JPEG");
  let i = 2;
  while (i + 9 < b.length) {
    if (b[i] !== 0xff) { i++; continue; }
    const m = b[i + 1];
    if (m === 0xd8 || m === 0x01 || (m >= 0xd0 && m <= 0xd7) || m === 0xff) { i += m === 0xff ? 1 : 2; continue; }
    const len = (b[i + 2] << 8) | b[i + 3];
    if (m >= 0xc0 && m <= 0xcf && m !== 0xc4 && m !== 0xc8 && m !== 0xcc) return { h: (b[i + 5] << 8) | b[i + 6], w: (b[i + 7] << 8) | b[i + 8], comps: b[i + 9] };
    i += 2 + len;
  }
  throw new Error("JPEG size not found");
}

export class PdfPage {
  readonly ops: string[] = [];
  readonly images: ImageRef[] = [];
  constructor(readonly wMm: number, readonly hMm: number) {}
  private X = (x: number) => n3(x * PT_PER_MM);
  private Y = (y: number) => n3((this.hMm - y) * PT_PER_MM);
  private stroke(o: StrokeOpts) {
    this.ops.push(`${rgb(o.col ?? "#000000")} RG ${n3((o.w ?? 0.25) * PT_PER_MM)} w ${o.cap ?? 1} J ${o.join ?? 1} j ${o.dash?.length ? `[${o.dash.map((d) => n3(d * PT_PER_MM)).join(" ")}] 0 d` : "[] 0 d"}`);
  }
  save() { this.ops.push("q"); }
  restore() { this.ops.push("Q"); }
  /** Clip to a rectangle until the matching restore(). */
  clipRect(x: number, y: number, w: number, h: number) { this.ops.push(`${this.X(x)} ${this.Y(y + h)} ${n3(w * PT_PER_MM)} ${n3(h * PT_PER_MM)} re W n`); }
  line(x0: number, y0: number, x1: number, y1: number, o: StrokeOpts = {}) {
    this.stroke(o);
    this.ops.push(`${this.X(x0)} ${this.Y(y0)} m ${this.X(x1)} ${this.Y(y1)} l S`);
  }
  /** A polyline or polygon. Fill and/or stroke. */
  path(pts: readonly (readonly [number, number])[], o: PathOpts = {}) {
    if (pts.length < 2) return;
    const doStroke = o.stroke ?? !o.fill;
    if (doStroke) this.stroke(o);
    if (o.fill) this.ops.push(`${rgb(o.fill)} rg`);
    const body = pts.map((p, i) => `${this.X(p[0])} ${this.Y(p[1])} ${i ? "l" : "m"}`).join(" ");
    const op = o.fill ? (doStroke ? (o.closed ? "b" : "B") : o.closed ? "f" : "f") : o.closed ? "s" : "S";
    this.ops.push(`${body} ${op}`);
  }
  rect(x: number, y: number, w: number, h: number, o: { stroke?: string; fill?: string; w?: number } = {}) {
    if (o.stroke) this.ops.push(`${rgb(o.stroke)} RG ${n3((o.w ?? 0.25) * PT_PER_MM)} w [] 0 d`);
    if (o.fill) this.ops.push(`${rgb(o.fill)} rg`);
    const op = o.fill && o.stroke ? "B" : o.fill ? "f" : "S";
    this.ops.push(`${this.X(x)} ${this.Y(y + h)} ${n3(w * PT_PER_MM)} ${n3(h * PT_PER_MM)} re ${op}`);
  }
  circle(cx: number, cy: number, r: number, o: { stroke?: string; fill?: string; w?: number } = {}) {
    const k = 0.5522847498 * r;
    const P = (x: number, y: number) => `${this.X(x)} ${this.Y(y)}`;
    if (o.stroke) this.ops.push(`${rgb(o.stroke)} RG ${n3((o.w ?? 0.25) * PT_PER_MM)} w [] 0 d`);
    if (o.fill) this.ops.push(`${rgb(o.fill)} rg`);
    this.ops.push(`${P(cx + r, cy)} m ${P(cx + r, cy + k)} ${P(cx + k, cy + r)} ${P(cx, cy + r)} c ${P(cx - k, cy + r)} ${P(cx - r, cy + k)} ${P(cx - r, cy)} c ${P(cx - r, cy - k)} ${P(cx - k, cy - r)} ${P(cx, cy - r)} c ${P(cx + k, cy - r)} ${P(cx + r, cy - k)} ${P(cx + r, cy)} c ${o.fill && o.stroke ? "B" : o.fill ? "f" : "S"}`);
  }
  /** Text with its baseline at y. */
  text(x: number, y: number, s: string, o: TextOpts = {}) {
    const pt = o.pt ?? 10, bold = !!o.bold;
    const w = textWidthMm(s, pt, bold);
    const x0 = o.anchor === "c" ? x - w / 2 : o.anchor === "r" ? x - w : x;
    this.ops.push(`BT ${rgb(o.col ?? "#000000")} rg /${bold ? "F2" : "F1"} ${n3(pt)} Tf ${this.X(x0)} ${this.Y(y)} Td (${esc(s)}) Tj ET`);
  }
  /** Wrapped paragraph; returns the y of the next baseline below it. */
  paragraph(x: number, y: number, s: string, widthMm: number, o: TextOpts & { lead?: number } = {}): number {
    const pt = o.pt ?? 10, lead = o.lead ?? (pt * 1.28) / PT_PER_MM;
    for (const ln of wrapText(s, widthMm, pt, !!o.bold)) { this.text(x, y, ln, { ...o, anchor: "l" }); y += lead; }
    return y;
  }
  /** A JPEG scaled to the box (x, y) top-left, w x h mm. */
  image(jpeg: Uint8Array, x: number, y: number, w: number, h: number) {
    const info = jpegInfo(jpeg), name = `Im${this.images.length + 1}`;
    this.images.push({ name, jpeg, ...info });
    this.ops.push(`q ${n3(w * PT_PER_MM)} 0 0 ${n3(h * PT_PER_MM)} ${this.X(x)} ${this.Y(y + h)} cm /${name} Do Q`);
  }
}

export class PdfDoc {
  readonly pages: PdfPage[] = [];
  constructor(public title = "", public printActualSize = true) {}
  addPage(wMm: number, hMm: number): PdfPage { const p = new PdfPage(wMm, hMm); this.pages.push(p); return p; }

  build(): Uint8Array {
    const chunks: Uint8Array[] = [];
    let size = 0;
    const offsets: number[] = [];
    const enc = (s: string) => { const b = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) b[i] = s.charCodeAt(i) & 255; return b; };
    const push = (b: Uint8Array | string) => { const u = typeof b === "string" ? enc(b) : b; chunks.push(u); size += u.length; };
    // object numbers: 1 catalog, 2 pages, 3 Helvetica, 4 Helvetica-Bold, 5 info; then per page: page, content, images
    const objs: (() => void)[] = [];
    const add = (body: () => void) => { objs.push(body); return objs.length; };
    const catalogId = add(() => push(`<< /Type /Catalog /Pages 2 0 R${this.printActualSize ? " /ViewerPreferences << /PrintScaling /None >>" : ""} >>`));
    const pagesId = objs.length + 1;
    const pageIds: number[] = [];
    const kids = () => this.pages.map((_, i) => `${pageIds[i]} 0 R`).join(" ");
    add(() => push(`<< /Type /Pages /Count ${this.pages.length} /Kids [${kids()}] >>`));
    const f1 = add(() => push("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"));
    const f2 = add(() => push("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"));
    const infoId = add(() => push(`<< /Title (${esc(this.title)}) /Producer (David's Cloisonne Tool) >>`));
    void catalogId; void pagesId;
    this.pages.forEach((pg) => {
      const pageObj = objs.length + 1, contentObj = pageObj + 1;
      const imgIds = pg.images.map((_, k) => contentObj + 1 + k);
      pageIds.push(pageObj);
      add(() => push(`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${n3(pg.wMm * PT_PER_MM)} ${n3(pg.hMm * PT_PER_MM)}] /Resources << /Font << /F1 ${f1} 0 R /F2 ${f2} 0 R >>${pg.images.length ? ` /XObject << ${pg.images.map((im, k) => `/${im.name} ${imgIds[k]} 0 R`).join(" ")} >>` : ""} >> /Contents ${contentObj} 0 R >>`));
      add(() => {
        const data = zlibSync(enc(pg.ops.join("\n")), { level: 6 });
        push(`<< /Length ${data.length} /Filter /FlateDecode >>\nstream\n`); push(data); push("\nendstream");
      });
      pg.images.forEach((im) => add(() => {
        push(`<< /Type /XObject /Subtype /Image /Width ${im.w} /Height ${im.h} /ColorSpace /${im.comps === 1 ? "DeviceGray" : im.comps === 4 ? "DeviceCMYK" : "DeviceRGB"} /BitsPerComponent 8 /Filter /DCTDecode /Length ${im.jpeg.length} >>\nstream\n`);
        push(im.jpeg); push("\nendstream");
      }));
    });
    push("%PDF-1.4\n%\xe2\xe3\xcf\xd3\n");
    objs.forEach((body, i) => { offsets.push(size); push(`${i + 1} 0 obj\n`); body(); push("\nendobj\n"); });
    const xref = size;
    push(`xref\n0 ${objs.length + 1}\n0000000000 65535 f \n`);
    for (const o of offsets) push(`${String(o).padStart(10, "0")} 00000 n \n`);
    push(`trailer\n<< /Size ${objs.length + 1} /Root 1 0 R /Info ${infoId} 0 R >>\nstartxref\n${xref}\n%%EOF\n`);
    const out = new Uint8Array(size);
    let p = 0;
    for (const c of chunks) { out.set(c, p); p += c.length; }
    return out;
  }
}
