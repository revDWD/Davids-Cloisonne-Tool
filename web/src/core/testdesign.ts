// Synthetic designs for tests. No DOM. Original, trivial art only.
import { replay, type Cell, type Design, type EditState, type Pt, type Wall } from "./graph";

const mkWall = (id: string, a: number, b: number, points: Pt[], closed = false): Wall => {
  let len = 0;
  for (let i = 1; i < points.length; i++) len += Math.hypot(points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1]);
  return { id, a, b, level: 1, closed, free: a === b, length_mm: len, points };
};

/** A design made only of the given wall polylines (one cell). */
export function designFromWalls(walls: Pt[][], size: [number, number] = [300, 300], closed: boolean[] = []): { design: Design; state: EditState } {
  const cells: Cell[] = [{ id: 1, color: "#ffffff", area_mm2: size[0] * size[1], centroid: [size[0] / 2, size[1] / 2] }];
  const labels = new Int32Array(size[0] * size[1]).fill(1);
  const design: Design = {
    schema: "test", kind: "outline", window_mm: size, cells, walls: walls.map((p, i) => mkWall(`t${i}`, 1, 1, p, closed[i] ?? false)),
    default_level: 0, max_level: 1, label_map: { width: size[0], height: size[1], mm_per_px: 1, labels }, stroke_px: 2, warnings: [],
  };
  return { design, state: replay(design, []) };
}

/** An nx x ny grid of rectangular cells on a 300 x 300 mm panel, walls cut at every node. Cell colours cycle through `palette`. */
export function gridDesign(nx: number, ny: number, palette = ["#2a6fb0", "#f2ebdd", "#c0392b"]): { design: Design; state: EditState } {
  const W = 300, H = 300, cw = W / nx, ch = H / ny, id = (i: number, j: number) => j * nx + i + 1;
  const cells: Cell[] = [];
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) cells.push({ id: id(i, j), color: palette[(i + j) % palette.length], area_mm2: cw * ch, centroid: [(i + 0.5) * cw, (j + 0.5) * ch] });
  const walls: Wall[] = [];
  for (let i = 1; i < nx; i++) for (let j = 0; j < ny; j++) walls.push(mkWall(`v${i}_${j}`, id(i - 1, j), id(i, j), [[i * cw, j * ch], [i * cw, (j + 1) * ch]]));
  for (let j = 1; j < ny; j++) for (let i = 0; i < nx; i++) walls.push(mkWall(`h${i}_${j}`, id(i, j - 1), id(i, j), [[i * cw, j * ch], [(i + 1) * cw, j * ch]]));
  const labels = new Int32Array(W * H);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const onLine = x % cw === 0 && x > 0 || y % ch === 0 && y > 0;
    labels[y * W + x] = onLine ? 0 : id(Math.min(nx - 1, Math.floor(x / cw)), Math.min(ny - 1, Math.floor(y / ch)));
  }
  const design: Design = { schema: "test", kind: "outline", window_mm: [W, H], cells, walls, default_level: 0, max_level: 1, label_map: { width: W, height: H, mm_per_px: 1, labels }, stroke_px: 2, warnings: [] };
  return { design, state: replay(design, []) };
}
