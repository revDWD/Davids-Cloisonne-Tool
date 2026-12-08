// A project is the ink of the cropped outline plus the ordered edit ops. Everything else
// (design graph, state, review) is derived, so undo, autosave and reopening are one mechanism.
import { interpretOutline, strokeWidth, type Ink } from "../engine/outline";
import { paintLine } from "../engine/raster";
import { replay, strokesOf, styledOf, validOp, type Design, type EditState, type Op, type Pt } from "./graph";

export interface Project { format: "pokecloisonne-project/0.3"; name: string; ink: Ink; ops: Op[] }

let cache: { ink: Ink; key: string; stroke: number; design: Design; painted: Ink } | null = null;

/** The ink with every drawn stroke added. */
export function inkWith(ink: Ink, strokes: Pt[][], strokePx: number): Ink {
  if (!strokes.length) return ink;
  const data = Uint8Array.from(ink.data);
  for (const s of strokes)
    paintLine(data, ink.width, ink.height, s.map(([x, y]): Pt => [x / ink.mm_per_px, y / ink.mm_per_px]), strokePx / 2);
  return { ...ink, data };
}

/** Design and edit state for a project. Re-interprets only when the drawn strokes change.
 *  Throws, leaving the cache as it was, if the drawing has no enclosed areas. */
export function derive(ink: Ink, ops: readonly Op[]): { design: Design; state: EditState; ink: Ink } {
  const strokes = strokesOf(ops), styled = styledOf(ops), key = (styled ? "S" : "P") + JSON.stringify(strokes);
  if (!cache || cache.ink !== ink || cache.key !== key) {
    const stroke = cache?.ink === ink ? cache.stroke : Math.min(40, Math.max(3, strokeWidth(ink)));
    const painted = inkWith(ink, strokes, stroke);
    cache = { ink, key, stroke, painted, design: interpretOutline(painted, { styled }) };
  }
  return { design: cache.design, state: replay(cache.design, ops), ink: cache.painted };
}

// ---- project file: ink as run lengths (alternating white, ink, white, ...) -----------------
export function serialize(p: Project): string {
  const runs: number[] = [];
  let cur = 0, n = 0;
  for (const v of p.ink.data) { if ((v ? 1 : 0) === cur) n++; else { runs.push(n); cur ^= 1; n = 1; } }
  runs.push(n);
  return JSON.stringify({ format: p.format, name: p.name, ink: { width: p.ink.width, height: p.ink.height, mm_per_px: p.ink.mm_per_px, runs }, ops: p.ops });
}

export function deserialize(text: string): Project {
  const j = JSON.parse(text);
  if (j?.format !== "pokecloisonne-project/0.3") throw new Error("not a PokeCloisonne project file (or an older version)");
  const { width, height, mm_per_px, runs } = j.ink ?? {};
  if (!Number.isInteger(width) || !Number.isInteger(height) || width < 8 || height < 8 || width * height > 4e6 || !Array.isArray(runs)
    || !(Number.isFinite(mm_per_px) && mm_per_px > 0.005 && mm_per_px < 5) || !Array.isArray(j.ops) || j.ops.length > 20000)
    throw new Error("incomplete project file");
  if (!j.ops.every(validOp)) throw new Error("project file contains an edit this version does not understand");
  if (!runs.every((n: unknown) => Number.isInteger(n) && (n as number) >= 0)) throw new Error("project file is damaged");
  const data = new Uint8Array(width * height);
  let i = 0, v = 0;
  for (const n of runs) { if (i + n > data.length) throw new Error("project file is damaged"); if (v) data.fill(1, i, i + n); i += n; v ^= 1; }
  if (i !== data.length) throw new Error("project file is damaged");
  return { format: j.format, name: String(j.name ?? "project"), ink: { data, width, height, mm_per_px }, ops: j.ops };
}
