// Browser harness (not part of the app): open /src/cad/test.html on the dev server and call window.run*().
import { demoInk } from "../demo";
import { patternDataScad } from "../core/scad";
import { derive } from "../core/session";
import { buildFixtures, PATTERN_PARTS, type BuildProgress } from "./index";

const { design, state } = derive(demoInk(), []);
const pattern = patternDataScad(design, state, "demo");
const patterns = { full: pattern, frames: patternDataScad(design, state, "demo", { framesOnly: true }) };

/** triangle count in the binary STL header must match the file length */
export function stlOk(b: Uint8Array): { tris: number; ok: boolean } {
  const tris = new DataView(b.buffer, b.byteOffset, b.byteLength).getUint32(80, true);
  return { tris, ok: b.length === 84 + 50 * tris && tris > 0 };
}
const b64 = (b: Uint8Array) => { let s = ""; for (let i = 0; i < b.length; i += 0x8000) s += String.fromCharCode(...b.subarray(i, i + 0x8000)); return btoa(s); };
const heap = () => (performance as any).memory?.usedJSHeapSize as number | undefined;

const w = window as any;
w.runAll = async (quality: "final" | "preview", parts?: string[]) => {
  const log: BuildProgress[] = [], t0 = performance.now(), stamp: Record<string, number> = {};
  let peak = 0;
  const timer = setInterval(() => { peak = Math.max(peak, heap() ?? 0); }, 100);
  const res = await buildFixtures(patterns, { quality, parts, onProgress: (p) => { log.push(p); stamp[p.part + ":" + p.phase] = performance.now() - t0; } });
  clearInterval(timer);
  const files = Object.fromEntries(Object.entries(res).map(([k, v]) => [k, { bytes: v.length, ...stlOk(v), b64: b64(v) }]));
  return { totalMs: performance.now() - t0, peakMainHeap: peak, log, stamp, files, patternBytes: pattern.length };
};
w.runAbort = async () => {
  const ac = new AbortController(); const t0 = performance.now();
  const p = buildFixtures(patterns, { quality: "final", signal: ac.signal, onProgress: (x) => { if (x.phase === "building") setTimeout(() => ac.abort(), 1500); } });
  try { await p; return "resolved?!"; } catch (e) { return { name: (e as Error).name, ms: performance.now() - t0 }; }
};
w.runBad = async () => {
  try { await buildFixtures("pattern_name = ;\n", { quality: "preview", parts: ["pin_jig"] }); return "resolved?!"; } catch (e) { return (e as Error).message; }
};
w.parts = PATTERN_PARTS;
document.getElementById("o")!.textContent = "ready";
