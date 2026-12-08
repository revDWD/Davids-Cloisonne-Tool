// Small raster toolkit for the outline engine. Plain typed arrays, no DOM, runs in node for tests.

/** Luma of RGBA pixels composited over white. */
export function gray(rgba: Uint8ClampedArray | Uint8Array, n: number): Uint8Array {
  const g = new Uint8Array(n);
  for (let i = 0, j = 0; i < n; i++, j += 4) {
    const a = rgba[j + 3] / 255;
    const y = 0.299 * rgba[j] + 0.587 * rgba[j + 1] + 0.114 * rgba[j + 2];
    g[i] = Math.round(y * a + 255 * (1 - a));
  }
  return g;
}

/** Separable 1-4-6-4-1 blur (sigma about 1). */
export function blur(g: Uint8Array, w: number, h: number): Uint8Array {
  const k = [1, 4, 6, 4, 1], t = new Float32Array(g.length), out = new Uint8Array(g.length);
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      let s = 0;
      for (let d = -2; d <= 2; d++) s += k[d + 2] * g[y * w + Math.min(w - 1, Math.max(0, x + d))];
      t[y * w + x] = s / 16;
    }
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      let s = 0;
      for (let d = -2; d <= 2; d++) s += k[d + 2] * t[Math.min(h - 1, Math.max(0, y + d)) * w + x];
      out[y * w + x] = Math.round(s / 16);
    }
  return out;
}

/** Otsu threshold: pixels below the returned value are the dark class. */
export function otsu(g: Uint8Array): number {
  const hist = new Float64Array(256);
  for (let i = 0; i < g.length; i++) hist[g[i]]++;
  let sum = 0;
  for (let i = 0; i < 256; i++) sum += i * hist[i];
  let wB = 0, sB = 0, best = -1, thr = 128;
  for (let t = 0; t < 256; t++) {
    wB += hist[t];
    if (!wB) continue;
    const wF = g.length - wB;
    if (!wF) break;
    sB += t * hist[t];
    const d = sB / wB - (sum - sB) / wF, v = wB * wF * d * d;
    if (v > best) { best = v; thr = t + 1; }
  }
  return thr;
}

/** 4-connected components of mask != 0. Labels start at 1; 0 = background. */
export function label4(mask: Uint8Array, w: number, h: number): { labels: Int32Array; areas: number[] } {
  const labels = new Int32Array(w * h), areas = [0], stack = new Int32Array(w * h);
  for (let s = 0; s < mask.length; s++) {
    if (!mask[s] || labels[s]) continue;
    const id = areas.length;
    let top = 0, area = 0;
    stack[top++] = s; labels[s] = id;
    while (top) {
      const p = stack[--top], x = p % w;
      area++;
      if (x > 0 && mask[p - 1] && !labels[p - 1]) { labels[p - 1] = id; stack[top++] = p - 1; }
      if (x < w - 1 && mask[p + 1] && !labels[p + 1]) { labels[p + 1] = id; stack[top++] = p + 1; }
      if (p >= w && mask[p - w] && !labels[p - w]) { labels[p - w] = id; stack[top++] = p - w; }
      if (p < w * (h - 1) && mask[p + w] && !labels[p + w]) { labels[p + w] = id; stack[top++] = p + w; }
    }
    areas.push(area);
  }
  return { labels, areas };
}

/** Give every 0 pixel the label of its nearest labelled pixel (breadth-first, so each region
 *  stays connected). Lines are thin, so the meeting line is close to their middle. */
export function nearestFill(labels: Int32Array, w: number, h: number): void {
  const q = new Int32Array(w * h);
  let head = 0, tail = 0;
  for (let i = 0; i < labels.length; i++) if (labels[i]) q[tail++] = i;
  while (head < tail) {
    const p = q[head++], x = p % w, l = labels[p];
    if (x > 0 && !labels[p - 1]) { labels[p - 1] = l; q[tail++] = p - 1; }
    if (x < w - 1 && !labels[p + 1]) { labels[p + 1] = l; q[tail++] = p + 1; }
    if (p >= w && !labels[p - w]) { labels[p - w] = l; q[tail++] = p - w; }
    if (p < w * (h - 1) && !labels[p + w]) { labels[p + w] = l; q[tail++] = p + w; }
  }
}

/** Two-pass 3-4 chamfer distance (in pixels) to the nearest pixel where feature != 0. */
export function chamfer(feature: Uint8Array, w: number, h: number): Float32Array {
  const d = new Float32Array(w * h).fill(1e9);
  for (let i = 0; i < d.length; i++) if (feature[i]) d[i] = 0;
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      const i = y * w + x;
      let v = d[i];
      if (x > 0) v = Math.min(v, d[i - 1] + 3);
      if (y > 0) {
        v = Math.min(v, d[i - w] + 3);
        if (x > 0) v = Math.min(v, d[i - w - 1] + 4);
        if (x < w - 1) v = Math.min(v, d[i - w + 1] + 4);
      }
      d[i] = v;
    }
  for (let y = h - 1; y >= 0; y--)
    for (let x = w - 1; x >= 0; x--) {
      const i = y * w + x;
      let v = d[i];
      if (x < w - 1) v = Math.min(v, d[i + 1] + 3);
      if (y < h - 1) {
        v = Math.min(v, d[i + w] + 3);
        if (x < w - 1) v = Math.min(v, d[i + w + 1] + 4);
        if (x > 0) v = Math.min(v, d[i + w - 1] + 4);
      }
      d[i] = v;
    }
  for (let i = 0; i < d.length; i++) d[i] /= 3;
  return d;
}

/** Zhang-Suen thinning to a one pixel skeleton. */
export function thin(mask: Uint8Array, w: number, h: number): Uint8Array {
  const m = Uint8Array.from(mask);
  const at = (x: number, y: number) => (x < 0 || y < 0 || x >= w || y >= h ? 0 : m[y * w + x]);
  let changed = true;
  const kill: number[] = [];
  while (changed) {
    changed = false;
    for (let pass = 0; pass < 2; pass++) {
      kill.length = 0;
      for (let y = 0; y < h; y++)
        for (let x = 0; x < w; x++) {
          if (!m[y * w + x]) continue;
          const p2 = at(x, y - 1), p3 = at(x + 1, y - 1), p4 = at(x + 1, y), p5 = at(x + 1, y + 1),
            p6 = at(x, y + 1), p7 = at(x - 1, y + 1), p8 = at(x - 1, y), p9 = at(x - 1, y - 1);
          const b = p2 + p3 + p4 + p5 + p6 + p7 + p8 + p9;
          if (b < 2 || b > 6) continue;
          const a = (!p2 && p3 ? 1 : 0) + (!p3 && p4 ? 1 : 0) + (!p4 && p5 ? 1 : 0) + (!p5 && p6 ? 1 : 0) +
            (!p6 && p7 ? 1 : 0) + (!p7 && p8 ? 1 : 0) + (!p8 && p9 ? 1 : 0) + (!p9 && p2 ? 1 : 0);
          if (a !== 1) continue;
          if (pass === 0 ? p2 * p4 * p6 === 0 && p4 * p6 * p8 === 0 : p2 * p4 * p8 === 0 && p2 * p6 * p8 === 0)
            kill.push(y * w + x);
        }
      for (const i of kill) m[i] = 0;
      if (kill.length) changed = true;
    }
  }
  return m;
}

/** Paint a round-capped line of the given radius (pixels) into a mask. */
export function paintLine(mask: Uint8Array, w: number, h: number, pts: [number, number][], radius: number, value = 1): void {
  const r = Math.max(0.5, radius), r2 = r * r;
  const disc = (cx: number, cy: number) => {
    for (let y = Math.max(0, Math.floor(cy - r)); y <= Math.min(h - 1, Math.ceil(cy + r)); y++)
      for (let x = Math.max(0, Math.floor(cx - r)); x <= Math.min(w - 1, Math.ceil(cx + r)); x++)
        if ((x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r2) mask[y * w + x] = value;
  };
  if (pts.length === 1) disc(pts[0][0], pts[0][1]);
  for (let i = 1; i < pts.length; i++) {
    const [x0, y0] = pts[i - 1], [x1, y1] = pts[i];
    const n = Math.max(1, Math.ceil(Math.hypot(x1 - x0, y1 - y0) / 0.5));
    for (let k = 0; k <= n; k++) disc(x0 + ((x1 - x0) * k) / n, y0 + ((y1 - y0) * k) / n);
  }
}
