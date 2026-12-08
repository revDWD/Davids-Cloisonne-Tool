// derive() and review() for the editor, computed in a Web Worker so the page stays responsive
// (a stroke re-derives everything: 3 to 8 s at 305 mm, docs/research/dct_scale.md). Falls back to
// the synchronous path where there is no module worker (tests, old browsers). The worker keeps
// its own copy of the base ink and of the last design.
//
// TODO regional re-derivation: after a stroke, re-interpret only a window round it (measured
// 0.13 to 0.44 s for 40 mm, dct_scale.md section 4 D) and splice cells and walls by place; only
// the merge hierarchy (sizeTree, assignLevels) is global. Not built: the worker keeps the UI
// live, but a stroke still takes seconds at 300 mm.
import { suggestGaps, type Gap } from "../engine/gaps";
import type { Ink } from "../engine/outline";
import type { Op } from "./graph";
import { review, type Review } from "./review";
import { computeDesign, derive, isCached, prime, strokeFor } from "./session";
import type { FromWorker, ToWorker } from "./derive.worker";

let worker: Worker | null | undefined;           // undefined: not tried yet; null: unavailable
let sentInk: Ink | null = null;
let seq = 0;
const waiting = new Map<number, { ink: Ink; ops: readonly Op[]; done: (m: FromWorker & { ok: true }) => void; fail: (e: Error) => void }>();
const gapMemo = new WeakMap<Ink, Gap[]>();

function getWorker(): Worker | null {
  if (worker !== undefined) return worker;
  try {
    if (typeof Worker === "undefined") return (worker = null);
    worker = new Worker(new URL("./derive.worker.ts", import.meta.url), { type: "module" });
    worker.onmessage = (e: MessageEvent<FromWorker>) => {
      const m = e.data, w = waiting.get(m.id);
      if (!w) return;
      waiting.delete(m.id);
      if (!m.ok) { w.fail(new Error(m.error)); return; }
      if (m.kind === "derive") prime(w.ink, w.ops, { design: m.design, painted: m.painted, stroke: m.stroke });
      w.done(m);
    };
    worker.onerror = () => {                      // the worker itself failed: do the work here from now on
      worker = null;
      for (const [id, w] of waiting) { waiting.delete(id); w.fail(new Error("the background worker stopped; try again")); }
    };
  } catch { worker = null; }
  return worker;
}

function send(ink: Ink, msg: (id: number) => ToWorker, ops: readonly Op[]): Promise<FromWorker & { ok: true }> | null {
  const w = getWorker();
  if (!w) return null;
  if (sentInk !== ink) { w.postMessage({ type: "ink", ink } satisfies ToWorker); sentInk = ink; }
  return new Promise((done, fail) => { const id = ++seq; waiting.set(id, { ink, ops: ops.slice(), done, fail }); w.postMessage(msg(id)); });
}

/** Resolves when derive(ink, ops) is answered from the cache, i.e. instantly. Rejects if the
 *  drawing has no enclosed areas. */
export async function deriveAsync(ink: Ink, ops: readonly Op[]): Promise<void> {
  if (isCached(ink, ops)) return;
  const p = send(ink, (id) => ({ type: "derive", id, ops: ops as Op[], stroke: strokeFor(ink) }), ops);
  if (p) { await p; return; }
  await new Promise((ok) => setTimeout(ok, 0));    // let the page show "working" first
  prime(ink, ops, computeDesign(ink, ops, strokeFor(ink)));
}

/** The manufacturability review and the gap suggestions for the current design (call after deriveAsync). */
export async function analyseAsync(ink: Ink, ops: readonly Op[]): Promise<{ review: Review; gaps: Gap[] }> {
  const p = send(ink, (id) => ({ type: "analyse", id, ops: ops as Op[] }), ops);
  if (p) { const m = await p; if (m.kind === "analyse") return { review: m.review, gaps: m.gaps }; }
  await new Promise((ok) => setTimeout(ok, 0));
  const d = derive(ink, ops);
  if (!gapMemo.has(d.ink)) gapMemo.set(d.ink, suggestGaps(d.ink));
  return { review: review(d.design, d.state), gaps: gapMemo.get(d.ink)! };
}
