import { boxAspect, defaultBox, dragBox, moveBox, placement, type Box } from "./core/crop";
import { strToU8, zipSync } from "fflate";
import { dctKit } from "./core/kitfiles";
import { cellAt, cellGroups, groupInfo, History, isWire, levelStops, midpoint, styledOf, wallAt, type Design, type EditState, type Op, type Pt } from "./core/graph";
import { review, type Review } from "./core/review";
import { derive, deserialize, isCached, PROJECT_FORMAT, serialize, type Project } from "./core/session";
import { analyseAsync, deriveAsync } from "./core/deriver";
import { DEFAULT_PIECE, workPx } from "./core/piece";
import { demoInk } from "./demo";
import { type Gap } from "./engine/gaps";
import { inkFromRGBA, quality, type Warning } from "./engine/ingest";
import { simplify } from "./engine/arcs";

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const SVG = "http://www.w3.org/2000/svg";
const PIECE = DEFAULT_PIECE;
const WORK = workPx(PIECE);                                     // 3000 x 3000 px: 10 px per mm over the 300 mm panel
const ASPECT = PIECE.panel_mm[0] / PIECE.panel_mm[1];
const AUTOSAVE = "dct:project/0.1";
type View = "pattern" | "wires" | "panel" | "original";
type Tool = "tap" | "draw" | "merge" | "paint" | "hand";

let project: Project | null = null;
let ingestWarnings: Warning[] = [];
let originalCrop: HTMLCanvasElement | null = null;              // the selection as uploaded; not saved
let view: View = "pattern", tool: Tool = "tap", reviewing = false;
let stops: number[] = [];
let mergeFirst: Pt | null = null;
let builtFor: Design | null = null, gaps: Gap[] = [];
let saveTimer = 0;
const history = new History();
const status = (t: string) => { $("status").textContent = t; };
const el = <K extends keyof SVGElementTagNameMap>(tag: K, attrs: Record<string, string | number>) => {
  const e = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, String(v));
  return e;
};

// ---- step 1 and 2: choose a picture, mark the illustration ---------------------------
// the chosen picture as a canvas of known size (an SVG has no reliable pixel size of its own)
let picture: HTMLCanvasElement | null = null, vector = false;
let box: Box = [0, 0, 1, 1];                                   // fractions of the picture

const aspect = () => ($<HTMLInputElement>("lockshape").checked ? ASPECT : null);
function resetBox() { box = defaultBox(picture!.width, picture!.height, aspect()); }

function drawCrop() {
  const c = $<HTMLCanvasElement>("cropcanvas"), g = c.getContext("2d")!, pic = picture!;
  g.drawImage(pic, 0, 0, c.width, c.height);
  const [x0, y0, x1, y1] = box.map((v, i) => v * (i % 2 ? c.height : c.width));
  g.fillStyle = "rgba(0,0,0,.45)";
  g.beginPath(); g.rect(0, 0, c.width, c.height); g.rect(x0, y0, x1 - x0, y1 - y0); g.fill("evenodd");
  g.strokeStyle = "#e3b341"; g.lineWidth = Math.max(2, c.width / 300); g.strokeRect(x0, y0, x1 - x0, y1 - y0);
  const grip = Math.max(14, c.width / 45);                        // move handle
  g.fillStyle = "rgba(227,179,65,.9)"; g.beginPath(); g.arc((x0 + x1) / 2, (y0 + y1) / 2, grip, 0, 7); g.fill();
  g.strokeStyle = "#22201c"; g.lineWidth = Math.max(2, grip / 6); g.beginPath();
  g.moveTo((x0 + x1) / 2 - grip * 0.55, (y0 + y1) / 2); g.lineTo((x0 + x1) / 2 + grip * 0.55, (y0 + y1) / 2);
  g.moveTo((x0 + x1) / 2, (y0 + y1) / 2 - grip * 0.55); g.lineTo((x0 + x1) / 2, (y0 + y1) / 2 + grip * 0.55); g.stroke();
  // the copper sheet and the panel, with the selection placed exactly as the pattern will be
  const pv = $<HTMLCanvasElement>("croppreview"), pg = pv.getContext("2d")!, [sw, sh] = PIECE.sheet_mm, [pw, ph] = PIECE.panel_mm, k = pv.width / sw;
  const ox = ((sw - pw) / 2) * k, oy = ((sh - ph) / 2) * k;
  pv.height = Math.round(k * sh);
  pg.clearRect(0, 0, pv.width, pv.height);
  pg.fillStyle = "#b9763a"; pg.fillRect(0, 0, pv.width, pv.height);
  pg.fillStyle = "#fff"; pg.fillRect(ox, oy, pw * k, ph * k);
  const pl = placement(box, pic.width, pic.height, pw * k, ph * k);
  pg.drawImage(pic, pl.sx, pl.sy, pl.sw, pl.sh, ox + pl.dx, oy + pl.dy, pl.dw, pl.dh);
  pg.strokeStyle = "#8a6508"; pg.lineWidth = 1.5;
  pg.strokeRect(ox, oy, pw * k, ph * k);
  const q = quality((box[2] - box[0]) * pic.width, vector);
  const out = $("quality"), shape = boxAspect(box, pic.width, pic.height);
  const fit = Math.abs(shape / ASPECT - 1) < 0.01 ? "" : shape > ASPECT ? " Wider than the panel: blank strips above and below." : " Taller than the panel: blank strips left and right.";
  out.textContent = q.message + fit; out.className = q.level === "ok" ? "ok" : "bad";
  $<HTMLButtonElement>("analyse").disabled = q.level === "block";
}

async function chooseFile(file: File) {
  const img = new Image();
  img.src = URL.createObjectURL(file);
  try { await img.decode(); } catch { status("That file is not a picture this browser can read."); return; }
  vector = file.type === "image/svg+xml" || /\.svg$/i.test(file.name);
  let nw = img.naturalWidth, nh = img.naturalHeight;
  if (vector) {                                                  // an SVG's true shape is its viewBox, not what the browser guesses
    const vb = /viewBox\s*=\s*["']\s*[-\d.eE]+[\s,]+[-\d.eE]+[\s,]+([\d.eE]+)[\s,]+([\d.eE]+)/.exec(await file.text());
    if (vb && +vb[1] > 0 && +vb[2] > 0) { nh = (nw || 1000) * (+vb[2] / +vb[1]); nw = nw || 1000; }
  }
  if (!nw || !nh) { status("That picture has no size this browser can work out. Export it as a PNG and try again."); return; }
  const k = vector ? 2400 / nw : Math.min(1, 6000 / Math.max(nw, nh));
  picture = document.createElement("canvas");
  picture.width = Math.round(nw * k); picture.height = Math.round(nh * k);
  const pg = picture.getContext("2d")!;
  pg.fillStyle = "#fff"; pg.fillRect(0, 0, picture.width, picture.height);
  pg.drawImage(img, 0, 0, picture.width, picture.height);
  URL.revokeObjectURL(img.src);
  const c = $<HTMLCanvasElement>("cropcanvas"), s = Math.min(1, 1200 / picture.width);
  c.width = Math.round(picture.width * s); c.height = Math.round(picture.height * s);
  resetBox();
  $("editor").hidden = true; $("crop").hidden = false;
  status("");
  drawCrop();
  pendingName = file.name.replace(/\.[^.]+$/, "").replace(/[^\w .-]+/g, "_").slice(0, 60) || "project";
}
let pendingName = "project";

{
  const c = $<HTMLCanvasElement>("cropcanvas");
  let start: Pt | null = null, moving: { from: Pt; box: Box } | null = null;
  const at = (e: PointerEvent): Pt => {
    const r = c.getBoundingClientRect();
    return [Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)), Math.min(1, Math.max(0, (e.clientY - r.top) / r.height))];
  };
  const end = () => { start = null; moving = null; };
  c.addEventListener("pointerdown", (e) => {
    const p = at(e);
    // the round grip in the middle of the box moves it; anywhere else starts a new box
    const r = c.getBoundingClientRect(), gx = ((box[0] + box[2]) / 2 - p[0]) * r.width, gy = ((box[1] + box[3]) / 2 - p[1]) * r.height;
    if (Math.hypot(gx, gy) < 26) moving = { from: p, box };
    else start = p;
    c.setPointerCapture(e.pointerId);
  });
  c.addEventListener("pointermove", (e) => {
    if (!picture || (!start && !moving)) return;
    const p = at(e);
    box = moving ? moveBox(moving.box, p[0] - moving.from[0], p[1] - moving.from[1]) : dragBox(start!, p, picture.width, picture.height, aspect());
    drawCrop();
  });
  c.addEventListener("pointercancel", end);
  c.addEventListener("lostpointercapture", end);
  c.addEventListener("pointerup", () => {
    const drew = !!start;
    end();
    if (drew && (box[2] - box[0] < 0.03 || box[3] - box[1] < 0.03)) { resetBox(); drawCrop(); }     // a stray tap
  });
  $("lockshape").addEventListener("change", () => { resetBox(); drawCrop(); });
}

async function makePattern() {
  if (!picture) return;
  working("Reading the outline…"); await paintFrame();
  try {
    const c = document.createElement("canvas");
    [c.width, c.height] = WORK;
    const g = c.getContext("2d", { willReadFrequently: true })!;
    g.fillStyle = "#fff"; g.fillRect(0, 0, c.width, c.height);
    g.imageSmoothingQuality = "high";
    const pl = placement(box, picture.width, picture.height, c.width, c.height);     // one scale for both axes
    g.drawImage(picture, pl.sx, pl.sy, pl.sw, pl.sh, pl.dx, pl.dy, pl.dw, pl.dh);
    const { ink, warnings } = inkFromRGBA(g.getImageData(0, 0, c.width, c.height).data, c.width, c.height, PIECE);
    const q = quality((box[2] - box[0]) * picture.width, vector);
    ingestWarnings = q.level === "warn" ? [{ code: "low_resolution", message: q.message }, ...warnings] : warnings;
    originalCrop = c;
    await open({ format: PROJECT_FORMAT, name: pendingName, ink, ops: [] });
  } finally { if (!busy) working(null); }
}

async function open(p: Project) {
  working("Making the pattern…"); await paintFrame();
  try {
    await deriveAsync(p.ink, p.ops);                               // fails early on an empty drawing
  } catch (e) { working(null); status(`Could not make a pattern: ${(e as Error).message}.`); return; }
  working(null);
  project = p;
  history.reset(p.ops);
  mergeFirst = null; builtFor = null; lastReview = null; fitZoom();
  $("crop").hidden = true; $("editor").hidden = false;
  status("");
  render();
}

// ---- the editor ----------------------------------------------------------------------
const cssColor = (() => {
  const g = document.createElement("canvas").getContext("2d", { willReadFrequently: true })!, memo = new Map<string, number[]>();
  return (c: string): number[] => {
    let v = memo.get(c);
    if (!v) { g.clearRect(0, 0, 1, 1); g.fillStyle = "#000"; g.fillStyle = c; g.fillRect(0, 0, 1, 1); v = [...g.getImageData(0, 0, 1, 1).data.slice(0, 3)]; memo.set(c, v); }
    return v;
  };
})();

function autosave() {
  clearTimeout(saveTimer);
  if (!project) return;
  try { localStorage.setItem(AUTOSAVE, serialize(project)); }
  catch { status("Autosave is not available in this browser right now; use Save project."); }
}
window.addEventListener("pagehide", autosave);                  // do not lose the last half second of work

function push(o: Op) { history.push(o); void refresh(); }

// ---- background work -------------------------------------------------------------------
// derive (the interpreter) and the review run in a worker. The page shows what it has, says it
// is working, and renders again when the new design arrives. `render` itself never interprets:
// it is only called when derive() would be answered from the cache.
let busy = false, running = false;
function working(text: string | null) {
  const b = $("working");
  b.hidden = text === null;
  if (text) b.querySelector("span")!.textContent = text;
  document.body.classList.toggle("busy", text !== null);
}
const paintFrame = () => new Promise<void>((ok) => requestAnimationFrame(() => setTimeout(ok, 0)));

/** Bring the screen up to date with project + history: wait for the worker if the strokes changed, then render. */
async function refresh() {
  if (!project) return;
  if (running) { if (isCached(project.ink, history.ops)) render(); return; }   // the loop below picks up anything newer
  running = true;
  try {
    while (project && !isCached(project.ink, history.ops)) {
      busy = true; working("Updating the pattern…");
      try { await deriveAsync(project.ink, history.ops); }
      catch (e) {
        status(`That edit could not be applied: ${(e as Error).message}.`);
        if (history.canUndo) history.undo(); else break;
      }
    }
  } finally { running = false; busy = false; working(null); }
  render();
}

let lastReview: Review | null = null, reviewSeq = 0, reviewTimer = 0, reviewStale = true;
/** The review and gap suggestions are computed in the worker a moment after the last change. */
function scheduleAnalysis() {
  if (!project) return;
  reviewStale = true;
  clearTimeout(reviewTimer);
  reviewTimer = window.setTimeout(async () => {
    const my = ++reviewSeq, p = project, ops = history.ops.slice();
    if (!p) return;
    let r: Awaited<ReturnType<typeof analyseAsync>>;
    try { r = await analyseAsync(p.ink, ops); } catch { return; }
    if (my !== reviewSeq || project !== p || !builtFor) return;
    if (!isCached(p.ink, history.ops)) return;                  // edited again meanwhile: render() will ask again
    lastReview = r.review; reviewStale = false; gaps = r.gaps;
    const { design, state } = derive(p.ink, history.ops);
    if (design !== builtFor) return;
    paintWalls(design, state); paintMarks(); paintPanel(design, state);
  }, 150);
}

function mmOf(e: PointerEvent | MouseEvent): Pt {
  const r = $("walls").getBoundingClientRect(), d = builtFor!;       // the bounding box includes the zoom
  return [((e.clientX - r.left) / r.width) * d.window_mm[0], ((e.clientY - r.top) / r.height) * d.window_mm[1]];
}

function toggleWall(id: string) {
  if (busy || spaceDown) return;
  const { design, state } = derive(project!.ink, history.ops);
  const w = design.walls.find((x) => x.id === id)!;
  const at = midpoint(w.points), want = !isWire(w, state);
  if (wallAt(design, at)?.id !== id) { status("That line is too close to another to pick. Zoom in and tap it again."); return; }
  push(state.overrides.has(id) && want === w.level > state.level ? { op: "reset_wall", at } : { op: "set_wall", at, wire: want });
}

function buildWalls(design: Design) {
  const svg = $("walls") as unknown as SVGSVGElement;
  svg.setAttribute("viewBox", `0 0 ${design.window_mm[0]} ${design.window_mm[1]}`);
  svg.setAttribute("preserveAspectRatio", "none");
  const g = el("g", { id: "wallg" });
  // one pair of lines per wall; clicks are handled once on the group (see the wiring section)
  for (const w of design.walls) {
    const pts = w.points.map((p) => p[0].toFixed(2) + "," + p[1].toFixed(2)).join(" ");
    const hit = el("polyline", { points: pts, class: "hit", tabindex: 0, role: "button" });
    hit.dataset.wall = w.id;
    const line = el("polyline", { points: pts, class: "wall" });
    line.dataset.wall = w.id;
    g.append(hit, line);
  }
  svg.replaceChildren(g, el("g", { id: "gapg" }), el("g", { id: "markg" }), el("polyline", { id: "draft", class: "draft", points: "" }));
  builtFor = design;
  gaps = [];                                                      // suggestions arrive from the worker with the review
  stops = levelStops(design);
  $<HTMLInputElement>("detail").max = String(stops.length - 1);
}

const SYMBOL: Record<string, string> = { small_cell: "S", narrow_cell: "N", short_wire: "T", dangling: "?", free_wire: "F", tight_bend: "B", crossing: "X", small_loop: "L" };
const WIRE_MM = 0.28;                                             // wire thickness, measured on the card app's wire; assumed for the panel

const colouredCells = document.createElement("canvas");       // only used while the main canvas shows wires or the original
let cellImage: ImageData | null = null;                       // reused: 36 MB at 300 mm

/** The pattern inside its frame on the copper sheet: drawn straight onto a canvas, no image encoding. */
function drawPanel(pv: HTMLCanvasElement, design: Design, state: EditState, cells: HTMLCanvasElement) {
  const [sw, sh] = PIECE.sheet_mm, [pw, ph] = PIECE.panel_mm, k = pv.width / sw;
  pv.height = Math.round(k * sh);
  const g = pv.getContext("2d")!, ox = ((sw - pw) / 2) * k, oy = ((sh - ph) / 2) * k;
  const grad = g.createLinearGradient(0, 0, pv.width, pv.height);
  grad.addColorStop(0, "#c98a4f"); grad.addColorStop(0.5, "#b9763a"); grad.addColorStop(1, "#a9672f");
  g.fillStyle = grad; g.fillRect(0, 0, pv.width, pv.height);
  g.fillStyle = "#fff"; g.fillRect(ox, oy, pw * k, ph * k);
  g.imageSmoothingQuality = "high";
  g.drawImage(cells, ox, oy, pw * k, ph * k);
  g.strokeStyle = "#8a6508"; g.lineJoin = "round"; g.lineCap = "round";
  g.lineWidth = Math.max(1.2, WIRE_MM * k);
  g.strokeRect(ox, oy, pw * k, ph * k);                           // the frame wire round the panel
  const sx = (pw / design.window_mm[0]) * k, sy = (ph / design.window_mm[1]) * k;
  g.beginPath();
  for (const w of design.walls) {
    if (!isWire(w, state)) continue;
    w.points.forEach((p, i) => (i ? g.lineTo(ox + p[0] * sx, oy + p[1] * sy) : g.moveTo(ox + p[0] * sx, oy + p[1] * sy)));
  }
  g.stroke();
}

let panelCells: HTMLCanvasElement = $<HTMLCanvasElement>("fill");
function paintPanel(design: Design, state: EditState) {
  drawPanel($<HTMLCanvasElement>("panelpreview"), design, state, panelCells);
  if (view === "panel") drawPanel($<HTMLCanvasElement>("panelview"), design, state, panelCells);
}

/** Wire / removed / flagged classes on every line. */
function paintWalls(design: Design, state: EditState) {
  const svg = $("walls"), byId = new Map(design.walls.map((w) => [w.id, w])), rv = lastReview;
  for (const e of $("wallg").children as HTMLCollectionOf<SVGElement>) {
    const id = e.dataset.wall!, w = byId.get(id)!, wire = isWire(w, state);
    if (e.classList.contains("hit")) {
      e.classList.toggle("g", !wire);
      e.setAttribute("aria-label", `${w.free ? "free line" : "line"} ${id}: ${wire ? "wire, press to remove" : "removed, press to make it a wire"}`);
    } else e.setAttribute("class", `wall ${wire ? "wire" : "ghost"}${w.free ? " free" : ""}${state.overrides.has(id) ? " pinned" : ""}${wire && rv?.flagged.has(id) ? " flag" : ""}`);
  }
  svg.setAttribute("class", `tool-${tool}${reviewing ? " review" : ""}${$<HTMLInputElement>("ghosts").checked ? "" : " noghosts"}`);
}

/** Gap suggestions, review marks, the list of items and the numbers. */
function paintMarks() {
  const rv = lastReview;
  const gg = $("gapg");
  gg.replaceChildren();
  gaps.forEach((gp) => {
    const line = el("line", { x1: gp.from[0], y1: gp.from[1], x2: gp.to[0], y2: gp.to[1], class: "gap" });
    const dot = el("circle", { cx: (gp.from[0] + gp.to[0]) / 2, cy: (gp.from[1] + gp.to[1]) / 2, r: 0.7, class: "gapdot", tabindex: 0, role: "button" });
    dot.setAttribute("aria-label", `gap of ${gp.length_mm.toFixed(1)} mm, press to close it`);
    const close = () => { if (!busy) push({ op: "add_stroke", points: [gp.from, gp.to] }); };
    for (const x of [line, dot]) x.addEventListener("click", close);
    dot.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); close(); } });
    const t = el("title", {}); t.textContent = `Gap of ${gp.length_mm.toFixed(1)} mm: click to close it`;
    dot.append(t);
    gg.append(line, dot);
  });
  $("gapbox").hidden = gaps.length === 0 || tool !== "draw";
  $("gapcount").textContent = `${gaps.length} gap${gaps.length === 1 ? "" : "s"} found (green)`;

  const mg = $("markg"), list: HTMLElement[] = [];
  mg.replaceChildren();
  if (mergeFirst) mg.append(el("circle", { cx: mergeFirst[0], cy: mergeFirst[1], r: 0.9, class: "mark pick" }));
  for (const is of rv?.issues ?? []) {
    const li = Object.assign(document.createElement("li"), { textContent: is.message });
    if (is.kind === "free_wire" || is.kind === "small_loop") li.className = "info";
    if (is.kind !== "short_wire" && is.kind !== "dangling") {
      const c = el("circle", { cx: is.at[0], cy: is.at[1], r: 0.8, class: "mark" });
      const t = el("title", {}); t.textContent = is.message;
      c.append(t);
      const tx = el("text", { x: is.at[0], y: is.at[1], class: "marktext" }); tx.textContent = SYMBOL[is.kind];
      mg.append(c, tx);
    }
    li.addEventListener("click", () => { zoomTo(is.at, 6); mg.append(el("circle", { cx: is.at[0], cy: is.at[1], r: 2.2, class: "mark pick", opacity: 0.5 })); });
    list.push(li);
  }
  const grouped = list.length > 12 ? [...list.slice(0, 12), Object.assign(document.createElement("li"), { className: "info", textContent: `and ${list.length - 12} more (all are in the build package's report)` })] : list;
  $("issues").replaceChildren(...grouped);
  const todo = rv ? rv.issues.filter((i) => i.kind !== "free_wire" && i.kind !== "small_loop").length : 0;
  $("reviewbtn").textContent = `Review the pattern${rv && !reviewStale ? (todo ? ` (${todo} to check)` : " (nothing flagged)") : ""}`;
  $("reviewbtn").setAttribute("aria-pressed", String(reviewing));
  $("reviewpanel").hidden = !reviewing;
  const pins = history.ops.filter((o) => o.op !== "set_level" && o.op !== "set_style").length;
  $("stats").classList.toggle("stale", reviewStale);
  $("stats").innerHTML = rv
    ? `<dt>Wires</dt><dd>${rv.wires}</dd><dt>Wire length</dt><dd>${(rv.wire_mm / 1000).toFixed(2)} m</dd>` +
      `<dt>Cells to fill</dt><dd>${rv.cells}</dd><dt>Sharp folds</dt><dd>${rv.corners}</dd><dt>Free wires</dt><dd>${rv.free}</dd><dt>Your edits</dt><dd>${pins}</dd>`
    : `<dt>Your edits</dt><dd>${pins}</dd>`;
}

/** Recolour the label map by colour cell, into a reused image. */
function paintCells(g: CanvasRenderingContext2D, design: Design, groups: Map<number, number>, info: ReturnType<typeof groupInfo>, coloured: boolean) {
  const { width, height, labels } = design.label_map;
  if (!cellImage || cellImage.width !== width || cellImage.height !== height) cellImage = new ImageData(width, height);
  const lut = new Uint32Array(design.cells.length + 1).fill(0xfffafafa);
  if (coloured) for (const c of design.cells) { const [r, gr, b] = cssColor(info.get(groups.get(c.id)!)!.color); lut[c.id] = (255 << 24) | (b << 16) | (gr << 8) | r; }
  const out = new Uint32Array(cellImage.data.buffer);
  for (let i = 0; i < labels.length; i++) out[i] = lut[labels[i]];
  g.putImageData(cellImage, 0, 0);
}

function render() {
  if (!project) return;
  const { design, state } = derive(project.ink, history.ops);
  const fresh = builtFor !== design;
  if (fresh) { buildWalls(design); lastReview = null; reviewStale = true; }
  const groups = cellGroups(design, state), info = groupInfo(design, groups, state);
  const { width, height } = design.label_map;

  // fills
  const canvas = $<HTMLCanvasElement>("fill");
  if (canvas.width !== width || canvas.height !== height) { canvas.width = width; canvas.height = height; }
  const ctx = canvas.getContext("2d")!;
  if (view === "original" && originalCrop) ctx.drawImage(originalCrop, 0, 0, width, height);
  else paintCells(ctx, design, groups, info, view !== "wires" && view !== "original");
  panelCells = canvas;
  if (view === "wires" || view === "original") {
    // the panel preview always shows the colours, whichever view the main canvas is in
    colouredCells.width = width; colouredCells.height = height;
    paintCells(colouredCells.getContext("2d")!, design, groups, info, true);
    panelCells = colouredCells;
  }
  paintWalls(design, state);
  paintMarks();
  paintPanel(design, state);
  $("detailnote").textContent = state.level > 0 ? `Cells smaller than ${(state.level * state.level).toFixed(1)} mm² are merged into their neighbour.` : "Every drawn line is a wire.";
  const warn = [...ingestWarnings.map((w) => w.message), ...(state.unresolved ? [`${state.unresolved} earlier edit(s) no longer match a line and were skipped`] : [])];
  $("warnings").replaceChildren(...warn.map((t) => Object.assign(document.createElement("li"), { textContent: t })));

  // whole-panel view
  const isPanel = view === "panel";
  $("panelview").toggleAttribute("hidden", !isPanel); $("zoomer").toggleAttribute("hidden", isPanel);
  $("stage").classList.toggle("panelmode", isPanel);
  $("zoombar").classList.toggle("off", isPanel);

  const idx = stops.findIndex((v) => v >= state.level - 1e-9);
  $<HTMLInputElement>("detail").value = String(stops.length - 1 - (idx < 0 ? stops.length - 1 : idx));
  $<HTMLInputElement>("style").checked = styledOf(history.ops);
  $("hint").textContent = isPanel ? `The panel as it will look: ${PIECE.panel_mm[0]} × ${PIECE.panel_mm[1]} mm inside its frame wire, on the ${PIECE.sheet_mm[0]} × ${PIECE.sheet_mm[1]} mm copper sheet. Wire drawn at ${WIRE_MM} mm (assumed).`
    : tool === "hand" ? "Drag to move the pattern. The wheel or two fingers zoom; holding the space bar also moves it."
    : tool === "tap" ? "Tap a solid line to remove that wire. Tap a dashed line to bring it back. Wheel or pinch to zoom, space bar and drag to move."
    : tool === "draw" ? "Drag to draw a wire. End it on another line to close a gap or split a cell."
    : tool === "merge" ? (mergeFirst ? "Now tap the neighbouring cell to join." : "Tap a cell, then a neighbouring cell, to remove the wires between them.")
    : "Tap a cell to colour it with the chosen colour.";
  $<HTMLButtonElement>("undo").disabled = !history.canUndo;
  $<HTMLButtonElement>("redo").disabled = !history.canRedo;
  $("panelprevbtn").setAttribute("aria-pressed", String(isPanel));
  for (const b of document.querySelectorAll<HTMLButtonElement>("[data-view]")) b.setAttribute("aria-pressed", String(b.dataset.view === view));
  for (const b of document.querySelectorAll<HTMLButtonElement>("[data-tool]")) b.setAttribute("aria-pressed", String(b.dataset.tool === tool));
  $("stage").dataset.tool = tool;
  applyZoom();
  project.ops = history.ops;
  clearTimeout(saveTimer);
  saveTimer = window.setTimeout(autosave, 600);
  scheduleAnalysis();
}

// ---- zoom and pan ----------------------------------------------------------------------
// The picture and the lines sit in #zoomer, which is scaled and moved with a CSS transform;
// the lines are vector, so they stay sharp, and their widths follow --u (millimetres per screen
// pixel) so a wire is never thinner than a pixel and a tap target is always about 12 px wide.
const zoom = { k: 1, x: 0, y: 0 }, ZOOM_MAX = 24;
let spaceDown = false;
function applyZoom() {
  const st = $("stage"), W = st.clientWidth, H = st.clientHeight;
  if (!W) return;
  zoom.k = Math.min(ZOOM_MAX, Math.max(1, zoom.k));
  zoom.x = Math.min(0, Math.max(W * (1 - zoom.k), zoom.x));
  zoom.y = Math.min(0, Math.max(H * (1 - zoom.k), zoom.y));
  $("zoomer").style.transform = `translate(${zoom.x}px, ${zoom.y}px) scale(${zoom.k})`;
  $("walls").style.setProperty("--u", String(PIECE.panel_mm[0] / (W * zoom.k)));
  $("zoomlbl").textContent = `${Math.round(zoom.k * 100)} %`;
  $("stage").classList.toggle("zoomed", zoom.k > 1.001); $("stage").classList.toggle("deep", zoom.k >= 4);
}
/** Zoom by `f` keeping the stage point (px, py), in CSS pixels from the stage's top left, fixed. */
function zoomAt(px: number, py: number, f: number) {
  const k = Math.min(ZOOM_MAX, Math.max(1, zoom.k * f)), r = k / zoom.k;
  zoom.x = px - (px - zoom.x) * r; zoom.y = py - (py - zoom.y) * r; zoom.k = k;
  applyZoom();
}
/** Bring a place (millimetres) to the middle of the stage at zoom `k` or more. */
function zoomTo(at: Pt, k: number) {
  const st = $("stage"), W = st.clientWidth, H = st.clientHeight, kk = Math.max(zoom.k, k);
  zoom.k = kk;
  zoom.x = W / 2 - (at[0] / PIECE.panel_mm[0]) * W * kk; zoom.y = H / 2 - (at[1] / PIECE.panel_mm[1]) * H * kk;
  if (view === "panel") { view = "pattern"; render(); } else applyZoom();
}
const fitZoom = () => { zoom.k = 1; zoom.x = zoom.y = 0; applyZoom(); };
let cancelDraft = () => {};

{
  const st = $("stage"), pts = new Map<number, Pt>();
  let pan: { x: number; y: number; zx: number; zy: number } | null = null;
  let pinch: { d: number; cx: number; cy: number } | null = null;
  const local = (cx: number, cy: number): Pt => { const r = st.getBoundingClientRect(); return [cx - r.left - st.clientLeft, cy - r.top - st.clientTop]; };
  const two = () => { const [a, b] = [...pts.values()]; return { d: Math.hypot(a[0] - b[0], a[1] - b[1]) || 1, cx: (a[0] + b[0]) / 2, cy: (a[1] + b[1]) / 2 }; };
  st.addEventListener("wheel", (e) => {
    if ($("panelview").hidden === false) return;
    e.preventDefault();
    const dy = e.deltaMode === 1 ? e.deltaY * 16 : e.deltaY, [px, py] = local(e.clientX, e.clientY);
    zoomAt(px, py, Math.exp(-dy * (e.ctrlKey ? 0.01 : 0.0018)));
  }, { passive: false });
  st.addEventListener("pointerdown", (e) => {
    if (view === "panel") return;
    pts.set(e.pointerId, [e.clientX, e.clientY]);
    if (pts.size === 2) { cancelDraft(); pan = null; pinch = two(); e.stopPropagation(); return; }
    if (tool === "hand" || spaceDown || e.button === 1) {
      pan = { x: e.clientX, y: e.clientY, zx: zoom.x, zy: zoom.y };
      st.setPointerCapture(e.pointerId); st.classList.add("panning");
      e.stopPropagation(); e.preventDefault();
    }
  }, true);
  st.addEventListener("pointermove", (e) => {
    if (!pts.has(e.pointerId)) return;
    pts.set(e.pointerId, [e.clientX, e.clientY]);
    if (pinch && pts.size >= 2) {
      const n = two(), [px, py] = local(n.cx, n.cy), [ox, oy] = local(pinch.cx, pinch.cy);
      zoom.x += px - ox; zoom.y += py - oy;                   // the pinch centre moved: pan
      zoomAt(px, py, n.d / pinch.d);
      pinch = n; e.stopPropagation();
    } else if (pan) {
      zoom.x = pan.zx + (e.clientX - pan.x); zoom.y = pan.zy + (e.clientY - pan.y);
      applyZoom(); e.stopPropagation();
    }
  }, true);
  const up = (e: PointerEvent) => {
    pts.delete(e.pointerId);
    if (pts.size < 2) pinch = null;
    if (pan) { pan = null; st.classList.remove("panning"); }
  };
  st.addEventListener("pointerup", up, true);
  st.addEventListener("pointercancel", up, true);
  $("zoomin").addEventListener("click", () => zoomAt(st.clientWidth / 2, st.clientHeight / 2, 1.6));
  $("zoomout").addEventListener("click", () => zoomAt(st.clientWidth / 2, st.clientHeight / 2, 1 / 1.6));
  $("zoomfit").addEventListener("click", fitZoom);
  new ResizeObserver(applyZoom).observe(st);
  const typing = (t: EventTarget | null) => t instanceof HTMLElement && (/^(INPUT|TEXTAREA|SELECT|BUTTON)$/.test(t.tagName) || t.classList.contains("hit") || t.classList.contains("gapdot"));
  document.addEventListener("keydown", (e) => {
    if (e.code !== "Space" || typing(e.target) || $("editor").hidden) return;
    e.preventDefault(); spaceDown = true; st.classList.add("spacehand");
  });
  const release = () => { spaceDown = false; st.classList.remove("spacehand"); };
  document.addEventListener("keyup", (e) => { if (e.code === "Space") release(); });
  window.addEventListener("blur", release);
}

// drawing, merging and colouring happen on the overlay itself
{
  const svg = $("walls");
  let draft: Pt[] | null = null;
  const drop = () => { draft = null; $("draft").setAttribute("points", ""); };
  cancelDraft = drop;
  svg.addEventListener("pointerdown", (e) => {
    if (!builtFor || busy || tool === "tap" || tool === "hand") return;
    const p = mmOf(e);
    if (tool === "draw") { draft = [p]; svg.setPointerCapture(e.pointerId); }
    else if (tool === "paint") push({ op: "set_color", at: p, color: $<HTMLInputElement>("color").value });
    else if (tool === "merge") {
      if (!cellAt(builtFor, p)) return;
      if (!mergeFirst) { mergeFirst = p; render(); }
      else { const a = mergeFirst; mergeFirst = null; push({ op: "merge", a, b: p }); }
    }
  });
  svg.addEventListener("pointermove", (e) => {
    if (!draft) return;
    draft.push(mmOf(e));
    $("draft").setAttribute("points", draft.map((p) => p.map((v) => v.toFixed(2)).join(",")).join(" "));
  });
  svg.addEventListener("pointercancel", drop);
  svg.addEventListener("pointerup", () => {
    if (!draft) return;
    const pts = simplify(draft, 0.15);
    drop();
    const len = pts.reduce((t, p, i) => (i ? t + Math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]) : 0), 0);
    if (len >= 0.8 && !busy) push({ op: "add_stroke", points: snapEnds(pts) });
  });
  // taps on lines: one listener for all of them
  const wallOf = (t: EventTarget | null) => (t instanceof Element && t.classList.contains("hit") ? (t as SVGElement).dataset.wall ?? null : null);
  svg.addEventListener("click", (e) => { const id = wallOf(e.target); if (id) toggleWall(id); });
  svg.addEventListener("keydown", (e) => { const id = wallOf(e.target); if (id && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); toggleWall(id); } });
}

/** Carry each end of a drawn stroke straight on, up to 1.5 mm, until it meets a line or the
 *  frame, so a stroke that stops just short still closes. */
function snapEnds(pts: Pt[]): Pt[] {
  const { ink } = derive(project!.ink, history.ops), mm = ink.mm_per_px, out = pts.map((p): Pt => [p[0], p[1]]);
  const isInk = (x: number, y: number) => { const ix = Math.round(x / mm), iy = Math.round(y / mm); return ix < 0 || iy < 0 || ix >= ink.width || iy >= ink.height || ink.data[iy * ink.width + ix] === 1; };
  for (const [end, prev] of [[0, 1], [out.length - 1, out.length - 2]]) {
    const [x, y] = out[end], dx = x - out[prev][0], dy = y - out[prev][1], d = Math.hypot(dx, dy) || 1;
    if (isInk(x, y)) continue;
    for (let t = 0.05; t <= 1.5; t += 0.05)
      if (isInk(x + (dx / d) * t, y + (dy / d) * t)) { out[end] = [x + (dx / d) * (t + 0.1), y + (dy / d) * (t + 0.1)]; break; }
  }
  return out;
}

// ---- wiring --------------------------------------------------------------------------
$<HTMLInputElement>("file").addEventListener("change", (e) => { const f = (e.target as HTMLInputElement).files?.[0]; if (f) void chooseFile(f); });
$("analyse").addEventListener("click", () => void makePattern());
$("recentre").addEventListener("click", () => { resetBox(); drawCrop(); });
$("demo").addEventListener("click", () => { ingestWarnings = []; originalCrop = null; void open({ format: PROJECT_FORMAT, name: "demo", ink: demoInk(...WORK), ops: [] }); });
$<HTMLInputElement>("open").addEventListener("change", async (e) => {
  const f = (e.target as HTMLInputElement).files?.[0];
  if (!f) return;
  try { ingestWarnings = []; originalCrop = null; await open(deserialize(await f.text())); }
  catch (err) { status(`Could not open that file: ${(err as Error).message}`); }
});
try {
  const last = localStorage.getItem(AUTOSAVE);
  if (last) { $("resume").hidden = false; $("resume").addEventListener("click", () => { try { ingestWarnings = []; originalCrop = null; void open(deserialize(last)); } catch (err) { localStorage.removeItem(AUTOSAVE); $("resume").hidden = true; status(`Could not resume: ${(err as Error).message}`); } }); }
} catch { /* no storage */ }
let sliding = false;                                              // one slider drag is one undo step
$<HTMLInputElement>("detail").addEventListener("input", (e) => {
  history.push({ op: "set_level", level: stops[stops.length - 1 - Number((e.target as HTMLInputElement).value)] }, sliding);
  sliding = true;
  void refresh();
});
$<HTMLInputElement>("detail").addEventListener("change", () => { sliding = false; });
$("ghosts").addEventListener("change", render);
$("style").addEventListener("change", (e) => push({ op: "set_style", on: (e.target as HTMLInputElement).checked }));
$("reviewbtn").addEventListener("click", () => { reviewing = !reviewing; if (reviewing && view === "panel") view = "pattern"; render(); });
const step = (redo: boolean) => { if ($("editor").hidden) return; if (redo) history.redo(); else history.undo(); mergeFirst = null; void refresh(); };
$("undo").addEventListener("click", () => step(false));
$("redo").addEventListener("click", () => step(true));
$("closegaps").addEventListener("click", () => { if (busy) return; for (const g of gaps) history.push({ op: "add_stroke", points: [g.from, g.to] }); void refresh(); });
let beforePanel: View = "pattern";                               // where the preview click returns to
for (const b of document.querySelectorAll<HTMLButtonElement>("[data-view]")) b.addEventListener("click", () => { view = b.dataset.view as View; render(); });
$("panelprevbtn").addEventListener("click", () => { if (view === "panel") view = beforePanel; else { beforePanel = view; view = "panel"; } render(); });
for (const b of document.querySelectorAll<HTMLButtonElement>("[data-tool]")) b.addEventListener("click", () => { tool = b.dataset.tool as Tool; mergeFirst = null; if (view === "panel") view = "pattern"; render(); });

function download(name: string, text: string, type: string) {
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(new Blob([text], { type })), download: name });
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
const fileName = (p: Project) => p.name.replace(/[^\w .-]+/g, "_").trim() || "project";
$("save").addEventListener("click", () => { if (project) download(`${fileName(project)}.pokecloisonne.json`, serialize(project), "application/json"); });

/** The fill canvas as JPEG bytes, for the build sheet's cover. */
function previewJpeg(): Uint8Array | undefined {
  try {
    const v = view; view = "pattern"; render();
    const url = $<HTMLCanvasElement>("fill").toDataURL("image/jpeg", 0.85);
    view = v; render();
    const bin = atob(url.slice(url.indexOf(",") + 1)), out = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out[0] === 0xff && out[1] === 0xd8 ? out : undefined;
  } catch { return undefined; }
}

$("kit").addEventListener("click", async () => {
  if (!project) return;
  const btn = $<HTMLButtonElement>("kit");
  btn.disabled = true;
  try {
    const { design, state } = derive(project.ink, history.ops), rv = review(design, state);
    if (!rv.wires) { status("There are no wires in the pattern yet, so there is nothing to make. Move the detail slider to the right or tap some dashed lines."); btn.disabled = false; return; }
    const name = fileName(project), date = new Date().toISOString().slice(0, 10);
    const files = { ...dctKit({ name, date, design, state, piece: DEFAULT_PIECE, previewJpeg: previewJpeg() }), [`${name}.project.json`]: strToU8(serialize(project)) };
    const zip = zipSync(files, { level: 6 });
    const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(new Blob([zip], { type: "application/zip" })), download: `${name}_build_package.zip` });
    document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    status("Build package downloaded.");
  } catch (e) {
    status(`Could not build the package: ${(e as Error).message}`);
  }
  btn.disabled = false;
});
document.addEventListener("keydown", (e) => {
  if (!(e.ctrlKey || e.metaKey) || e.key.toLowerCase() !== "z" || !project) return;
  e.preventDefault();
  step(e.shiftKey);
});
