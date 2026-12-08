// ../../../../../../../home/user/pokecloisonne_v2/web/src/engine/raster.ts
function gray(rgba2, n2) {
  const g = new Uint8Array(n2);
  for (let i = 0, j = 0; i < n2; i++, j += 4) {
    const a2 = rgba2[j + 3] / 255;
    const y = 0.299 * rgba2[j] + 0.587 * rgba2[j + 1] + 0.114 * rgba2[j + 2];
    g[i] = Math.round(y * a2 + 255 * (1 - a2));
  }
  return g;
}
function blur(g, w, h) {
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
function otsu(g) {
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
    if (v > best) {
      best = v;
      thr = t + 1;
    }
  }
  return thr;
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
    const n2 = Math.max(1, Math.ceil(Math.hypot(x1 - x0, y1 - y0) / 0.5));
    for (let k = 0; k <= n2; k++) disc(x0 + (x1 - x0) * k / n2, y0 + (y1 - y0) * k / n2);
  }
}

// gen.ts
function rng(seed) {
  let s = seed >>> 0;
  return () => {
    s = s + 1831565813 >>> 0;
    let t = s;
    t = Math.imul(t ^ t >>> 15, t | 1);
    t ^= t + Math.imul(t ^ t >>> 7, t | 61);
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}
function drawing(Wmm, Hmm, seed = 1, density = 1) {
  const R = rng(seed), lines = [];
  const area = Wmm * Hmm, nb = Math.max(2, Math.round(area / 1e3 * density)), nf = Math.round(area / 2500 * density);
  let leaves = 0;
  const leaf = (bx, by, ang, L) => {
    const w = L * (0.32 + 0.12 * R()), n2 = 14, up = [], dn = [], rib = [];
    const c = Math.cos(ang), s = Math.sin(ang), bend = (R() - 0.5) * 0.25 * L;
    for (let i = 0; i <= n2; i++) {
      const t = i / n2, off = Math.sin(Math.PI * t) ** 0.8 * w / 2, bd = Math.sin(Math.PI * t) * bend;
      const ax = t * L, ay = bd;
      const pt = (o) => [bx + c * ax - s * (ay + o), by + s * ax + c * (ay + o)];
      up.push(pt(off));
      dn.push(pt(-off));
      rib.push(pt(0));
    }
    lines.push([...up, ...dn.reverse(), up[0]]);
    if (R() < 0.85) lines.push(R() < 0.7 ? rib : rib.slice(0, Math.round(n2 * 0.75)));
    leaves++;
  };
  for (let b = 0; b < nb; b++) {
    let x = R() * Wmm, y = R() * Hmm, a2 = R() * 2 * Math.PI;
    const len = 50 + 40 * R(), br = [[x, y]];
    let da = 0, side = 1, next = 4 + 4 * R();
    for (let d = 0; d < len; d += 1) {
      da = 0.9 * da + (R() - 0.5) * 0.06;
      a2 += da;
      x += Math.cos(a2);
      y += Math.sin(a2);
      br.push([x, y]);
      if (d >= next) {
        leaf(x, y, a2 + side * (0.6 + 0.4 * R()), 9 + 7 * R());
        side = -side;
        next += 6 + 6 * R();
      }
    }
    leaf(x, y, a2, 11 + 5 * R());
    lines.push(br);
  }
  for (let f = 0; f < nf; f++) {
    const cx = R() * Wmm, cy = R() * Hmm, r0 = 2 + R(), pr = 5 + 3 * R(), a0 = R() * 6.28;
    const ring = [];
    for (let i = 0; i <= 24; i++) ring.push([cx + r0 * Math.cos(i * Math.PI / 12), cy + r0 * Math.sin(i * Math.PI / 12)]);
    lines.push(ring);
    for (let k = 0; k < 5; k++) {
      const a2 = a0 + k * 2 * Math.PI / 5, p = [];
      for (let i = 0; i <= 20; i++) {
        const t = i / 20 * 2 * Math.PI, u = Math.cos(t) * pr / 2 + pr / 2 + r0 * 0.6, v = Math.sin(t) * pr * 0.32;
        p.push([cx + Math.cos(a2) * u - Math.sin(a2) * v, cy + Math.sin(a2) * u + Math.cos(a2) * v]);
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

// ../../../../../../../home/user/pokecloisonne_v2/web/src/engine/outline.ts
var WINDOW_MM = [47, 36];

// ../../../../../../../home/user/pokecloisonne_v2/web/src/engine/ingest.ts
function inkFromRGBA(rgba2, width, height) {
  const n2 = width * height, raw = gray(rgba2, n2), g = blur(raw, width, height), thr = otsu(g);
  const data = new Uint8Array(n2);
  let dark = 0;
  for (let i = 0; i < n2; i++) if (g[i] < thr) {
    data[i] = 1;
    dark++;
  }
  if (dark > n2 / 2) {
    for (let i = 0; i < n2; i++) data[i] ^= 1;
    dark = n2 - dark;
  }
  const warnings = [];
  const hist = new Uint32Array(256);
  let sat = 0;
  for (let i = 0, j = 0; i < n2; i++, j += 4) {
    hist[raw[i]]++;
    const mx = Math.max(rgba2[j], rgba2[j + 1], rgba2[j + 2]), mn = Math.min(rgba2[j], rgba2[j + 1], rgba2[j + 2]);
    sat += mx ? (mx - mn) / mx : 0;
  }
  const pct = (p) => {
    let c = 0;
    for (let v = 0; v < 256; v++) {
      c += hist[v];
      if (c >= p * n2) return v;
    }
    return 255;
  };
  const lo = pct(0.02), hi = pct(0.98);
  let mid = 0;
  for (let v = Math.ceil(lo + 0.25 * (hi - lo)); v < lo + 0.75 * (hi - lo); v++) mid += hist[v];
  if (mid / n2 > 0.2 || sat / n2 > 0.15)
    warnings.push({ code: "not_an_outline", message: "This looks like colour or shaded artwork, not a line drawing. Use a black-and-white outline." });
  else if (dark / n2 < 5e-3 || dark / n2 > 0.45)
    warnings.push({ code: "not_an_outline", message: `This does not look like a line drawing (${(100 * dark / n2).toFixed(0)} % of it is line).` });
  return { ink: { data, width, height, mm_per_px: WINDOW_MM[0] / width }, warnings };
}

// ing.ts
var [W, H, ppm] = process.argv.slice(2).map(Number);
var ink = rasterise(drawing(W, H, 1, 0.25), W, H, ppm);
var n = ink.width * ink.height;
var rgba = new Uint8ClampedArray(n * 4);
for (let i = 0; i < n; i++) {
  const v = ink.data[i] ? 0 : 255;
  rgba[i * 4] = rgba[i * 4 + 1] = rgba[i * 4 + 2] = v;
  rgba[i * 4 + 3] = 255;
}
var a = performance.now();
inkFromRGBA(rgba, ink.width, ink.height);
console.log(W, ppm, "node ingest ms", Math.round(performance.now() - a), "rgba MB", Math.round(rgba.length / 1048576), "maxrss", Math.round(process.resourceUsage().maxRSS / 1024));
