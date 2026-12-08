// Module worker: interprets the ink and reviews the design off the main thread. The base ink is
// sent once per project ("ink"); each request carries only the ops, so a stroke costs a few
// hundred bytes, not 9 MB.
import { suggestGaps, type Gap } from "../engine/gaps";
import type { Ink } from "../engine/outline";
import { replay, type Design, type Op } from "./graph";
import { review, type Review } from "./review";
import { computeDesign, designKey } from "./session";

export type ToWorker =
  | { type: "ink"; ink: Ink }
  | { type: "derive"; id: number; ops: Op[]; stroke?: number }
  | { type: "analyse"; id: number; ops: Op[] };
export type FromWorker =
  | { id: number; ok: true; kind: "derive"; design: Design; painted: Ink; stroke: number }
  | { id: number; ok: true; kind: "analyse"; review: Review; gaps: Gap[] }
  | { id: number; ok: false; error: string };

let base: Ink | null = null;
let last: { key: string; design: Design; painted: Ink; stroke: number; gaps?: Gap[] } | null = null;
const post = (m: FromWorker, transfer: Transferable[] = []) => (self as unknown as Worker).postMessage(m, transfer);

self.onmessage = (e: MessageEvent<ToWorker>) => {
  const m = e.data;
  if (m.type === "ink") { base = m.ink; last = null; return; }
  try {
    const key = designKey(m.ops);
    if (m.type === "derive") {
      const c = computeDesign(base!, m.ops, m.stroke);
      last = { key, ...c };
      // the big arrays move to the page; the worker keeps its own copy for the review
      post({ id: m.id, ok: true, kind: "derive", design: c.design, painted: c.painted, stroke: c.stroke });
    } else {
      if (!last || last.key !== key) { const c = computeDesign(base!, m.ops, last?.stroke); last = { key, ...c }; }
      last.gaps ??= suggestGaps(last.painted);
      post({ id: m.id, ok: true, kind: "analyse", review: review(last.design, replay(last.design, m.ops)), gaps: last.gaps });
    }
  } catch (err) {
    post({ id: m.id, ok: false, error: (err as Error).message });
  }
};
