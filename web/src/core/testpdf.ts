// Test helpers for PDF output: a minimal structural parse. No DOM.
import { expect } from "vitest";

export const txt = (b: Uint8Array) => new TextDecoder("latin1").decode(b);

/** A minimal structural parse: header, every xref offset points at "N 0 obj", trailer, page boxes. */
export function parsePdf(bytes: Uint8Array) {
  const s = txt(bytes);
  expect(s.startsWith("%PDF-1.4")).toBe(true);
  expect(s.trimEnd().endsWith("%%EOF")).toBe(true);
  const sx = Number(/startxref\n(\d+)\n%%EOF/.exec(s)![1]);
  expect(s.slice(sx, sx + 4)).toBe("xref");
  const m = /xref\n0 (\d+)\n/.exec(s.slice(sx))!, n = Number(m[1]);
  const body = s.slice(sx + m[0].length).split("\n");
  const offs: number[] = [];
  for (let i = 1; i < n; i++) offs.push(Number(body[i].slice(0, 10)));
  offs.forEach((o, i) => expect(s.slice(o, o + `${i + 1} 0 obj`.length)).toBe(`${i + 1} 0 obj`));
  expect(Number(/\/Size (\d+)/.exec(s)![1])).toBe(n);
  const boxes = [...s.matchAll(/\/MediaBox \[0 0 ([\d.]+) ([\d.]+)\]/g)].map((x) => [Number(x[1]), Number(x[2])] as [number, number]);
  return { n, boxes, text: s };
}


export const same = (a: Uint8Array, b: Uint8Array) => a.length === b.length && a.every((v, i) => v === b[i]);
export const sha256 = async (b: Uint8Array) => [...new Uint8Array(await crypto.subtle.digest("SHA-256", b as Uint8Array<ArrayBuffer>))].map((x) => x.toString(16).padStart(2, "0")).join("");
