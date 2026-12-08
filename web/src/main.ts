import { CARD, cardSvg } from "./core/card";
import { boxAspect, defaultBox, dragBox, moveBox, placement, type Box } from "./core/crop";
import { buildSheet } from "./core/sheet";
import { annotations, cutList, kitReadme, kitWires, reportText } from "./core/kit";
// core/gate.ts (toolingGate: groove-spacing checks for the old wire jig) is deliberately not used by the UI any more:
// there is no wire jig for the artwork. The module and its tests stay in the repository, unused here.
import { assemblyGuide, printGuide } from "./core/guide";
import { patternData, patternDataScad } from "./core/scad";
import { buildFixtures, KIT_PREBUILT, PATTERN_PARTS } from "./cad";
import { strToU8, zipSync } from "fflate";
import { cellAt, cellGroups, groupInfo, History, isWire, levelStops, midpoint, styledOf, wallAt, type Design, type EditState, type Op, type Pt } from "./core/graph";
import { review, type Review } from "./core/review";
import { derive, deserialize, serialize, type Project } from "./core/session";
import { demoInk } from "./demo";
import { suggestGaps, type Gap } from "./engine/gaps";
import { inkFromRGBA, quality, type Warning } from "./engine/ingest";
import { simplify } from "./engine/arcs";
import { WINDOW_MM } from "./engine/outline";

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const SVG = "http://www.w3.org/2000/svg";
const WORK: [number, number] = [940, 720];                      // 20 px per mm in the 47 x 36 mm window
const ASPECT = WINDOW_MM[0] / WINDOW_MM[1];
const AUTOSAVE = "pokecloisonne:project/0.3";
type View = "pattern" | "wires" | "card" | "original";
type Tool = "tap" | "draw" | "merge" | "paint";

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
  // the card, with the selection placed exactly as the pattern will be
  const pv = $<HTMLCanvasElement>("croppreview"), pg = pv.getContext("2d")!, k = pv.width / CARD.w, win = CARD.window;
  pg.clearRect(0, 0, pv.width, pv.height);
  pg.fillStyle = "#e9dcc3"; pg.beginPath(); pg.roundRect(0, 0, CARD.w * k, CARD.h * k, CARD.r * k); pg.fill();
  pg.fillStyle = "#fff"; pg.fillRect(win.x * k, win.y * k, win.w * k, win.h * k);
  const pl = placement(box, pic.width, pic.height, win.w * k, win.h * k);
  pg.drawImage(pic, pl.sx, pl.sy, pl.sw, pl.sh, win.x * k + pl.dx, win.y * k + pl.dy, pl.dw, pl.dh);
  pg.strokeStyle = "#8a6508"; pg.lineWidth = 1.2;
  pg.strokeRect(win.x * k, win.y * k, win.w * k, win.h * k);
  pg.strokeRect(CARD.middle_inset * k, CARD.middle_inset * k, (CARD.w - 2 * CARD.middle_inset) * k, (CARD.h - 2 * CARD.middle_inset) * k);
  const q = quality((box[2] - box[0]) * pic.width, vector);
  const out = $("quality"), shape = boxAspect(box, pic.width, pic.height);
  const fit = Math.abs(shape / ASPECT - 1) < 0.01 ? "" : shape > ASPECT ? " Wider than the window: blank strips above and below." : " Taller than the window: blank strips left and right.";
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

function makePattern() {
  if (!picture) return;
  const c = document.createElement("canvas");
  [c.width, c.height] = WORK;
  const g = c.getContext("2d", { willReadFrequently: true })!;
  g.fillStyle = "#fff"; g.fillRect(0, 0, c.width, c.height);
  g.imageSmoothingQuality = "high";
  const pl = placement(box, picture.width, picture.height, c.width, c.height);     // one scale for both axes
  g.drawImage(picture, pl.sx, pl.sy, pl.sw, pl.sh, pl.dx, pl.dy, pl.dw, pl.dh);
  const { ink, warnings } = inkFromRGBA(g.getImageData(0, 0, c.width, c.height).data, c.width, c.height);
  const q = quality((box[2] - box[0]) * picture.width, vector);
  ingestWarnings = q.level === "warn" ? [{ code: "low_resolution", message: q.message }, ...warnings] : warnings;
  originalCrop = c;
  open({ format: "pokecloisonne-project/0.3", name: pendingName, ink, ops: [] });
}

function open(p: Project) {
  try {
    derive(p.ink, p.ops);                                          // fails early on an empty drawing
  } catch (e) { status(`Could not make a pattern: ${(e as Error).message}.`); return; }
  project = p;
  history.reset(p.ops);
  mergeFirst = null; builtFor = null;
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

function push(o: Op) { history.push(o); render(); }

function mmOf(e: PointerEvent | MouseEvent): Pt {
  const r = $("walls").getBoundingClientRect(), d = builtFor!;
  return [((e.clientX - r.left) / r.width) * d.window_mm[0], ((e.clientY - r.top) / r.height) * d.window_mm[1]];
}

function toggleWall(id: string) {
  const { design, state } = derive(project!.ink, history.ops);
  const w = design.walls.find((x) => x.id === id)!;
  const at = midpoint(w.points), want = !isWire(w, state);
  if (wallAt(design, at)?.id !== id) { status("That line is too close to another to pick; zoom is not built yet."); return; }
  push(state.overrides.has(id) && want === w.level > state.level ? { op: "reset_wall", at } : { op: "set_wall", at, wire: want });
}

function buildWalls(design: Design) {
  const svg = $("walls") as unknown as SVGSVGElement;
  svg.setAttribute("viewBox", `0 0 ${design.window_mm[0]} ${design.window_mm[1]}`);
  svg.setAttribute("preserveAspectRatio", "none");
  const g = el("g", { id: "wallg" });
  for (const w of design.walls) {
    const pts = w.points.map((p) => p[0].toFixed(3) + "," + p[1].toFixed(3)).join(" ");
    const hit = el("polyline", { points: pts, class: "hit", tabindex: 0, role: "button" });
    hit.dataset.wall = w.id;
    hit.addEventListener("click", () => toggleWall(w.id));
    hit.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggleWall(w.id); } });
    const line = el("polyline", { points: pts, class: "wall" });
    line.dataset.wall = w.id;
    g.append(hit, line);
  }
  svg.replaceChildren(g, el("g", { id: "gapg" }), el("g", { id: "markg" }), el("polyline", { id: "draft", class: "draft", points: "" }));
  builtFor = design;
  gaps = suggestGaps(derive(project!.ink, history.ops).ink);
  stops = levelStops(design);
  $<HTMLInputElement>("detail").max = String(stops.length - 1);
}

const SYMBOL: Record<string, string> = { small_cell: "S", narrow_cell: "N", short_wire: "T", dangling: "?", free_wire: "F", tight_bend: "B", crossing: "X", small_loop: "L" };

const colouredCells = document.createElement("canvas");       // only used while the main canvas shows wires or the original

/** The whole card, small and always current: drawn straight onto a canvas, no image encoding. */
function drawCardPreview(design: Design, state: EditState, cells: HTMLCanvasElement) {
  const pv = $<HTMLCanvasElement>("cardpreview"), g = pv.getContext("2d")!, k = pv.width / CARD.w, win = CARD.window, o = CARD.wire / 2, m = CARD.middle_inset;
  g.clearRect(0, 0, pv.width, pv.height);
  g.fillStyle = "#e9dcc3"; g.beginPath(); g.roundRect(0, 0, CARD.w * k, CARD.h * k, CARD.r * k); g.fill();
  g.strokeStyle = "#b9a988"; g.lineWidth = 1; g.stroke();
  g.fillStyle = "#fff"; g.fillRect(win.x * k, win.y * k, win.w * k, win.h * k);
  g.imageSmoothingQuality = "high";
  g.drawImage(cells, win.x * k, win.y * k, win.w * k, win.h * k);
  g.strokeStyle = "#8a6508"; g.lineJoin = "round"; g.lineCap = "round";
  g.lineWidth = Math.max(1.4, CARD.wire * k);
  g.beginPath(); g.roundRect(o * k, o * k, (CARD.w - 2 * o) * k, (CARD.h - 2 * o) * k, (CARD.r - o) * k);
  g.rect(m * k, m * k, (CARD.w - 2 * m) * k, (CARD.h - 2 * m) * k);
  g.rect(win.x * k, win.y * k, win.w * k, win.h * k);
  g.stroke();
  const sx = (win.w / design.window_mm[0]) * k, sy = (win.h / design.window_mm[1]) * k, ox = win.x * k, oy = win.y * k;
  g.beginPath();
  for (const w of design.walls) {
    if (!isWire(w, state)) continue;
    w.points.forEach((p, i) => (i ? g.lineTo(ox + p[0] * sx, oy + p[1] * sy) : g.moveTo(ox + p[0] * sx, oy + p[1] * sy)));
  }
  g.stroke();
}

function render() {
  if (!project) return;
  const { design, state } = derive(project.ink, history.ops);
  if (builtFor !== design) buildWalls(design);
  const groups = cellGroups(design, state), info = groupInfo(design, groups, state), rv: Review = review(design, state);
  const { width, height, labels } = design.label_map;

  // fills: recolour the label map by colour cell
  const canvas = $<HTMLCanvasElement>("fill");
  canvas.width = width; canvas.height = height;
  const ctx = canvas.getContext("2d")!;
  // the cell colours as a picture; the card preview always shows them, whichever view the main canvas is in
  const paintCells = (g: CanvasRenderingContext2D, coloured: boolean) => {
    const lut = new Uint8ClampedArray((design.cells.length + 1) * 3).fill(250);
    if (coloured) for (const c of design.cells) lut.set(cssColor(info.get(groups.get(c.id)!)!.color), c.id * 3);
    const out = g.createImageData(width, height);
    for (let i = 0; i < labels.length; i++) {
      const k = labels[i] * 3;
      out.data[i * 4] = lut[k]; out.data[i * 4 + 1] = lut[k + 1]; out.data[i * 4 + 2] = lut[k + 2]; out.data[i * 4 + 3] = 255;
    }
    g.putImageData(out, 0, 0);
  };
  let coloured: HTMLCanvasElement = canvas;
  if (view === "original" && originalCrop) ctx.drawImage(originalCrop, 0, 0, width, height);
  else paintCells(ctx, view !== "wires" && view !== "original");
  if (view === "wires" || view === "original") {
    coloured = colouredCells; colouredCells.width = width; colouredCells.height = height;
    paintCells(colouredCells.getContext("2d")!, true);
  }
  drawCardPreview(design, state, coloured);

  const svg = $("walls");
  const byId = new Map(design.walls.map((w) => [w.id, w]));
  for (const e of $("wallg").children as HTMLCollectionOf<SVGElement>) {
    const id = e.dataset.wall!, w = byId.get(id)!, wire = isWire(w, state);
    if (e.classList.contains("hit")) {
      e.classList.toggle("g", !wire);
      e.setAttribute("aria-label", `${w.free ? "free line" : "line"} ${id}: ${wire ? "wire, press to remove" : "removed, press to make it a wire"}`);
    } else e.setAttribute("class", `wall ${wire ? "wire" : "ghost"}${w.free ? " free" : ""}${state.overrides.has(id) ? " pinned" : ""}${wire && rv.flagged.has(id) ? " flag" : ""}`);
  }
  svg.setAttribute("class", `tool-${tool}${reviewing ? " review" : ""}${$<HTMLInputElement>("ghosts").checked ? "" : " noghosts"}`);

  // gap suggestions
  const gg = $("gapg");
  gg.replaceChildren();
  gaps.forEach((gp) => {
    const line = el("line", { x1: gp.from[0], y1: gp.from[1], x2: gp.to[0], y2: gp.to[1], class: "gap" });
    const dot = el("circle", { cx: (gp.from[0] + gp.to[0]) / 2, cy: (gp.from[1] + gp.to[1]) / 2, r: 0.7, class: "gapdot", tabindex: 0, role: "button" });
    dot.setAttribute("aria-label", `gap of ${gp.length_mm.toFixed(1)} mm, press to close it`);
    const close = () => push({ op: "add_stroke", points: [gp.from, gp.to] });
    for (const x of [line, dot]) x.addEventListener("click", close);
    dot.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); close(); } });
    const t = el("title", {}); t.textContent = `Gap of ${gp.length_mm.toFixed(1)} mm: click to close it`;
    dot.append(t);
    gg.append(line, dot);
  });
  $("gapbox").hidden = gaps.length === 0 || tool !== "draw";
  $("gapcount").textContent = `${gaps.length} gap${gaps.length === 1 ? "" : "s"} found (green)`;

  // problems, on the canvas and in the list
  const mg = $("markg"), list: HTMLElement[] = [];
  mg.replaceChildren();
  if (mergeFirst) mg.append(el("circle", { cx: mergeFirst[0], cy: mergeFirst[1], r: 0.9, class: "mark pick" }));
  rv.issues.forEach((is) => {
    const li = Object.assign(document.createElement("li"), { textContent: is.message });
    if (is.kind === "free_wire" || is.kind === "small_loop") li.className = "info";
    if (is.kind !== "short_wire" && is.kind !== "dangling") {
      const c = el("circle", { cx: is.at[0], cy: is.at[1], r: 0.8, class: "mark" });
      const t = el("title", {}); t.textContent = is.message;
      c.append(t);
      const tx = el("text", { x: is.at[0], y: is.at[1], class: "marktext" }); tx.textContent = SYMBOL[is.kind];
      mg.append(c, tx);
    }
    li.addEventListener("click", () => { mg.append(el("circle", { cx: is.at[0], cy: is.at[1], r: 2.2, class: "mark pick", opacity: 0.5 })); });
    list.push(li);
  });
  const grouped = list.length > 12 ? [...list.slice(0, 12), Object.assign(document.createElement("li"), { className: "info", textContent: `and ${list.length - 12} more (all are in the kit's report)` })] : list;
  $("issues").replaceChildren(...grouped);
  const todo = rv.issues.filter((i) => i.kind !== "free_wire" && i.kind !== "small_loop").length;
  $("reviewbtn").textContent = `Manufacturability review${todo ? ` (${todo} to check)` : " (nothing flagged)"}`;
  $("reviewbtn").setAttribute("aria-pressed", String(reviewing));
  $("reviewpanel").hidden = !reviewing;
  $("detailnote").textContent = state.level > 0 ? `Cells smaller than ${(state.level * state.level).toFixed(1)} mm² are merged into their neighbour.` : "Every drawn line is a wire.";
  const warn = [...ingestWarnings.map((w) => w.message), ...(state.unresolved ? [`${state.unresolved} earlier edit(s) no longer match a line and were skipped`] : [])];
  $("warnings").replaceChildren(...warn.map((t) => Object.assign(document.createElement("li"), { textContent: t })));

  // whole-card view
  const card = $("card"), isCard = view === "card";
  card.toggleAttribute("hidden", !isCard); canvas.hidden = isCard; svg.toggleAttribute("hidden", isCard);
  $("stage").classList.toggle("cardview", isCard);
  if (isCard) {
    const tmp = document.createElement("div");
    tmp.innerHTML = cardSvg(design, state, canvas.toDataURL());
    const inner = tmp.firstElementChild!;
    card.setAttribute("viewBox", inner.getAttribute("viewBox")!);
    card.replaceChildren(...inner.children);
  }

  const idx = stops.findIndex((v) => v >= state.level - 1e-9);
  $<HTMLInputElement>("detail").value = String(stops.length - 1 - (idx < 0 ? stops.length - 1 : idx));
  const pins = history.ops.filter((o) => o.op !== "set_level" && o.op !== "set_style").length;
  $<HTMLInputElement>("style").checked = styledOf(history.ops);
  $("stats").innerHTML =
    `<dt>Wires in the art</dt><dd>${rv.wires}</dd><dt>Wire length</dt><dd>${rv.wire_mm.toFixed(0)} mm</dd>` +
    `<dt>Cells to fill</dt><dd>${rv.cells}</dd><dt>Sharp folds</dt><dd>${rv.corners}</dd><dt>Free wires</dt><dd>${rv.free}</dd><dt>Your edits</dt><dd>${pins}</dd>`;
  $("hint").textContent = isCard ? `Front of the card at true proportions: ${CARD.w} × ${CARD.h} mm blank, three frame wires, art window ${CARD.window.w} × ${CARD.window.h} mm. Wire drawn at its real ${CARD.wire} mm.`
    : tool === "tap" ? "Tap a solid line to remove that wire. Tap a dashed line to bring it back."
    : tool === "draw" ? "Drag to draw a wire. End it on another line to close a gap or split a cell."
    : tool === "merge" ? (mergeFirst ? "Now tap the neighbouring cell to join." : "Tap a cell, then a neighbouring cell, to remove the wires between them.")
    : "Tap a cell to colour it with the chosen colour.";
  $<HTMLButtonElement>("undo").disabled = !history.canUndo;
  $<HTMLButtonElement>("redo").disabled = !history.canRedo;
  $("cardprevbtn").setAttribute("aria-pressed", String(isCard));
  for (const b of document.querySelectorAll<HTMLButtonElement>("[data-view]")) b.setAttribute("aria-pressed", String(b.dataset.view === view));
  for (const b of document.querySelectorAll<HTMLButtonElement>("[data-tool]")) b.setAttribute("aria-pressed", String(b.dataset.tool === tool));
  project.ops = history.ops;
  clearTimeout(saveTimer);
  saveTimer = window.setTimeout(autosave, 600);
}

// drawing, merging and colouring happen on the overlay itself
{
  const svg = $("walls");
  let draft: Pt[] | null = null;
  svg.addEventListener("pointerdown", (e) => {
    if (!builtFor || tool === "tap") return;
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
    $("draft").setAttribute("points", draft.map((p) => p.join(",")).join(" "));
  });
  const drop = () => { draft = null; $("draft").setAttribute("points", ""); };
  svg.addEventListener("pointercancel", drop);
  svg.addEventListener("pointerup", () => {
    if (!draft) return;
    const pts = simplify(draft, 0.15);
    draft = null;
    $("draft").setAttribute("points", "");
    const len = pts.reduce((t, p, i) => (i ? t + Math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]) : 0), 0);
    if (len >= 0.8) push({ op: "add_stroke", points: snapEnds(pts) });
  });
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
$("analyse").addEventListener("click", makePattern);
$("recentre").addEventListener("click", () => { resetBox(); drawCrop(); });
$("demo").addEventListener("click", () => { ingestWarnings = []; originalCrop = null; open({ format: "pokecloisonne-project/0.3", name: "demo", ink: demoInk(...WORK), ops: [] }); });
$<HTMLInputElement>("open").addEventListener("change", async (e) => {
  const f = (e.target as HTMLInputElement).files?.[0];
  if (!f) return;
  try { ingestWarnings = []; originalCrop = null; open(deserialize(await f.text())); }
  catch (err) { status(`Could not open that file: ${(err as Error).message}`); }
});
try {
  const last = localStorage.getItem(AUTOSAVE);
  if (last) { $("resume").hidden = false; $("resume").addEventListener("click", () => { try { ingestWarnings = []; originalCrop = null; open(deserialize(last)); } catch (err) { localStorage.removeItem(AUTOSAVE); $("resume").hidden = true; status(`Could not resume: ${(err as Error).message}`); } }); }
} catch { /* no storage */ }
let sliding = false;                                              // one slider drag is one undo step
$<HTMLInputElement>("detail").addEventListener("input", (e) => {
  history.push({ op: "set_level", level: stops[stops.length - 1 - Number((e.target as HTMLInputElement).value)] }, sliding);
  sliding = true;
  render();
});
$<HTMLInputElement>("detail").addEventListener("change", () => { sliding = false; });
$("ghosts").addEventListener("change", render);
$("style").addEventListener("change", (e) => push({ op: "set_style", on: (e.target as HTMLInputElement).checked }));
$("reviewbtn").addEventListener("click", () => { reviewing = !reviewing; if (reviewing && view === "card") view = "pattern"; render(); });
const step = (redo: boolean) => { if ($("editor").hidden) return; if (redo) history.redo(); else history.undo(); mergeFirst = null; render(); };
$("undo").addEventListener("click", () => step(false));
$("redo").addEventListener("click", () => step(true));
$("closegaps").addEventListener("click", () => { for (const g of gaps) history.push({ op: "add_stroke", points: [g.from, g.to] }); render(); });
let beforeCard: View = "pattern";                                // where the preview click returns to
for (const b of document.querySelectorAll<HTMLButtonElement>("[data-view]")) b.addEventListener("click", () => { view = b.dataset.view as View; render(); });
$("cardprevbtn").addEventListener("click", () => { if (view === "card") view = beforeCard; else { beforeCard = view; view = "card"; } render(); });
for (const b of document.querySelectorAll<HTMLButtonElement>("[data-tool]")) b.addEventListener("click", () => { tool = b.dataset.tool as Tool; mergeFirst = null; if (view === "card") view = "pattern"; render(); });

function download(name: string, text: string, type: string) {
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(new Blob([text], { type })), download: name });
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
const fileName = (p: Project) => p.name.replace(/[^\w .-]+/g, "_").trim() || "project";
$("save").addEventListener("click", () => { if (project) download(`${fileName(project)}.pokecloisonne.json`, serialize(project), "application/json"); });

/** Render an SVG string to PNG bytes at `px` pixels per millimetre. */
async function svgToPng(svg: string, wMm: number, hMm: number, px: number): Promise<Uint8Array> {
  const img = new Image();
  img.src = URL.createObjectURL(new Blob([svg], { type: "image/svg+xml" }));
  await img.decode();
  const c = document.createElement("canvas");
  c.width = Math.round(wMm * px); c.height = Math.round(hMm * px);
  const g = c.getContext("2d")!;
  g.fillStyle = "#fff"; g.fillRect(0, 0, c.width, c.height);
  g.drawImage(img, 0, 0, c.width, c.height);
  URL.revokeObjectURL(img.src);
  const blob: Blob = await new Promise((ok, no) => c.toBlob((b) => (b ? ok(b) : no(new Error("could not make the preview image"))), "image/png"));
  return new Uint8Array(await blob.arrayBuffer());
}

let kitAbort: AbortController | null = null;
$("kitcancel").addEventListener("click", () => kitAbort?.abort());

$("kit").addEventListener("click", async () => {
  if (!project) return;
  const btn = $<HTMLButtonElement>("kit"), note = $("kitnote"), noteText = note.textContent;
  btn.disabled = true;
  try {
    const { design, state } = derive(project.ink, history.ops), rv = review(design, state), wires = kitWires(design, state);
    const name = fileName(project), date = new Date().toISOString().slice(0, 10);
    const fills = (() => { const v = view; view = "pattern"; render(); const url = $<HTMLCanvasElement>("fill").toDataURL(); view = v; render(); return url; })();
    const pd = patternData(design, state, name);
    if (!rv.wires) { status("There are no wires in the pattern yet, so there is nothing to make. Move the detail slider to the right or tap some dashed lines."); btn.disabled = false; return; }
    const wantStl = $<HTMLInputElement>("withstl").checked;
    const stl: Record<string, Uint8Array> = {};
    const fixtures: { file: string; what: string; prebuilt: boolean; included: boolean }[] = [];
    let stlNote = "";
    if (wantStl) {
      // parts that are the same for every card were built once and ship with the site; only the ones this kit uses are taken
      try {
        const man = await (await fetch("/fixtures/manifest.json")).json();
        const have = new Set((man.files as { file: string }[]).map((f) => f.file));
        for (const k of KIT_PREBUILT) {
          if (!have.has(k.file)) throw new Error("missing " + k.file);
          stl[`stl/${k.file}`] = new Uint8Array(await (await fetch(`/fixtures/${k.file}`)).arrayBuffer());
          fixtures.push({ file: k.file, what: k.what, prebuilt: true, included: true });
        }
      } catch { stlNote += "The standard parts (registration tray, tolerance coupon) could not be loaded. "; }
      kitAbort = new AbortController();
      $("kitcancel").hidden = false;
      const built = await buildFixtures({ full: patternDataScad(design, state, name), frames: patternDataScad(design, state, name, { framesOnly: true }) }, {
        quality: "final", signal: kitAbort.signal,
        onProgress: (p) => { note.textContent = p.phase === "loading" ? "Loading the fixture builder (about 10 MB, first time only)…" : `Making fixture ${p.index + 1} of ${p.total}: ${p.part.replace(/_/g, " ")}… Keep this tab open.`; },
      });
      for (const p of PATTERN_PARTS) { if (built[p.file]) stl[`stl/${p.file}`] = built[p.file]; fixtures.push({ file: p.file, what: p.what, prebuilt: false, included: !!built[p.file] }); }
    }
    const guideIn = { name, date, wires, review: rv, fixtures, pins: pd.pins.length };
    const files: Record<string, Uint8Array> = {
      "README.txt": strToU8(kitReadme(name, date, fixtures.filter((f) => f.included).map((f) => f.file), stlNote)),
      "previews/master_pattern.svg": strToU8(cardSvg(design, state, undefined, annotations(wires, false))),
      "previews/template_print.svg": strToU8(cardSvg(design, state, undefined, annotations(wires, true))),
      "previews/preview.png": await svgToPng(cardSvg(design, state, fills), CARD.w + 4, CARD.h + 4, 20),
      "manufacturing/build_sheet.html": strToU8(buildSheet(name, date, wires, design, state)),
      "manufacturing/cut_list.txt": strToU8(cutList(name, wires)),
      "manufacturing/report.txt": strToU8(reportText(name, rv, wires, [...ingestWarnings.map((w) => w.message), ...(stlNote ? [stlNote] : [])])),
      "manufacturing/assembly_guide.md": strToU8(assemblyGuide(guideIn)),
      "manufacturing/print_guide.md": strToU8(printGuide(guideIn)),
      "manufacturing/pattern_data.scad": strToU8(patternDataScad(design, state, name)),
      ...stl,
      [`manufacturing/${name}.pokecloisonne.json`]: strToU8(serialize(project)),
      "manufacturing/metadata.json": strToU8(JSON.stringify({ name, date, generator: "PokeCloisonne web 0.4", stage: Object.keys(stl).length ? "pattern and fixtures" : "pattern only", fixtures: fixtures.filter((f) => f.included).map((f) => f.file), pins: pd.pins.length, card_mm: [CARD.w, CARD.h], window_mm: [CARD.window.w, CARD.window.h], wire_mm: CARD.wire, wires: rv.wires, wire_length_mm: Math.round(rv.wire_mm), cells: rv.cells, bench_validated: false }, null, 2)),
    };
    const zip = zipSync(files, { level: 6 });
    const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(new Blob([zip], { type: "application/zip" })), download: `${name}_Manufacturing_Kit.zip` });
    document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    status(stlNote ? `Kit exported. ${stlNote}` : "Kit exported.");
  } catch (e) {
    status((e as Error).name === "AbortError" ? "Kit export cancelled." : `Could not build the kit: ${(e as Error).message}`);
  }
  kitAbort = null;
  $("kitcancel").hidden = true;
  note.textContent = noteText;
  btn.disabled = false;
});
document.addEventListener("keydown", (e) => {
  if (!(e.ctrlKey || e.metaKey) || e.key.toLowerCase() !== "z" || !project) return;
  e.preventDefault();
  step(e.shiftKey);
});
