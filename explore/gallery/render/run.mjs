// DCT harness: ink mask (or any image, baseline mode) -> PokeCloisonne engine -> stats JSON + preview PNG.
// Usage: npx tsx run.mjs --ink ink.png --size 305x305 --out outdir [--name n] [--max-px 2000] [--level mm]
//        npx tsx run.mjs --image pic.png --size 305x305 --out outdir      (baseline: the app's Otsu ingest, no model)
//        npx tsx run.mjs --manifest ../testset/manifest.json --size 305x305 --out ../baseline   (baseline for all)
import fs from "node:fs";
import path from "node:path";
import { PNG } from "pngjs";
import { chromium } from "playwright";
const REPO = process.env.PC_REPO ?? "/home/user/pokecloisonne_v2/web/src";
const { interpretOutline, strokeWidth } = await import(`${REPO}/engine/outline.ts`);
const { inkFromRGBA } = await import(`${REPO}/engine/ingest.ts`);
const { replay, cellGroups, isWire, chainWires } = await import(`${REPO}/core/graph.ts`);

const args = Object.fromEntries(process.argv.slice(2).reduce((a, v, i, r) => (v.startsWith("--") ? [...a, [v.slice(2), r[i + 1]?.startsWith("--") || r[i + 1] === undefined ? "1" : r[i + 1]]] : a), []));

function readPng(f) { const p = PNG.sync.read(fs.readFileSync(f)); return p; }
/** area-average resize of float channels; src RGBA -> dst RGBA (composited on white) */
function resizeRGBA(p, W, H) {
  const out = new Uint8ClampedArray(W * H * 4), sx = p.width / W, sy = p.height / H;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const x0 = Math.floor(x * sx), x1 = Math.max(x0 + 1, Math.floor((x + 1) * sx)), y0 = Math.floor(y * sy), y1 = Math.max(y0 + 1, Math.floor((y + 1) * sy));
    let r = 0, g = 0, b = 0, n = 0;
    for (let yy = y0; yy < y1; yy++) for (let xx = x0; xx < x1; xx++) {
      const i = (yy * p.width + xx) * 4, a = p.data[i + 3] / 255;
      r += p.data[i] * a + 255 * (1 - a); g += p.data[i + 1] * a + 255 * (1 - a); b += p.data[i + 2] * a + 255 * (1 - a); n++;
    }
    const o = (y * W + x) * 4; out[o] = r / n; out[o + 1] = g / n; out[o + 2] = b / n; out[o + 3] = 255;
  }
  return out;
}
function dims(p, size, maxPx) {
  let [wmm, hmm] = size ? size.split("x").map(Number) : [305, 305];
  if (!hmm) hmm = wmm * p.height / p.width;           // "305" alone: height from aspect
  const mmpp = Math.max(wmm, hmm) / maxPx;
  return { wmm, hmm, W: Math.round(wmm / mmpp), H: Math.round(hmm / mmpp), mmpp };
}
function inkFromInkPng(p, size, maxPx) {
  const d = dims(p, size, maxPx), rgba = resizeRGBA(p, d.W, d.H), data = new Uint8Array(d.W * d.H);
  for (let i = 0; i < data.length; i++) data[i] = (rgba[i * 4] + rgba[i * 4 + 1] + rgba[i * 4 + 2]) / 3 < 150 ? 1 : 0;   // area-averaged: thin lines kept
  return { ink: { data, width: d.W, height: d.H, mm_per_px: d.mmpp }, d, warnings: [] };
}
function inkFromImage(p, size, maxPx) {                  // the app's default ingest: gray -> blur -> Otsu
  const d = dims(p, size, maxPx), rgba = resizeRGBA(p, d.W, d.H);
  const r = inkFromRGBA(rgba, d.W, d.H);
  r.ink.mm_per_px = d.mmpp;
  return { ink: r.ink, d, warnings: r.warnings };
}

function derive(ink, level) {
  const t0 = performance.now();
  const design = interpretOutline(ink, {});             // app default: smoothing (bend-aware) is inside; styled off
  const state = replay(design, level != null ? [{ op: "set_level", level: +level }] : []);
  const groups = cellGroups(design, state), wires = chainWires(design, state);
  const ms = performance.now() - t0;
  const gArea = new Map();
  for (const c of design.cells) gArea.set(groups.get(c.id), (gArea.get(groups.get(c.id)) ?? 0) + c.area_mm2);
  const areas = [...gArea.values()].sort((a, b) => a - b);
  const wireLen = wires.reduce((s, w) => s + w.length_mm, 0);
  return { design, state, groups, wires, stats: {
    ink_px: [ink.width, ink.height], mm_per_px: +ink.mm_per_px.toFixed(4), stroke_px: +strokeWidth(ink).toFixed(2),
    base_cells: design.cells.length, cells: areas.length, wires: wires.length, wire_walls: design.walls.filter((w) => isWire(w, state)).length,
    total_wire_length_mm: +wireLen.toFixed(1), smallest_cell_mm2: areas.length ? +areas[0].toFixed(3) : null,
    median_cell_mm2: areas.length ? +areas[areas.length >> 1].toFixed(2) : null, cells_under_3mm2: areas.filter((a) => a < 3).length,
    default_level_mm: +design.default_level.toFixed(3), level_used_mm: +state.level.toFixed(3), run_ms: Math.round(ms) } };
}

function svgOf(r, d) {
  const { design, state, groups, wires } = r, [W, H] = design.window_mm, s = 1600 / Math.max(W, H);
  const lm = design.label_map;
  // fill: cell colour of group representative, drawn as pixel-run rects from the label map
  const col = new Map(); for (const c of design.cells) if (!col.has(groups.get(c.id))) col.set(groups.get(c.id), state.colors.get(c.id) ?? c.color);
  const cellCol = new Map(design.cells.map((c) => [c.id, col.get(groups.get(c.id))]));
  const rects = [];
  for (let y = 0; y < lm.height; y++) { let x = 0; while (x < lm.width) { const l = lm.labels[y * lm.width + x]; let x2 = x + 1; while (x2 < lm.width && cellCol.get(lm.labels[y * lm.width + x2]) === cellCol.get(l)) x2++; const c = cellCol.get(l); if (c) rects.push(`<rect x="${x}" y="${y}" width="${x2 - x}" height="1.02" fill="${c}"/>`); x = x2; } }
  const wl = design.walls.filter((w) => isWire(w, state)).map((w) => `<polyline points="${w.points.map(([x, y]) => `${(x * s).toFixed(1)},${(y * s).toFixed(1)}`).join(" ")}" />`);
  const k = lm.width / (W * s);
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${(W * s) | 0}" height="${(H * s) | 0}" viewBox="0 0 ${(W * s) | 0} ${(H * s) | 0}"><rect width="100%" height="100%" fill="#fff"/><g transform="scale(${1 / k})">${rects.join("")}</g><g fill="none" stroke="#111" stroke-width="${Math.max(1.5, 0.9 * s)}" stroke-linecap="round" stroke-linejoin="round">${wl.join("")}</g></svg>`;
}

/** Gallery extension: label map (24-bit: id = R + 256 G + 65536 B, 0 = wire/unassigned), wires JSON (mm), cell list. */
function writeGallery(r, name, out) {
  const { design, state, groups, wires } = r, lm = design.label_map;
  const gid = new Map(); let n = 0;
  for (const c of design.cells) { const g = groups.get(c.id); if (!gid.has(g)) gid.set(g, ++n); }
  const cellG = new Map(design.cells.map((c) => [c.id, gid.get(groups.get(c.id))]));
  const png = new PNG({ width: lm.width, height: lm.height });
  for (let i = 0; i < lm.labels.length; i++) { const v = cellG.get(lm.labels[i]) ?? 0; png.data.set([v & 255, (v >> 8) & 255, (v >> 16) & 255, 255], i * 4); }
  fs.writeFileSync(`${out}/${name}_labels.png`, PNG.sync.write(png));
  const acc = new Map();
  for (const c of design.cells) { const g = cellG.get(c.id), a = acc.get(g) ?? { id: g, area_mm2: 0, sx: 0, sy: 0, color: c.color, base_ids: [] };
    a.area_mm2 += c.area_mm2; a.sx += c.centroid[0] * c.area_mm2; a.sy += c.centroid[1] * c.area_mm2; a.base_ids.push(c.id); acc.set(g, a); }
  const cells = [...acc.values()].map((a) => ({ id: a.id, area_mm2: +a.area_mm2.toFixed(3), centroid_mm: [+(a.sx / a.area_mm2).toFixed(2), +(a.sy / a.area_mm2).toFixed(2)], base_ids: a.base_ids }));
  const wallBy = new Map(design.walls.map((w) => [w.id, w]));
  const chains = wires.map((w, i) => {
    let pts = [];
    for (const id of w.walls) { let p = wallBy.get(id).points.map(([x, y]) => [+x.toFixed(3), +y.toFixed(3)]);
      if (pts.length) { const e = pts[pts.length - 1], d0 = Math.hypot(p[0][0] - e[0], p[0][1] - e[1]), d1 = Math.hypot(p[p.length - 1][0] - e[0], p[p.length - 1][1] - e[1]); if (d1 < d0) p = p.reverse(); }
      pts = pts.concat(pts.length ? p.slice(1) : p); }
    return { id: i, length_mm: +w.length_mm.toFixed(2), points_mm: pts };
  });
  const walls = design.walls.filter((w) => isWire(w, state)).map((w) => ({ id: w.id, closed: w.closed, free: w.free, points_mm: w.points.map(([x, y]) => [+x.toFixed(3), +y.toFixed(3)]) }));
  fs.writeFileSync(`${out}/${name}_wires.json`, JSON.stringify({ window_mm: design.window_mm, label_px: [lm.width, lm.height], mm_per_px: lm.mm_per_px, cells, wires: chains, walls }));
}

let browser;
async function job({ name, ink, d, warnings, out, level }) {
  fs.mkdirSync(out, { recursive: true });
  let res;
  try { res = derive(ink, level); } catch (e) { fs.writeFileSync(`${out}/${name}.json`, JSON.stringify({ name, error: String(e.message), warnings }, null, 1)); console.log(name, "ERROR", e.message); return; }
  const svg = svgOf(res, d);
  fs.writeFileSync(`${out}/${name}.svg`, svg);
  writeGallery(res, name, out);
  browser ??= await chromium.launch();
  const pg = await browser.newPage({ viewport: { width: 1600, height: 1600 } });
  await pg.setContent(`<body style="margin:0">${svg}</body>`);
  await (await pg.$("svg")).screenshot({ path: `${out}/${name}_preview.png` });
  await pg.close();
  // ink alongside for reference
  const png = new PNG({ width: ink.width, height: ink.height });
  for (let i = 0; i < ink.data.length; i++) { const v = ink.data[i] ? 0 : 255; png.data.set([v, v, v, 255], i * 4); }
  fs.writeFileSync(`${out}/${name}_ink.png`, PNG.sync.write(png));
  const stats = { name, size_mm: [d.wmm, d.hmm], ...res.stats, ingest_warnings: warnings.map((w) => w.message) };
  fs.writeFileSync(`${out}/${name}.json`, JSON.stringify(stats, null, 1));
  console.log(name, JSON.stringify({ cells: stats.cells, wires: stats.wires, wire_mm: stats.total_wire_length_mm, min_mm2: stats.smallest_cell_mm2, ms: stats.run_ms }));
}

const maxPx = +(args["max-px"] ?? 2000), out = args.out ?? "out";
if (args.manifest) {
  const m = JSON.parse(fs.readFileSync(args.manifest, "utf8")), base = path.dirname(args.manifest);
  for (const e of m.images ?? m) { const r = inkFromImage(readPng(path.join(base, e.file)), args.size, maxPx); await job({ name: e.id, ...r, out, level: args.level }); }
} else if (args.image) {
  const r = inkFromImage(readPng(args.image), args.size, maxPx);
  await job({ name: args.name ?? path.basename(args.image, ".png"), ...r, out, level: args.level });
} else if (args.ink) {
  const r = inkFromInkPng(readPng(args.ink), args.size, maxPx);
  await job({ name: args.name ?? path.basename(args.ink, ".png"), ...r, out, level: args.level });
} else console.log("see header of run.mjs");
await browser?.close();
