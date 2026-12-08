// Label placement for the build sheet. No DOM. Near-linear: an occupancy grid, local (bounding-box)
// distance transforms, and capped candidate searches. The card app's placeLabels took 92 s at 716 wires.
import type { Pt } from "./graph";
import { PT_PER_MM, textWidthMm } from "./pdf";

export const RES = 4;            // grid cells per mm
export const OFF = 20;           // margin round the panel, mm

export type Bounds = [number, number, number, number];   // x0, y0, x1, y1 in panel mm

export class Occupancy {
  readonly nx: number; readonly ny: number;
  readonly wires: Uint8Array;    // wires, outside-of-bounds, labels
  readonly labels: Uint8Array;   // labels and leader lines only
  bounds: Bounds;
  constructor(readonly wMm: number, readonly hMm: number, bounds?: Bounds) {
    this.nx = Math.ceil((wMm + 2 * OFF) * RES); this.ny = Math.ceil((hMm + 2 * OFF) * RES);
    this.wires = new Uint8Array(this.nx * this.ny); this.labels = new Uint8Array(this.nx * this.ny);
    this.bounds = bounds ?? [-8, -8, wMm + 8, hMm + 8];
  }
  gx(x: number) { return Math.round((x + OFF) * RES); }
  gy(y: number) { return Math.round((y + OFF) * RES); }
  /** Stamp a thick polyline into the wire layer. */
  stamp(pts: readonly Pt[], thickMm: number, layers: Uint8Array[] = [this.wires]) {
    const r = Math.max(1, Math.round((thickMm * RES) / 2));
    for (let i = 1; i < pts.length; i++) {
      const a = pts[i - 1], b = pts[i], L = Math.hypot(b[0] - a[0], b[1] - a[1]), steps = Math.max(1, Math.ceil(L * RES));
      for (let s = 0; s <= steps; s++) {
        const cx = this.gx(a[0] + ((b[0] - a[0]) * s) / steps), cy = this.gy(a[1] + ((b[1] - a[1]) * s) / steps);
        for (let dy = -r; dy <= r; dy++) {
          const y = cy + dy; if (y < 0 || y >= this.ny) continue;
          const half = Math.round(Math.sqrt(r * r - dy * dy));
          const x0 = Math.max(0, cx - half), x1 = Math.min(this.nx - 1, cx + half);
          for (const l of layers) l.fill(1, y * this.nx + x0, y * this.nx + x1 + 1);
        }
      }
    }
  }
  private rectPx(cx: number, cy: number, w: number, h: number): [number, number, number, number] {
    return [Math.floor((cx - w / 2 + OFF) * RES), Math.floor((cy - h / 2 + OFF) * RES), Math.ceil((cx + w / 2 + OFF) * RES), Math.ceil((cy + h / 2 + OFF) * RES)];
  }
  inBounds(cx: number, cy: number, w: number, h: number) {
    const b = this.bounds;
    return cx - w / 2 >= b[0] && cx + w / 2 <= b[2] && cy - h / 2 >= b[1] && cy + h / 2 <= b[3];
  }
  /** True if the rectangle is inside the bounds and touches nothing. Early exit on the first hit. */
  rectFree(cx: number, cy: number, w: number, h: number, layer: Uint8Array = this.wires) {
    if (!this.inBounds(cx, cy, w, h)) return false;
    const [x0, y0, x1, y1] = this.rectPx(cx, cy, w, h);
    if (x0 < 0 || y0 < 0 || x1 > this.nx || y1 > this.ny) return false;
    for (let y = y0; y < y1; y++) { const o = y * this.nx; for (let x = x0; x < x1; x++) if (layer[o + x]) return false; }
    return true;
  }
  reserve(cx: number, cy: number, w: number, h: number, pad = 0.3, layers: Uint8Array[] = [this.wires, this.labels]) {
    const [x0, y0, x1, y1] = this.rectPx(cx, cy, w + 2 * pad, h + 2 * pad);
    for (let y = Math.max(0, y0); y < Math.min(this.ny, y1); y++) for (const l of layers) l.fill(1, y * this.nx + Math.max(0, x0), y * this.nx + Math.min(this.nx, x1));
  }
}

/** Size, in panel mm, of a label of `pt` points when the panel is drawn at `scale` (page mm per panel mm). */
export function textBoxMm(txt: string, pt: number, scale: number, bold = true, pad = 0.7): [number, number] {
  return [(textWidthMm(txt, pt, bold) + 2 * pad) / scale, (pt * 0.72 / PT_PER_MM + 2 * pad) / scale];
}

export function resamplePath(p: readonly Pt[], ds: number): Pt[] {
  if (p.length < 2) return p.map((q) => [q[0], q[1]] as Pt);
  const out: Pt[] = [[p[0][0], p[0][1]]];
  let next = ds;
  let run = 0;
  for (let i = 1; i < p.length; i++) {
    const seg = Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]);
    while (next <= run + seg && seg > 0) { const f = (next - run) / seg; out.push([p[i - 1][0] + f * (p[i][0] - p[i - 1][0]), p[i - 1][1] + f * (p[i][1] - p[i - 1][1])]); next += ds; }
    run += seg;
  }
  return out;
}

export interface WireLabel { x: number; y: number; w: number; h: number; anchor: Pt; text: string }

export interface WireLabelOpts {
  /** Wires whose label sits where the wire starts (and says "start"), on the outer side. */
  start?: ReadonlySet<number>;
}

/** One number box per wire, beside the wire, near its middle, clear of every wire and earlier label.
 *  No two boxes overlap: if the first search fails, the search widens, then it ignores other wires (never other labels);
 *  a wire that still finds no room gets `null`. */
/** `scale` is page mm per panel mm; all offsets below are page millimetres, so a zoom page behaves like the main one. */
export function placeWireLabels(paths: readonly (readonly Pt[])[], scale: number, occ: Occupancy, pt = 8.5, thickPageMm = 1.4, opts: WireLabelOpts = {}): (WireLabel | null)[] {
  for (const p of paths) occ.stamp(p, thickPageMm / scale);
  const out: (WireLabel | null)[] = [];
  const b = occ.bounds, EXTRA = [0, 1.5, 3, 5, 7.5, 11, 16, 22, 30, 40].map((e) => e / scale), MAX_TRIES = 6000;
  paths.forEach((p, n) => {
    const atStart = opts.start?.has(n) ?? false, txt = atStart ? `${n + 1} start` : String(n + 1), [w, h] = textBoxMm(txt, pt, scale, true, 0.5);
    const q = resamplePath(p, 3).filter((v) => v[0] >= b[0] && v[0] <= b[2] && v[1] >= b[1] && v[1] <= b[3]);
    if (!q.length) { out.push(null); return; }
    const order = atStart ? q.map((_, i) => i) : q.map((_, i) => i).sort((i, j) => Math.abs(i - q.length / 2) - Math.abs(j - q.length / 2) || i - j);
    const sides = atStart ? [-1, 1] : [1, -1];
    let found: [Pt, Pt] | null = null, tries = 0;
    for (const layer of [occ.wires, occ.labels]) {                    // 2nd pass: may touch a wire, never a label
      search: for (const extra of EXTRA) {
        for (const i of order) {
          const a = q[Math.max(i - 1, 0)], c = q[Math.min(i + 1, q.length - 1)], tx = c[0] - a[0], ty = c[1] - a[1], tn = Math.hypot(tx, ty);
          if (tn < 1e-6) continue;
          const nx = -ty / tn, ny = tx / tn, d = 0.5 * (Math.abs(nx) * w + Math.abs(ny) * h) + 1 / scale + extra;
          for (const s of sides) {
            if (++tries > MAX_TRIES) break search;
            const cx = q[i][0] + s * nx * d, cy = q[i][1] + s * ny * d;
            if (occ.rectFree(cx, cy, w, h, layer)) { found = [[cx, cy], q[i]]; break search; }
          }
        }
      }
      if (found) break;
      tries = 0;
    }
    if (!found) { out.push(null); return; }
    out.push({ x: found[0][0], y: found[0][1], w, h, anchor: found[1], text: txt });
    occ.reserve(found[0][0], found[0][1], w, h, 0.6);
  });
  return out;
}

export interface CellLabel { x: number; y: number; w: number; h: number; leader: Pt | null; text: string }
export interface CellLabelInput {
  mapW: number; mapH: number; mmPerPx: number; labels: Int32Array;     // the design's label map
  groupOf: (baseCell: number) => number | undefined;                   // base cell -> colour cell
  letters: Map<number, string>; areas: Map<number, number>;           // by colour cell
  scale: number; pt?: number;
}
export interface CellLabelResult { labels: Map<number, CellLabel>; inscribed_mm: Map<number, number> }

/** Chamfer (3-4) distance transform of a mask over a w x h window; result in grid cells. */
function chamfer(mask: Uint8Array, w: number, h: number): Float32Array {
  const d = new Float32Array(w * h), BIG = 1e6;
  for (let i = 0; i < d.length; i++) d[i] = mask[i] ? BIG : 0;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const i = y * w + x; if (!d[i]) continue;
    let v = d[i];
    v = Math.min(v, x > 0 ? d[i - 1] + 3 : 3, y > 0 ? d[i - w] + 3 : 3, x > 0 && y > 0 ? d[i - w - 1] + 4 : 4, x < w - 1 && y > 0 ? d[i - w + 1] + 4 : 4);
    d[i] = v;
  }
  for (let y = h - 1; y >= 0; y--) for (let x = w - 1; x >= 0; x--) {
    const i = y * w + x; if (!d[i]) continue;
    let v = d[i];
    v = Math.min(v, x < w - 1 ? d[i + 1] + 3 : 3, y < h - 1 ? d[i + w] + 3 : 3, x < w - 1 && y < h - 1 ? d[i + w + 1] + 4 : 4, x > 0 && y < h - 1 ? d[i + w - 1] + 4 : 4);
    d[i] = v;
  }
  for (let i = 0; i < d.length; i++) d[i] /= 3;
  return d;
}

/** One label per colour cell: inside it where a box fits (the deepest spot), otherwise beside it with a leader. */
export function placeCellLabels(inp: CellLabelInput, occ: Occupancy): CellLabelResult {
  const pt = inp.pt ?? 9, { nx, ny } = occ;
  // group id per grid cell (-1: wire or outside)
  const gid = new Int32Array(nx * ny).fill(-1);
  const bbox = new Map<number, [number, number, number, number]>();
  const wpx = Math.min(nx, Math.ceil((occ.wMm + OFF) * RES));
  for (let y = 0; y < ny; y++) {
    const my = Math.floor(((y / RES - OFF) + 0.5 / RES) / inp.mmPerPx);
    if (my < 0 || my >= inp.mapH) continue;
    for (let x = 0; x < wpx; x++) {
      const mx = Math.floor(((x / RES - OFF) + 0.5 / RES) / inp.mmPerPx);
      if (mx < 0 || mx >= inp.mapW) continue;
      const base = inp.labels[my * inp.mapW + mx];
      if (!base) continue;
      const g = inp.groupOf(base);
      if (g === undefined) continue;
      gid[y * nx + x] = g;
      const bb = bbox.get(g);
      if (!bb) bbox.set(g, [x, y, x, y]); else { if (x < bb[0]) bb[0] = x; if (y < bb[1]) bb[1] = y; if (x > bb[2]) bb[2] = x; if (y > bb[3]) bb[3] = y; }
    }
  }
  const b = occ.bounds, bx0 = Math.floor((b[0] + OFF) * RES), by0 = Math.floor((b[1] + OFF) * RES), bx1 = Math.ceil((b[2] + OFF) * RES), by1 = Math.ceil((b[3] + OFF) * RES);
  const labels = new Map<number, CellLabel>(), inscribed = new Map<number, number>();
  const ids = [...bbox.keys()].filter((g) => inp.letters.has(g)).sort((a, c) => (inp.areas.get(c) ?? 0) - (inp.areas.get(a) ?? 0) || a - c);
  const pending: { g: number; ax: number; ay: number }[] = [];
  const toMm = (gx: number, gy: number): Pt => [gx / RES - OFF, gy / RES - OFF];
  for (const g of ids) {
    const bb = bbox.get(g)!;
    // clip to the bounds; skip cells wholly outside the region
    const x0 = Math.max(bb[0], bx0), y0 = Math.max(bb[1], by0), x1 = Math.min(bb[2], bx1 - 1), y1 = Math.min(bb[3], by1 - 1);
    if (x1 < x0 || y1 < y0) continue;
    const w = x1 - x0 + 3, h = y1 - y0 + 3;          // one cell of margin all round
    const mask = new Uint8Array(w * h);
    let any = false;
    for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) if (gid[y * nx + x] === g) { mask[(y - y0 + 1) * w + (x - x0 + 1)] = 1; any = true; }
    if (!any) continue;
    const dt = chamfer(mask, w, h);
    let best = -1, bi = 0;
    for (let i = 0; i < dt.length; i++) if (dt[i] > best) { best = dt[i]; bi = i; }
    inscribed.set(g, (2 * (best - 0.5)) / RES);
    const [bw, bh] = textBoxMm(inp.letters.get(g)!, pt, inp.scale), rw = Math.ceil(bw * RES) + 1, rh = Math.ceil(bh * RES) + 1;
    const anchor: [number, number] = [x0 - 1 + (bi % w), y0 - 1 + Math.floor(bi / w)];
    // free = in the cell and not under a wire or label; a summed-area table finds boxes that fit
    const sat = new Int32Array((w + 1) * (h + 1));
    for (let y = 0; y < h; y++) {
      let row = 0;
      for (let x = 0; x < w; x++) {
        const gx = x0 - 1 + x, gy = y0 - 1 + y;
        const free = mask[y * w + x] && !occ.wires[gy * nx + gx] ? 0 : 1;      // 1 = blocked
        row += free; sat[(y + 1) * (w + 1) + x + 1] = sat[y * (w + 1) + x + 1] + row;
      }
    }
    let pick = -1, pv = -1;
    for (let y = 0; y + rh <= h; y++) for (let x = 0; x + rw <= w; x++) {
      const blocked = sat[(y + rh) * (w + 1) + x + rw] - sat[y * (w + 1) + x + rw] - sat[(y + rh) * (w + 1) + x] + sat[y * (w + 1) + x];
      if (blocked) continue;
      const c = (y + (rh >> 1)) * w + x + (rw >> 1);
      if (dt[c] > pv) { pv = dt[c]; pick = c; }
    }
    if (pick >= 0) {
      const [cx, cy] = toMm(x0 - 1 + (pick % w) + 0.5, y0 - 1 + Math.floor(pick / w) + 0.5);
      if (occ.inBounds(cx, cy, bw, bh)) {
        labels.set(g, { x: cx, y: cy, w: bw, h: bh, leader: null, text: inp.letters.get(g)! });
        occ.reserve(cx, cy, bw, bh);
        continue;
      }
    }
    pending.push({ g, ax: anchor[0], ay: anchor[1] });
  }
  // cells too small for a box: the box goes beside the cell, a leader runs to its deepest point
  pending.sort((a, c) => (inp.areas.get(a.g) ?? 0) - (inp.areas.get(c.g) ?? 0) || a.g - c.g);
  for (const { g, ax, ay } of pending) {
    const text = inp.letters.get(g)!, [w, h] = textBoxMm(text, pt, inp.scale), [px, py] = toMm(ax + 0.5, ay + 0.5);
    let found: Pt | null = null;
    outer: for (const strict of [true, false]) {
      for (let r = w / 2 + 1.5 / inp.scale; r < 52 / inp.scale; r += 0.9 / inp.scale) {
        for (let k = 0; k < 32; k++) {
          const a = (2 * Math.PI * k) / 32 + 0.4, cx = px + r * Math.cos(a), cy = py + r * Math.sin(a);
          if (!occ.rectFree(cx, cy, w + 1, h + 1)) continue;
          if (strict) {
            const ns = Math.max(2, Math.floor((r * inp.scale) / 0.25));
            let hit = false;
            for (let s = 0; s <= ns && !hit; s++) {
              const qx = cx + ((px - cx) * s) / ns, qy = cy + ((py - cy) * s) / ns;
              if (Math.abs(qx - cx) < w / 2 + 0.5 / inp.scale && Math.abs(qy - cy) < h / 2 + 0.5 / inp.scale) continue;
              const ix = occ.gx(qx), iy = occ.gy(qy);
              if (ix >= 0 && iy >= 0 && ix < nx && iy < ny && occ.labels[iy * nx + ix]) hit = true;
            }
            if (hit) continue;
          }
          found = [cx, cy]; break outer;
        }
      }
    }
    const [fx, fy] = found ?? [px + 5 / inp.scale, py];
    labels.set(g, { x: fx, y: fy, w, h, leader: [px, py], text });
    occ.reserve(fx, fy, w + 1, h + 1);
    occ.stamp([[fx, fy], [px, py]], 0.4 / inp.scale, [occ.wires, occ.labels]);
  }
  return { labels, inscribed_mm: inscribed };
}
