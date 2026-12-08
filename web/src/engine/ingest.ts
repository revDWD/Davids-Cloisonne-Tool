// Picture -> ink mask. The source must be a clean, high-resolution outline; this does not
// try to rescue poor input, it says so.
import { blur, gray, otsu } from "./raster";
import { DEFAULT_PIECE, type Piece } from "../core/piece";
import type { Ink } from "./outline";

// Width of the selection in source pixels. ASSUMED, scaled from the card app's 600 / 300 px for a 47 mm window
// (about 13 px/mm) to a 300 mm panel: 1500 px is 5 px/mm; the stability test held 99.6 % of cells down to 5 px/mm for 0.3 mm lines (measured, dct_scale.md).
export const QUALITY = { good_px: 1500, min_px: 800 };

export interface Warning { code: string; message: string }

export function quality(sourcePx: number, vector: boolean): { level: "ok" | "warn" | "block"; message: string } {
  if (vector) return { level: "ok", message: "Vector outline: resolution is not a concern." };
  const px = Math.round(sourcePx);
  if (px >= QUALITY.good_px) return { level: "ok", message: `Selection is ${px} px wide. Good.` };
  if (px >= QUALITY.min_px) return { level: "warn", message: `Selection is only ${px} px wide. ${QUALITY.good_px} px or more is needed for reliable results: expect wobbly lines and gaps.` };
  return { level: "block", message: `Selection is only ${px} px wide. That is too small to work from: lines run together and do not close. Find a larger version of the outline (${QUALITY.good_px} px or more across this area) or an SVG.` };
}

/** rgba: the selection resampled to width x height (the working size), which maps onto the piece's panel. */
export function inkFromRGBA(rgba: Uint8ClampedArray | Uint8Array, width: number, height: number, piece: Piece = DEFAULT_PIECE): { ink: Ink; warnings: Warning[] } {
  const n = width * height, raw = gray(rgba, n), g = blur(raw, width, height), thr = otsu(g);
  const data = new Uint8Array(n);
  let dark = 0;
  for (let i = 0; i < n; i++) if (g[i] < thr) { data[i] = 1; dark++; }
  if (dark > n / 2) { for (let i = 0; i < n; i++) data[i] ^= 1; dark = n - dark; }       // light lines on dark
  const warnings: Warning[] = [];
  // an outline is two-level and has no colour
  const hist = new Uint32Array(256);
  let sat = 0;
  for (let i = 0, j = 0; i < n; i++, j += 4) {
    hist[raw[i]]++;
    const mx = Math.max(rgba[j], rgba[j + 1], rgba[j + 2]), mn = Math.min(rgba[j], rgba[j + 1], rgba[j + 2]);
    sat += mx ? (mx - mn) / mx : 0;
  }
  const pct = (p: number) => { let c = 0; for (let v = 0; v < 256; v++) { c += hist[v]; if (c >= p * n) return v; } return 255; };
  const lo = pct(0.02), hi = pct(0.98);
  let mid = 0;
  for (let v = Math.ceil(lo + 0.25 * (hi - lo)); v < lo + 0.75 * (hi - lo); v++) mid += hist[v];
  if (mid / n > 0.2 || sat / n > 0.15)
    warnings.push({ code: "not_an_outline", message: "This looks like colour or shaded artwork, not a line drawing. Use a black-and-white outline." });
  else if (dark / n < 0.005 || dark / n > 0.45)
    warnings.push({ code: "not_an_outline", message: `This does not look like a line drawing (${((100 * dark) / n).toFixed(0)} % of it is line).` });
  return { ink: { data, width, height, mm_per_px: piece.panel_mm[0] / width }, warnings };
}
