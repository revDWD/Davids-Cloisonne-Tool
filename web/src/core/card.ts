// The whole card: blank, the three frame wires (V1's derive_frames), and the art wires in
// the window. Millimetres, origin top-left of the blank.
import { isWire, type Design, type EditState } from "./graph";

export const CARD = {
  w: 63.5, h: 88.9, r: 3.175,                // 2.5 x 3.5 in blank, measured
  wire: 0.28,                                // wire thickness, measured
  middle_inset: 3.861,                       // card edge to middle-frame centre-line, measured on the prototype
  window: { x: 8.25, y: 8.0, w: 47.0, h: 36.0 },
};

/** SVG of the card. `fillHref` is an image of the filled cells for the window (optional). */
export function cardSvg(design: Design, s: EditState, fillHref?: string, extra = ""): string {
  const { w, h, r, wire, middle_inset: m, window: win } = CARD, o = wire / 2;
  const sx = win.w / design.window_mm[0], sy = win.h / design.window_mm[1];
  const path = (pts: [number, number][]) => pts.map(([x, y], i) => `${i ? "L" : "M"}${(win.x + x * sx).toFixed(3)} ${(win.y + y * sy).toFixed(3)}`).join("");
  const wires = design.walls.filter((wl) => isWire(wl, s)).map((wl) => `<path id="${wl.id}" d="${path(wl.points)}"/>`).join("");
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="-2 -2 ${w + 4} ${h + 4}" width="${w + 4}mm" height="${h + 4}mm">
<title>Cloisonne master pattern (front view, millimetres)</title>
<rect x="0" y="0" width="${w}" height="${h}" rx="${r}" fill="#e9dcc3" stroke="#b9a988" stroke-width="0.1"/>
${fillHref ? `<image href="${fillHref}" x="${win.x}" y="${win.y}" width="${win.w}" height="${win.h}" preserveAspectRatio="none"/>` : ""}
<g id="frames" fill="none" stroke="#8a6508" stroke-width="${wire}">
<rect id="f_outer" x="${o}" y="${o}" width="${w - 2 * o}" height="${h - 2 * o}" rx="${r - o}"/>
<rect id="f_middle" x="${m}" y="${m}" width="${w - 2 * m}" height="${h - 2 * m}"/>
<rect id="f_window" x="${win.x}" y="${win.y}" width="${win.w}" height="${win.h}"/>
</g>
<g id="art" fill="none" stroke="#8a6508" stroke-width="${wire}" stroke-linecap="round" stroke-linejoin="round">${wires}</g>
${extra}</svg>`;
}
