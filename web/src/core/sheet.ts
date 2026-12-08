// The build sheet: ONE self-contained HTML page (inline CSS and SVG, no scripts, nothing fetched) to print
// at 100 % and keep at the bench. Page 1: a 3x map of the art window with every wire numbered. Then one
// row per wire, in suggested order, with the wire alone at true size (and, where it has curves, one quiet line
// naming a post size to round them on), then the three frame loops, then a small block of ruled lines for
// what happened. Wire numbers are KitWire.n (kit.ts is the one order).
import { CARD } from "./card";
import type { Design, EditState, Pt } from "./graph";
import { curveText, frameLengths, type EndMeets, type KitWire } from "./kit";
import { LIMITS, smallLoopNote } from "./review";

export const MAP_SCALE = 3;          // the wire map is the art window enlarged 3x
const MAP_MARGIN = 9;                // printed mm of room round the window for labels
export const LABEL_FS = 3.4;         // label font size, printed mm (digit height about 2.5 mm)
const ROW_PAD = 3.5;                 // printed mm of room round a wire in its row drawing

const esc = (s: string | number) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
const f = (x: number, d = 2) => (Number.isFinite(x) ? x : 0).toFixed(d);

// ---------- geometry helpers ----------
const len = (pts: Pt[]) => { let t = 0; for (let i = 1; i < pts.length; i++) t += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); return t; };

/** Point and unit heading at arclength fraction `t` (0..1) along a polyline. */
export function pointAt(pts: Pt[], t: number): { p: Pt; dir: Pt } {
  const total = len(pts), target = Math.max(0, Math.min(1, t)) * total;
  let run = 0;
  for (let i = 1; i < pts.length; i++) {
    const dx = pts[i][0] - pts[i - 1][0], dy = pts[i][1] - pts[i - 1][1], seg = Math.hypot(dx, dy);
    if (seg > 0 && (run + seg >= target || i === pts.length - 1)) {
      const u = (target - run) / seg;
      return { p: [pts[i - 1][0] + u * dx, pts[i - 1][1] + u * dy], dir: [dx / seg, dy / seg] };
    }
    run += seg;
  }
  return { p: pts[0] ?? [0, 0], dir: [1, 0] };
}

/** Resample a polyline evenly (closed: ring without the repeated point). */
function resample(pts: Pt[], step: number, closed: boolean): Pt[] {
  const total = len(pts);
  if (total < step) return pts.slice();
  const n = Math.max(2, Math.round(total / step)), out: Pt[] = [];
  for (let i = 0; i <= n; i++) out.push(pointAt(pts, i / n).p);
  if (closed) out.pop();
  return out;
}

export interface Fold { at: Pt; out: Pt }
/** Where the sharp folds of a wire are: the `count` sharpest places where the heading turns more than 55 degrees
 *  over a 1 mm span either side (the same test pathMetrics counts with). `out` is the unit direction away
 *  from the inside of the fold, for drawing a tick outside the wire. */
export function foldPoints(pts: Pt[], closed: boolean, count: number): Fold[] {
  if (count <= 0 || pts.length < 3) return [];
  const STEP = 0.1, k = 10, S = resample(pts, STEP, closed), N = S.length;
  const turn = new Array<number>(N).fill(0), outv: Pt[] = new Array(N).fill([0, 0] as Pt);
  for (let i = 0; i < N; i++) {
    let a: number, b: number;
    if (closed) { a = (i - k + N * 4) % N; b = (i + k) % N; } else { const ke = Math.min(k, i, N - 1 - i); if (ke < 5) continue; a = i - ke; b = i + ke; }
    const ux = S[i][0] - S[a][0], uy = S[i][1] - S[a][1], vx = S[b][0] - S[i][0], vy = S[b][1] - S[i][1];
    const lu = Math.hypot(ux, uy), lv = Math.hypot(vx, vy);
    if (lu < 1e-9 || lv < 1e-9) continue;
    turn[i] = Math.acos(Math.max(-1, Math.min(1, (ux * vx + uy * vy) / (lu * lv))));
    let ox = ux / lu - vx / lv, oy = uy / lu - vy / lv;
    const lo = Math.hypot(ox, oy);
    if (lo < 1e-6) { ox = ux / lu; oy = uy / lu; } else { ox /= lo; oy /= lo; }
    outv[i] = [ox, oy];
  }
  const thr = (55 * Math.PI) / 180, peaks: number[] = [];
  let cluster: number[] = [];
  const flush = () => { if (cluster.length) { peaks.push(cluster.reduce((m, i) => (turn[i] > turn[m] ? i : m))); cluster = []; } };
  for (let i = 0; i < N; i++) { if (turn[i] > thr) cluster.push(i); else flush(); }
  flush();
  return peaks.sort((x, y) => turn[y] - turn[x]).slice(0, count).map((i) => ({ at: S[i], out: outv[i] }));
}

// ---------- label placement on the map ----------
export interface Label { n: number; x: number; y: number; w: number; h: number; ax: number; ay: number }   // x,y = box centre; ax,ay = anchor on the wire
export interface PlaceInput { n: number; pts: Pt[]; closed?: boolean }
export interface Bounds { x0: number; y0: number; x1: number; y1: number }

export const rectSegDist = (x0: number, y0: number, x1: number, y1: number, a: Pt, b: Pt) => {
  // distance from an axis-aligned rectangle to a segment (0 if they touch)
  const inR = (p: Pt) => p[0] >= x0 && p[0] <= x1 && p[1] >= y0 && p[1] <= y1;
  if (inR(a) || inR(b)) return 0;
  const pr = (p: Pt): Pt => [Math.max(x0, Math.min(x1, p[0])), Math.max(y0, Math.min(y1, p[1]))];
  const dPt = (p: Pt, s: Pt, e: Pt) => {
    const dx = e[0] - s[0], dy = e[1] - s[1], l2 = dx * dx + dy * dy, t = l2 ? Math.max(0, Math.min(1, ((p[0] - s[0]) * dx + (p[1] - s[1]) * dy) / l2)) : 0;
    return Math.hypot(p[0] - s[0] - t * dx, p[1] - s[1] - t * dy);
  };
  const ccw = (p: Pt, q: Pt, r: Pt) => (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]);
  const corners: Pt[] = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
  let d = Math.min(Math.hypot(a[0] - pr(a)[0], a[1] - pr(a)[1]), Math.hypot(b[0] - pr(b)[0], b[1] - pr(b)[1]));
  for (let i = 0; i < 4; i++) {
    const c = corners[i], c2 = corners[(i + 1) % 4];
    d = Math.min(d, dPt(c, a, b));
    if (ccw(c, c2, a) * ccw(c, c2, b) < 0 && ccw(a, b, c) * ccw(a, b, c2) < 0) return 0;     // crosses an edge
  }
  return d;
};

const LABEL_GAP = 0.8;     // printed mm kept clear between two labels
/** Put each wire's number beside it. Greedy, in number order: for each wire try anchors along it, and for
 *  each anchor a ring of directions at growing distances (so a longer leader is the fallback); take the first
 *  box that is inside the bounds, at least `clear` mm from every wire, and LABEL_GAP from the labels already
 *  placed. If nothing qualifies at 1 mm, the wire clearance is relaxed (0.6, then 0.3 mm) before giving up. */
export function placeLabels(wires: PlaceInput[], bounds: Bounds, fs = LABEL_FS): Label[] {
  const segs: [Pt, Pt, number][] = [];
  for (const w of wires) for (let i = 1; i < w.pts.length; i++) segs.push([w.pts[i - 1], w.pts[i], w.n]);
  const cross = (p: Pt, q: Pt, a: Pt, b: Pt) => {
    const o = (u: Pt, v: Pt, t: Pt) => (v[0] - u[0]) * (t[1] - u[1]) - (v[1] - u[1]) * (t[0] - u[0]);
    return o(p, q, a) * o(p, q, b) < 0 && o(a, b, p) * o(a, b, q) < 0;
  };
  const out: Label[] = [];
  const hh = fs * 0.5 + 0.1;
  const fracs = [0.5, 0.35, 0.65, 0.2, 0.8, 0.08, 0.92];
  const dists = [0, 2.5, 4.5, 7, 10, 14, 19, 26];
  const angles = [90, -90, 45, -45, 135, -135, 0, 180];
  for (const w of [...wires].sort((a, b) => a.n - b.n)) {
    const text = String(w.n), bw = text.length * fs * 0.62 + 0.8, bh = fs * 0.9 + 0.2;
    const cands: { cx: number; cy: number; ax: number; ay: number }[] = [];
    for (const d of dists) for (const t of fracs) {
      const { p, dir } = pointAt(w.pts, t);
      for (const deg of angles) {
        const a = (deg * Math.PI) / 180, dx = dir[0] * Math.cos(a) - dir[1] * Math.sin(a), dy = dir[0] * Math.sin(a) + dir[1] * Math.cos(a);
        const reach = Math.abs(dx) * bw / 2 + Math.abs(dy) * hh + 1.2 + d;          // box edge is `1.2 + d` mm from the wire
        cands.push({ cx: p[0] + dx * reach, cy: p[1] + dy * reach, ax: p[0], ay: p[1] });
      }
    }
    const ok = (c: { cx: number; cy: number; ax: number; ay: number }, clear: number, noCross: boolean) => {
      const x0 = c.cx - bw / 2, x1 = c.cx + bw / 2, y0 = c.cy - bh / 2, y1 = c.cy + bh / 2;
      if (x0 < bounds.x0 || x1 > bounds.x1 || y0 < bounds.y0 || y1 > bounds.y1) return false;
      for (const l of out) if (x0 < l.x + l.w / 2 + LABEL_GAP && x1 > l.x - l.w / 2 - LABEL_GAP && y0 < l.y + l.h / 2 + LABEL_GAP && y1 > l.y - l.h / 2 - LABEL_GAP) return false;
      if (noCross) {            // the leader must not run across another wire
        const ex = Math.max(x0, Math.min(x1, c.ax)), ey = Math.max(y0, Math.min(y1, c.ay));
        for (const [a, b, n] of segs) if (n !== w.n && cross([c.ax, c.ay], [ex, ey], a, b)) return false;
      }
      for (const [a, b] of segs) {
        if (Math.min(a[0], b[0]) > x1 + clear || Math.max(a[0], b[0]) < x0 - clear || Math.min(a[1], b[1]) > y1 + clear || Math.max(a[1], b[1]) < y0 - clear) continue;
        if (rectSegDist(x0, y0, x1, y1, a, b) < clear) return false;
      }
      return true;
    };
    let pick: (typeof cands)[number] | undefined;
    for (const [clear, nc] of [[1.0, true], [0.6, true], [0.3, true], [1.0, false], [0.6, false], [0.3, false]] as [number, boolean][]) { pick = cands.find((c) => ok(c, clear, nc)); if (pick) break; }
    pick ??= cands[0] ?? { cx: bounds.x0 + bw, cy: bounds.y0 + bh, ax: bounds.x0, ay: bounds.y0 };
    out.push({ n: w.n, x: pick.cx, y: pick.cy, w: bw, h: bh, ax: pick.ax, ay: pick.ay });
  }
  return out;
}

// ---------- pieces of the page ----------
/** One wire alone at true size: the SVG is drawn in millimetres and sized in millimetres. */
export function wireDrawing(w: KitWire): { svg: string; width: number; height: number; box: { x0: number; y0: number; x1: number; y1: number } } {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const [x, y] of w.points) { x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); }
  if (!Number.isFinite(x0)) { x0 = y0 = 0; x1 = y1 = 1; }
  const width = Math.max(14, x1 - x0 + 2 * ROW_PAD), height = Math.max(10, y1 - y0 + 2 * ROW_PAD);
  const ox = (width - (x1 - x0)) / 2 - x0, oy = (height - (y1 - y0)) / 2 - y0;      // centre the wire in its box
  const P = (p: Pt) => `${f(p[0] + ox)} ${f(p[1] + oy)}`;
  const d = w.points.map((p, i) => `${i ? "L" : "M"}${P(p)}`).join("");
  const parts: string[] = [`<rect x="0" y="0" width="${f(width)}" height="${f(height)}" fill="none" stroke="#ccc" stroke-width="0.15" stroke-dasharray="1 1"/>`];
  parts.push(`<path d="${d}" fill="none" stroke="#222" stroke-width="0.5" stroke-linecap="round" stroke-linejoin="round"/>`);
  for (const fo of foldPoints(w.points, w.closed, w.folds)) {
    const a: Pt = [fo.at[0] + fo.out[0] * 0.7, fo.at[1] + fo.out[1] * 0.7], b: Pt = [fo.at[0] + fo.out[0] * 2.3, fo.at[1] + fo.out[1] * 2.3];
    parts.push(`<path class="fold" d="M${P(a)}L${P(b)}" stroke="#c0392b" stroke-width="0.45" stroke-linecap="round"/>`);
  }
  const a = pointAt(w.points, w.closed ? 0.25 : 0.4), ang = (Math.atan2(a.dir[1], a.dir[0]) * 180) / Math.PI;
  parts.push(`<path class="arrow" d="M-1.1 -1.1L1.3 0L-1.1 1.1Z" fill="#1a3fb0" transform="translate(${P(a.p)}) rotate(${f(ang, 1)})"/>`);
  parts.push(`<circle class="start" cx="${f(w.points[0][0] + ox)}" cy="${f(w.points[0][1] + oy)}" r="0.95" fill="#111"/>`);
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" class="wiredraw" width="${f(width)}mm" height="${f(height)}mm" viewBox="0 0 ${f(width)} ${f(height)}" role="img" aria-label="Wire ${w.n} at true size">${parts.join("")}</svg>`;
  return { svg, width, height, box: { x0, y0, x1, y1 } };
}

const endText = (e: EndMeets): string =>
  e.to === "frame" ? "on the frame" : e.to === "free" ? "free end" : e.through ? `against W${e.n}` : `meets the end of W${e.n}`;

/** What the maker is told about the two ends (or the seam) of a wire. */
export function endsText(w: KitWire): string {
  if (w.closed || !w.ends) return "Closed loop: join it at the dot.";
  const [s, e] = w.ends;
  if (s.to === "free" && e.to === "free") return "Both ends free: it touches no other wire.";
  return `Starts (dot) ${endText(s)}. Ends (arrow side) ${endText(e)}.`;
}

const bar = () => `<svg xmlns="http://www.w3.org/2000/svg" class="bar" width="50mm" height="7mm" viewBox="0 0 50 7" role="img" aria-label="50 mm check bar"><rect x="0" y="0" width="50" height="2.2" fill="#111"/>${[0, 10, 20, 30, 40, 50].map((x) => `<path d="M${x} 2.2v2.4" stroke="#111" stroke-width="0.25"/>`).join("")}<text x="0" y="6.6" font-size="2.2" font-family="Arial,sans-serif">0</text><text x="25" y="6.6" font-size="2.2" font-family="Arial,sans-serif" text-anchor="middle">25</text><text x="50" y="6.6" font-size="2.2" font-family="Arial,sans-serif" text-anchor="end">50 mm</text></svg>`;

function mapSvg(wires: KitWire[], design: Design): string {
  const [ww, wh] = design.window_mm, S = MAP_SCALE, M = MAP_MARGIN, W = ww * S, H = wh * S;
  const mp = (p: Pt): Pt => [p[0] * S, p[1] * S];
  const mapped = wires.map((w) => ({ n: w.n, pts: w.points.map(mp), closed: w.closed }));
  const labels = placeLabels(mapped, { x0: -M, y0: -M, x1: W + M, y1: H + M });
  const paths = mapped.map((w) => `<path d="${w.pts.map((p, i) => `${i ? "L" : "M"}${f(p[0])} ${f(p[1])}`).join("")}"/>`).join("");
  const labs = labels.map((l) => {
    // leader from the wire to the nearest point of the label box
    const ex = Math.max(l.x - l.w / 2, Math.min(l.x + l.w / 2, l.ax)), ey = Math.max(l.y - l.h / 2, Math.min(l.y + l.h / 2, l.ay));
    return `<g class="lab" data-n="${l.n}" data-x="${f(l.x)}" data-y="${f(l.y)}" data-w="${f(l.w)}" data-h="${f(l.h)}"><circle cx="${f(l.ax)}" cy="${f(l.ay)}" r="0.55" fill="#1a3fb0"/><path d="M${f(l.ax)} ${f(l.ay)}L${f(ex)} ${f(ey)}" stroke="#1a3fb0" stroke-width="0.25"/><text x="${f(l.x)}" y="${f(l.y)}">${l.n}</text></g>`;
  }).join("");
  return `<svg xmlns="http://www.w3.org/2000/svg" class="map" width="${f(W + 2 * M)}mm" height="${f(H + 2 * M)}mm" viewBox="${-M} ${-M} ${f(W + 2 * M)} ${f(H + 2 * M)}" role="img" aria-label="Wire map, art window enlarged 3 times">`
    + `<rect x="0" y="0" width="${f(W)}" height="${f(H)}" fill="none" stroke="#bbb" stroke-width="0.4" stroke-dasharray="2 1.5"/>`
    + `<g fill="none" stroke="#7a5a05" stroke-width="0.7" stroke-linecap="round" stroke-linejoin="round">${paths}</g>`
    + `<g font-family="Arial,Helvetica,sans-serif" font-size="${LABEL_FS}" font-weight="700" fill="#1a3fb0" text-anchor="middle" dominant-baseline="central">${labs}</g></svg>`;
}

function wireRow(w: KitWire): string {
  const d = wireDrawing(w);
  const bits: string[] = [];
  bits.push(`<div class="cut"><b>Cut ${f(w.length_mm, 1)} mm</b> along the centre-line. Cut it a little long and trim to the template.</div>`);
  bits.push(`<div>${esc(endsText(w))}</div>`);
  bits.push(`<div>${w.folds ? `<b>${w.folds} sharp fold${w.folds === 1 ? "" : "s"}</b> (red ticks).` : "No sharp folds."}</div>`);
  const curves = curveText(w.curves, w.gentle);
  if (curves) bits.push(`<div class="curves">${esc(curves)}</div>`);
  if (w.length_mm < LIMITS.tweezers_mm) bits.push(`<div class="note">Under ${LIMITS.tweezers_mm} mm: handle with tweezers.</div>`);
  if (w.small_loop) bits.push(`<div class="note small-loop">${esc(smallLoopNote(w.small_loop))}</div>`);
  return `<div class="row wire" data-n="${w.n}"><div class="num">${w.n}</div><div class="pic">${d.svg}</div><div class="txt">${bits.join("")}<div class="tick"><span class="box"></span> placed</div></div></div>`;
}

function frameRow(name: string, mm: number, i: number): string {
  const icon = `<svg xmlns="http://www.w3.org/2000/svg" class="frameicon" width="26mm" height="16mm" viewBox="0 0 26 16" role="img" aria-label="${esc(name)}, not to scale"><rect x="${3 + i * 2}" y="${3 + i * 1.5}" width="${20 - i * 4}" height="${10 - i * 3}" rx="${i === 0 ? 2 : 0}" fill="none" stroke="#222" stroke-width="0.5"/></svg>`;
  return `<div class="row frame"><div class="num">F${i + 1}</div><div class="pic">${icon}</div><div class="txt"><div class="cut"><b>${esc(name)}: cut ${f(mm, 1)} mm</b></div><div>Closed loop. Wrap it round the frame mandrel (notch ${i + 1}), butt the two ends and slide it off. Check it against the stamped line.</div><div class="tick"><span class="box"></span> formed</div></div></div>`;
}

const CSS = `
@page{margin:10mm}
*{box-sizing:border-box}
html{-webkit-print-color-adjust:exact;print-color-adjust:exact;background:#fff}
body{font:10pt/1.35 Arial,Helvetica,sans-serif;color:#111;background:#fff;margin:0 auto;width:188mm}
@media screen{body{padding:6mm 0}}
h1{font-size:17pt;margin:0 0 1mm}
h2{font-size:12pt;margin:5mm 0 2mm;break-after:avoid}
p{margin:0 0 2mm}
.head{display:flex;justify-content:space-between;align-items:flex-end;gap:6mm;border-bottom:0.4mm solid #111;padding-bottom:3mm;break-inside:avoid}
.sub{color:#444}
.map{display:block;margin:0 auto}
.lab text{paint-order:stroke;stroke:#fff;stroke-width:0.8;stroke-linejoin:round}
.cap{font-size:9pt;color:#444;break-inside:avoid}
.row{display:grid;grid-template-columns:14mm 56mm 1fr;gap:3mm;padding:2mm 0;border-top:0.25mm solid #bbb;break-inside:avoid;page-break-inside:avoid}
.num{font-size:20pt;font-weight:700;color:#1a3fb0;line-height:1;padding-top:1mm}
.pic{min-height:10mm}
.txt>div{margin:0 0 1mm}
.cut b{font-size:11pt}
.note{color:#7a2a00}
.curves{color:#555;font-size:9pt}
.small-loop{border-left:1mm solid #c0392b;padding-left:2mm}
.tick{margin-top:2mm}
.box{display:inline-block;width:5mm;height:5mm;border:0.4mm solid #111;vertical-align:middle;margin-right:2mm}
.notes{break-inside:avoid;margin-top:6mm}
.ruled{height:8mm;border-bottom:0.25mm solid #888}
.ruled span{font-size:8.5pt;color:#555}
`;

/** The whole page. `name` is user input and is escaped. */
export function buildSheet(name: string, date: string, wires: KitWire[], design: Design, _state: EditState): string {
  const ordered = [...wires].sort((a, b) => a.n - b.n);
  const frames = frameLengths();
  const total = ordered.reduce((t, w) => t + w.length_mm, 0);
  const small = ordered.filter((w) => w.small_loop).length;
  const html: string[] = [];
  html.push(`<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Build sheet - ${esc(name)}</title><style>${CSS}</style></head><body>`);
  html.push(`<div class="head"><div><h1>${esc(name)}: build sheet</h1><div class="sub">${esc(date)} &middot; ${ordered.length} art wire${ordered.length === 1 ? "" : "s"}, ${f(total, 0)} mm, and 3 frame loops</div><p><b>Print at 100 % (no scaling).</b> Check the 50 mm bar with a ruler before you cut anything.</p></div><div>${bar()}</div></div>`);
  html.push(`<h2>Wire map</h2>`);
  html.push(mapSvg(ordered, design));
  html.push(`<p class="cap">The art window enlarged 3 times, as the card looks from the front. The number beside each wire is its name on this sheet, the cut list and the guides. The numbers run in a suggested order, large shapes before the pieces that butt against them, but working section by section is fine. The dot shows which wire a number belongs to. Nothing is numbered on the stamped card: match each wire to the stamped line.</p>`);
  html.push(`<h2>Art wires, in suggested order</h2>`);
  html.push(`<p class="cap">Each wire is drawn alone at true size. The black dot is where to start bending; the blue arrow shows the direction; red ticks mark sharp folds. Form the wire against its drawing and check it against the stamped line on the card, then tick the box once it is on the card. Post sizes, where given, are only a suggestion for what to round a curve on.${small ? ` ${small} small loop${small === 1 ? "" : "s"} marked in red: information only, the shape is still yours to keep.` : ""}</p>`);
  for (const w of ordered) html.push(wireRow(w));
  html.push(`<h2>Frame loops</h2>`);
  html.push(`<p class="cap">Wrap round the frame mandrel, then lay the loop on its stamped line. Icons are not to scale. Lengths are the same as the cut list.</p>`);
  frames.forEach(([n, mm], i) => html.push(frameRow(n, mm, i)));
  html.push(`<div class="notes"><h2>Build notes</h2><p class="cap">Write down what happened: the ink and pressure that worked for the stamp, the glue you used and how long it took to go tacky, and any print problems. This is what the next version of the kit is calibrated from.</p>`);
  for (const t of ["Ink and stamping pressure that worked:", "Glue (brand, amount) and time until tacky:", "Print problems (stamp, tray, mandrels):", "Anything else:"]) html.push(`<div class="ruled"><span>${esc(t)}</span></div>`);
  html.push(`<div class="ruled"></div></div>`);
  html.push(`<p class="cap">Wire: flat, ${CARD.wire} mm thick, 1.0 mm tall, on edge. Stamping and placing wires section by section has been bench-tested by the owner; glue brand and amount, curing and filling have not.</p>`);
  html.push(`</body></html>`);
  return html.join("\n");
}
