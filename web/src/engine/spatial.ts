// A uniform grid over line segments, to find the nearest point on any segment within `reach`
// without scanning them all. Replaces the free-stroke end snapping loop in outline.ts, which
// compared every end with every wall segment (quadratic; 4.5 s of 8.2 s on dense art at 305 mm,
// docs/research/dct_scale.md).
import type { Pt } from "./arcs";

export class SegGrid {
  private cells = new Map<number, number[]>();
  private seg: number[] = [];                     // ax, ay, bx, by per segment
  /** `cell` should be about the query reach; a query looks at the 3 x 3 cells round the point. */
  constructor(private cell: number) {}

  private key(i: number, j: number) { return (i + 0x8000) * 0x10000 + (j + 0x8000); }

  add(a: Pt, b: Pt): void {
    const id = this.seg.length / 4, c = this.cell;
    this.seg.push(a[0], a[1], b[0], b[1]);
    const i0 = Math.floor(Math.min(a[0], b[0]) / c), i1 = Math.floor(Math.max(a[0], b[0]) / c);
    const j0 = Math.floor(Math.min(a[1], b[1]) / c), j1 = Math.floor(Math.max(a[1], b[1]) / c);
    for (let i = i0; i <= i1; i++)
      for (let j = j0; j <= j1; j++) {
        const k = this.key(i, j), l = this.cells.get(k);
        if (l) l.push(id); else this.cells.set(k, [id]);
      }
  }

  addPath(p: Pt[]): void { for (let i = 1; i < p.length; i++) this.add(p[i - 1], p[i]); }

  /** The closest point on any added segment that is nearer than `reach` (ties go to the segment added first). */
  nearest(p: Pt, reach: number): Pt | null {
    const c = this.cell, ci = Math.floor(p[0] / c), cj = Math.floor(p[1] / c), n = Math.max(1, Math.ceil(reach / c));
    let best: Pt | null = null, bd = reach, bid = Infinity;
    const s = this.seg;
    for (let i = ci - n; i <= ci + n; i++)
      for (let j = cj - n; j <= cj + n; j++) {
        const l = this.cells.get(this.key(i, j));
        if (!l) continue;
        for (const id of l) {
          const o = id * 4, ax = s[o], ay = s[o + 1], dx = s[o + 2] - ax, dy = s[o + 3] - ay, l2 = dx * dx + dy * dy;
          const t = l2 ? Math.max(0, Math.min(1, ((p[0] - ax) * dx + (p[1] - ay) * dy) / l2)) : 0;
          const qx = ax + t * dx, qy = ay + t * dy, d = Math.hypot(p[0] - qx, p[1] - qy);
          if (d < bd || (d === bd && best && id < bid)) { bd = d; best = [qx, qy]; bid = id; }
        }
      }
    return best;
  }
}
