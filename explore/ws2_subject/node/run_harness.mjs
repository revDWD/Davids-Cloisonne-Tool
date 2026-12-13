// WS2-owned harness: ink mask -> PokeCloisonne/DCT engine -> stats JSON + wires JSON + label-map PNG.
// This is a trimmed copy of explore/gallery/render/run.mjs (same repo, not modified) with the
// Playwright/Chromium SVG-preview step removed: the real Phase4 composers (japanese/nouveau
// auto.py) only read back <name>.json and <name>_wires.json/<name>_labels.png, never the preview
// PNG, so the browser dependency is unnecessary for integration. Used only because
// explore/gallery/render has no node_modules of its own in this environment; the engine logic
// below is the same DCT engine import, not a reimplementation.
// Usage: node run_harness.mjs --ink ink.png --size 300x300 --level 1.5 --name plate --out outdir
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { PNG } from "pngjs";
const REPO = process.env.PC_REPO ?? "/home/user/pokecloisonne_v2/web/src";
const u = (rel) => pathToFileURL(path.resolve(REPO, rel)).href;
const { interpretOutline, strokeWidth } = await import(u("engine/outline.ts"));
const { replay, cellGroups, isWire, chainWires } = await import(u("core/graph.ts"));

const args = Object.fromEntries(process.argv.slice(2).reduce((a, v, i, r) => (v.startsWith("--") ? [...a, [v.slice(2), r[i + 1]?.startsWith("--") || r[i + 1] === undefined ? "1" : r[i + 1]]] : a), []));

function readPng(f) { return PNG.sync.read(fs.readFileSync(f)); }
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
  if (!hmm) hmm = wmm * p.height / p.width;
  const mmpp = Math.max(wmm, hmm) / maxPx;
  return { wmm, hmm, W: Math.round(wmm / mmpp), H: Math.round(hmm / mmpp), mmpp };
}
function inkFromInkPng(p, size, maxPx) {
  const d = dims(p, size, maxPx), rgba = resizeRGBA(p, d.W, d.H), data = new Uint8Array(d.W * d.H);
  for (let i = 0; i < data.length; i++) data[i] = (rgba[i * 4] + rgba[i * 4 + 1] + rgba[i * 4 + 2]) / 3 < 150 ? 1 : 0;
  return { ink: { data, width: d.W, height: d.H, mm_per_px: d.mmpp }, d, warnings: [] };
}

function derive(ink, level) {
  const t0 = performance.now();
  const design = interpretOutline(ink, {});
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

async function job({ name, ink, d, warnings, out, level }) {
  fs.mkdirSync(out, { recursive: true });
  let res;
  try { res = derive(ink, level); } catch (e) { fs.writeFileSync(`${out}/${name}.json`, JSON.stringify({ name, error: String(e.message), warnings }, null, 1)); console.log(name, "ERROR", e.message); return; }
  writeGallery(res, name, out);
  const stats = { name, size_mm: [d.wmm, d.hmm], ...res.stats, ingest_warnings: warnings.map((w) => w.message) };
  fs.writeFileSync(`${out}/${name}.json`, JSON.stringify(stats, null, 1));
  console.log(name, JSON.stringify({ cells: stats.cells, wires: stats.wires, wire_mm: stats.total_wire_length_mm, min_mm2: stats.smallest_cell_mm2, ms: stats.run_ms }));
}

const maxPx = +(args["max-px"] ?? 2000), out = args.out ?? "out";
if (args.ink) {
  const r = inkFromInkPng(readPng(args.ink), args.size, maxPx);
  await job({ name: args.name ?? "plate", ...r, out, level: args.level });
} else console.log("usage: node run_harness.mjs --ink ink.png --size WxH --level mm --name n --out dir");

