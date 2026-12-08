// An original demo drawing, made in code so the repository carries no third-party art.
import { paintLine } from "./engine/raster";
import type { Ink } from "./engine/outline";
import { DEFAULT_PIECE } from "./core/piece";
import type { Pt } from "./engine/arcs";

export function demoInk(W = 3000, H = 3000): Ink {
  const d = new Uint8Array(W * H), k = W / 600;
  const ring = (cx: number, cy: number, r: number, from = 0, to = 360) => {
    const pts: Pt[] = [];
    for (let a = from; a <= to; a += 2) pts.push([(cx + r * Math.cos((a * Math.PI) / 180)) * k, (cy + r * Math.sin((a * Math.PI) / 180)) * k]);
    paintLine(d, W, H, pts, 2.5);
  };
  const line = (...p: Pt[]) => paintLine(d, W, H, p.map(([x, y]): Pt => [x * k, y * k]), 2.5);
  ring(250, 250, 150); ring(250, 310, 70); ring(200, 180, 24); ring(300, 180, 24);
  ring(205, 180, 6); ring(305, 180, 6);                       // pupils: too small to fill
  line([225, 228], [250, 238], [275, 228]);                   // mouth: a free stroke
  line([390, 190], [560, 70], [530, 300], [398, 262]);        // wing, with a gap where it meets the body
  line([120, 330], [40, 400], [128, 372]);                    // tail
  return { data: d, width: W, height: H, mm_per_px: DEFAULT_PIECE.panel_mm[0] / W };
}
