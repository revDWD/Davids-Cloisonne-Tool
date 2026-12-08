// In-browser fixture generator: pattern_data.scad text -> STL files, OpenSCAD (WebAssembly) in a Web Worker.
// The wasm (~9.6 MB) is fetched from /openscad/ on the first buildFixtures() call, never at page load.
import config from "../../../cad/config.scad?raw";
import frameMandrels from "../../../cad/frame_mandrels.scad?raw";
import pinJig from "../../../cad/pin_jig.scad?raw";
import transferStamp from "../../../cad/transfer_stamp.scad?raw";
import wireSetJig from "../../../cad/wire_set_jig.scad?raw";
import partsJson from "../../../cad/parts.json";
import type { BuildJob, WorkerIn, WorkerOut } from "./types";

/** `pattern`: which pattern_data.scad text the part is built from. "frames": the three frame rectangles only
 *  (no wires, no pins): the frame jig is cad/wire_set_jig.scad built from that. */
export interface FixturePart { name: string; file: string; what: string; pattern: "full" | "frames"; table: string }
export interface BuildProgress { part: string; index: number; total: number; phase: "loading" | "building" | "done"; ms?: number }
/** The text of pattern_data.scad for each kind of part. A bare string is the full pattern only. */
export interface PatternTexts { full: string; frames?: string }

interface PartsEntry { name: string; scad: string; pattern_dependent: boolean; defines: Record<string, unknown>; what: string }
const TABLE = partsJson as PartsEntry[];

/** The pattern-dependent fixtures (the others do not depend on the drawing). `table` is the cad/parts.json entry
 *  that says which .scad file and settings to use; `what` is the wording for this kit (parts.json describes the
 *  old flip-and-press method). */
export const PATTERN_PARTS: FixturePart[] = [
  { name: "transfer_stamp", table: "transfer_stamp", file: "transfer_stamp.stl", pattern: "full", what: "the key tool: stamps the pattern onto the blank, with the registration tray" },
  { name: "frame_mandrels", table: "frame_mandrels", file: "frame_mandrels.stl", pattern: "full", what: "blocks the three frame loops are formed round" },
  { name: "frame_jig", table: "wire_set_jig", file: "frame_jig.stl", pattern: "frames", what: "optional, untested: a pocket with only the three frame grooves, to seat the frame loops" },
  { name: "pin_jig", table: "pin_jig", file: "pin_jig.stl", pattern: "full", what: "optional forming aid: a bending board with pegs at the bends" },
];

/** The same-for-every-card parts that ship prebuilt in web/public/fixtures and belong in this kit. The press block,
 *  glue spreader and glue-transfer coupon of the old flip-and-press method are in that folder but are not used. */
export const KIT_PREBUILT: { file: string; what: string }[] = [
  { file: "tolerance_coupon.stl", what: "test print: how narrow a slot your printer makes (matters for the frame jig)" },
  { file: "registration_tray.stl", what: "holds the blank flat and square for stamping, and later for filling and curing" },
];

const SOURCES: Record<string, string> = {
  "config.scad": config, "frame_mandrels.scad": frameMandrels, "pin_jig.scad": pinJig,
  "transfer_stamp.scad": transferStamp, "wire_set_jig.scad": wireSetJig,
};

const abortError = () => new DOMException("fixture build aborted", "AbortError");

export function buildFixtures(
  patterns: string | PatternTexts,
  opts: { parts?: string[]; quality?: "final" | "preview"; onProgress?: (p: BuildProgress) => void; signal?: AbortSignal } = {},
): Promise<Record<string, Uint8Array>> {
  const quality = opts.quality ?? "final";
  const names = opts.parts ?? PATTERN_PARTS.map((p) => p.name);
  const texts: PatternTexts = typeof patterns === "string" ? { full: patterns } : patterns;
  const picked = names.map((n) => {
    const fp = PATTERN_PARTS.find((p) => p.name === n);
    const entry = fp && TABLE.find((p) => p.name === fp.table);
    if (!fp || !entry) throw new Error(`unknown fixture part "${n}"`);
    const text = fp.pattern === "frames" ? texts.frames : texts.full;
    if (text === undefined) throw new Error(`${n} needs the frames-only pattern text`);
    return { fp, entry, text };
  });
  const { signal, onProgress } = opts;
  if (signal?.aborted) return Promise.reject(abortError());

  return new Promise((resolve, reject) => {
    const worker = new Worker(new URL("./worker.ts", import.meta.url), { type: "module" });
    const out: Record<string, Uint8Array> = {};
    const base = new URL(import.meta.env.BASE_URL + "openscad/", self.location.href).href;
    let idx = 0, settled = false;
    const finish = (err?: unknown) => {
      if (settled) return;
      settled = true; worker.terminate(); signal?.removeEventListener("abort", onAbort);
      err ? reject(err) : resolve(out);
    };
    const onAbort = () => finish(abortError());
    signal?.addEventListener("abort", onAbort);

    const send = () => {
      const { fp, entry, text } = picked[idx];
      const job: BuildJob = { id: idx, part: fp.name, scadFile: entry.scad, defines: entry.defines, patternDependent: entry.pattern_dependent, patternData: text, quality, base };
      worker.postMessage({ type: "build", job } satisfies WorkerIn);
    };
    const prog = (phase: BuildProgress["phase"], ms?: number) =>
      onProgress?.({ part: picked[idx].fp.name, index: idx, total: picked.length, phase, ms });

    worker.onmessage = (ev: MessageEvent<WorkerOut>) => {
      const m = ev.data;
      if (m.type === "loading") prog("loading");
      else if (m.type === "building") prog("building");
      else if (m.type === "done") {
        out[picked[idx].fp.file] = m.stl;
        prog("done", m.ms);
        if (++idx >= picked.length) finish(); else send();
      } else finish(new Error(m.message));
    };
    worker.onerror = (e) => finish(new Error(`fixture worker failed: ${e.message || "could not start"}`));
    if (picked.length === 0) return finish();
    worker.postMessage({ type: "init", sources: SOURCES, base } satisfies WorkerIn);
    send();
  });
}
