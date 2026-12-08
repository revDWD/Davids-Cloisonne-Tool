// The build sheet: Letter pages for the maker. No DOM. Cover and materials, colour plan (jar letter per
// cell, zoom pages where cells are tiny, jar table), wire map and wire table in placement order, build steps.
// Every number says whether it is measured in software, calculated or ASSUMED; nothing is bench-tested.
import { cellGroups, groupInfo, type Design, type EditState } from "./graph";
import { jpegInfo, PdfDoc, PdfPage, textWidthMm, wrapText, PT_PER_MM } from "./pdf";
import { Occupancy, placeCellLabels, placeWireLabels, type CellLabel, type WireLabel } from "./labels";
import type { Piece } from "./piece";
import { WIRE_LIMITS, type WireGroup, type WiresResult } from "./wires";

export const ASSUME = { fill_depth_mm: 1.5, bulk_g_cm3: 1.4, wire_thick_mm: 0.5 };   // ASSUMED (wire_thick_mm is used only in the narrowest-cell text)
const GROUP_COL: Record<WireGroup, string> = { frame: "#222222", "horizon/water": "#1f6fb5", scenery: "#2a8a3a", subject: "#c0302a", detail: "#d9801a" };
const MIN_PT = 8;

// ---------------------------------------------------------------- colour names and jars
const NAMES: [string, string][] = [
  ["Cream", "#F2EBDD"], ["Ivory", "#EFE6D2"], ["White", "#FFFFFF"], ["Black", "#1C1C1E"], ["Charcoal grey", "#4A4A4A"], ["Mid grey", "#8C8C8C"],
  ["Light warm grey", "#C9C5BC"], ["Dusty blue", "#8FA7B8"], ["Pale sage-blue", "#9DB4AE"], ["Sage green", "#9CAF88"], ["Olive green", "#6B7A3A"],
  ["Forest green", "#2F5233"], ["Indigo navy", "#1F2F4F"], ["Sky blue", "#6FA8DC"], ["Teal", "#2A7F83"], ["Vermilion red", "#B3302A"], ["Red", "#C0392B"],
  ["Burnt orange", "#C8641E"], ["Gold yellow", "#D9A81E"], ["Mustard", "#B58A1A"], ["Terracotta", "#B5603F"], ["Brown", "#6B4A2F"], ["Sand beige", "#C8B48C"],
  ["Pink", "#E3A6A6"], ["Plum purple", "#5B3A5E"], ["Lavender", "#A89CC8"],
  ["Pale mint", "#CFEBD9"], ["Pale blue", "#CFE3F1"], ["Pale yellow", "#F4EBB5"], ["Peach", "#F2C9A8"], ["Pale pink", "#F5D5D5"], ["Light grey", "#DDDDDD"],
  ["Grass green", "#5DA04A"], ["Navy", "#1B2A5C"], ["Rust", "#9A4A2A"], ["Warm yellow", "#F0C84A"], ["Orange", "#E8872A"], ["Violet", "#7A58A8"],
];
export const hex2rgb = (h: string): [number, number, number] => { const s = h.replace("#", ""); return [0, 2, 4].map((i) => parseInt(s.slice(i, i + 2), 16)) as [number, number, number]; };
function lab([r, g, b]: [number, number, number]): [number, number, number] {
  const lin = (v: number) => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
  const R = lin(r), G = lin(g), B = lin(b);
  const X = (0.4124 * R + 0.3576 * G + 0.1805 * B) / 0.95047, Y = 0.2126 * R + 0.7152 * G + 0.0722 * B, Z = (0.0193 * R + 0.1192 * G + 0.9505 * B) / 1.08883;
  const f = (t: number) => (t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116);
  return [116 * f(Y) - 16, 500 * (f(X) - f(Y)), 200 * (f(Y) - f(Z))];
}
const NAME_LAB = NAMES.map(([n, h]) => [n, lab(hex2rgb(h))] as const);
export function colourName(hex: string): string {
  const l = lab(hex2rgb(hex));
  let best = NAME_LAB[0][0], bd = Infinity;
  for (const [n, c] of NAME_LAB) { const d = (c[0] - l[0]) ** 2 + (c[1] - l[1]) ** 2 + (c[2] - l[2]) ** 2; if (d < bd) { bd = d; best = n; } }
  return best;
}
/** Any CSS colour the editor may hold (#rgb, #rrggbb, hsl(), rgb()) as #RRGGBB. Unreadable colours become mid grey. */
export function toHex(c: string): string {
  const t = c.trim().toLowerCase(), h = (n: number) => Math.round(Math.max(0, Math.min(255, n))).toString(16).padStart(2, "0");
  let m = /^#([0-9a-f]{6})$/.exec(t);
  if (m) return "#" + m[1].toUpperCase();
  m = /^#([0-9a-f])([0-9a-f])([0-9a-f])$/.exec(t);
  if (m) return ("#" + m[1] + m[1] + m[2] + m[2] + m[3] + m[3]).toUpperCase();
  const n = (t.match(/-?[\d.]+/g) ?? []).map(Number);
  if (t.startsWith("hsl") && n.length >= 3) {
    const hue = ((n[0] % 360) + 360) % 360, s = n[1] / 100, l = n[2] / 100, a = s * Math.min(l, 1 - l);
    const f = (k: number) => { const kk = (k + hue / 30) % 12; return l - a * Math.max(-1, Math.min(kk - 3, 9 - kk, 1)); };
    return ("#" + h(f(0) * 255) + h(f(8) * 255) + h(f(4) * 255)).toUpperCase();
  }
  if (t.startsWith("rgb") && n.length >= 3) return ("#" + h(n[0]) + h(n[1]) + h(n[2])).toUpperCase();
  return "#808080";
}
const lum = (h: string) => { const [r, g, b] = hex2rgb(h); return 0.299 * r + 0.587 * g + 0.114 * b; };

export interface Jar { letter: string; hex: string; name: string; groups: number[]; cells: number; area_mm2: number; area_cm2: number; g_per_mm: number; vol_cm3: number; grams: number }
export interface ColourPlan {
  jars: Jar[];
  groupJar: Map<number, Jar>;
  groupOf: Map<number, number>;               // base cell -> colour cell
  groupArea: Map<number, number>;
  baseJar: Map<number, Jar>;
  cells: number;                              // colour cells
  smallest_mm2: number | null; largest_mm2: number | null;
  total_area_mm2: number;
}

export const jarLetter = (k: number) => (k < 26 ? String.fromCharCode(65 + k) : String.fromCharCode(65 + Math.floor(k / 26) - 1) + String.fromCharCode(65 + (k % 26)));

/** One jar per distinct colour of the editor's colour cells, biggest area first. */
export function colourPlan(design: Design, state: EditState): ColourPlan {
  const groupOf = cellGroups(design, state), info = groupInfo(design, groupOf, state);
  const byHex = new Map<string, { groups: number[]; area: number }>();
  for (const g of info.values()) {
    const hex = toHex(g.color), e = byHex.get(hex) ?? { groups: [], area: 0 };
    e.groups.push(g.id); e.area += g.area_mm2; byHex.set(hex, e);
  }
  const used = new Map<string, number>();
  const jars: Jar[] = [...byHex.entries()].sort((a, b) => b[1].area - a[1].area || (a[0] < b[0] ? -1 : 1)).map(([hex, e], k) => {
    const nm = colourName(hex), c = (used.get(nm) ?? 0) + 1;
    used.set(nm, c);
    const vol = (e.area * ASSUME.fill_depth_mm) / 1000;
    return { letter: jarLetter(k), hex, name: c === 1 ? nm : `${nm} (${c})`, groups: e.groups, cells: e.groups.length, area_mm2: e.area, area_cm2: e.area / 100, g_per_mm: (e.area / 1000) * ASSUME.bulk_g_cm3, vol_cm3: vol, grams: vol * ASSUME.bulk_g_cm3 };
  });
  const groupJar = new Map<number, Jar>(), groupArea = new Map<number, number>(), baseJar = new Map<number, Jar>();
  for (const j of jars) for (const g of j.groups) { groupJar.set(g, j); groupArea.set(g, info.get(g)!.area_mm2); }
  for (const c of design.cells) { const j = groupJar.get(groupOf.get(c.id)!); if (j) baseJar.set(c.id, j); }
  const areas = [...groupArea.values()];
  return { jars, groupJar, groupOf, groupArea, baseJar, cells: areas.length, smallest_mm2: areas.length ? Math.min(...areas) : null, largest_mm2: areas.length ? Math.max(...areas) : null, total_area_mm2: areas.reduce((s, v) => s + v, 0) };
}

// ---------------------------------------------------------------- the sheet
export interface BuildSheetInput {
  name: string; title: string; date: string; design: Design; state: EditState; piece: Piece;
  wires: WiresResult; plan: ColourPlan; previewJpeg?: Uint8Array;
}
export interface BuildSheetResult { pdf: Uint8Array; pages: number; narrowest_cell_mm: number | null; zoom: [number, number, number, number] | null; min_text_pt: number; overflows: string[]; unlabelled_wires: number[] }

const LW = 215.9, LH = 279.4, M = 15, CW = LW - 2 * M;
const fmt = (v: number, n = 1) => v.toLocaleString("en-US", { minimumFractionDigits: n, maximumFractionDigits: n });
const GRID_STEP = 0.5;

export function buildSheetPdf(inp: BuildSheetInput): BuildSheetResult {
  const { design, wires: wr, plan } = inp, [W, H] = design.window_mm;
  const L = WIRE_LIMITS, items = wr.wires, T = wr.totals;
  const doc = new PdfDoc(`${inp.name} build sheet`, false);
  let P!: PdfPage, pageNo = 0, minPt = Infinity;
  const t = (x: number, y: number, s: string, o: { pt?: number; bold?: boolean; col?: string; anchor?: "l" | "c" | "r" } = {}) => { minPt = Math.min(minPt, o.pt ?? 10); P.text(x, y, s, o); };
  const para = (x: number, y: number, s: string, w: number, o: { pt?: number; bold?: boolean; col?: string } = {}) => { minPt = Math.min(minPt, o.pt ?? 10); return P.paragraph(x, y, s, w, o); };
  const foot = () => t(M, LH - 9, "Nothing here is bench-tested. Every number is measured in software, calculated, or marked ASSUMED.", { pt: MIN_PT, col: "#444444" });
  const head = (title: string) => {
    if (pageNo) foot();
    P = doc.addPage(LW, LH); pageNo++;
    t(M, M, inp.title === inp.name ? inp.name : `${inp.name}  -  ${inp.title}`, { pt: 9, bold: true });
    t(LW - M, M, `Build sheet  |  page ${pageNo}`, { pt: 9, col: "#444444", anchor: "r" });
    P.line(M, M + 2, LW - M, M + 2, { w: 0.3, col: "#888888" });
    t(M, M + 11, title, { pt: 15, bold: true });
    return M + 22;
  };

  type Cell = string | { sw: string };
  const overflows: string[] = [], unlabelled: number[] = [];          // any header or cell text wider than its column
  const table = (y0: number, cols: [number, "l" | "c" | "r"][], header: string[], rows: Cell[][], o: { rowh?: number; pt?: number; again: string; boldLast?: boolean }) => {
    const rowh = o.rowh ?? 5.6, pt = o.pt ?? 8.5, LEAD = 3.8;
    const nl = Math.max(...header.map((h) => h.split("\n").length)), hh = rowh + 0.6 + (nl - 1) * LEAD;
    const fit = (txt: string, w: number, bold: boolean) => { if (textWidthMm(txt, pt, bold) > w - 2.4) overflows.push(txt); };
    const hdr = (y: number) => {
      P.rect(M, y - 4.2, CW, hh, { stroke: "#999999", fill: "#e6e6e6", w: 0.2 });
      let x = M;
      cols.forEach(([w, al], i) => { header[i].split("\n").forEach((ln, li) => { fit(ln, w, true); t(x + (al === "l" ? 1.2 : al === "r" ? w - 1.2 : w / 2), y + li * LEAD, ln, { pt, bold: true, anchor: al }); }); x += w; });
      return y + hh;
    };
    let y = hdr(y0);
    rows.forEach((row, ri) => {
      if (y > LH - 22) { y = head(o.again); y = hdr(y); }
      if (ri % 2) P.rect(M, y - 4.2, CW, rowh, { fill: "#f5f5f5" });
      let x = M;
      const last = !!o.boldLast && ri === rows.length - 1;
      cols.forEach(([w, al], i) => {
        const cell = row[i];
        if (typeof cell === "object") P.rect(x + 1.2, y - 3.7, w - 2.4, rowh - 1.2, { stroke: "#444444", fill: cell.sw, w: 0.3 });
        else { fit(cell, w, last); t(x + (al === "l" ? 1.2 : al === "r" ? w - 1.2 : w / 2), y, cell, { pt, bold: last, anchor: al }); }
        x += w;
      });
      P.line(M, y + rowh - 4.2, M + CW, y + rowh - 4.2, { w: 0.15, col: "#cccccc", cap: 0 });
      y += rowh;
    });
    return y;
  };

  const tot = { len: T.measured_mm, cut: T.cut_mm, buy: T.buy_mm };
  const sand1 = plan.jars.reduce((s, j) => s + j.g_per_mm, 0), sandG = plan.jars.reduce((s, j) => s + j.grams, 0);
  const nShort = items.filter((w) => w.short).length;
  const tiny = items.filter((w) => w.tiny_loop);
  const groupsHere = (["frame", "horizon/water", "scenery", "subject", "detail"] as WireGroup[]).filter((g) => items.some((w) => w.group === g));
  const edge = (inp.piece.sheet_mm[0] - W) / 2;

  // ---- cover
  let y = head("Cover");
  if (inp.previewJpeg) {
    const info = jpegInfo(inp.previewJpeg), side = 110, k = Math.min(side / info.w, side / info.h), iw = info.w * k, ih = info.h * k, ix = M + (CW - iw) / 2;
    P.image(inp.previewJpeg, ix, y, iw, ih);
    P.rect(ix, y, iw, ih, { stroke: "#000000", w: 0.3 });
    t(M + CW / 2, y + ih + 5, "Preview: a computer picture of the colour plan, not a photo of a built piece", { pt: MIN_PT, col: "#444444", anchor: "c" });
    y += ih + 13;
  }
  t(M, y, inp.title === inp.name ? inp.name : `${inp.title}   (${inp.name})`, { pt: 14, bold: true });
  y += 7;
  const facts: [string, string][] = [
    ["Size", `${W} x ${H} mm pattern frame, on a ${fmt(inp.piece.sheet_mm[0] / 25.4, 0)} in (${inp.piece.sheet_mm[0]} mm) copper sheet (the frame sits about ${fmt(edge, 1)} mm in from each edge, if centred)`],
    ["Cells / jars", `${plan.cells} cells, ${plan.jars.length} sand colours (jars)   [measured in software]`],
    ["Wires", `${items.length} wires including the ${W} mm frame, ${nShort} of them under ${L.short_mm} mm (short)   [measured in software; the ${L.short_mm} mm limit is ASSUMED]`],
    ...(tiny.length ? [["Too small to bend", `${tiny.length} closed loop${tiny.length > 1 ? "s" : ""} (wire${tiny.length > 1 ? "s" : ""} ${tiny.map((w) => w.n).join(", ")}) with a perimeter under ${L.tiny_loop_mm} mm [ASSUMED limit]: too small to bend. Leave ${tiny.length > 1 ? "them" : "it"} out and fill with the surrounding colour (SUGGESTION). See the Wire table.`] as [string, string]] : []),
    ...(T.folded ? [["Joined by a fold", `${T.folded} piece${T.folded > 1 ? "s" : ""} under ${L.short_mm} mm [ASSUMED threshold] that touched another wire ${T.folded > 1 ? "were" : "was"} joined onto it through a fold instead of being left as separate pieces (sharp folds are easy: a bench finding in the sister card app, not tested on this build).`] as [string, string]] : []),
    ["Wire height", `Not specified: use the wire you have. Sand amounts assume a fill depth of ${ASSUME.fill_depth_mm} mm [ASSUMED], so the wire should stand at least about that tall (SUGGESTION).`],
    ["Wire, measured", `${fmt(tot.len / 1000, 2)} m total centre-line length of the printed pattern lines   [measured in software]`],
    ["Wire, cut", `${fmt(tot.cut / 1000, 2)} m = each wire + ${L.cut_pct * 100}% + ${L.cut_add_mm} mm   [ASSUMED allowance]`],
    ["Wire to buy", `${fmt(tot.buy / 1000, 2)} m = cut total + ${L.buy_margin * 100}% margin   [ASSUMED margin]`],
    ["Sand", `about ${fmt(sand1, 0)} g per 1 mm of fill depth; ${fmt(sandG, 0)} g at an ASSUMED ${ASSUME.fill_depth_mm} mm depth, at an ASSUMED ${ASSUME.bulk_g_cm3} g/cm3`],
  ];
  for (const [k, v] of facts) { t(M, y, k, { pt: 9, bold: true }); y = para(M + 32, y, v, CW - 32, { pt: 9 }) + 1.2; }
  y += 3;
  t(M, y, "Materials  (all are suggestions, nothing is bench-tested)", { pt: 10, bold: true });
  y += 5.5;
  const mats = [
    `Copper sheet, ${fmt(inp.piece.sheet_mm[0] / 25.4, 0)} in (${inp.piece.sheet_mm[0]} mm) square, flat and clean.`,
    `Gold-colour wire, about ${fmt(tot.buy / 1000, 1)} m to buy. Wire height: use what you have (not specified, see above); sand quantities scale with fill depth.`,
    "Coloured sand, one jar per colour: " + plan.jars.map((j) => `${j.letter} ${j.name} ${fmt(j.grams, 0)} g`).join(", ") + ` (at the assumed ${ASSUME.fill_depth_mm} mm depth, see Colour plan).`,
    "Glue for the wire (suggestion: clear epoxy or gel-type superglue) and a thin clear glue for the sand (suggestion: diluted PVA).",
    "Graphite transfer paper (preferred over waxy carbon paper, which can weaken glue), painter's tape, a hard pencil or stylus, two straight strips for a corner fence, a square.",
    "Tweezers, round-nose pliers, flush cutters, a fine brush or pointed stick for the sand, clear sealer (spray or brush-on).",
    "A second paper copy of the pattern to bend wires on (print the full-size sheet twice, or tile the Letter pages twice).",
  ];
  for (const m of mats) { t(M + 1, y, "-", { pt: 9 }); y = para(M + 5, y, m, CW - 5, { pt: 9 }) + 1; }
  if (wr.notes.length) {
    y += 2; t(M, y, "Notes from building the wires", { pt: 9, bold: true }); y += 5;
    for (const n of wr.notes.slice(0, 8)) y = para(M + 1, y, n, CW - 1, { pt: MIN_PT, col: "#444444" }) + 0.8;
  }

  // ---- maps
  const lm = design.label_map;
  const baseColour = (id: number) => plan.baseJar.get(id)?.hex;
  /** Vector fill of the colour cells from the label map, wire pixels taking the colour beside them. */
  const drawFill = (tf: (x: number, y: number) => [number, number], region: [number, number, number, number], scale: number) => {
    const [rx0, ry0, rx1, ry1] = region, cx0 = Math.max(0, rx0), cy0 = Math.max(0, ry0), cx1 = Math.min(W, rx1), cy1 = Math.min(H, ry1);
    const s = GRID_STEP, mp = lm.mm_per_px;
    for (let yy = cy0; yy < cy1; yy += s) {
      const my = Math.min(lm.height - 1, Math.floor((yy + s / 2) / mp));
      const cols: (string | undefined)[] = [];
      for (let xx = cx0; xx < cx1; xx += s) cols.push(baseColour(lm.labels[my * lm.width + Math.min(lm.width - 1, Math.floor((xx + s / 2) / mp))]));
      for (let i = 0; i < cols.length; i++) if (!cols[i]) { let j = i - 1; while (j >= 0 && !cols[j]) j--; if (j < 0) { j = i + 1; while (j < cols.length && !cols[j]) j++; } cols[i] = cols[j]; }
      let i = 0;
      while (i < cols.length) {
        let j = i + 1; while (j < cols.length && cols[j] === cols[i]) j++;
        if (cols[i]) { const [px, py] = tf(cx0 + i * s, yy); P.rect(px, py, (j - i) * s * scale + 0.05, s * scale + 0.05, { fill: cols[i]! }); }
        i = j;
      }
    }
  };
  const mapBox = (y: number, region: [number, number, number, number], scale: number) => {
    const wpg = (region[2] - region[0]) * scale, hpg = (region[3] - region[1]) * scale, x0 = M + (CW - wpg) / 2;
    return { x0, wpg, hpg, tf: (px: number, py: number): [number, number] => [x0 + (px - region[0]) * scale, y + (py - region[1]) * scale] };
  };
  const isFull = (r: [number, number, number, number]) => r[0] <= 0 && r[1] <= 0 && r[2] >= W && r[3] >= H;
  const mainScale = Math.min(175 / W, 175 / H);
  const FULL: [number, number, number, number] = [0, 0, W, H];

  // colour plan
  const letters = new Map<number, string>(), areas = new Map<number, number>();
  for (const [g, j] of plan.groupJar) { letters.set(g, j.letter); areas.set(g, plan.groupArea.get(g)!); }
  const cellInput = (scale: number) => ({ mapW: lm.width, mapH: lm.height, mmPerPx: lm.mm_per_px, labels: lm.labels, groupOf: (b: number) => plan.groupOf.get(b), letters, areas, scale, pt: 9 });
  const colourMap = (y: number, region: [number, number, number, number], scale: number) => {
    const { x0, wpg, hpg, tf } = mapBox(y, region, scale);
    P.save(); P.clipRect(x0, y, wpg, hpg);
    drawFill(tf, region, scale);
    for (const w of items) { const pts = w.points.map((p) => tf(p[0], p[1])); P.path(pts, { w: 1.3, col: "#4a3600", closed: w.group === "frame" }); P.path(pts, { w: 0.7, col: "#e0b020", closed: w.group === "frame" }); }
    P.restore();
    P.rect(x0, y, wpg, hpg, { stroke: "#444444", w: 0.3 });
    const occ = new Occupancy(W, H, isFull(region) ? undefined : region);
    for (const w of items) occ.stamp(w.points, 0.7 / scale);
    const res = placeCellLabels(cellInput(scale), occ);
    for (const [g, lb] of res.labels) {
      const jar = plan.groupJar.get(g)!, [bx, by] = tf(lb.x, lb.y), base = by + (9 * 0.36) / PT_PER_MM + 0.1;
      if (lb.leader) {
        const [lx, ly] = tf(lb.leader[0], lb.leader[1]);
        P.line(bx, by, lx, ly, { w: 2, col: "#ffffff", cap: 1 }); P.line(bx, by, lx, ly, { w: 0.5, col: "#000000", cap: 1 });
        P.circle(lx, ly, 0.6, { fill: "#000000" });
        P.rect(bx - (lb.w * scale) / 2, by - (lb.h * scale) / 2, lb.w * scale, lb.h * scale, { stroke: "#000000", fill: "#ffffff", w: 0.3 });
        t(bx, base, lb.text, { pt: 9, bold: true, anchor: "c" });
      } else t(bx, base, lb.text, { pt: 9, bold: true, col: lum(jar.hex) < 140 ? "#ffffff" : "#000000", anchor: "c" });
    }
    return { bottom: y + hpg, labels: res.labels, inscribed: res.inscribed_mm };
  };

  y = head("Colour plan: which jar goes in which cell");
  const main = colourMap(y, FULL, mainScale);
  y = main.bottom + 14;
  t(M, y, "Letter = jar. A label in a white box with a line goes to the dot on the (small) cell it names. Gold lines are the wires.", { pt: 8.5, col: "#444444" });
  const leaders = [...main.labels.values()].filter((l: CellLabel) => l.leader).map((l) => l.leader!);
  let zoom: [number, number, number, number] | null = null, zs = 1;
  if (leaders.length >= 4) {
    const mx = [...leaders].map((p) => p[0]).sort((a, b) => a - b)[leaders.length >> 1], my = [...leaders].map((p) => p[1]).sort((a, b) => a - b)[leaders.length >> 1];
    const near = leaders.filter((p) => Math.hypot(p[0] - mx, p[1] - my) < 80 * (W / 300));
    if (near.length >= 2) {
      const pad = 14;
      zoom = [Math.max(0, Math.min(...near.map((p) => p[0])) - pad), Math.max(0, Math.min(...near.map((p) => p[1])) - pad), Math.min(W, Math.max(...near.map((p) => p[0])) + pad), Math.min(H, Math.max(...near.map((p) => p[1])) + pad)];
      zs = Math.min(180 / (zoom[2] - zoom[0]), 200 / (zoom[3] - zoom[1]), 4);
      t(M, y + 5, "Crowded areas are enlarged on the next page.", { pt: 8.5, col: "#444444" });
    }
  }
  let narrowest: number | null = null;
  for (const v of main.inscribed.values()) if (narrowest === null || v < narrowest) narrowest = v;
  if (zoom) {
    y = head("Colour plan: zoom on the small cells");
    const z = colourMap(y, zoom, zs);
    y = z.bottom + 6;
    t(M, y, `Zoom of the region x ${fmt(zoom[0], 0)}-${fmt(zoom[2], 0)} mm, y ${fmt(zoom[1], 0)}-${fmt(zoom[3], 0)} mm (from the top-left corner of the frame); ${fmt(zs / mainScale, 1)}x the colour-plan page.`, { pt: 8.5, col: "#444444" });
  }

  y = head("Colour plan: jar table");
  const cols: [number, "l" | "c" | "r"][] = [[9, "c"], [15, "c"], [19, "l"], [32, "l"], [12, "r"], [19, "r"], [37, "r"], [37, "r"]];
  const rows: Cell[][] = plan.jars.map((j) => [j.letter, { sw: j.hex }, j.hex, j.name, String(j.cells), fmt(j.area_cm2, 1), fmt(j.g_per_mm, 1), fmt(j.grams, 1)]);
  rows.push(["", "", "", "Total", String(plan.cells), fmt(plan.total_area_mm2 / 100, 1), fmt(sand1, 1), fmt(sandG, 1)]);
  y = table(y, cols, ["Jar", "Swatch", "Hex", "Colour name", "Cells", "Area cm\xb2", "g per 1 mm depth", `g at ${ASSUME.fill_depth_mm} mm (assumed)`], rows, { rowh: 7.5, pt: 9, again: "Colour plan: jar table (cont.)", boldLast: true }) + 5;
  const sm = plan.smallest_mm2, lg = plan.largest_mm2;
  for (const s of [
    `Area is measured in software from the cell map, out to the wire centre lines: all jars together come to ${fmt(plan.total_area_mm2 / 100, 0)} cm\xb2 of the ${fmt((W * H) / 100, 0)} cm\xb2 panel. The sand really sits between the wire edges, so the true area is a little smaller and these amounts lean slightly high.`,
    `Fill to just below the top of the wire. The wire height is not known (use the wire you have), so the table gives sand per 1 mm of depth; multiply by your depth in mm. The last column uses an ASSUMED ${ASSUME.fill_depth_mm} mm depth. Grams use an ASSUMED bulk density of ${ASSUME.bulk_g_cm3} g/cm3. Weigh a test fill before buying sand.`,
    "Jar letters follow the colours set for each cell in the editor: one jar per distinct colour, the biggest area first. Colour names are plain descriptions chosen for this sheet; match them by eye to your sand.",
    sm !== null && lg !== null ? `Smallest cell: ${fmt(sm, 1)} mm\xb2 (measured).  Largest: ${fmt(lg / 100, 1)} cm\xb2.` : "",
  ]) if (s) y = para(M, y, s, CW, { pt: 9 }) + 2;

  // wire map
  const frameIdx = items.findIndex((w) => w.group === "frame");
  const wireMap = (y: number, region: [number, number, number, number], scale: number) => {
    const { x0, wpg, hpg, tf } = mapBox(y, region, scale);
    P.save(); P.clipRect(x0, y, wpg, hpg);
    for (const w of items) P.path(w.points.map((p) => tf(p[0], p[1])), { w: w.group === "frame" ? 1.5 : 1.2, col: GROUP_COL[w.group], closed: w.group === "frame" });
    P.restore();
    P.rect(x0, y, wpg, hpg, { stroke: "#bbbbbb", w: 0.3 });
    const occ = new Occupancy(W, H, isFull(region) ? undefined : region);
    const st = frameIdx >= 0 ? items[frameIdx].points[0] : null, startHere = !!st && st[0] >= occ.bounds[0] && st[0] <= occ.bounds[2] && st[1] >= occ.bounds[1] && st[1] <= occ.bounds[3];
    for (const w of items) for (const e of [...w.free_ends, ...(w.seam ? [w.seam] : [])]) occ.reserve(e[0], e[1], 3 / scale, 3 / scale, 0, [occ.labels]);   // keep number boxes off the marks
    const labels: (WireLabel | null)[] = placeWireLabels(items.map((w) => w.points), scale, occ, 8.5, 1.4, { start: startHere ? new Set([frameIdx]) : undefined });
    items.forEach((w, i) => {
      const lb = labels[i]; if (!lb) { if (isFull(region)) unlabelled.push(w.n); return; }
      const [bx, by] = tf(lb.x, lb.y), [ax, ay] = tf(lb.anchor[0], lb.anchor[1]);
      P.line(bx, by, ax, ay, { w: 0.4, col: GROUP_COL[w.group], cap: 1 });
      P.rect(bx - (lb.w * scale) / 2, by - (lb.h * scale) / 2, lb.w * scale, lb.h * scale, { stroke: GROUP_COL[w.group], fill: "#ffffff", w: 0.5 });
      t(bx, by + (8.5 * 0.36) / PT_PER_MM + 0.1, lb.text, { pt: 8.5, bold: true, anchor: "c" });
    });
    for (const w of items) {
      for (const e of w.free_ends) { const [ex, ey] = tf(e[0], e[1]); if (ex > x0 && ex < x0 + wpg && ey > y && ey < y + hpg) P.circle(ex, ey, 1.1, { stroke: GROUP_COL[w.group], fill: "#ffffff", w: 0.5 }); }
      if (w.seam) { const [ex, ey] = tf(w.seam[0], w.seam[1]); if (ex > x0 && ex < x0 + wpg && ey > y && ey < y + hpg) P.circle(ex, ey, 0.9, { fill: GROUP_COL[w.group] }); }
    }
    if (startHere && st) { const [sx, sy] = tf(st[0], st[1]); P.circle(sx, sy, 1.3, { fill: GROUP_COL.frame }); P.circle(sx, sy, 0.5, { fill: "#ffffff" }); }
    return y + hpg;
  };
  const legend = (y: number) => {
    let lx = M;
    for (const g of groupsHere) {
      P.line(lx, y - 1, lx + 8, y - 1, { w: 2, col: GROUP_COL[g], cap: 0 });
      t(lx + 10, y, g, { pt: 9 });
      lx += 12 + textWidthMm(g, 9) + 6;
    }
  };
  const markKey = (y: number) => {   // key to the two small marks, drawn (the PDF font has no such glyphs)
    const ky = y + 4.2;
    P.circle(M + 2, ky - 0.9, 1.1, { stroke: "#444444", fill: "#ffffff", w: 0.5 }); t(M + 5, ky, "free end: check it does not leave a cell open.", { pt: 8.5, col: "#444444" });
    P.circle(M + 85, ky - 0.9, 0.9, { fill: "#444444" }); t(M + 88, ky, "closed wire: suggested place for its butt joint (a junction).", { pt: 8.5, col: "#444444" });
    return ky + 5;
  };
  const OVERLAP_NOTE = "Where wires cross or touch on the pattern, they meet at junctions; short pieces are cut from offcuts and placed with tweezers.";
  y = head("Wire map: every wire numbered");
  y = wireMap(y, FULL, mainScale) + 14;
  legend(y); y += 7;
  y = para(M, y, "Numbers are the placement order (the frame is wire 1; it starts and ends at the dot at the middle of the bottom edge, labelled 1 start). A number sits beside its wire; a short line points to the wire it names.", CW, { pt: 8.5, col: "#444444" });
  y = markKey(y);
  para(M, y, OVERLAP_NOTE, CW, { pt: 8.5, col: "#444444" });
  if (zoom) {
    y = head("Wire map: zoom on the crowded region");
    y = wireMap(y, zoom, zs) + 8;
    legend(y);
    para(M, markKey(y + 7), OVERLAP_NOTE, CW, { pt: 8.5, col: "#444444" });
  }

  y = head("Wire table");
  const flagOf = (w: (typeof items)[number]) => (w.tiny_loop ? "too small**" : w.short ? "short*" : "");
  const wrows: Cell[][] = items.map((w) => [String(w.n), w.group, fmt(w.length_mm, 1), fmt(w.cut_mm, 0), w.closed ? "closed" : "open", w.bend, w.group === "frame" ? "start/end mid-bottom" : w.ends, flagOf(w)]);
  y = table(y, [[9, "c"], [25, "l"], [15, "r"], [20, "r"], [16, "c"], [38, "c"], [34, "l"], [28, "l"]], ["No.", "Group", "Length\nmm", "Cut mm\n(assumed)", "Open or\nclosed", "Tightest bend", "Ends (open wires)", "Flag"], wrows, { rowh: 5.3, pt: 8.5, again: "Wire table (cont.)" }) + 4;
  if (y > LH - 110) y = head("Wire table notes");
  P.line(M, y - 3, M + CW, y - 3, { w: 0.3, cap: 0 });
  const nFree = items.filter((w) => w.group !== "frame" && !w.closed && /free/.test(w.ends)).length;
  for (const s of [
    `Totals: ${items.length} wires.  Measured length ${fmt(tot.len, 0)} mm (${fmt(tot.len / 1000, 2)} m).  Cut length ${fmt(tot.cut, 0)} mm (${fmt(tot.cut / 1000, 2)} m).`,
    `Wire to buy with a ${L.buy_margin * 100}% margin (ASSUMED): ${fmt(tot.buy, 0)} mm = ${fmt(tot.buy / 1000, 2)} m.`,
    `Cut length = measured length + ${L.cut_pct * 100}% + ${L.cut_add_mm} mm.  This allowance is ASSUMED (it is meant for trimming after bending); nothing here is bench-tested.`,
    `Length: centre-line of the pattern line as printed, measured in software. Tightest bend: smallest radius of the line, measured in software; "sharp tip" means a corner or a radius under ${L.sharp_mm} mm. Sharp folds are easy to make and are not a problem in this build method. A "ring" is a small closed circle: suggestion, wrap it around a rod of about the diameter shown.`,
    ...(items.some((w) => w.short && !w.tiny_loop) ? [`* short (under ${L.short_mm} mm, ASSUMED limit): cut from a straight offcut, place with tweezers. ${nShort} of ${items.length} wires are short. A short piece that touched another wire is joined onto it through a fold instead (${T.folded} here), so a short piece left over touches no wire it can join, or is a loop (**).`] : []),
    ...(tiny.length ? [`** too small to bend: a closed loop with a perimeter under ${L.tiny_loop_mm} mm (ASSUMED limit)${tiny.length ? `; here wire${tiny.length > 1 ? "s" : ""} ${tiny.map((w) => w.n).join(", ")}` : ""}. Suggestion: leave it out and fill the cell with the surrounding colour. It stays in the numbering and in the length totals so the numbers match the pattern.`] : []),
    `Ends: "joined" = the wire end lies within ${L.ends_join_mm} mm of another wire or the frame; "free" = a dead end, where the line simply stops. Free ends are fine to build (${nFree} wire${nFree === 1 ? " has" : "s have"} at least one); they need no closing, but check in step 7 that a free end is not meant to close a cell, because sand can pass there.`,
  ]) y = para(M, y, s, CW, { pt: 8.5, bold: s.startsWith("Totals") }) + 1.6;

  // ---- steps
  y = head("Build steps");
  t(M, y + 1, "None of these steps has been bench-tested on this piece. Each is tagged [ASSUMED] or [SUGGESTION].", { pt: 9, bold: true, col: "#aa0000" });
  y += 8;
  const narrowTxt = narrowest !== null
    ? `The narrowest cell on this pattern is about ${fmt(narrowest, 1)} mm wide between the pattern lines (measured in software on a ${1 / 4} mm grid; the edges are those of the drawn line in the pattern, not of your wire). A wire takes up room in the cell: at an ASSUMED wire thickness of ${ASSUME.wire_thick_mm} mm the opening left is about ${fmt(Math.max(0, narrowest - ASSUME.wire_thick_mm), 1)} mm, and thicker wire leaves less. Fill narrow cells with a fine-tip applicator (suggestion).`
    : "Fill narrow cells with a fine-tip applicator (suggestion).";
  const sheetIn = fmt(inp.piece.sheet_mm[0] / 25.4, 0);
  const orderNames: string[] = ["the frame (wire 1)"];
  const hasWater = groupsHere.includes("horizon/water"), hasScenery = groupsHere.includes("scenery");
  if (hasWater || hasScenery) orderNames.push(hasWater && hasScenery ? "the long scenery and water lines" : hasWater ? "the water and horizon lines" : "the scenery");
  if (groupsHere.includes("subject")) orderNames.push("the subject outline");
  if (groupsHere.includes("detail")) orderNames.push("the details");
  const orderTxt = `The wire number is the placement order: ${orderNames.join(", then ")}. Within each group the longest wire comes first.`;
  const tinyTxt = tiny.length ? ` Wire${tiny.length > 1 ? "s" : ""} ${tiny.map((w) => w.n).join(", ")} ${tiny.length > 1 ? "are" : "is"} flagged too small to bend (closed loop under ${L.tiny_loop_mm} mm, ASSUMED limit): leave ${tiny.length > 1 ? "them" : "it"} out and fill with the surrounding colour (suggestion).` : "";
  const steps: [string, "ASSUMED" | "SUGGESTION", string][] = [
    ["1. Before you start: safety and a small test piece", "SUGGESTION", "Copper sheet has sharp edges and corners: file or sand them smooth (deburr) before you handle the sheet, or wear cut-resistant gloves. Cut wire ends are sharp and can fly off when snipped: wear eye protection and hold the piece you cut. Sealer fumes: work outdoors or with good ventilation, and read the sealer's label. Glue: cyanoacrylate (superglue) bonds skin in seconds, so keep acetone and a damp cloth to hand and do not rub your eyes; wear gloves and work with ventilation for epoxy and for solvents such as isopropyl alcohol or acetone, and read each label. Before you work on the real sheet, make a small test piece on an offcut of the same copper: glue a short wire, fill one small cell, seal it, and watch how the glue, sand and sealer behave together. Nothing in this sheet has been tested, so the test piece is where you find out."],
    ["2. Prepare the copper", "SUGGESTION", `Use a flat ${sheetIn} in (${inp.piece.sheet_mm[0]} mm) copper sheet. Wipe it with isopropyl alcohol or acetone to take off grease, then rub it lightly with fine steel wool or fine sandpaper so glue can grip. Wipe again. From here on handle the sheet by its edges and wear clean gloves (or wipe it again before you touch the middle), so fingerprints do not tarnish the copper.`],
    ["3. Transfer the pattern against a corner fence", "SUGGESTION", `Prefer the full-size print for transfer; the tiles work too, but check the joins against a ruler. Tape two straight strips to the bench at 90 degrees (check with a square) and push the copper sheet hard into the corner. Lay graphite transfer paper on the copper, graphite side down (preferred over waxy carbon paper, which can weaken glue), then the paper pattern on top. Slide the paper until the frame sits about ${fmt(edge, 1)} mm in from every edge of the copper (sheet ${inp.piece.sheet_mm[0]} mm, frame ${W} mm) and tape it along its top edge only, like a hinge. Trace every line with a hard pencil or stylus. Lift a corner to check the lines came through. The line on the copper is your reference for placing every wire.`],
    ["4. Bend each wire on the paper pattern", "ASSUMED", `${orderTxt} Use a second paper copy of the pattern. Cut each wire to the cut length in the Wire table (measured length + ${L.cut_pct * 100}% + ${L.cut_add_mm} mm, an assumed allowance; trim extra at the end). Press the wire onto its line on the paper copy and bend it with tweezers and pliers until it follows the line (sharp folds are fine). Frame (wire 1): bend the four corners square; it starts and ends at the middle of the bottom edge, marked on the wire map, where the join shows least; butt the two ends and glue them (suggestion). Wires flagged short are cut from a straight offcut and placed with tweezers. A ring can be wrapped around a rod of about its diameter (suggestion).${tinyTxt}`],
    ["5. Glue each wire down, in order", "SUGGESTION", "A wire stands on its edge on the copper, so only the thin bottom edge touches the sheet: lift it from the paper copy, run a thin line of glue on the copper along the transferred line, set the wire upright on it and press it down along the line. Start the frame at its start dot (middle of the bottom edge). For every other wire start gluing at an end that touches a wire already placed (a joined end in the Wire table), and work towards the free end, so the wire is anchored before it can wander. A closed wire (other than the frame) has no end: put its butt joint at a junction with another wire if it has one (marked with a dot on the wire map), otherwise at the least visible point of the loop (SUGGESTION). Hold the wire in place while the glue sets: tape it down at both ends with painter's tape, or rest a light weight or a straight strip against it, or hold it with tweezers. The time to hold comes from the glue maker and is not known here. Do not bump the wire until it holds."],
    ["6. Join wires at junctions", "SUGGESTION", "A junction is where wires meet. Butt the end of the wire you are placing against the side or end of the wire already glued: no gap, no overlap. A wire may run onto another through a sharp fold (a short piece that touched a neighbour is already joined to it on the pattern); sharp folds are easy, a bench finding in the sister card app that has not been tested on this build. Add a small dab of glue on the joint and hold it until it sets. Trim a wire end that sticks out past a junction."],
    ["7. Check that every cell is closed", "SUGGESTION", "Look along every wire with a magnifier and a low, raking light. There must be no gap between a wire and the copper, and none where two wires or a wire and the frame meet. Use the Colour plan to count the cells and check that each is fully enclosed. Fix any gap with a small dab of glue or a short piece of wire before any sand goes in. Free ends marked in the Wire table are dead-end lines and do not need to join, unless one is meant to close a cell."],
    ["8. Remove the graphite transfer marks", "SUGGESTION", "Graphite lines left on the copper inside the cells can dirty the glue and show through light sand. When the wire glue has set, lift the marks with a soft eraser or a clean, barely damp cotton swab, taking care not to knock the wires. Keep acetone away from glued joints: it softens many glues. Try it on the test piece first. Do this before any sand goes in."],
    ["9. Fill one colour at a time", "ASSUMED", `Let the wire glue cure fully before any sand goes in (the time comes from the glue maker). Then take one jar at a time, with the jar table beside you. Brush a thin layer of clear glue into one cell, sprinkle that jar's sand on it, tap the sheet so the sand settles against the wires, and tip the extra onto paper to pour back into the jar. Fill to just below the top of the wire. The wire height is not known, so the jar table gives sand per 1 mm of depth, and a total at an assumed ${ASSUME.fill_depth_mm} mm: test on a small cell first. Finish all cells of one colour, let the glue go off, then do the next colour. Starting with the smallest cells is a suggestion: it keeps mistakes small and loose sand off finished areas. ${narrowTxt}`],
    ["10. Seal", "SUGGESTION", "Let the glue dry fully (follow the glue maker's time, the time here is unknown). Brush loose sand off with a soft brush, then seal with a clear spray or brush-on sealer in several light coats, letting each dry. Use sealer outdoors or with good ventilation (spray fumes), away from flames. Do not soak the sand in one go: it can shift or darken. Let the sealer cure before handling."],
  ];
  for (const [ttl, tag, body] of steps) {
    const need = 6 + wrapText(body, CW - 3, 8.5).length * ((8.5 * 1.28) / PT_PER_MM);
    if (y + need > LH - 14) { y = head("Build steps (cont.)"); }
    t(M, y, ttl, { pt: 10.5, bold: true });
    t(LW - M, y, `[${tag}]`, { pt: 9, bold: true, col: tag === "ASSUMED" ? "#aa5500" : "#005599", anchor: "r" });
    y = para(M + 3, y + 4.5, body, CW - 3, { pt: 8.5 }) + 3.5;
  }
  foot();
  return { pdf: doc.build(), pages: pageNo, narrowest_cell_mm: narrowest, zoom, min_text_pt: minPt, overflows, unlabelled_wires: unlabelled };
}
