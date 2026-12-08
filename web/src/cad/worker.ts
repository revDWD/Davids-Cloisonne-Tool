/// <reference lib="webworker" />
// Module worker: one fresh OpenSCAD instance per part (callMain cannot be repeated on an instance).
import type { BuildJob, WorkerIn, WorkerOut } from "./types";

let sources: Record<string, string> = {};
let base = "/openscad/";
let wasmModule: WebAssembly.Module | null = null;
let factory: ((o: Record<string, unknown>) => Promise<any>) | null = null;
let fontConf = "";
let fontData: Uint8Array | null = null;

const post = (m: WorkerOut, transfer: Transferable[] = []) => (self as DedicatedWorkerGlobalScope).postMessage(m, transfer);

async function load(): Promise<void> {
  if (wasmModule) return;
  const fetchOk = async (u: string) => { const r = await fetch(u); if (!r.ok) throw new Error(`fetch ${u}: HTTP ${r.status}`); return r; };
  const [js, wasm, conf, font] = await Promise.all([
    import(/* @vite-ignore */ base + "openscad.js"),
    fetchOk(base + "openscad.wasm").then((r) => r.arrayBuffer()),
    fetchOk(base + "fonts.conf").then((r) => r.text()),
    fetchOk(base + "NotoSans-Regular.ttf").then((r) => r.arrayBuffer()),
  ]);
  factory = js.default;
  wasmModule = await WebAssembly.compile(wasm);
  fontConf = conf; fontData = new Uint8Array(font);
}

const lit = (v: unknown) => JSON.stringify(v);

async function build(job: BuildJob): Promise<void> {
  const log: string[] = [];
  post({ type: "loading", id: job.id });
  try { await load(); } catch (e) { post({ type: "error", id: job.id, message: `could not load OpenSCAD: ${(e as Error).message}`, log }); return; }
  const t0 = performance.now();
  post({ type: "building", id: job.id });
  let inst: any;
  try {
    inst = await factory!({
      noInitialRun: true,
      print: (s: string) => log.push(s),
      printErr: (s: string) => log.push(s),
      instantiateWasm: (imports: WebAssembly.Imports, ok: (i: WebAssembly.Instance) => void) => {
        WebAssembly.instantiate(wasmModule!, imports).then(ok, (e) => log.push("wasm instantiate failed: " + e));
        return {};
      },
      preRun: [(m: any) => { m.ENV.FONTCONFIG_PATH = "/fonts"; m.ENV.FONTCONFIG_FILE = "/fonts/fonts.conf"; }],
    });
    const FS = inst.FS;
    FS.mkdir("/cad"); FS.mkdir("/fonts");
    FS.writeFile("/fonts/fonts.conf", fontConf);
    FS.writeFile("/fonts/NotoSans-Regular.ttf", fontData!);
    for (const [name, text] of Object.entries(sources)) FS.writeFile("/cad/" + name, text);
    if (job.patternDependent) FS.writeFile("/cad/pattern_data.scad", job.patternData);
    let w = `include </cad/${job.scadFile}>\n`;
    for (const [k, v] of Object.entries(job.defines)) w += `${k} = ${lit(v)};\n`;
    FS.writeFile("/w.scad", w);
    const args = ["/w.scad", "-o", "/out.stl", "--export-format=binstl"];
    if (job.quality === "preview") args.push("--backend=manifold");
    let rc: unknown = 0;
    try { rc = inst.callMain(args); } catch (e) { rc = e instanceof Error ? e.message : (e as any)?.status ?? String(e); }
    const hasErr = log.some((l) => /^\s*(ERROR|Assertion)|Assertion .* failed|Parser error/i.test(l));
    let stl: Uint8Array | null = null;
    try { stl = FS.readFile("/out.stl") as Uint8Array; } catch { /* missing */ }
    if (rc !== 0 || !stl || stl.length < 84 || hasErr) {
      const lines = log.filter((l) => /ERROR|WARNING|Assertion|error|failed/i.test(l));
      post({ type: "error", id: job.id, message: `OpenSCAD failed on ${job.part} (exit ${String(rc)}${stl ? "" : ", no output"}):\n${(lines.length ? lines : log).slice(0, 30).join("\n")}`, log });
      return;
    }
    const copy = stl.slice();                       // detach from the wasm heap
    const heap = (inst.HEAPU8 as Uint8Array | undefined)?.length;
    post({ type: "done", id: job.id, stl: copy, ms: performance.now() - t0, log, heap }, [copy.buffer]);
  } catch (e) {
    post({ type: "error", id: job.id, message: `OpenSCAD crashed on ${job.part}: ${(e as Error)?.message ?? e}\n${log.slice(-20).join("\n")}`, log });
  }
}

self.onmessage = (ev: MessageEvent<WorkerIn>) => {
  const m = ev.data;
  if (m.type === "init") { sources = m.sources; base = m.base; }
  else void build(m.job);
};
