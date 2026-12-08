// ../../../../../../../home/user/pokecloisonne_v2/web/src/engine/raster.ts
function label4(mask, w, h) {
  const labels = new Int32Array(w * h), areas = [0], stack = new Int32Array(w * h);
  for (let s = 0; s < mask.length; s++) {
    if (!mask[s] || labels[s]) continue;
    const id = areas.length;
    let top = 0, area = 0;
    stack[top++] = s;
    labels[s] = id;
    while (top) {
      const p = stack[--top], x = p % w;
      area++;
      if (x > 0 && mask[p - 1] && !labels[p - 1]) {
        labels[p - 1] = id;
        stack[top++] = p - 1;
      }
      if (x < w - 1 && mask[p + 1] && !labels[p + 1]) {
        labels[p + 1] = id;
        stack[top++] = p + 1;
      }
      if (p >= w && mask[p - w] && !labels[p - w]) {
        labels[p - w] = id;
        stack[top++] = p - w;
      }
      if (p < w * (h - 1) && mask[p + w] && !labels[p + w]) {
        labels[p + w] = id;
        stack[top++] = p + w;
      }
    }
    areas.push(area);
  }
  return { labels, areas };
}
function nearestFill(labels, w, h) {
  const q = new Int32Array(w * h);
  let head = 0, tail = 0;
  for (let i = 0; i < labels.length; i++) if (labels[i]) q[tail++] = i;
  while (head < tail) {
    const p = q[head++], x = p % w, l = labels[p];
    if (x > 0 && !labels[p - 1]) {
      labels[p - 1] = l;
      q[tail++] = p - 1;
    }
    if (x < w - 1 && !labels[p + 1]) {
      labels[p + 1] = l;
      q[tail++] = p + 1;
    }
    if (p >= w && !labels[p - w]) {
      labels[p - w] = l;
      q[tail++] = p - w;
    }
    if (p < w * (h - 1) && !labels[p + w]) {
      labels[p + w] = l;
      q[tail++] = p + w;
    }
  }
}
function chamfer(feature, w, h) {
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
function thin(mask, w, h) {
  const m = Uint8Array.from(mask);
  const at = (x, y) => x < 0 || y < 0 || x >= w || y >= h ? 0 : m[y * w + x];
  let changed = true;
  const kill = [];
  while (changed) {
    changed = false;
    for (let pass = 0; pass < 2; pass++) {
      kill.length = 0;
      for (let y = 0; y < h; y++)
        for (let x = 0; x < w; x++) {
          if (!m[y * w + x]) continue;
          const p2 = at(x, y - 1), p3 = at(x + 1, y - 1), p4 = at(x + 1, y), p5 = at(x + 1, y + 1), p6 = at(x, y + 1), p7 = at(x - 1, y + 1), p8 = at(x - 1, y), p9 = at(x - 1, y - 1);
          const b = p2 + p3 + p4 + p5 + p6 + p7 + p8 + p9;
          if (b < 2 || b > 6) continue;
          const a = (!p2 && p3 ? 1 : 0) + (!p3 && p4 ? 1 : 0) + (!p4 && p5 ? 1 : 0) + (!p5 && p6 ? 1 : 0) + (!p6 && p7 ? 1 : 0) + (!p7 && p8 ? 1 : 0) + (!p8 && p9 ? 1 : 0) + (!p9 && p2 ? 1 : 0);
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
function paintLine(mask, w, h, pts, radius, value = 1) {
  const r = Math.max(0.5, radius), r2 = r * r;
  const disc = (cx, cy) => {
    for (let y = Math.max(0, Math.floor(cy - r)); y <= Math.min(h - 1, Math.ceil(cy + r)); y++)
      for (let x = Math.max(0, Math.floor(cx - r)); x <= Math.min(w - 1, Math.ceil(cx + r)); x++)
        if ((x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r2) mask[y * w + x] = value;
  };
  if (pts.length === 1) disc(pts[0][0], pts[0][1]);
  for (let i = 1; i < pts.length; i++) {
    const [x0, y0] = pts[i - 1], [x1, y1] = pts[i];
    const n = Math.max(1, Math.ceil(Math.hypot(x1 - x0, y1 - y0) / 0.5));
    for (let k = 0; k <= n; k++) disc(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n);
  }
}

// gen.ts
function rng(seed2) {
  let s = seed2 >>> 0;
  return () => {
    s = s + 1831565813 >>> 0;
    let t2 = s;
    t2 = Math.imul(t2 ^ t2 >>> 15, t2 | 1);
    t2 ^= t2 + Math.imul(t2 ^ t2 >>> 7, t2 | 61);
    return ((t2 ^ t2 >>> 14) >>> 0) / 4294967296;
  };
}
function drawing(Wmm, Hmm, seed2 = 1, density = 1) {
  const R2 = rng(seed2), lines = [];
  const area = Wmm * Hmm, nb = Math.max(2, Math.round(area / 1e3 * density)), nf = Math.round(area / 2500 * density);
  let leaves = 0;
  const leaf = (bx, by, ang, L) => {
    const w = L * (0.32 + 0.12 * R2()), n = 14, up = [], dn = [], rib = [];
    const c = Math.cos(ang), s = Math.sin(ang), bend = (R2() - 0.5) * 0.25 * L;
    for (let i = 0; i <= n; i++) {
      const t2 = i / n, off = Math.sin(Math.PI * t2) ** 0.8 * w / 2, bd = Math.sin(Math.PI * t2) * bend;
      const ax = t2 * L, ay = bd;
      const pt = (o) => [bx + c * ax - s * (ay + o), by + s * ax + c * (ay + o)];
      up.push(pt(off));
      dn.push(pt(-off));
      rib.push(pt(0));
    }
    lines.push([...up, ...dn.reverse(), up[0]]);
    if (R2() < 0.85) lines.push(R2() < 0.7 ? rib : rib.slice(0, Math.round(n * 0.75)));
    leaves++;
  };
  for (let b = 0; b < nb; b++) {
    let x = R2() * Wmm, y = R2() * Hmm, a = R2() * 2 * Math.PI;
    const len = 50 + 40 * R2(), br = [[x, y]];
    let da = 0, side = 1, next = 4 + 4 * R2();
    for (let d = 0; d < len; d += 1) {
      da = 0.9 * da + (R2() - 0.5) * 0.06;
      a += da;
      x += Math.cos(a);
      y += Math.sin(a);
      br.push([x, y]);
      if (d >= next) {
        leaf(x, y, a + side * (0.6 + 0.4 * R2()), 9 + 7 * R2());
        side = -side;
        next += 6 + 6 * R2();
      }
    }
    leaf(x, y, a, 11 + 5 * R2());
    lines.push(br);
  }
  for (let f = 0; f < nf; f++) {
    const cx = R2() * Wmm, cy = R2() * Hmm, r0 = 2 + R2(), pr = 5 + 3 * R2(), a0 = R2() * 6.28;
    const ring = [];
    for (let i = 0; i <= 24; i++) ring.push([cx + r0 * Math.cos(i * Math.PI / 12), cy + r0 * Math.sin(i * Math.PI / 12)]);
    lines.push(ring);
    for (let k = 0; k < 5; k++) {
      const a = a0 + k * 2 * Math.PI / 5, p = [];
      for (let i = 0; i <= 20; i++) {
        const t2 = i / 20 * 2 * Math.PI, u = Math.cos(t2) * pr / 2 + pr / 2 + r0 * 0.6, v = Math.sin(t2) * pr * 0.32;
        p.push([cx + Math.cos(a) * u - Math.sin(a) * v, cy + Math.sin(a) * u + Math.cos(a) * v]);
      }
      lines.push(p);
    }
  }
  return { lines, leaves, branches: nb, flowers: nf };
}
function rasterise(d, Wmm, Hmm, ppm2, lineMm = 0.3) {
  const w = Math.round(Wmm * ppm2), h = Math.round(Hmm * ppm2), data = new Uint8Array(w * h);
  for (const l of d.lines) paintLine(data, w, h, l.map(([x, y]) => [x * ppm2, y * ppm2]), Math.max(0.75, lineMm * ppm2 / 2));
  return { data, width: w, height: h, mm_per_px: 1 / ppm2 };
}

// ../../../../../../../home/user/pokecloisonne_v2/web/src/engine/arcs.ts
function traceArcs(labels, w, h) {
  const W2 = w + 2, H2 = h + 2;
  const lab = new Int32Array(W2 * H2);
  for (let y = 0; y < h; y++) lab.set(labels.subarray(y * w, y * w + w), (y + 1) * W2 + 1);
  const VW = W2 + 1, nV = VW * (H2 + 1);
  const nbr = new Int32Array(nV * 4).fill(-1), pa = new Int32Array(nV * 4), pb = new Int32Array(nV * 4);
  const deg = new Uint8Array(nV), used = new Uint8Array(nV * 4);
  const link = (u, v, a, b) => {
    if (a > b) {
      const t2 = a;
      a = b;
      b = t2;
    }
    for (const [s, t2] of [[u, v], [v, u]]) {
      const k = s * 4 + deg[s]++;
      nbr[k] = t2;
      pa[k] = a;
      pb[k] = b;
    }
  };
  for (let y = 0; y < H2; y++)
    for (let x = 0; x < W2; x++) {
      const l = lab[y * W2 + x];
      if (x + 1 < W2 && lab[y * W2 + x + 1] !== l) link(y * VW + x + 1, (y + 1) * VW + x + 1, l, lab[y * W2 + x + 1]);
      if (y + 1 < H2 && lab[(y + 1) * W2 + x] !== l) link((y + 1) * VW + x, (y + 1) * VW + x + 1, l, lab[(y + 1) * W2 + x]);
    }
  const isNode = (v) => deg[v] !== 2 || pa[v * 4] !== pa[v * 4 + 1] || pb[v * 4] !== pb[v * 4 + 1];
  const mark = (u, v) => {
    for (let k = 0; k < deg[u]; k++) if (nbr[u * 4 + k] === v) used[u * 4 + k] = 1;
    for (let k = 0; k < deg[v]; k++) if (nbr[v * 4 + k] === u) used[v * 4 + k] = 1;
  };
  const xy = (v) => [v % VW - 1, Math.floor(v / VW) - 1];
  const arcs = [];
  const walk = (start, slot, island) => {
    const a = pa[slot], b = pb[slot];
    const pts = [xy(start)];
    let prev = start, cur = nbr[slot];
    mark(prev, cur);
    pts.push(xy(cur));
    while (!isNode(cur) && cur !== start) {
      const nx = nbr[cur * 4] !== prev ? nbr[cur * 4] : nbr[cur * 4 + 1];
      mark(cur, nx);
      prev = cur;
      cur = nx;
      pts.push(xy(cur));
    }
    arcs.push({ a, b, pts, island });
  };
  for (let v = 0; v < nV; v++)
    if (deg[v] && isNode(v)) {
      for (let k = 0; k < deg[v]; k++) if (!used[v * 4 + k]) walk(v, v * 4 + k, false);
    }
  for (let v = 0; v < nV; v++)
    for (let k = 0; k < deg[v]; k++) if (!used[v * 4 + k]) walk(v, v * 4 + k, true);
  return arcs;
}
var same = (p, q) => p[0] === q[0] && p[1] === q[1];
function simplify(pts, tol) {
  if (pts.length < 3) return pts;
  if (same(pts[0], pts[pts.length - 1])) {
    let far = 0, best = -1;
    pts.forEach((p, i) => {
      const d = (p[0] - pts[0][0]) ** 2 + (p[1] - pts[0][1]) ** 2;
      if (d > best) {
        best = d;
        far = i;
      }
    });
    if (far === 0 || far === pts.length - 1) return pts;
    const out2 = [...simplify(pts.slice(0, far + 1), tol).slice(0, -1), ...simplify(pts.slice(far), tol)];
    return out2.length >= 4 ? out2 : pts;
  }
  const keep = new Uint8Array(pts.length);
  keep[0] = keep[pts.length - 1] = 1;
  const stack = [[0, pts.length - 1]];
  while (stack.length) {
    const [i, j] = stack.pop();
    if (j <= i + 1) continue;
    const dx = pts[j][0] - pts[i][0], dy = pts[j][1] - pts[i][1], n = Math.hypot(dx, dy);
    let k = -1, dmax = tol;
    for (let m = i + 1; m < j; m++) {
      const ex = pts[m][0] - pts[i][0], ey = pts[m][1] - pts[i][1];
      const d = n > 0 ? Math.abs(ex * dy - ey * dx) / n : Math.hypot(ex, ey);
      if (d > dmax) {
        dmax = d;
        k = m;
      }
    }
    if (k >= 0) {
      keep[k] = 1;
      stack.push([i, k], [k, j]);
    }
  }
  return pts.filter((_, i) => keep[i]);
}
function chaikin(pts, rounds = 2, island = false) {
  const closed = island && pts.length > 3;
  for (let r = 0; r < rounds && pts.length >= 3; r++) {
    const mid2 = [];
    for (let i = 0; i + 1 < pts.length; i++) {
      const [ax, ay] = pts[i], [bx, by] = pts[i + 1];
      mid2.push([0.75 * ax + 0.25 * bx, 0.75 * ay + 0.25 * by], [0.25 * ax + 0.75 * bx, 0.25 * ay + 0.75 * by]);
    }
    pts = closed ? [...mid2, mid2[0]] : [pts[0], ...mid2, pts[pts.length - 1]];
  }
  return pts;
}
var length = (pts) => pts.reduce((t2, p, i) => i ? t2 + Math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]) : 0, 0);

// ../../../../../../../home/user/pokecloisonne_v2/web/src/engine/smooth.ts
var STEP = 0.1;
var CORNER_SPAN = 1;
var RADIUS_SCALE = 0.5;
var SIMPLIFY_TOL = 5e-3;
var MAX_RADIUS = 1e3;
var EPS = 1e-9;
function clean(pts, closed) {
  const c = [];
  for (const p of pts) {
    if (!Number.isFinite(p[0]) || !Number.isFinite(p[1])) continue;
    const q = c[c.length - 1];
    if (!q || Math.hypot(p[0] - q[0], p[1] - q[1]) > EPS) c.push([p[0], p[1]]);
  }
  if (closed && c.length > 1) {
    const a = c[0], b = c[c.length - 1];
    if (Math.hypot(a[0] - b[0], a[1] - b[1]) > EPS) c.push([a[0], a[1]]);
    else c[c.length - 1] = [a[0], a[1]];
  }
  return c;
}
function polyLength(c) {
  let t2 = 0;
  for (let i = 1; i < c.length; i++) t2 += Math.hypot(c[i][0] - c[i - 1][0], c[i][1] - c[i - 1][1]);
  return t2;
}
function resample(c, closed, h) {
  const m = c.length;
  const cum = new Float64Array(m);
  for (let i = 1; i < m; i++) cum[i] = cum[i - 1] + Math.hypot(c[i][0] - c[i - 1][0], c[i][1] - c[i - 1][1]);
  const L = cum[m - 1];
  const n = Math.max(closed ? 4 : 2, Math.round(L / h));
  const step = L / n;
  const N = closed ? n : n + 1;
  const x = new Float64Array(N), y = new Float64Array(N);
  let j = 0;
  for (let i = 0; i < N; i++) {
    if (!closed && i === N - 1) {
      x[i] = c[m - 1][0];
      y[i] = c[m - 1][1];
      break;
    }
    const s = i * step;
    while (j < m - 2 && cum[j + 1] < s) j++;
    const sl = cum[j + 1] - cum[j];
    const t2 = sl > 0 ? Math.min(1, Math.max(0, (s - cum[j]) / sl)) : 0;
    x[i] = c[j][0] + t2 * (c[j + 1][0] - c[j][0]);
    y[i] = c[j][1] + t2 * (c[j + 1][1] - c[j][1]);
  }
  return { x, y, N, step, L };
}
function detectCorners(x, y, N, closed, step, cornerDeg) {
  const flagged = new Uint8Array(N);
  const k = Math.max(1, Math.round(CORNER_SPAN / step));
  if (closed ? N <= 2 * k + 1 : N < 2 * Math.ceil(k / 2) + 3) return { peaks: [], flagged };
  const thr = cornerDeg * Math.PI / 180;
  const turn = new Float64Array(N);
  const kmin = Math.ceil(k / 2);
  for (let i = 0; i < N; i++) {
    let a, b;
    if (closed) {
      a = (i - k + N * 4) % N;
      b = (i + k) % N;
    } else {
      const ke = Math.min(k, i, N - 1 - i);
      if (ke < kmin) continue;
      a = i - ke;
      b = i + ke;
    }
    const ax = x[i] - x[a], ay = y[i] - y[a], bx = x[b] - x[i], by = y[b] - y[i];
    const la = Math.hypot(ax, ay), lb = Math.hypot(bx, by);
    if (la < EPS || lb < EPS) continue;
    const cs = Math.max(-1, Math.min(1, (ax * bx + ay * by) / (la * lb)));
    turn[i] = Math.acos(cs);
    if (turn[i] > thr) flagged[i] = 1;
  }
  const peaks = [];
  let s0 = 0;
  if (closed) {
    s0 = -1;
    for (let i = 0; i < N; i++) if (!flagged[i]) {
      s0 = i;
      break;
    }
    if (s0 < 0) {
      let bi = 0;
      for (let i = 1; i < N; i++) if (turn[i] > turn[bi]) bi = i;
      return { peaks: [bi], flagged };
    }
  }
  let cluster = [];
  const flush = () => {
    if (!cluster.length) return;
    let mx = -1;
    for (const i of cluster) mx = Math.max(mx, turn[i]);
    const ties = cluster.filter((i) => turn[i] >= mx - 1e-9);
    peaks.push(ties[Math.floor(ties.length / 2)]);
    cluster = [];
  };
  for (let t2 = 0; t2 < N; t2++) {
    const i = closed ? (s0 + t2) % N : t2;
    if (flagged[i]) cluster.push(i);
    else flush();
  }
  flush();
  peaks.sort((a, b) => a - b);
  return { peaks, flagged };
}
function radiusAt(px, py, i, k, m, cyc) {
  let a, b;
  if (cyc) {
    a = ((i - k) % m + m) % m;
    b = (i + k) % m;
  } else {
    const ke = Math.min(k, i, m - 1 - i);
    if (ke < 2) return Infinity;
    a = i - ke;
    b = i + ke;
  }
  const x0 = px[a], y0 = py[a], x1 = px[i], y1 = py[i], x2 = px[b], y2 = py[b];
  const area2 = Math.abs((x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0));
  if (area2 < 1e-12) return Infinity;
  const r = Math.hypot(x1 - x0, y1 - y0) * Math.hypot(x2 - x1, y2 - y1) * Math.hypot(x2 - x0, y2 - y0) / (2 * area2);
  return Number.isFinite(r) ? r : Infinity;
}
function gaussPiece(px, py, m, cyc, sig) {
  let R2 = Math.ceil(3 * sig);
  R2 = cyc ? Math.min(R2, Math.floor((m - 1) / 2)) : Math.min(R2, m - 1);
  if (R2 < 1 || !cyc && m < 3) return;
  const w = new Float64Array(R2 + 1);
  let tot = 0;
  for (let j = 0; j <= R2; j++) {
    w[j] = Math.exp(-j * j / (2 * sig * sig));
    tot += j ? 2 * w[j] : w[j];
  }
  for (let j = 0; j <= R2; j++) w[j] /= tot;
  const nx = new Float64Array(m), ny = new Float64Array(m);
  const last = m - 1;
  for (let i = 0; i < m; i++) {
    if (!cyc && (i === 0 || i === last)) {
      nx[i] = px[i];
      ny[i] = py[i];
      continue;
    }
    let sx = 0, sy = 0;
    for (let j = -R2; j <= R2; j++) {
      const idx = i + j;
      let vx, vy;
      if (cyc) {
        const q = (idx % m + m) % m;
        vx = px[q];
        vy = py[q];
      } else if (idx < 0) {
        vx = 2 * px[0] - px[-idx];
        vy = 2 * py[0] - py[-idx];
      } else if (idx > last) {
        const q = 2 * last - idx;
        vx = 2 * px[last] - px[q];
        vy = 2 * py[last] - py[q];
      } else {
        vx = px[idx];
        vy = py[idx];
      }
      const ww = w[Math.abs(j)];
      sx += ww * vx;
      sy += ww * vy;
    }
    nx[i] = sx;
    ny[i] = sy;
  }
  px.set(nx);
  py.set(ny);
}
function relaxPiece(px, py, m, cyc, k, minR) {
  if (m < 5) return;
  for (let pass = 0; pass < 80; pass++) {
    const mask = new Uint8Array(m);
    let any = false;
    for (let i = 0; i < m; i++) {
      if (!cyc && (i === 0 || i === m - 1)) continue;
      if (radiusAt(px, py, i, k, m, cyc) < minR) {
        any = true;
        for (let d = -k; d <= k; d++) {
          const q = cyc ? ((i + d) % m + m) % m : i + d;
          if (q >= (cyc ? 0 : 1) && q <= (cyc ? m - 1 : m - 2)) mask[q] = 1;
        }
      }
    }
    if (!any) return;
    const nx = Float64Array.from(px), ny = Float64Array.from(py);
    for (let i = 0; i < m; i++) {
      if (!mask[i]) continue;
      let a = i - k, b = i + k;
      if (cyc) {
        a = (a % m + m) % m;
        b %= m;
      } else {
        a = Math.max(0, a);
        b = Math.min(m - 1, b);
      }
      nx[i] = (px[a] + 2 * px[i] + px[b]) / 4;
      ny[i] = (py[a] + 2 * py[i] + py[b]) / 4;
    }
    px.set(nx);
    py.set(ny);
  }
}
function smoothPath(pts, closed, opts = {}) {
  const sigma = opts.sigma_mm ?? 0.35;
  const minR = opts.min_radius_mm ?? 0.8;
  const maxShift = opts.max_shift_mm ?? 0.3;
  const cornerDeg = opts.corner_deg ?? 55;
  const unchanged = () => pts.map((p) => [p[0], p[1]]);
  if (pts.length < 3) return unchanged();
  const c = clean(pts, closed);
  if (c.length < (closed ? 4 : 3) || polyLength(c) < 0.5) return unchanged();
  const m = c.length;
  const cum = new Float64Array(m);
  for (let i = 1; i < m; i++) cum[i] = cum[i - 1] + Math.hypot(c[i][0] - c[i - 1][0], c[i][1] - c[i - 1][1]);
  const S = resample(c, closed, STEP);
  const { N, step } = S;
  const x = S.x, y = S.y;
  const det = detectCorners(x, y, N, closed, step, cornerDeg);
  const corners = det.peaks.filter((i) => closed || i > 0 && i < N - 1);
  for (const i of corners) {
    let bd = Infinity, bv = -1;
    for (let v = 0; v < m; v++) {
      const d = Math.hypot(c[v][0] - x[i], c[v][1] - y[i]);
      if (d < bd) {
        bd = d;
        bv = v;
      }
    }
    if (bv >= 0 && bd <= step) {
      x[i] = c[bv][0];
      y[i] = c[bv][1];
    }
  }
  const ox = Float64Array.from(x), oy = Float64Array.from(y);
  const sig = Math.max(0.01, sigma / step);
  const kr = 3;
  const pieces = [];
  const smoothSub = (start, len, cyc) => {
    const px = new Float64Array(len), py = new Float64Array(len);
    for (let t2 = 0; t2 < len; t2++) {
      const q = (start + t2) % N;
      px[t2] = x[q];
      py[t2] = y[q];
    }
    if (sigma > 0) gaussPiece(px, py, len, cyc, sig);
    if (minR > 0) relaxPiece(px, py, len, cyc, kr, minR);
    const lo = cyc ? 0 : 1, hi = cyc ? len : len - 1;
    for (let t2 = lo; t2 < hi; t2++) {
      const q = (start + t2) % N;
      ox[q] = px[t2];
      oy[q] = py[t2];
    }
  };
  const wholeRing = closed && corners.length === 0;
  if (wholeRing) smoothSub(0, N, true);
  else if (!closed) {
    const fx = [0, ...corners, N - 1];
    for (let j = 0; j + 1 < fx.length; j++) {
      pieces.push([fx[j], fx[j + 1] - fx[j] + 1, 0]);
      smoothSub(fx[j], fx[j + 1] - fx[j] + 1, false);
    }
  } else {
    for (let j = 0; j < corners.length; j++) {
      const a = corners[j], b = corners[(j + 1) % corners.length];
      const len = ((b - a + N) % N || N) + 1;
      pieces.push([a, len, 0]);
      smoothSub(a, len, false);
    }
  }
  const nseg = m - 1;
  const segLen = (j) => cum[j + 1] - cum[j];
  const segDist = (px, py, j) => {
    const ax = c[j][0], ay = c[j][1], dx = c[j + 1][0] - ax, dy = c[j + 1][1] - ay;
    const l2 = dx * dx + dy * dy;
    const t2 = l2 > 0 ? Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / l2)) : 0;
    return Math.hypot(px - (ax + t2 * dx), py - (ay + t2 * dy));
  };
  const devAt = (px, py, s) => {
    let lo = 0, hi = nseg - 1;
    while (lo < hi) {
      const mid2 = lo + hi + 1 >> 1;
      if (cum[mid2] <= s) lo = mid2;
      else hi = mid2 - 1;
    }
    const jc = lo, W2 = 1 + maxShift;
    let best = segDist(px, py, jc);
    let cnt = 1, acc = s - cum[jc], j = jc;
    while (cnt < nseg) {
      j--;
      if (j < 0) {
        if (!closed) break;
        j = nseg - 1;
      }
      if (acc > W2) break;
      best = Math.min(best, segDist(px, py, j));
      acc += segLen(j);
      cnt++;
    }
    acc = cum[jc + 1] - s;
    j = jc;
    while (cnt < nseg) {
      j++;
      if (j >= nseg) {
        if (!closed) break;
        j = 0;
      }
      if (acc > W2) break;
      best = Math.min(best, segDist(px, py, j));
      acc += segLen(j);
      cnt++;
    }
    return best;
  };
  const lim = maxShift * 0.999;
  for (let i = 0; i < N; i++) {
    if (ox[i] === x[i] && oy[i] === y[i]) continue;
    const s = Math.min(S.L, i * step);
    if (devAt(ox[i], oy[i], s) <= lim) continue;
    const dx = ox[i] - x[i], dy = oy[i] - y[i];
    let t2 = 1, ok = false;
    for (let it = 0; it < 8; it++) {
      t2 *= 0.6;
      if (devAt(x[i] + t2 * dx, y[i] + t2 * dy, s) <= lim) {
        ok = true;
        break;
      }
    }
    if (!ok) t2 = 0;
    ox[i] = x[i] + t2 * dx;
    oy[i] = y[i] + t2 * dy;
  }
  const take = (start, len) => {
    const a = [];
    for (let t2 = 0; t2 < len; t2++) {
      const q = (start + t2) % N;
      a.push([ox[q], oy[q]]);
    }
    return a;
  };
  let out2;
  if (wholeRing) {
    out2 = simplify(take(0, N + 1), SIMPLIFY_TOL);
  } else {
    out2 = [];
    pieces.forEach(([start, len], j) => {
      const sp = simplify(take(start, len), SIMPLIFY_TOL);
      out2.push(...j ? sp.slice(1) : sp);
    });
    if (closed) {
      const f = out2[0];
      out2[out2.length - 1] = [f[0], f[1]];
    }
  }
  if (out2.length < (closed ? 4 : 2)) out2 = take(0, closed ? N : N).concat(closed ? [[ox[0], oy[0]]] : []);
  if (!closed) {
    out2[0] = [c[0][0], c[0][1]];
    out2[out2.length - 1] = [c[m - 1][0], c[m - 1][1]];
  } else {
    out2[0] = [out2[0][0], out2[0][1]];
    out2[out2.length - 1] = [out2[0][0], out2[0][1]];
  }
  return out2;
}
function pathMetrics(pts, closed, opts = {}) {
  const minR = opts.min_radius_mm ?? 0.8;
  const cornerDeg = opts.corner_deg ?? 55;
  const c = clean(pts, closed);
  const length_mm = c.length > 1 ? polyLength(c) : 0;
  const none = { length_mm, corners: 0, min_radius_mm: MAX_RADIUS, tight_mm: 0 };
  if (pts.length < 3 || c.length < (closed ? 4 : 3) || length_mm < 0.5) return none;
  const S = resample(c, closed, STEP / 2);
  const { N, step, x, y } = S;
  const det = detectCorners(x, y, N, closed, step, cornerDeg);
  const peaks = closed ? det.peaks : det.peaks.filter((i) => i > 0 && i < N - 1);
  const kr = Math.max(2, Math.round(RADIUS_SCALE / step));
  const excl = new Uint8Array(N);
  for (let i = 0; i < N; i++) if (det.flagged[i]) excl[i] = 1;
  for (const p of peaks) {
    for (let d = -kr; d <= kr; d++) {
      const q = closed ? ((p + d) % N + N) % N : p + d;
      if (q >= 0 && q < N) excl[q] = 1;
    }
  }
  const sx = Float64Array.from(x), sy = Float64Array.from(y);
  gaussPiece(sx, sy, N, closed, 0.25 / step);
  const kap = new Float64Array(N);
  for (let i = 0; i < N; i++) {
    let a, b;
    if (closed) {
      a = ((i - kr) % N + N) % N;
      b = (i + kr) % N;
    } else {
      if (i < kr || i > N - 1 - kr) continue;
      a = i - kr;
      b = i + kr;
    }
    const cr = (sx[i] - sx[a]) * (sy[b] - sy[a]) - (sy[i] - sy[a]) * (sx[b] - sx[a]);
    const d = Math.hypot(sx[i] - sx[a], sy[i] - sy[a]) * Math.hypot(sx[b] - sx[i], sy[b] - sy[i]) * Math.hypot(sx[b] - sx[a], sy[b] - sy[a]);
    kap[i] = d > EPS ? 2 * cr / d : 0;
  }
  const w = Math.max(1, Math.round(0.15 / step));
  let minRad = MAX_RADIUS, tight = 0;
  for (let i = 0; i < N; i++) {
    if (excl[i]) continue;
    if (!closed && (i < kr + w || i > N - 1 - kr - w)) continue;
    let sum = 0;
    for (let j = -w; j <= w; j++) sum += kap[closed ? ((i + j) % N + N) % N : i + j];
    const k = Math.abs(sum / (2 * w + 1));
    const r = k > 1 / MAX_RADIUS ? 1 / k : MAX_RADIUS;
    if (r < minRad) minRad = r;
    if (r < minR) tight += step;
  }
  return { length_mm, corners: peaks.length, min_radius_mm: Math.min(minRad, MAX_RADIUS), tight_mm: tight };
}

// ../../../../../../../home/user/pokecloisonne_v2/web/src/core/checks.ts
var TOUCH_TOL = 1e-6;
function cmpId(a, b) {
  return a < b ? -1 : a > b ? 1 : 0;
}
function buildScene(lines, cellHint) {
  const sorted = lines.slice().sort((p, q) => cmpId(p.id, q.id));
  const pts = sorted.map((l) => {
    const out2 = [];
    for (const p of l.points) {
      if (!p || !Number.isFinite(p[0]) || !Number.isFinite(p[1])) continue;
      const last = out2[out2.length - 1];
      if (last && Math.hypot(p[0] - last[0], p[1] - last[1]) < 1e-9) continue;
      out2.push([p[0], p[1]]);
    }
    return out2;
  });
  let nSeg = 0;
  for (const p of pts) nSeg += Math.max(0, p.length - 1);
  const x0 = new Float64Array(nSeg), y0 = new Float64Array(nSeg);
  const x1 = new Float64Array(nSeg), y1 = new Float64Array(nSeg);
  const len = new Float64Array(nSeg), arc0 = new Float64Array(nSeg);
  const line = new Int32Array(nSeg), idx = new Int32Array(nSeg);
  const lineFirst = new Int32Array(sorted.length), lineCount = new Int32Array(sorted.length);
  let minx = Infinity, miny = Infinity, maxx = -Infinity, maxy = -Infinity;
  let s = 0;
  for (let li = 0; li < pts.length; li++) {
    const p = pts[li];
    lineFirst[li] = s;
    lineCount[li] = Math.max(0, p.length - 1);
    let arc = 0;
    for (let k = 0; k + 1 < p.length; k++, s++) {
      x0[s] = p[k][0];
      y0[s] = p[k][1];
      x1[s] = p[k + 1][0];
      y1[s] = p[k + 1][1];
      len[s] = Math.hypot(x1[s] - x0[s], y1[s] - y0[s]);
      arc0[s] = arc;
      arc += len[s];
      line[s] = li;
      idx[s] = k;
      minx = Math.min(minx, x0[s], x1[s]);
      maxx = Math.max(maxx, x0[s], x1[s]);
      miny = Math.min(miny, y0[s], y1[s]);
      maxy = Math.max(maxy, y0[s], y1[s]);
    }
  }
  if (nSeg === 0) {
    minx = miny = 0;
    maxx = maxy = 1;
  }
  const c = Math.max(cellHint, (Math.max(maxx - minx, maxy - miny) + 1) / 1e3, 1e-3);
  const gx0 = minx - 1e-9, gy0 = miny - 1e-9;
  const nx = Math.floor((maxx - gx0) / c) + 1, ny = Math.floor((maxy - gy0) / c) + 1;
  const grid = { c, gx0, gy0, nx, ny, cells: /* @__PURE__ */ new Map() };
  const eps = 1e-9;
  for (let i = 0; i < nSeg; i++) {
    const sxmin = Math.min(x0[i], x1[i]), sxmax = Math.max(x0[i], x1[i]);
    const cx0 = Math.max(0, Math.floor((sxmin - gx0) / c)), cx1 = Math.min(nx - 1, Math.floor((sxmax - gx0) / c));
    const dx = x1[i] - x0[i];
    for (let cx = cx0; cx <= cx1; cx++) {
      const xa = Math.max(sxmin, gx0 + cx * c), xb = Math.min(sxmax, gx0 + (cx + 1) * c);
      let ya, yb;
      if (Math.abs(dx) < 1e-12) {
        ya = y0[i];
        yb = y1[i];
      } else {
        const sl = (y1[i] - y0[i]) / dx;
        ya = y0[i] + (xa - x0[i]) * sl;
        yb = y0[i] + (xb - x0[i]) * sl;
      }
      const cy0 = Math.max(0, Math.floor((Math.min(ya, yb) - eps - gy0) / c));
      const cy1 = Math.min(ny - 1, Math.floor((Math.max(ya, yb) + eps - gy0) / c));
      for (let cy = cy0; cy <= cy1; cy++) {
        const key2 = cx * ny + cy;
        const arr = grid.cells.get(key2);
        if (arr) arr.push(i);
        else grid.cells.set(key2, [i]);
      }
    }
  }
  return { ids: sorted.map((l) => l.id), nSeg, x0, y0, x1, y1, len, arc0, line, idx, lineFirst, lineCount, pts, grid };
}
function cmpPt(p, q) {
  return p[0] - q[0] || p[1] - q[1];
}
function findCrossings(lines) {
  const sc = buildScene(lines, 2);
  const { x0, y0, x1, y1, len, line, idx } = sc;
  const seen = /* @__PURE__ */ new Set();
  const found = [];
  for (const cell of sc.grid.cells.values()) {
    for (let i = 0; i < cell.length; i++) {
      const s = cell[i];
      for (let j = i + 1; j < cell.length; j++) {
        const u = cell[j];
        if (line[s] === line[u] && Math.abs(idx[s] - idx[u]) <= 1) continue;
        if (Math.max(x0[s], x1[s]) < Math.min(x0[u], x1[u]) || Math.max(x0[u], x1[u]) < Math.min(x0[s], x1[s])) continue;
        if (Math.max(y0[s], y1[s]) < Math.min(y0[u], y1[u]) || Math.max(y0[u], y1[u]) < Math.min(y0[s], y1[s])) continue;
        const rx = x1[s] - x0[s], ry = y1[s] - y0[s], sx = x1[u] - x0[u], sy = y1[u] - y0[u];
        const d = rx * sy - ry * sx;
        if (Math.abs(d) <= 1e-12 * len[s] * len[u]) continue;
        const qx = x0[u] - x0[s], qy = y0[u] - y0[s];
        const t2 = (qx * sy - qy * sx) / d, w = (qx * ry - qy * rx) / d;
        if (!(t2 > 0 && t2 < 1 && w > 0 && w < 1)) continue;
        const px = x0[s] + t2 * rx, py = y0[s] + t2 * ry;
        if (Math.hypot(px - x0[s], py - y0[s]) < TOUCH_TOL || Math.hypot(px - x1[s], py - y1[s]) < TOUCH_TOL || Math.hypot(px - x0[u], py - y0[u]) < TOUCH_TOL || Math.hypot(px - x1[u], py - y1[u]) < TOUCH_TOL) continue;
        const key2 = Math.min(s, u) * sc.nSeg + Math.max(s, u);
        if (seen.has(key2)) continue;
        seen.add(key2);
        found.push({ la: Math.min(line[s], line[u]), lb: Math.max(line[s], line[u]), at: [px, py] });
      }
    }
  }
  found.sort((p, q) => p.la - q.la || p.lb - q.lb || cmpPt(p.at, q.at));
  return found.map((f) => ({ a: sc.ids[f.la], b: sc.ids[f.lb], at: f.at }));
}

// ../../../../../../../home/user/pokecloisonne_v2/web/src/engine/outline.ts
var DEFAULT_CELL_MM2 = 0.4;
var STAND_SAGITTA_MM = 0.5;
function sagitta(p) {
  const [ax, ay] = p[0], [bx, by] = p[p.length - 1], dx = bx - ax, dy = by - ay, n = Math.hypot(dx, dy);
  let m = 0;
  for (const [x, y] of p) m = Math.max(m, n > 0 ? Math.abs((x - ax) * dy - (y - ay) * dx) / n : Math.hypot(x - ax, y - ay));
  return m;
}
function strokeWidth(ink2) {
  const { data, width: w, height: h } = ink2;
  const inv = new Uint8Array(data.length);
  for (let i = 0; i < inv.length; i++) inv[i] = data[i] ? 0 : 1;
  const d = chamfer(inv, w, h), v = [];
  for (let i = 0; i < data.length; i++) if (data[i]) v.push(d[i]);
  if (!v.length) return 2;
  v.sort((a, b) => a - b);
  return Math.max(2, 2 * v[v.length >> 1]);
}
var STYLE_SMOOTH = { sigma_mm: 0.9, min_radius_mm: 1.6, max_shift_mm: 0.8, corner_deg: 100 };
function interpretOutline(ink2, opts = {}) {
  const { width: w, height: h, mm_per_px: mm } = ink2;
  const tol = (opts.simplify_mm ?? 0.12) / mm;
  const sw = strokeWidth(ink2), solid = new Uint8Array(w * h);
  const white = new Uint8Array(w * h);
  for (let i = 0; i < white.length; i++) white[i] = ink2.data[i] ? 0 : 1;
  const depth = chamfer(white, w, h), core = new Uint8Array(w * h);
  let anyCore = false;
  for (let i = 0; i < core.length; i++) if (depth[i] > 2 * sw) {
    core[i] = 1;
    anyCore = true;
  }
  let data = ink2.data;
  if (anyCore) {
    const toCore = chamfer(core, w, h);
    data = Uint8Array.from(ink2.data);
    for (let i = 0; i < data.length; i++) if (data[i] && toCore[i] <= 1.5 * sw) {
      data[i] = 0;
      white[i] = 1;
      solid[i] = 1;
    }
  }
  const cc = label4(white, w, h);
  const minPx = 0.2 / (mm * mm), remap = new Int32Array(cc.areas.length);
  let n = 0;
  for (let i = 1; i < cc.areas.length; i++) if (cc.areas[i] >= minPx) remap[i] = ++n;
  if (!n) throw new Error("no enclosed areas found in the drawing");
  const labels = cc.labels;
  for (let i = 0; i < labels.length; i++) labels[i] = remap[labels[i]];
  nearestFill(labels, w, h);
  const area = new Float64Array(n + 1), sx = new Float64Array(n + 1), sy = new Float64Array(n + 1);
  const dark = new Float64Array(n + 1);
  for (let y = 0, i = 0; y < h; y++) for (let x = 0; x < w; x++, i++) {
    const l = labels[i];
    area[l]++;
    sx[l] += x;
    sy[l] += y;
    dark[l] += solid[i];
  }
  const cells = [];
  for (let id = 1; id <= n; id++)
    cells.push({ id, color: dark[id] > area[id] / 2 ? "#2b2b2b" : tint(id), area_mm2: area[id] * mm * mm, centroid: [sx[id] / area[id] * mm, sy[id] / area[id] * mm] });
  const arcs = traceArcs(labels, w, h);
  const walls = [], rough = [];
  const wallPx = new Uint8Array(w * h);
  const border = Array.from({ length: n + 1 }, () => /* @__PURE__ */ new Map());
  for (const arc of arcs) {
    for (const [x, y] of arc.pts) wallPx[Math.min(h - 1, y) * w + Math.min(w - 1, x)] = 1;
    if (arc.a === 0) continue;
    const len = length(arc.pts);
    border[arc.a].set(arc.b, (border[arc.a].get(arc.b) ?? 0) + len);
    border[arc.b].set(arc.a, (border[arc.b].get(arc.a) ?? 0) + len);
    const style = opts.styled && !(arc.island && length(arc.pts) * mm < 20) ? STYLE_SMOOTH : void 0;
    const p = smoothPath(arc.pts.map(([x, y]) => [x * mm, y * mm]), arc.island, style);
    walls.push({ id: `w${walls.length + 1}`, a: arc.a, b: arc.b, level: 0, closed: arc.island, free: false, length_mm: length(p), points: p });
    rough.push(arc);
  }
  for (let pass = 0; pass < 3; pass++) {
    const bad = new Set(findCrossings(walls).flatMap((c) => [c.a, c.b]));
    if (!bad.size) break;
    walls.forEach((wl, i) => {
      if (!bad.has(wl.id)) return;
      wl.points = pass === 0 && opts.styled ? smoothPath(rough[i].pts.map(([x, y]) => [x * mm, y * mm]), rough[i].island) : chaikin(simplify(rough[i].pts, tol), 2, rough[i].island).map(([x, y]) => [x * mm, y * mm]);
      wl.length_mm = length(wl.points);
    });
  }
  const dist = chamfer(wallPx, w, h), width = new Float64Array(n + 1);
  for (let i = 0; i < dist.length; i++) if (dist[i] > width[labels[i]]) width[labels[i]] = dist[i];
  for (let id = 1; id <= n; id++) width[id] *= 2 * mm;
  assignLevels(walls, sizeTree(n, area, width, border, mm), n);
  const default_level = Math.sqrt(DEFAULT_CELL_MM2);
  const r = Math.round(sw * 1.5) + 1;
  const loose = new Uint8Array(w * h);
  for (let i = 0; i < loose.length; i++) loose[i] = data[i] && dist[i] > r ? 1 : 0;
  for (const path of strokes(thin(loose, w, h), w, h)) {
    const p = smoothPath(path.map(([x, y]) => [x * mm, y * mm]), false, opts.styled ? STYLE_SMOOTH : void 0);
    const reach = (r + 4) * mm;
    for (const end of [0, p.length - 1]) {
      let best = null, bd = reach;
      for (const wl of walls) {
        if (wl.free) continue;
        for (let i = 1; i < wl.points.length; i++) {
          const [ax, ay] = wl.points[i - 1], [bx, by] = wl.points[i], dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy;
          const t2 = l2 ? Math.max(0, Math.min(1, ((p[end][0] - ax) * dx + (p[end][1] - ay) * dy) / l2)) : 0;
          const q = [ax + t2 * dx, ay + t2 * dy], d = Math.hypot(p[end][0] - q[0], p[end][1] - q[1]);
          if (d < bd) {
            bd = d;
            best = q;
          }
        }
      }
      if (best) {
        if (end === 0) p.unshift(best);
        else p.push(best);
      }
    }
    const len = length(p);
    if (len < 1) continue;
    const [mx, my] = path[path.length >> 1];
    const cell = labels[Math.min(h - 1, Math.floor(my)) * w + Math.min(w - 1, Math.floor(mx))];
    const stands = sagitta(p) >= STAND_SAGITTA_MM && len >= 4;
    const level = stands ? len / 3 : Math.min(len / 3, default_level * 0.99);
    walls.push({ id: `w${walls.length + 1}`, a: cell, b: cell, level, closed: false, free: true, length_mm: len, points: p });
  }
  return {
    schema: "design-graph/0.3",
    kind: "outline",
    window_mm: [w * mm, h * mm],
    cells,
    walls,
    default_level,
    max_level: Math.max(default_level, ...walls.map((x) => x.level)),
    label_map: { width: w, height: h, mm_per_px: mm, labels },
    stroke_px: sw,
    warnings: []
  };
}
function tint(id) {
  const hue = id * 0.618034 % 1 * 360;
  return `hsl(${hue.toFixed(0)} 55% 86%)`;
}
function sizeTree(n, areaPx, widthMm, border, mm) {
  const K = Math.sqrt(Math.PI) / 2;
  const area = /* @__PURE__ */ new Map(), wid = /* @__PURE__ */ new Map(), nb = /* @__PURE__ */ new Map();
  for (let i = 1; i <= n; i++) {
    area.set(i, areaPx[i] * mm * mm);
    wid.set(i, widthMm[i]);
    nb.set(i, new Map(border[i]));
  }
  const size = (i) => Math.min(Math.sqrt(area.get(i)), K * wid.get(i));
  const merges = [];
  let next = n + 1, level = 0;
  while (area.size > 1) {
    let s = -1;
    for (const i of area.keys()) if (nb.get(i).size && (s < 0 || size(i) < size(s))) s = i;
    if (s < 0) break;
    let t2 = -1, best = -1;
    for (const [m, len] of nb.get(s)) if (len > best) {
      best = len;
      t2 = m;
    }
    level = Math.max(level, size(s));
    const id = next++, joined = /* @__PURE__ */ new Map();
    for (const k of [s, t2]) {
      for (const [m, len] of nb.get(k)) if (m !== s && m !== t2) {
        joined.set(m, (joined.get(m) ?? 0) + len);
        nb.get(m).delete(k);
      }
      nb.delete(k);
    }
    area.set(id, area.get(s) + area.get(t2));
    wid.set(id, Math.max(wid.get(s), wid.get(t2)));
    area.delete(s);
    area.delete(t2);
    wid.delete(s);
    wid.delete(t2);
    nb.set(id, joined);
    for (const [m, len] of joined) nb.get(m).set(id, len);
    merges.push([s, t2, id, level]);
  }
  return merges;
}
function assignLevels(walls, merges, n) {
  const rep = Array.from({ length: n + 1 }, (_, i) => i), leaf = /* @__PURE__ */ new Map();
  const find = (i) => {
    while (rep[i] !== i) i = rep[i] = rep[rep[i]];
    return i;
  };
  let pending = walls;
  for (const [a, b, id, level] of merges) {
    const la = leaf.get(a) ?? a, lb = leaf.get(b) ?? b;
    leaf.set(id, la);
    rep[find(lb)] = find(la);
    pending = pending.filter((wl) => find(wl.a) === find(wl.b) ? (wl.level = level, false) : true);
  }
  const top = merges.length ? merges[merges.length - 1][3] : 0;
  for (const wl of pending) wl.level = top + 1;
}
function strokes(skel, w, h) {
  const todo = /* @__PURE__ */ new Set();
  for (let i = 0; i < skel.length; i++) if (skel[i]) todo.add(i);
  const nbrs = (p) => {
    const x = p % w, y = (p - x) / w, out3 = [];
    for (let dy = -1; dy <= 1; dy++)
      for (let dx = -1; dx <= 1; dx++) {
        if (!dx && !dy) continue;
        const X = x + dx, Y = y + dy;
        if (X >= 0 && Y >= 0 && X < w && Y < h && todo.has(Y * w + X)) out3.push(Y * w + X);
      }
    return out3;
  };
  const out2 = [];
  while (todo.size) {
    let start = -1;
    for (const p of todo) {
      if (start < 0) start = p;
      if (nbrs(p).length === 1) {
        start = p;
        break;
      }
    }
    const path = [start];
    todo.delete(start);
    for (; ; ) {
      const cur = path[path.length - 1], nb = nbrs(cur);
      if (!nb.length) break;
      const nx = nb.find((p) => Math.abs(p % w - cur % w) + Math.abs(Math.floor(p / w) - Math.floor(cur / w)) === 1) ?? nb[0];
      path.push(nx);
      todo.delete(nx);
    }
    if (path.length >= 4) out2.push(path.map((p) => [p % w + 0.5, Math.floor(p / w) + 0.5]));
  }
  return out2;
}

// ../../../../../../../home/user/pokecloisonne_v2/web/src/core/graph.ts
var styledOf = (ops) => ops.reduce((v, o) => o.op === "set_style" ? o.on : v, false);
var strokesOf = (ops) => ops.flatMap((o) => o.op === "add_stroke" ? [o.points] : []);
function distToWall(w, p) {
  let best = Infinity;
  for (let i = 1; i < w.points.length; i++) {
    const [ax, ay] = w.points[i - 1], [bx, by] = w.points[i];
    const dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy;
    const t2 = l2 ? Math.max(0, Math.min(1, ((p[0] - ax) * dx + (p[1] - ay) * dy) / l2)) : 0;
    best = Math.min(best, Math.hypot(p[0] - ax - t2 * dx, p[1] - ay - t2 * dy));
  }
  return best;
}
function midpoint(pts) {
  let total = 0;
  for (let i = 1; i < pts.length; i++) total += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
  let run = 0;
  for (let i = 1; i < pts.length; i++) {
    const seg = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
    if (run + seg >= total / 2 && seg > 0) {
      const t2 = (total / 2 - run) / seg;
      return [pts[i - 1][0] + t2 * (pts[i][0] - pts[i - 1][0]), pts[i - 1][1] + t2 * (pts[i][1] - pts[i - 1][1])];
    }
    run += seg;
  }
  return pts[0];
}
function wallAt(design2, p, reach = 1.5) {
  let best, d = reach;
  for (const w of design2.walls) {
    const k = distToWall(w, p);
    if (k < d) {
      d = k;
      best = w;
    }
  }
  return best;
}
function cellAt(design2, p) {
  const m = design2.label_map, x = Math.floor(p[0] / m.mm_per_px), y = Math.floor(p[1] / m.mm_per_px);
  return x < 0 || y < 0 || x >= m.width || y >= m.height ? 0 : m.labels[y * m.width + x];
}
function replay(design2, ops) {
  const s = { level: design2.default_level, overrides: /* @__PURE__ */ new Map(), colors: /* @__PURE__ */ new Map(), unresolved: 0 };
  for (const o of ops) {
    if (o.op === "set_level") s.level = o.level;
    else if (o.op === "set_wall" || o.op === "reset_wall") {
      const w = wallAt(design2, o.at);
      if (!w) s.unresolved++;
      else if (o.op === "set_wall") s.overrides.set(w.id, o.wire);
      else s.overrides.delete(w.id);
    } else if (o.op === "merge") {
      const g = cellGroups(design2, s), ga = g.get(cellAt(design2, o.a)), gb = g.get(cellAt(design2, o.b));
      let hit = 0;
      if (ga !== void 0 && gb !== void 0 && ga !== gb)
        for (const w of design2.walls) {
          const x = g.get(w.a), y = g.get(w.b);
          if (x === ga && y === gb || x === gb && y === ga) {
            s.overrides.set(w.id, false);
            hit++;
          }
        }
      if (!hit) s.unresolved++;
    } else if (o.op === "set_color") {
      const c = cellAt(design2, o.at);
      if (!c) {
        s.unresolved++;
        continue;
      }
      const g = cellGroups(design2, s), gc = g.get(c);
      for (const cell of design2.cells) if (g.get(cell.id) === gc) s.colors.set(cell.id, o.color);
    }
  }
  return s;
}
function isWire(w, s) {
  return s.overrides.get(w.id) ?? w.level > s.level;
}
function cellGroups(design2, s) {
  const rep = new Map(design2.cells.map((c) => [c.id, c.id]));
  const find = (i) => {
    let r = i;
    while (rep.get(r) !== r) r = rep.get(r);
    while (rep.get(i) !== r) {
      const n = rep.get(i);
      rep.set(i, r);
      i = n;
    }
    return r;
  };
  for (const w of design2.walls) if (!w.free && !isWire(w, s)) rep.set(find(w.b), find(w.a));
  return new Map(design2.cells.map((c) => [c.id, find(c.id)]));
}
function groupInfo(design2, groups, s) {
  const out2 = /* @__PURE__ */ new Map(), lead = /* @__PURE__ */ new Map();
  for (const c of design2.cells) {
    const g = groups.get(c.id), painted = s.colors.has(c.id);
    const info = out2.get(g) ?? { id: g, area_mm2: 0, color: c.color, painted: false, at: c.centroid };
    info.area_mm2 += c.area_mm2;
    const rank = c.area_mm2 + (painted ? 1e9 : 0);
    if (rank > (lead.get(g) ?? -1)) {
      lead.set(g, rank);
      info.color = s.colors.get(c.id) ?? c.color;
      info.painted = painted;
      info.at = c.centroid;
    }
    out2.set(g, info);
  }
  return out2;
}
function chainWires(design2, s) {
  const walls = design2.walls.filter((w) => isWire(w, s));
  const rep = new Map(walls.map((w) => [w.id, w.id]));
  const find = (i) => {
    while (rep.get(i) !== i) i = rep.get(i);
    return i;
  };
  const ends = /* @__PURE__ */ new Map();
  const heading = (pts, from, step) => {
    const p0 = pts[from];
    let i = from + step;
    while (i + step >= 0 && i + step < pts.length && Math.hypot(pts[i][0] - p0[0], pts[i][1] - p0[1]) < 1) i += step;
    const d = Math.hypot(pts[i][0] - p0[0], pts[i][1] - p0[1]) || 1;
    return [(pts[i][0] - p0[0]) / d, (pts[i][1] - p0[1]) / d];
  };
  for (const w of walls) {
    if (w.closed || w.free || w.points.length < 2) continue;
    const n = w.points.length - 1;
    for (const [at, step] of [[0, 1], [n, -1]]) {
      const k = w.points[at][0].toFixed(3) + "," + w.points[at][1].toFixed(3);
      ends.set(k, [...ends.get(k) ?? [], { wall: w.id, dir: heading(w.points, at, step) }]);
    }
  }
  for (const list of ends.values()) {
    const pairs = [];
    for (let i = 0; i < list.length; i++)
      for (let j = i + 1; j < list.length; j++)
        pairs.push([list[i].dir[0] * list[j].dir[0] + list[i].dir[1] * list[j].dir[1], i, j]);
    pairs.sort((x, y) => x[0] - y[0]);
    const taken = /* @__PURE__ */ new Set();
    for (const [dot, i, j] of pairs) {
      if (taken.has(i) || taken.has(j)) continue;
      if (list.length > 2 && dot > -0.5) break;
      taken.add(i);
      taken.add(j);
      if (find(list[i].wall) !== find(list[j].wall)) rep.set(find(list[j].wall), find(list[i].wall));
    }
  }
  const out2 = /* @__PURE__ */ new Map();
  for (const w of walls) {
    const r = find(w.id);
    const wire = out2.get(r) ?? { walls: [], length_mm: 0 };
    wire.walls.push(w.id);
    wire.length_mm += w.length_mm;
    out2.set(r, wire);
  }
  return [...out2.values()];
}

// ../../../../../../../home/user/pokecloisonne_v2/web/src/core/session.ts
var cache = null;
function inkWith(ink2, strokes2, strokePx) {
  if (!strokes2.length) return ink2;
  const data = Uint8Array.from(ink2.data);
  for (const s of strokes2)
    paintLine(data, ink2.width, ink2.height, s.map(([x, y]) => [x / ink2.mm_per_px, y / ink2.mm_per_px]), strokePx / 2);
  return { ...ink2, data };
}
function derive(ink2, ops) {
  const strokes2 = strokesOf(ops), styled = styledOf(ops), key2 = (styled ? "S" : "P") + JSON.stringify(strokes2);
  if (!cache || cache.ink !== ink2 || cache.key !== key2) {
    const stroke2 = cache?.ink === ink2 ? cache.stroke : Math.min(40, Math.max(3, strokeWidth(ink2)));
    const painted = inkWith(ink2, strokes2, stroke2);
    cache = { ink: ink2, key: key2, stroke: stroke2, painted, design: interpretOutline(painted, { styled }) };
  }
  return { design: cache.design, state: replay(cache.design, ops), ink: cache.painted };
}
function serialize(p) {
  const runs = [];
  let cur = 0, n = 0;
  for (const v of p.ink.data) {
    if ((v ? 1 : 0) === cur) n++;
    else {
      runs.push(n);
      cur ^= 1;
      n = 1;
    }
  }
  runs.push(n);
  return JSON.stringify({ format: p.format, name: p.name, ink: { width: p.ink.width, height: p.ink.height, mm_per_px: p.ink.mm_per_px, runs }, ops: p.ops });
}

// ../../../../../../../home/user/pokecloisonne_v2/web/src/core/scad.ts
var key = (p) => p[0].toFixed(3) + "," + p[1].toFixed(3);
function stitch(walls) {
  const ids = walls.map((w) => w.id);
  if (walls.length === 1) {
    const w = walls[0], pts = w.points.map((p) => [p[0], p[1]]);
    const closed2 = w.closed || key(pts[0]) === key(pts[pts.length - 1]);
    if (closed2 && key(pts[0]) !== key(pts[pts.length - 1])) pts.push([pts[0][0], pts[0][1]]);
    return { points: pts, closed: closed2 && pts.length > 2, walls: ids };
  }
  const ends = /* @__PURE__ */ new Map();
  walls.forEach((w, i) => {
    for (const p of [w.points[0], w.points[w.points.length - 1]]) ends.set(key(p), [...ends.get(key(p)) ?? [], i]);
  });
  const start = walls.findIndex((w) => (ends.get(key(w.points[0])) ?? []).length === 1);
  let first = 0, flip = false;
  if (start >= 0) first = start;
  else {
    const j = walls.findIndex((w) => (ends.get(key(w.points[w.points.length - 1])) ?? []).length === 1);
    if (j >= 0) {
      first = j;
      flip = true;
    }
  }
  const used = /* @__PURE__ */ new Set([first]);
  const out2 = (flip ? [...walls[first].points].reverse() : walls[first].points).map((p) => [p[0], p[1]]);
  for (; ; ) {
    const tail = key(out2[out2.length - 1]);
    const next = (ends.get(tail) ?? []).find((i) => !used.has(i));
    if (next === void 0) break;
    used.add(next);
    const w = walls[next];
    const seg = key(w.points[0]) === tail ? w.points : [...w.points].reverse();
    for (let i = 1; i < seg.length; i++) out2.push([seg[i][0], seg[i][1]]);
  }
  if (used.size < walls.length) throw new Error("wire walls do not form one continuous chain");
  const closed = out2.length > 2 && key(out2[0]) === key(out2[out2.length - 1]);
  return { points: out2, closed, walls: ids };
}

// ../../../../../../../home/user/pokecloisonne_v2/web/src/core/review.ts
var LIMITS = {
  min_cell_mm2: 3,
  // ASSUMED (V1): a smaller cell cannot be filled
  min_width_mm: 1.1,
  // ASSUMED (V1 min gap): wires closer than this leave no room to fill
  tweezers_mm: 5,
  // ASSUMED (V1): a shorter wire is placed with tweezers
  min_radius_mm: 0.8,
  // ASSUMED (V1): a smooth curl tighter than this is hard to form. Sharp folds are easy (bench, owner 2026-12) and never reported
  small_loop_mm: 1.6,
  // ASSUMED: a closed loop whose inscribed circle is narrower than 2 x min_radius_mm cannot be bent freehand
  small_loop_perimeter_mm: 2 * Math.PI * 0.8,
  // ASSUMED: or one shorter than a circle of the minimum bend radius (about 5 mm)
  tight_mm: 0.6
  // length of too-tight bend in one wall before it is worth mentioning
};
var mid = midpoint;
var metricsMemo = /* @__PURE__ */ new WeakMap();
var metrics = (w) => {
  let m = metricsMemo.get(w);
  if (!m) {
    m = pathMetrics(w.points, w.closed, { min_radius_mm: LIMITS.min_radius_mm });
    metricsMemo.set(w, m);
  }
  return m;
};
function inscribedWidth(pts, enough = Infinity) {
  const ring = pts.length > 1 && pts[0][0] === pts[pts.length - 1][0] && pts[0][1] === pts[pts.length - 1][1] ? pts.slice(0, -1) : pts;
  if (ring.length < 3) return 0;
  const n = ring.length;
  const inside = (x, y) => {
    let c = false;
    for (let i = 0, j = n - 1; i < n; j = i++) {
      const [xi, yi] = ring[i], [xj, yj] = ring[j];
      if (yi > y !== yj > y && x < (xj - xi) * (y - yi) / (yj - yi) + xi) c = !c;
    }
    return c;
  };
  const dist = (x, y) => {
    if (!inside(x, y)) return -1;
    let d = Infinity;
    for (let i = 0, j = n - 1; i < n; j = i++) {
      const [ax2, ay2] = ring[j], dx = ring[i][0] - ax2, dy = ring[i][1] - ay2, l2 = dx * dx + dy * dy;
      const t2 = l2 ? Math.max(0, Math.min(1, ((x - ax2) * dx + (y - ay2) * dy) / l2)) : 0;
      d = Math.min(d, Math.hypot(x - ax2 - t2 * dx, y - ay2 - t2 * dy));
    }
    return d;
  };
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const [x, y] of ring) {
    x0 = Math.min(x0, x);
    y0 = Math.min(y0, y);
    x1 = Math.max(x1, x);
    y1 = Math.max(y1, y);
  }
  let best = -1, bx = 0, by = 0;
  const tryAt = (x, y) => {
    const d = dist(x, y);
    if (d > best) {
      best = d;
      bx = x;
      by = y;
    }
    return 2 * best >= enough;
  };
  let ax = 0, ay = 0;
  for (const [x, y] of ring) {
    ax += x;
    ay += y;
  }
  if (tryAt(ax / n, ay / n) || tryAt((x0 + x1) / 2, (y0 + y1) / 2)) return 2 * best;
  const step = Math.max(0.04, Math.min(x1 - x0, y1 - y0) / 30);
  for (let x = x0 + step / 2; x < x1; x += step) for (let y = y0 + step / 2; y < y1; y += step) if (tryAt(x, y)) return 2 * best;
  for (let h = step; h > 5e-3; h /= 2) for (const [dx, dy] of [[-1, -1], [0, -1], [1, -1], [-1, 0], [1, 0], [-1, 1], [0, 1], [1, 1]]) if (tryAt(bx + dx * h / 2, by + dy * h / 2)) return 2 * best;
  return Math.max(0, 2 * best);
}
function smallLoop(pts, closed) {
  if (!closed || pts.length < 4) return null;
  let perimeter = 0;
  for (let i = 1; i < pts.length; i++) perimeter += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
  const width = inscribedWidth(pts, LIMITS.small_loop_mm);
  return width < LIMITS.small_loop_mm || perimeter < LIMITS.small_loop_perimeter_mm ? { width_mm: width, perimeter_mm: perimeter } : null;
}
var smallLoopNote = (l) => `Loop only ${l.width_mm.toFixed(1)} mm across: too small to bend freehand. Wrap it round a pin or drill shank of about that size, or remove it.`;
function review(design2, s) {
  const groups = cellGroups(design2, s), info = groupInfo(design2, groups, s);
  const walls = design2.walls.filter((w) => isWire(w, s));
  const byId = new Map(design2.walls.map((w) => [w.id, w]));
  const wires = chainWires(design2, s);
  const issues = [];
  const { width: W2, height: H2, mm_per_px: mm, labels } = design2.label_map;
  const mask = new Uint8Array(W2 * H2);
  for (let x = 0; x < W2; x++) mask[x] = mask[(H2 - 1) * W2 + x] = 1;
  for (let y = 0; y < H2; y++) mask[y * W2] = mask[y * W2 + W2 - 1] = 1;
  for (const w of walls) paintLine(mask, W2, H2, w.points.map(([x, y]) => [x / mm, y / mm]), 0.5);
  const d = chamfer(mask, W2, H2), widest = /* @__PURE__ */ new Map();
  for (let i = 0; i < d.length; i++) {
    const g = groups.get(labels[i]);
    if (g !== void 0 && d[i] > (widest.get(g) ?? 0)) widest.set(g, d[i]);
  }
  for (const g of info.values()) {
    const width = 2 * (widest.get(g.id) ?? 0) * mm;
    if (g.area_mm2 < LIMITS.min_cell_mm2)
      issues.push({ kind: "small_cell", at: g.at, walls: [], message: `Cell of ${g.area_mm2.toFixed(1)} mm\xB2 may be too small to fill` });
    else if (width < LIMITS.min_width_mm)
      issues.push({ kind: "narrow_cell", at: g.at, walls: [], message: `Cell only ${width.toFixed(1)} mm wide: the wires either side are very close` });
  }
  for (const w of wires) {
    const first = byId.get(w.walls[0]);
    if (!first.free) {
      let st = null;
      try {
        st = stitch(w.walls.map((id) => byId.get(id)));
      } catch {
      }
      const sl = st && smallLoop(st.points, st.closed);
      if (sl) issues.push({ kind: "small_loop", at: mid(st.points), walls: w.walls, message: smallLoopNote(sl) });
    }
    if (first.free)
      issues.push({ kind: "free_wire", at: mid(first.points), walls: w.walls, message: sagitta(first.points) >= STAND_SAGITTA_MM ? `Free wire, ${w.length_mm.toFixed(0)} mm: curved enough to stand, but it encloses nothing` : `Free wire, ${w.length_mm.toFixed(0)} mm: nearly straight, so it will not stand on its own` });
    else if (w.length_mm < LIMITS.tweezers_mm)
      issues.push({ kind: "short_wire", at: mid(first.points), walls: w.walls, message: `Wire of ${w.length_mm.toFixed(1)} mm needs tweezers` });
  }
  for (const c of findCrossings(walls))
    issues.push({ kind: "crossing", at: c.at, walls: [c.a, c.b], message: "Two wires cross here. Wire on edge cannot cross: remove one, or redraw" });
  for (const w of walls) {
    const m = metrics(w);
    if (m.tight_mm >= LIMITS.tight_mm)
      issues.push({ kind: "tight_bend", at: mid(w.points), walls: [w.id], message: `Tight curve: ${m.tight_mm.toFixed(1)} mm of this wire curls tighter than ${LIMITS.min_radius_mm} mm radius (down to ${m.min_radius_mm.toFixed(1)} mm). A sharp fold there is often easier than a tight curl` });
  }
  for (const w of walls)
    if (!w.free && groups.get(w.a) === groups.get(w.b))
      issues.push({ kind: "dangling", at: mid(w.points), walls: [w.id], message: "This wire separates nothing: the cells on both sides are joined elsewhere" });
  return {
    wires: wires.length,
    wire_mm: wires.reduce((t2, w) => t2 + w.length_mm, 0),
    cells: info.size,
    free: walls.filter((w) => w.free).length,
    issues,
    flagged: new Set(issues.flatMap((i) => i.kind === "free_wire" || i.kind === "small_loop" ? [] : i.walls)),
    corners: walls.reduce((t2, w) => t2 + metrics(w).corners, 0)
  };
}

// run.ts
import { writeFileSync } from "node:fs";
var [W, H, ppm, tag] = [+process.argv[2], +process.argv[3], +process.argv[4], process.argv[5] ?? ""];
var seed = +(process.env.SEED ?? 1);
var t = (f) => {
  const a = performance.now();
  const r = f();
  return [r, performance.now() - a];
};
var mb = (b) => Math.round(b / 1048576);
var out = { W, H, ppm, px: `${Math.round(W * ppm)}x${Math.round(H * ppm)}`, Mpx: +(W * H * ppm * ppm / 1e6).toFixed(1) };
var [dr, tg] = t(() => drawing(W, H, seed, +(process.env.DENS ?? 1)));
out.gen_ms = Math.round(tg);
out.leaves = dr.leaves;
var [ink, tr] = t(() => rasterise(dr, W, H, ppm, +(process.env.LINE ?? 0.3)));
out.raster_ms = Math.round(tr);
out.ink_px = ink.data.reduce((a, b) => a + b, 0);
var poll = setInterval(() => {
}, 1e3);
var [design, ti] = t(() => interpretOutline(ink));
out.interpret_ms = Math.round(ti);
out.rss_after_interp_mb = mb(process.memoryUsage().rss);
out.maxrss_mb = mb(process.resourceUsage().maxRSS * 1024);
out.heap_mb = mb(process.memoryUsage().heapUsed);
out.stroke_px = design.stroke_px;
out.cells = design.cells.length;
out.walls = design.walls.length;
out.free = design.walls.filter((w) => w.free).length;
var lv = new Set(design.walls.map((w) => +w.level.toFixed(3)));
out.merge_levels = lv.size;
out.pts = design.walls.reduce((s, w) => s + w.points.length, 0);
out.cells_ge3mm2 = design.cells.filter((c) => c.area_mm2 >= 3).length;
if (process.env.ONLY) {
  console.log(JSON.stringify(out));
  process.exit(0);
}
var [, tc] = t(() => findCrossings(design.walls));
out.findCrossings_ms = Math.round(tc);
var state0 = replay(design, []);
out.wires_default = design.walls.filter((w) => isWire(w, state0)).length;
var [rv, trv] = t(() => review(design, state0));
out.review_ms = Math.round(trv);
out.review_issues = rv.issues.length;
out.wire_mm = Math.round(rv.wire_mm);
var [ch, tch] = t(() => chainWires(design, state0));
out.chain_ms = Math.round(tch);
out.chained_wires = ch.length;
var R = /* @__PURE__ */ (() => {
  let s = 7;
  return () => (s = s * 1103515245 + 12345 & 2147483647) / 2147483647;
})();
var mk = (n) => Array.from({ length: n }, (_, i) => {
  const p = () => [R() * W, R() * H];
  return i % 3 === 0 ? { op: "set_wall", at: p(), wire: R() < 0.5 } : i % 3 === 1 ? { op: "merge", a: p(), b: p() } : { op: "set_color", at: p(), color: "#aa3300" };
});
for (const n of [10, 100]) {
  const ops = mk(n);
  const [, tt] = t(() => replay(design, ops));
  out["replay" + n + "_ms"] = Math.round(tt);
}
var stroke = { op: "add_stroke", points: [[W * 0.3, H * 0.3], [W * 0.3 + 6, H * 0.3 + 4], [W * 0.3 + 12, H * 0.3]] };
var [d1, td] = t(() => derive(ink, [stroke]));
out.derive_add_stroke_ms = Math.round(td);
var [, td2] = t(() => derive(ink, [stroke, { op: "set_wall", at: [W / 2, H / 2], wire: true }]));
out.derive_cached_ms = Math.round(td2);
var [ser, tsr] = t(() => serialize({ format: "pokecloisonne-project/0.3", name: "x", ink, ops: [] }));
out.project_kb = Math.round(ser.length / 1024);
out.serialize_ms = Math.round(tsr);
out.runs = JSON.parse(ser).ink.runs.length;
var [, tp] = t(() => {
  const lab = design.label_map.labels, o = new Uint8ClampedArray(lab.length * 4), lut = new Uint8ClampedArray((design.cells.length + 1) * 3).fill(250);
  for (let i = 0; i < lab.length; i++) {
    const k = lab[i] * 3;
    o[i * 4] = lut[k];
    o[i * 4 + 1] = lut[k + 1];
    o[i * 4 + 2] = lut[k + 2];
    o[i * 4 + 3] = 255;
  }
  return o;
});
out.paintCells_loop_ms = Math.round(tp);
out.maxrss_final_mb = mb(process.resourceUsage().maxRSS * 1024);
clearInterval(poll);
console.log(JSON.stringify(out));
if (process.env.SAVE) writeFileSync(process.env.SAVE, JSON.stringify({ cells: design.cells.map((c) => [c.area_mm2, c.centroid]), walls: design.walls.map((w) => [w.a, w.b, w.free, w.closed, w.length_mm, w.level, w.points]) }));
