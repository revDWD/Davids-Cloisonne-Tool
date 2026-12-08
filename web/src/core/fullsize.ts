// The full-size pattern: the panel at exactly 100% on one 13 x 19 in page, the same pattern on US Letter
// tiles with an assembly page, and pattern.svg in millimetres. No DOM.
//
// Rules (docs/FIRST_BUILD.md, from an independent print review):
//  - nothing inside the frame except pattern lines (graphite paper copies whatever is printed there);
//  - registration crosses and tile marks only outside the frame, at least 12 mm from the page edge;
//  - tiles overlap 15 mm and are aligned on the pattern lines;
//  - 100 mm and 4 in scale bars on every page, the words PRINT AT ACTUAL SIZE, line width 0.3 mm.
import { PdfDoc, PdfPage } from "./pdf";
import type { Pt } from "./graph";
import type { BuildWire } from "./wires";

export const IN = 25.4;
export const LINE_MM = 0.3;
export const MARK_OUT = 8;              // crosses sit this far outside the frame
export const MARK_R = 3;                // cross arm length
export const MIN_EDGE_MM = 12;          // nothing but pattern closer than this to a page edge
export const OVERLAP_MM = 15;
export const TILE_PAD_MM = 12;          // tile coverage beyond the frame, each side
export const LETTER: [number, number] = [8.5 * IN, 11 * IN];
export const SUPER_B: [number, number] = [13 * IN, 19 * IN];
const TILE_MARGIN = 18;                 // Letter page margin: leaves room for trim ticks 12 mm from the edge

export interface PatternInfo { name: string; title: string; panel: [number, number]; wires: BuildWire[] }

export interface Tile { id: string; r: number; k: number; x0: number; y0: number; x1: number; y1: number }
export interface TileLayout { cols: number; rows: number; tw: number; th: number; printable: [number, number]; tiles: Tile[]; seamX: number[]; seamY: number[] }

/** Tiles in panel millimetres: the panel plus TILE_PAD_MM all round, cut into Letter pages with a 15 mm overlap. */
export function tileLayout(panel: [number, number]): TileLayout {
  const pw = LETTER[0] - 2 * TILE_MARGIN, ph = LETTER[1] - 2 * TILE_MARGIN;
  const cw = panel[0] + 2 * TILE_PAD_MM, ch = panel[1] + 2 * TILE_PAD_MM;
  const cols = Math.max(1, Math.ceil((cw - OVERLAP_MM) / (pw - OVERLAP_MM))), rows = Math.max(1, Math.ceil((ch - OVERLAP_MM) / (ph - OVERLAP_MM)));
  const tw = (cw + OVERLAP_MM * (cols - 1)) / cols, th = (ch + OVERLAP_MM * (rows - 1)) / rows;
  const tiles: Tile[] = [];
  for (let r = 0; r < rows; r++) for (let k = 0; k < cols; k++) {
    const x0 = -TILE_PAD_MM + k * (tw - OVERLAP_MM), y0 = -TILE_PAD_MM + r * (th - OVERLAP_MM);
    tiles.push({ id: String.fromCharCode(65 + r) + (k + 1), r, k, x0, y0, x1: x0 + tw, y1: y0 + th });
  }
  const seamX = Array.from({ length: cols - 1 }, (_, k) => -TILE_PAD_MM + (k + 1) * (tw - OVERLAP_MM) + OVERLAP_MM / 2);
  const seamY = Array.from({ length: rows - 1 }, (_, r) => -TILE_PAD_MM + (r + 1) * (th - OVERLAP_MM) + OVERLAP_MM / 2);
  return { cols, rows, tw, th, printable: [pw, ph], tiles, seamX, seamY };
}

/** Every mark that is not pattern: where it sits in panel mm (all outside the frame). */
export function registrationMarks(panel: [number, number], lay: TileLayout | null): Pt[] {
  const [W, H] = panel;
  const marks: Pt[] = [[0, -MARK_OUT], [W, -MARK_OUT], [0, H + MARK_OUT], [W, H + MARK_OUT]];
  if (lay) {
    for (const x of lay.seamX) marks.push([x, -MARK_OUT], [x, H + MARK_OUT]);
    for (const y of lay.seamY) marks.push([-MARK_OUT, y], [W + MARK_OUT, y]);
  }
  return marks;
}

const INK = "#000000";

function cross(P: PdfPage, x: number, y: number, r = MARK_R, w = 0.3) {
  P.line(x - r, y, x + r, y, { w, col: INK, cap: 0 });
  P.line(x, y - r, x, y + r, { w, col: INK, cap: 0 });
  P.circle(x, y, 1.2, { stroke: INK, w });
}

export function scaleBar(P: PdfPage, x: number, y: number, lengthMm: number, label: string, pt = 9) {
  P.line(x, y, x + lengthMm, y, { w: 1.2, col: INK, cap: 0 });
  for (const xx of [x, x + lengthMm]) P.line(xx, y - 3, xx, y + 3, { w: 0.6, col: INK, cap: 0 });
  P.line(x + lengthMm / 2, y - 2, x + lengthMm / 2, y + 2, { w: 0.4, col: INK, cap: 0 });
  P.text(x, y + 7.2, label, { pt });
}

function drawPattern(P: PdfPage, wires: BuildWire[], tf: (p: Pt) => Pt, w = LINE_MM, col = INK) {
  for (const wr of wires) P.path(wr.points.map(tf), { w, col, closed: wr.group === "frame" || wr.closed });
}

/** The panel at 100% on one 13 x 19 in page. Returns the PDF bytes. */
export function fullsizePdf(info: PatternInfo): Uint8Array {
  const [W, H] = info.panel, [FW, FH] = SUPER_B;
  const doc = new PdfDoc(`${info.name} full-size pattern`);
  const P = doc.addPage(FW, FH);
  const fx = (FW - W) / 2, fy = 48;
  drawPattern(P, info.wires, (p) => [fx + p[0], fy + p[1]]);
  for (const [mx, my] of registrationMarks(info.panel, null)) cross(P, fx + mx, fy + my);
  P.text(FW / 2, 24, (info.title === info.name ? info.name : `${info.name}  -  ${info.title}`), { pt: 18, bold: true, anchor: "c" });
  P.text(FW / 2, 34, "PRINT AT ACTUAL SIZE (100%).  Do not 'fit to page' or 'shrink to printable area'.", { pt: 11, bold: true, anchor: "c" });
  const by = fy + H + 22;
  scaleBar(P, fx, by, 100, "100 mm scale-check bar");
  scaleBar(P, fx + 120, by, 4 * IN, "4 in scale-check bar");
  P.text(fx, by + 22, `Check both bars with a ruler after printing. The frame is ${W} x ${H} mm (line centre to line centre).`, { pt: 10 });
  P.text(fx, by + 29, `The four crosses sit ${MARK_OUT} mm outside the frame corners, in line with the frame edges. Everything inside the frame is pattern line only.`, { pt: 10 });
  P.text(fx, by + 36, `Page 13 x 19 in (Super B / A3+).  Line width ${LINE_MM} mm.`, { pt: 10 });
  return doc.build();
}

export function patternSvg(info: PatternInfo): string {
  const [W, H] = info.panel, f = (v: number) => v.toFixed(3).replace(/0+$/, "").replace(/\.$/, "");
  const esc = (s: string) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]!);
  const out = [`<svg xmlns="http://www.w3.org/2000/svg" width="${W}mm" height="${H}mm" viewBox="0 0 ${W} ${H}">`,
    `<title>${esc(info.name)} - ${esc(info.title)} - full-size pattern, ${W} x ${H} mm</title>`,
    `<g fill="none" stroke="#000" stroke-width="${LINE_MM}" stroke-linecap="round" stroke-linejoin="round">`];
  for (const w of info.wires) {
    if (w.group === "frame") out.push(`<rect id="frame" x="0" y="0" width="${W}" height="${H}"/>`);
    else out.push(`<polyline id="wire${w.n}" points="${w.points.map((p) => `${f(p[0])},${f(p[1])}`).join(" ")}"/>`);
  }
  out.push("</g></svg>");
  return out.join("\n");
}

/** The same pattern on Letter tiles, an assembly page first. */
export function tilesPdf(info: PatternInfo): { pdf: Uint8Array; layout: TileLayout; marks: { tile: string; x: number; y: number }[] } {
  const [W, H] = info.panel, [LW, LH] = LETTER, mg = TILE_MARGIN, lay = tileLayout(info.panel), { cols: nc, rows: nr, tw, th } = lay;
  const doc = new PdfDoc(`${info.name} letter tiles`);
  const frame = info.wires.find((w) => w.group === "frame")?.points ?? ([[0, 0], [W, 0], [W, H], [0, H], [0, 0]] as Pt[]);
  const cover: [number, number] = [W + 2 * TILE_PAD_MM, H + 2 * TILE_PAD_MM];

  // ---- assembly page
  let P = doc.addPage(LW, LH);
  P.text(mg, mg + 6, `${info.name}  -  ${info.title}: assembly map`, { pt: 14, bold: true });
  P.text(mg, mg + 13, `${lay.tiles.length} Letter pages (${nc} across x ${nr} down), printed at actual size (100%). PRINT AT ACTUAL SIZE.`, { pt: 10 });
  const ms = Math.min(92 / cover[0], 92 / cover[1]), mx = (LW - cover[0] * ms) / 2, my = mg + 20;
  const mtf = (p: Pt): Pt => [mx + (p[0] + TILE_PAD_MM) * ms, my + (p[1] + TILE_PAD_MM) * ms];
  const fills = ["#e8f0fb", "#fdf1dc", "#e9f6e6", "#f6e6f2"];
  for (const t of lay.tiles) { const [x, y] = mtf([t.x0, t.y0]); P.rect(x, y, tw * ms, th * ms, { stroke: "#555555", fill: fills[(t.r * nc + t.k) % 4], w: 0.3 }); }
  for (const t of lay.tiles) {
    const [x, y] = mtf([t.x0, t.y0]);
    if (t.k < nc - 1) P.rect(x + (tw - OVERLAP_MM) * ms, y, OVERLAP_MM * ms, th * ms, { fill: "#f4c9c9" });
    if (t.r < nr - 1) P.rect(x, y + (th - OVERLAP_MM) * ms, tw * ms, OVERLAP_MM * ms, { fill: "#f4c9c9" });
  }
  drawPattern(P, info.wires, mtf, 0.25, "#777777");
  for (const t of lay.tiles) { const [x, y] = mtf([t.x0, t.y0]); P.text(x + 3, y + 11, t.id, { pt: 20, bold: true, col: "#222222" }); }
  let y = my + cover[1] * ms + 10;
  P.text(mg, y, "How to assemble", { pt: 11, bold: true });
  y += 6;
  // stacking order: each page goes over its neighbours to the left and above, so row B lies over row A and column 2 over column 1
  const id = (r: number, k: number) => String.fromCharCode(65 + r) + (k + 1);
  const over = lay.tiles.filter((t) => t.k > 0 || t.r > 0).map((t) => `${t.id} over ${[t.k > 0 ? id(t.r, t.k - 1) : "", t.r > 0 ? id(t.r - 1, t.k) : "", t.r > 0 && t.k > 0 ? id(t.r - 1, t.k - 1) : ""].filter(Boolean).join(" and ")}`);
  const stack = lay.tiles.length <= 9
    ? `Stacking order: lay ${lay.tiles[0].id} first, then ${over.join("; ")}. In general each page goes on top of its neighbours to the left and above, so row ${String.fromCharCode(66)} lies over row A and column 2 over column 1.`
    : "Stacking order: lay A1 first, then work in reading order along each row; each page goes on top of its neighbours to the left and above.";
  const steps = [
    "1. Print every page at actual size (100%): in the print dialog choose 'Actual size' or 'Scale 100%', never 'Fit'. Check the 100 mm and 4 in bars on each page with a ruler.",
    "2. Pages are lettered by row (A, B) and numbered by column (1, 2). Each page carries its label and a small page map.",
    "3. Short grey ticks outside each page's pattern area show where the printed area ends. On a page that has a neighbour to its left or above, trim the white paper along those ticks and lay it over its neighbour.",
    stack,
    "   Why: each page's label, page map, scale bars and 'joins' notes are printed outside its pattern area, which on the assembled sheet is inside the frame footprint. They are hidden only if the neighbours to the right and below go on top.",
    "4. Inside the frame, pages are aligned by laying the pattern lines on top of each other: the pink strips are the 15 mm overlaps, and the same lines are printed on both pages. There are no marks inside the frame, because carbon or graphite transfer would copy them.",
    "5. Outside the frame, small crosses mark where each seam meets the frame edge. Match them too, then tape the pages together on the back.",
    "6. The four crosses at the frame corners match those on the full-size sheet. 'joins' beside a page names the neighbour on that side.",
    `7. The frame drawn on the tiles is only valid once the pages are assembled: on a single page it is a partial line that runs off the edge. Measure the assembled frame against a ruler (it should be ${W} mm by ${H} mm, centre of line to centre of line) before you transfer anything. Prefer the full-size print for transfer.`,
  ];
  for (const s of steps) y = P.paragraph(mg, y, s, LW - 2 * mg, { pt: 8.5 }) + 1;
  y = Math.max(y + 6, LH - 48);
  scaleBar(P, mg, y, 100, "100 mm scale-check bar");
  scaleBar(P, mg, y + 14, 4 * IN, "4 in scale-check bar");
  P.text(mg, y + 28, `Tile size ${tw.toFixed(1)} x ${th.toFixed(1)} mm. Overlap ${OVERLAP_MM} mm. Pages printed at 100%.`, { pt: 8.5, col: "#444444" });

  // ---- tile pages
  const log: { tile: string; x: number; y: number }[] = [];
  const marks = registrationMarks(info.panel, lay);
  for (const t of lay.tiles) {
    P = doc.addPage(LW, LH);
    const bx = mg, by0 = mg, ttf = (p: Pt): Pt => [bx + (p[0] - t.x0), by0 + (p[1] - t.y0)];
    P.save();
    P.clipRect(bx, by0, tw, th);
    drawPattern(P, info.wires, ttf);
    for (const [xx, yy] of marks) if (xx >= t.x0 + 3 && xx <= t.x1 - 3 && yy >= t.y0 + 3 && yy <= t.y1 - 3) { const q = ttf([xx, yy]); cross(P, q[0], q[1], MARK_R, 0.3); log.push({ tile: t.id, x: xx, y: yy }); }
    P.restore();
    for (const [sx, sy] of [[0, 0], [1, 0], [0, 1], [1, 1]]) {      // trim ticks start 1 mm outside the box and stop 6 mm out: still 12 mm or more from the page edge
      const cx = bx + sx * tw, cy = by0 + sy * th, dx = sx ? 1 : -1, dy = sy ? 1 : -1;
      P.line(cx + dx, cy, cx + dx * 6, cy, { w: 0.3, col: "#888888", cap: 0 });
      P.line(cx, cy + dy, cx, cy + dy * 6, { w: 0.3, col: "#888888", cap: 0 });
    }
    const iy0 = by0 + th + 14;
    P.text(bx, iy0 + 6, t.id, { pt: 40, bold: true });
    P.text(bx + 34, iy0 - 2, (info.title === info.name ? info.name : `${info.name}  -  ${info.title}`), { pt: 11, bold: true });
    P.text(bx + 34, iy0 + 5, `Tile ${t.id} of ${lay.tiles.length}  (row ${String.fromCharCode(65 + t.r)}, column ${t.k + 1})`, { pt: 10 });
    P.text(bx + 34, iy0 + 12, "PRINT AT ACTUAL SIZE (100%)", { pt: 10, bold: true });
    if (t.k < nc - 1) { P.text(bx + tw + 2, by0 + th / 2, "joins", { pt: 8.5, col: "#444444" }); P.text(bx + tw + 2, by0 + th / 2 + 4, String.fromCharCode(65 + t.r) + (t.k + 2), { pt: 8.5, bold: true, col: "#444444" }); }
    if (t.r < nr - 1) P.text(bx + tw / 2 - 12, by0 + th + 5, `joins ${String.fromCharCode(65 + t.r + 1)}${t.k + 1} below`, { pt: 8.5, col: "#444444" });
    // page map
    const pm = 44, pmx = LW - mg - pm, pmy = iy0 - 8, s2 = Math.min(pm / cover[0], pm / cover[1]);
    P.rect(pmx, pmy, pm, pm, { stroke: INK, w: 0.4 });
    P.path(frame.map((p): Pt => [pmx + (p[0] + TILE_PAD_MM) * s2, pmy + (p[1] + TILE_PAD_MM) * s2]), { w: 0.3, col: "#555555", closed: true });
    for (const u of lay.tiles) {
      const ux = pmx + (u.x0 + TILE_PAD_MM) * s2, uy = pmy + (u.y0 + TILE_PAD_MM) * s2;
      P.rect(ux, uy, tw * s2, th * s2, { stroke: "#555555", fill: u === t ? "#c8d8f4" : undefined, w: 0.3 });
    }
    for (const u of lay.tiles) P.text(pmx + (u.x0 + TILE_PAD_MM) * s2 + (tw * s2) / 2, pmy + (u.y0 + TILE_PAD_MM) * s2 + (th * s2) / 2 + 1.5, u.id, { pt: 8, bold: u === t, anchor: "c" });
    P.text(pmx, pmy + pm + 4, "page map (you are here)", { pt: 8 });
    const sb = iy0 + 24;
    scaleBar(P, bx, sb, 100, "100 mm scale-check bar", 9);
    scaleBar(P, bx, sb + 16, 4 * IN, "4 in scale-check bar", 9);
    P.text(bx, sb + 32, "Align crosses with the neighbouring tile, then tape. Crosses are not pattern.", { pt: 8.5, col: "#444444" });
  }
  return { pdf: doc.build(), layout: lay, marks: log };
}
