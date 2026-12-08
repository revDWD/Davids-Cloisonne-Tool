#!/usr/bin/env python
"""Build package generator: cloisonne pattern (harness output + colour plan) -> printable kit.

Run:  $G/../venv/bin/python -I make_kit.py --wires X_wires.json --labels X_labels.png \
        --plan X_plan.json --render X_render.png --name M3 --title "Heron, Minimalist" --out OUT
Needs numpy, scipy, opencv, pillow, reportlab.
"""
import argparse, json, math, os
import numpy as np
import cv2
from PIL import Image
from scipy.ndimage import gaussian_filter1d, distance_transform_edt
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.lib.utils import ImageReader

MM = 72.0 / 25.4
IN = 25.4
WIN = 300.0                      # pattern window, mm
FILL_DEPTH_MM = 1.5              # ASSUMED
BULK_G_CM3 = 1.4                 # ASSUMED
CUT_PCT, CUT_ADD = 0.10, 10.0    # ASSUMED allowance
BUY_MARGIN = 0.15                # ASSUMED
SHEET_MM = 305.0
LINE_MM = 0.3
MARK_OUT = 8.0
REED_NOTE = "The reed blades overlap each other and the water lines; where they cross, wires meet at junctions, as on the pattern."
CORNER_MARKS = [(0, -MARK_OUT), (300, -MARK_OUT), (0, 300 + MARK_OUT), (300, 300 + MARK_OUT)]
FONT, FONTB = "Helvetica", "Helvetica-Bold"
GROUP_COL = {"frame": "#222222", "horizon/water": "#1f6fb5", "scenery": "#2a8a3a",
             "subject": "#c0302a", "detail": "#d9801a"}
GROUP_RANK = {"frame": 0, "horizon/water": 1, "scenery": 1, "subject": 2, "detail": 4}

# ----------------------------------------------------------------- colour names
NAMES = [
    ("Cream", "#F2EBDD"), ("Ivory", "#EFE6D2"), ("White", "#FFFFFF"), ("Black", "#1C1C1E"),
    ("Charcoal grey", "#4A4A4A"), ("Mid grey", "#8C8C8C"), ("Light warm grey", "#C9C5BC"),
    ("Dusty blue", "#8FA7B8"), ("Pale sage-blue", "#9DB4AE"), ("Sage green", "#9CAF88"),
    ("Olive green", "#6B7A3A"), ("Forest green", "#2F5233"), ("Indigo navy", "#1F2F4F"),
    ("Sky blue", "#6FA8DC"), ("Teal", "#2A7F83"), ("Vermilion red", "#B3302A"), ("Red", "#C0392B"),
    ("Burnt orange", "#C8641E"), ("Gold yellow", "#D9A81E"), ("Mustard", "#B58A1A"),
    ("Terracotta", "#B5603F"), ("Brown", "#6B4A2F"), ("Sand beige", "#C8B48C"), ("Pink", "#E3A6A6"),
    ("Plum purple", "#5B3A5E"), ("Lavender", "#A89CC8"),
]


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb2lab(rgb):
    a = np.array([[rgb]], np.uint8)
    return cv2.cvtColor(a, cv2.COLOR_RGB2LAB)[0, 0].astype(float)


def colour_name(h):
    lab = rgb2lab(hex2rgb(h))
    return min(NAMES, key=lambda n: np.linalg.norm(rgb2lab(hex2rgb(n[1])) - lab))[0]


def lum(h):
    r, g, b = hex2rgb(h)
    return 0.299 * r + 0.587 * g + 0.114 * b


# ----------------------------------------------------------------- geometry
def plen(p):
    return float(np.hypot(*np.diff(p, axis=0).T).sum()) if len(p) > 1 else 0.0


def resample(p, ds):
    seg = np.hypot(*np.diff(p, axis=0).T)
    s = np.r_[0, np.cumsum(seg)]
    n = max(3, int(round(s[-1] / ds)) + 1)
    t = np.linspace(0, s[-1], n)
    return np.c_[np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])]


def smooth(p, sigma, ds, closed):
    q = resample(p, ds)
    sg = sigma / ds
    if closed:
        q = q[:-1]
        q = gaussian_filter1d(q, sg, axis=0, mode="wrap")
        return np.vstack([q, q[:1]])
    k = int(4 * sg) + 2
    qq = np.pad(q, ((k, k), (0, 0)), mode="reflect", reflect_type="odd")
    qq = gaussian_filter1d(qq, sg, axis=0)
    return qq[k:-k]


def min_radius(p, closed, sigma=1.5, ds=0.5):
    """Tightest bend radius (mm) of a polyline after smoothing by `sigma` mm."""
    if plen(p) < 4 * ds:
        return None
    q = smooth(p, sigma, ds, closed)
    if closed:
        qq = np.vstack([q[-6:-1], q, q[1:6]])
    else:
        qq = q
    d1 = np.gradient(qq, ds, axis=0)
    d2 = np.gradient(d1, ds, axis=0)
    k = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / np.maximum((d1 ** 2).sum(1), 1e-9) ** 1.5
    if closed:
        k = k[5:-5]
    else:
        m = int(round(1.5 / ds))
        k = k[m:-m] if len(k) > 2 * m + 2 else k
    km = float(k.max())
    return None if km < 1e-3 else 1.0 / km


ABSORBED = []


def chain_walls(walls, merge=3.0, max_dev=45.0):
    """Rebuild wires from the wall segments: dedupe by construction (each wall used once) and chain through
    junctions where the continuation is nearly straight (X crossings, straight-through T junctions)."""
    from scipy.spatial import cKDTree
    edges = []                     # (points array)
    closed_own = []
    for w in walls:
        p = np.array(w["points_mm"], float)
        if len(p) < 2:
            continue
        if w.get("closed") or np.hypot(*(p[0] - p[-1])) < 0.2 and plen(p) > 5:
            closed_own.append(p)
        else:
            edges.append(p)
    ends = np.array([e[i] for e in edges for i in (0, -1)])
    tree = cKDTree(ends)
    par = list(range(len(ends)))

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    for i, j in tree.query_pairs(merge):
        par[find(i)] = find(j)
    cl = {}
    for i in range(len(ends)):
        cl.setdefault(find(i), []).append(i)
    node_of = {}
    node_pos = {}
    for k, (r, mem) in enumerate(cl.items()):
        node_pos[k] = ends[mem].mean(0)
        for i in mem:
            node_of[i] = k
    # drop tiny edges whose two ends fall in the same node
    keep, bridges = [], []
    for ei, p in enumerate(edges):
        a, b = node_of[2 * ei], node_of[2 * ei + 1]
        if a == b and plen(p) < merge + 0.5:
            bridges.append(p)          # inside a crossing: replaced by a straight connector when two wires are paired
            continue
        keep.append(ei)

    def tangent(ei, end):
        p = edges[ei]
        q = resample(p if end == 0 else p[::-1], 0.5)
        k = min(len(q) - 1, 6)
        v = q[k] - q[0]
        return v / max(np.hypot(*v), 1e-9)
    at_node = {}
    for ei in keep:
        for end in (0, 1):
            at_node.setdefault(node_of[2 * ei + end], []).append((ei, end))
    link = {}
    for n, lst in at_node.items():
        if len(lst) < 2:
            continue
        if len(lst) == 2:
            link[lst[0]] = lst[1]
            link[lst[1]] = lst[0]
            continue
        cand = []
        for i in range(len(lst)):
            for j in range(i + 1, len(lst)):
                u, v = tangent(*lst[i]), tangent(*lst[j])
                ang = math.degrees(math.acos(max(-1, min(1, float(u @ v)))))
                cand.append((180 - ang, i, j))
        used = set()
        for dev, i, j in sorted(cand):
            if dev > max_dev:
                break
            if i in used or j in used:
                continue
            used.update((i, j))
            link[lst[i]] = lst[j]
            link[lst[j]] = lst[i]
    seen = set()
    chains = []

    def walk(ei, end):
        pts = []
        cur = (ei, end)
        while True:
            e, en = cur
            seen.add(e)
            p = edges[e] if en == 0 else edges[e][::-1]
            pts.append(p if (not pts or np.hypot(*(pts[-1][-1] - p[0])) > 0.01) else p[1:])
            nxt = link.get((e, 1 - en))
            if nxt is None or nxt[0] in seen:
                break
            cur = nxt
        return np.vstack(pts)
    for ei in keep:                      # open chains start at an unlinked end
        if ei in seen:
            continue
        for end in (0, 1):
            if (ei, end) not in link:
                chains.append(walk(ei, end))
                break
    for ei in keep:                      # remaining cycles
        if ei not in seen:
            pts = walk(ei, 0)
            if np.hypot(*(pts[0] - pts[-1])) > 0.01:
                pts = np.vstack([pts, pts[:1]])
            chains.append(pts)
    chains += closed_own
    # a bridge that no chain covers would leave a gap: keep it as its own short wire
    if bridges:
        dense = np.vstack([resample(c, 0.3) for c in chains]) if chains else np.zeros((1, 2))
        tr = cKDTree(dense)
        for b_ in bridges:
            if tr.query(resample(b_, 0.3))[0].max() > 0.6:
                chains.append(b_)
    # walls under 2 mm are not wires: append each to the neighbouring wire that continues most nearly straight
    ABSORBED.clear()
    for ci in [i for i, c in enumerate(chains) if plen(c) < 2.0]:
        c = chains[ci]
        best = None
        for cend in (0, 1):
            cp = c if cend == 0 else c[::-1]            # cp[0] is the shared end
            vc = cp[-1] - cp[0]
            vc = vc / max(np.hypot(*vc), 1e-9)
            for oi, o in enumerate(chains):
                if oi == ci or plen(o) < 2.0:
                    continue
                for oend in (0, 1):
                    op = o if oend == 0 else o[::-1]    # op[0] is the end of o
                    dd = float(np.hypot(*(op[0] - cp[0])))
                    if dd > 3.0:
                        continue
                    q = resample(op, 0.5)
                    uo = q[0] - q[min(len(q) - 1, 4)]    # direction pointing out of o
                    uo = uo / max(np.hypot(*uo), 1e-9)
                    score = float(uo @ vc) - 0.05 * dd
                    if best is None or score > best[0]:
                        best = (score, oi, oend, cend)
        if best is None or best[0] < 0.2:
            # no wire ends here: the stub hangs off a closed outline. Open that outline at the joint and run the stub into it.
            for cend in (0, 1):
                cp = c if cend == 0 else c[::-1]
                for oi, o in enumerate(chains):
                    if oi == ci or o is None or plen(o) < 2.0 or np.hypot(*(o[0] - o[-1])) > 0.05:
                        continue
                    k = int(np.argmin(np.hypot(*(o - cp[0]).T)))
                    if np.hypot(*(o[k] - cp[0])) <= 0.6 and 0 < k < len(o) - 1:
                        rot = np.vstack([o[k:-1], o[:k + 1]])
                        chains[oi] = np.vstack([cp[::-1], rot[0:]]) if False else np.vstack([cp[::-1], rot])
                        ABSORBED.append(dict(length_mm=round(plen(c), 2), at_mm=[round(float(cp[0][0]), 1), round(float(cp[0][1]), 1)], into_chain=oi, via="closed outline opened at the joint"))
                        chains[ci] = None
                        best = "done"
                        break
                if best == "done":
                    break
            if best == "done" or best is None:
                continue
        _, oi, oend, cend = best
        o = chains[oi]
        o2 = o if oend == 1 else o[::-1]                 # end of o last
        cp = c if cend == 0 else c[::-1]
        chains[oi] = np.vstack([o2, cp[1:]]) if np.hypot(*(o2[-1] - cp[0])) < 0.01 else np.vstack([o2, cp])
        ABSORBED.append(dict(length_mm=round(plen(c), 2), at_mm=[round(float(cp[0][0]), 1), round(float(cp[0][1]), 1)], into_chain=oi))
        chains[ci] = None
    keep_idx = [i for i, c in enumerate(chains) if c is not None]
    for rank, i in enumerate(keep_idx):
        for a_ in ABSORBED:
            if a_["into_chain"] == i:
                a_["into_chain_id"] = f"c{rank + 1}"
    chains = [chains[i] for i in keep_idx]
    return [dict(id=f"c{k + 1}", points_mm=c.tolist(), length_mm=plen(c)) for k, c in enumerate(chains)]


def classify(wires):
    info = []
    for w in wires:
        p = np.array(w["points_mm"])
        closed = bool(np.hypot(*(p[0] - p[-1])) < 0.3)
        x0, y0 = p.min(0)
        x1, y1 = p.max(0)
        info.append(dict(p=p, closed=closed, bb=(x0, y0, x1, y1), L=plen(p), w=x1 - x0, h=y1 - y0))
    flat = [(not i["closed"]) and i["h"] <= max(6.0, 0.15 * i["w"]) and i["w"] >= 4 * i["h"] - 1e-9 for i in info]
    nonflat = [k for k in range(len(info)) if not flat[k]]
    subj_bb, subj = None, set()
    if nonflat:
        top = max(info[k]["L"] for k in nonflat)
        subj = {k for k in nonflat if info[k]["L"] >= 0.5 * top and info[k]["L"] > 250}
        if subj:
            b = np.array([info[k]["bb"] for k in subj])
            subj_bb = (b[:, 0].min() - 2, b[:, 1].min() - 2, b[:, 2].max() + 2, b[:, 3].max() + 2)
    groups = []
    for k, i in enumerate(info):
        bb = i["bb"]
        inside = subj_bb and bb[0] >= subj_bb[0] and bb[1] >= subj_bb[1] and bb[2] <= subj_bb[2] and bb[3] <= subj_bb[3]
        if k in subj:
            g = "subject"
        elif flat[k]:
            g = "horizon/water"
        elif inside or i["L"] < 40:
            g = "detail"
        else:
            g = "scenery"
        groups.append(g)
    return info, groups


# ----------------------------------------------------------------- label placement
RES = 4.0       # grid px per mm
OFF = 20.0      # grid margin, mm
GN = int((WIN + 2 * OFF) * RES)


def g2(p):
    return np.round((np.asarray(p) + OFF) * RES).astype(np.int32)


def rasterise_wires(paths, thick_mm):
    m = np.zeros((GN, GN), np.uint8)
    for p in paths:
        cv2.polylines(m, [g2(p).reshape(-1, 1, 2)], False, 1, int(round(thick_mm * RES)))
    return m.astype(bool)


def rect_px(cx, cy, w, h):
    x0, x1 = int(math.floor((cx - w / 2 + OFF) * RES)), int(math.ceil((cx + w / 2 + OFF) * RES))
    y0, y1 = int(math.floor((cy - h / 2 + OFF) * RES)), int(math.ceil((cy + h / 2 + OFF) * RES))
    return x0, y0, x1, y1


def rect_free(occ, cx, cy, w, h):
    x0, y0, x1, y1 = rect_px(cx, cy, w, h)
    if x0 < 0 or y0 < 0 or x1 > GN or y1 > GN:
        return False
    return not occ[y0:y1, x0:x1].any()


def reserve(occ, cx, cy, w, h, pad=0.3):
    x0, y0, x1, y1 = rect_px(cx, cy, w + 2 * pad, h + 2 * pad)
    occ[max(y0, 0):y1, max(x0, 0):x1] = True


def text_box_mm(txt, pt, scale, font=FONTB, pad_mm=0.7):
    """Size (pattern mm) of a label of `pt` points when the pattern is drawn at `scale` (page mm per pattern mm)."""
    w = stringWidth(txt, font, pt) / MM + 2 * pad_mm
    h = pt * 0.72 / MM + 2 * pad_mm
    return w / scale, h / scale


def region_mask(bounds):
    m = np.zeros((GN, GN), bool)
    x0, y0, x1, y1 = bounds
    m[max(int((y0 + OFF) * RES), 0):int((y1 + OFF) * RES), max(int((x0 + OFF) * RES), 0):int((x1 + OFF) * RES)] = True
    return m


def place_cell_labels(grid, occ_wires, letters, areas, scale, pt=9, bounds=(-8, -8, 308, 308)):
    """Return {cell: dict(x,y,w,h,leader:(x,y) or None, text)}.  grid: HxW id map on the OFF/RES grid."""
    inreg = region_mask(bounds)
    occ_wires = occ_wires | ~inreg
    occ = occ_wires.copy()
    occ_lab = np.zeros_like(occ)
    out = {}
    pending = []
    present = set(np.unique(grid[inreg]).tolist())
    letters = {c: v for c, v in letters.items() if c in present}
    for cid in sorted(letters, key=lambda c: -areas[c]):
        txt = letters[cid]
        w, h = text_box_mm(txt, pt, scale)
        mask = (grid == cid) & ~occ_wires
        if not mask.any():
            pending.append(cid)
            continue
        er = cv2.erode(mask.astype(np.uint8), np.ones((int(math.ceil(h * RES)) + 2, int(math.ceil(w * RES)) + 2), np.uint8))
        edt = distance_transform_edt(mask)
        er = (er > 0) & ~occ
        if er.any():
            sc = np.where(er, edt, -1)
            iy, ix = np.unravel_index(np.argmax(sc), sc.shape)
            cx, cy = ix / RES - OFF, iy / RES - OFF
            out[cid] = dict(x=cx, y=cy, w=w, h=h, leader=None, text=txt)
            reserve(occ, cx, cy, w, h)
            reserve(occ_lab, cx, cy, w, h)
        else:
            pending.append(cid)
    for cid in sorted(pending, key=lambda c: areas[c]):
        txt = letters[cid]
        w, h = text_box_mm(txt, pt, scale)
        mask = (grid == cid) & inreg
        edt = distance_transform_edt(mask) if mask.any() else None
        if edt is not None:
            iy, ix = np.unravel_index(np.argmax(edt), edt.shape)
            px, py = ix / RES - OFF, iy / RES - OFF
        else:
            px = py = WIN / 2
        found = None
        for strict in (True, False):
            for r in np.arange(w / 2 + 3, 90, 1.5):
                for a in np.linspace(0, 2 * math.pi, 32, endpoint=False) + 0.4:
                    cx, cy = px + r * math.cos(a), py + r * math.sin(a)
                    if not rect_free(occ, cx, cy, w + 1.0, h + 1.0):
                        continue
                    if strict:
                        n_s = int(r / 0.4)
                        hit = False
                        for u in np.linspace(0.0, 1.0, max(n_s, 2)):
                            qx, qy = cx + (px - cx) * u, cy + (py - cy) * u
                            if abs(qx - cx) < w / 2 + 0.8 and abs(qy - cy) < h / 2 + 0.8:
                                continue
                            gx, gy = int((qx + OFF) * RES), int((qy + OFF) * RES)
                            if 0 <= gx < GN and 0 <= gy < GN and occ_lab[gy, gx]:
                                hit = True
                                break
                        if hit:
                            continue
                    found = (cx, cy)
                    break
                if found:
                    break
            if found:
                break
        if found is None:
            found = (px + 8, py)
        out[cid] = dict(x=found[0], y=found[1], w=w, h=h, leader=(px, py), text=txt)
        reserve(occ, found[0], found[1], w + 1.0, h + 1.0)
        reserve(occ_lab, found[0], found[1], w + 1.0, h + 1.0)
        for m_ in (occ, occ_lab):
            cv2.line(m_.view(np.uint8), tuple(g2(found)), tuple(g2((px, py))), 1, 3)
    return out


def place_wire_labels(paths, order_idx, scale, pt=8.5, bounds=(-8, -8, 308, 308)):
    """paths: list of smoothed polylines in placement order.  Returns list of dict(x,y,w,h,anchor,text)."""
    occ = rasterise_wires(paths, 2.4) | ~region_mask(bounds)
    out = []
    for n, p in enumerate(paths):
        txt = str(n + 1)
        w, h = text_box_mm(txt, pt, scale, pad_mm=0.5)
        q = resample(p, 3.0)
        bx0, by0_, bx1, by1 = bounds
        q = q[(q[:, 0] >= bx0) & (q[:, 0] <= bx1) & (q[:, 1] >= by0_) & (q[:, 1] <= by1)]
        if len(q) == 0:
            out.append(None)
            continue
        nq = len(q)
        order = sorted(range(nq), key=lambda i: abs(i - nq / 2))
        found = None
        for extra in (0.0, 2.5, 5.0, 8.0, 12.0, 18.0, 26.0, 36.0):
            for i in order:
                a = q[max(i - 1, 0)]
                b = q[min(i + 1, nq - 1)]
                t = b - a
                tn = np.hypot(*t)
                if tn < 1e-6:
                    continue
                nrm = np.array([-t[1], t[0]]) / tn
                d = 0.5 * (abs(nrm[0]) * w + abs(nrm[1]) * h) + 1.6 + extra
                for sgn in (1, -1):
                    c = q[i] + sgn * nrm * d
                    if rect_free(occ, c[0], c[1], w, h):
                        found = (c, q[i])
                        break
                if found:
                    break
            if found:
                break
        if found is None:
            found = (q[nq // 2] + np.array([15, 15]), q[nq // 2])
        c, anc = found
        out.append(dict(x=float(c[0]), y=float(c[1]), w=w, h=h, anchor=(float(anc[0]), float(anc[1])), text=txt))
        reserve(occ, c[0], c[1], w, h, pad=0.6)
    return out


# ----------------------------------------------------------------- pdf helpers
class Page:
    """Canvas wrapper in mm, origin top-left, y down."""

    def __init__(self, c, h_mm):
        self.c, self.H = c, h_mm

    def X(self, x):
        return x * MM

    def Y(self, y):
        return (self.H - y) * MM

    def line(self, x0, y0, x1, y1, w_pt=0.5, col="#000000", cap=0):
        c = self.c
        c.setStrokeColor(col)
        c.setLineWidth(w_pt)
        c.setLineCap(cap)
        c.line(self.X(x0), self.Y(y0), self.X(x1), self.Y(y1))

    def rect(self, x, y, w, h, stroke=1, fill=0, w_pt=0.5, scol="#000000", fcol=None):
        c = self.c
        c.setLineWidth(w_pt)
        c.setStrokeColor(scol)
        if fcol:
            c.setFillColor(fcol)
        c.rect(self.X(x), self.Y(y + h), w * MM, h * MM, stroke=stroke, fill=fill)

    def text(self, x, y, s, pt=9, font=FONT, col="#000000", anchor="l"):
        """y is the text baseline."""
        c = self.c
        c.setFillColor(col)
        c.setFont(font, pt)
        if anchor == "l":
            c.drawString(self.X(x), self.Y(y), s)
        elif anchor == "c":
            c.drawCentredString(self.X(x), self.Y(y), s)
        else:
            c.drawRightString(self.X(x), self.Y(y), s)

    def poly(self, pts, tf, w_pt, col, closed=False, dash=None):
        c = self.c
        c.setStrokeColor(col)
        c.setLineWidth(w_pt)
        c.setLineCap(1)
        c.setLineJoin(1)
        c.setDash(*(dash or ([], 0)))
        p = c.beginPath()
        for k, (x, y) in enumerate(pts):
            X, Y = self.X(tf(x, y)[0]), self.Y(tf(x, y)[1])
            (p.moveTo if k == 0 else p.lineTo)(X, Y)
        if closed:
            p.close()
        c.drawPath(p, stroke=1, fill=0)
        c.setDash([], 0)

    def wrap(self, x, y, s, width, pt=9, font=FONT, lead=None, col="#000000"):
        lead = lead or pt * 1.28 / MM
        words, cur, ln = s.split(), "", []
        for wd in words:
            t = (cur + " " + wd).strip()
            if stringWidth(t, font, pt) / MM <= width:
                cur = t
            else:
                ln.append(cur)
                cur = wd
        ln.append(cur)
        for k, t in enumerate(ln):
            self.text(x, y + k * lead, t, pt, font, col)
        return y + len(ln) * lead


def fmt(x, n=1):
    return f"{x:,.{n}f}"


def draw_bar(P, x, y, length_mm, label, pt=9):
    """Scale-check bar with end ticks; baseline of label under bar."""
    P.line(x, y, x + length_mm, y, 1.4, "#000000", 0)
    for xx in (x, x + length_mm):
        P.line(xx, y - 3, xx, y + 3, 0.8, "#000000", 0)
    P.line(x + length_mm / 2, y - 2, x + length_mm / 2, y + 2, 0.6)
    P.text(x, y + 7.2, label, pt, FONT)


def cross(P, x, y, r=4.0, w_pt=0.6):
    P.line(x - r, y, x + r, y, w_pt)
    P.line(x, y - r, x, y + r, w_pt)
    P.c.setStrokeColor("#000000")
    P.c.setLineWidth(w_pt)
    P.c.circle(P.X(x), P.Y(y), 1.2 * MM, stroke=1, fill=0)


# ----------------------------------------------------------------- main build
def build(a):
    os.makedirs(a.out, exist_ok=True)
    name = a.name
    d = json.load(open(a.wires))
    plan = json.load(open(a.plan))
    lab = np.array(Image.open(a.labels).convert("RGB")).astype(np.int64)
    ids = lab[..., 0] + 256 * lab[..., 1] + 65536 * lab[..., 2]
    mmpx = d["mm_per_px"]
    wmm = float(d["window_mm"][0])
    assert abs(wmm - WIN) < 1e-6 and abs(float(d["window_mm"][1]) - WIN) < 1e-6, "window must be 300 x 300"

    # ---- wires: classify, order, smooth
    harness_n = len(d["wires"])
    harness_short = sum(1 for w in d["wires"] if w["length_mm"] < 10)
    harness_len = sum(plen(np.array(w["points_mm"])) for w in d["wires"])
    wires_in = chain_walls(d["walls"])
    absorbed = [dict(a_) for a_ in ABSORBED]
    wall_len = sum(plen(np.array(w["points_mm"])) for w in d["walls"])
    info, groups = classify(wires_in)
    d["wires"] = wires_in
    frame_pts = np.array([[WIN / 2, WIN], [0, WIN], [0, 0], [WIN, 0], [WIN, WIN], [WIN / 2, WIN]], float)
    border_in_wires = any(i["L"] > 1000 for i in info)
    SHORT_MM = 10.0
    items = []
    for i, g, w in zip(info, groups, d["wires"]):
        items.append(dict(src_id=w["id"], group=g, closed=i["closed"], src=i["p"], src_len=float(w["length_mm"])))
    for t in items:
        t["short"] = t["src_len"] < SHORT_MM
        t["rank"] = 3 if (t["short"] and t["group"] != "detail") else GROUP_RANK[t["group"]]
    items.sort(key=lambda t: (t["rank"], -t["src_len"]))
    for t in items:
        t["pts"] = smooth(t["src"], 0.75, 0.25, t["closed"])
        if t["closed"]:
            t["pts"][-1] = t["pts"][0]
        else:
            t["pts"][0], t["pts"][-1] = t["src"][0], t["src"][-1]
        t["len"] = plen(t["pts"])
        t["rad"] = min_radius(t["src"], t["closed"])
        t["ring"] = None
        if t["closed"] and t["len"] < 40:
            q = resample(t["pts"], 0.25)
            r = np.hypot(*(q - q.mean(0)).T)
            if r.max() / max(r.min(), 1e-6) < 1.25:
                t["ring"] = 2 * float(r.mean())
    items.insert(0, dict(src_id="frame", group="frame", closed=True, src=frame_pts, pts=frame_pts, src_len=4 * WIN,
                         len=4 * WIN, rad=None, ring=None, short=False, rank=0))
    for n, t in enumerate(items):
        t["n"] = n + 1
        t["cut"] = t["len"] * (1 + CUT_PCT) + CUT_ADD
    # ends joined/free
    for n, t in enumerate(items):
        if t["closed"]:
            t["ends"] = "-"
            t["ends_joined"] = None
            continue
        res = []
        for e in (t["pts"][0], t["pts"][-1]):
            best = 1e9
            for m, o in enumerate(items):
                if m == n:
                    continue
                q = resample(o["pts"], 0.5) if o["group"] != "frame" else None
                if o["group"] == "frame":
                    dd = min(e[0], WIN - e[0], e[1], WIN - e[1])
                else:
                    dd = float(np.hypot(*(q - e).T).min())
                best = min(best, dd)
            res.append(best <= 1.6)
        t["ends_joined"] = res
        nj = sum(res)
        t["ends"] = "2 joined" if nj == 2 else ("1 joined, 1 free" if nj == 1 else "2 free")

    n_short = sum(1 for t in items if t['short'])
    cid2n = {t["src_id"]: t["n"] for t in items}
    for a_ in absorbed:
        a_["into_wire_number"] = cid2n.get(a_.get("into_chain_id"))
        a_.pop("into_chain", None)
    tot_len = sum(t["len"] for t in items)
    tot_cut = sum(t["cut"] for t in items)
    buy = tot_cut * (1 + BUY_MARGIN)

    # ---- jars
    area = {c["id"]: c["area_mm2"] for c in d["cells"]}
    jars = []
    for j in plan["palette"]:
        cells = [int(c) for c in j["cells"]]
        ar = sum(area[c] for c in cells)
        jars.append(dict(hex=j["hex"].upper(), cells=cells, area_mm2=ar))
    jars.sort(key=lambda j: -j["area_mm2"])
    used = {}
    for k, j in enumerate(jars):
        j["letter"] = chr(65 + k) if k < 26 else f"A{chr(65 + k - 26)}"
        nm = colour_name(j["hex"])
        used[nm] = used.get(nm, 0) + 1
        j["name"] = nm if used[nm] == 1 else f"{nm} ({used[nm]})"
        j["area_cm2"] = j["area_mm2"] / 100.0
        j["vol_cm3"] = j["area_mm2"] * FILL_DEPTH_MM / 1000.0
        j["g_per_mm"] = j["area_mm2"] * 1.0 / 1000.0 * BULK_G_CM3
        j["grams"] = j["vol_cm3"] * BULK_G_CM3
    cell_jar = {}
    for j in jars:
        for c in j["cells"]:
            cell_jar[c] = j
    letters = {c: j["letter"] for c, j in cell_jar.items()}
    n_cells = len(d["cells"])
    tot_sand = sum(j["grams"] for j in jars)
    tot_sand_1mm = sum(j["g_per_mm"] for j in jars)

    # ---- label grid (id map on the 2 px/mm grid)
    small = cv2.resize(ids.astype(np.int32), (int(WIN * RES), int(WIN * RES)), interpolation=cv2.INTER_NEAREST)
    grid = np.full((GN, GN), -1, np.int32)
    o = int(OFF * RES)
    grid[o:o + small.shape[0], o:o + small.shape[1]] = small

    # ---- narrowest cells (between wire edges, from the label map)
    narrow = []
    for c_ in d["cells"]:
        m_ = ids == c_["id"]
        if not m_.any():
            continue
        ys_, xs_ = np.where(m_)
        y0_, y1_, x0_, x1_ = ys_.min(), ys_.max() + 1, xs_.min(), xs_.max() + 1
        sub = np.pad(m_[y0_:y1_, x0_:x1_], 1)
        e_ = distance_transform_edt(sub)
        k_ = np.unravel_index(np.argmax(e_), e_.shape)
        narrow.append(dict(cell=c_["id"], width_mm=2 * float(e_.max()) * mmpx, x=(x0_ + k_[1] - 1) * mmpx, y=(y0_ + k_[0] - 1) * mmpx))
    narrow.sort(key=lambda r_: r_["width_mm"])
    sb = None
    for t in items:
        if t["group"] == "subject":
            b_ = np.array([t["pts"].min(0), t["pts"].max(0)])
            sb = b_ if sb is None else np.array([np.minimum(sb[0], b_[0]), np.maximum(sb[1], b_[1])])
    leg = None
    if sb is not None:
        r0 = int((sb[0][1] + 0.62 * (sb[1][1] - sb[0][1])) / mmpx)
        r1 = int((sb[1][1] - 3.0) / mmpx)
        cx0_, cx1_ = int((sb[0][0] - 3) / mmpx), int((sb[1][0] + 3) / mmpx)
        runs = []
        for row in range(r0, max(r1, r0 + 1)):
            seg = ids[row, cx0_:cx1_]
            st = 0
            for k_ in range(1, len(seg) + 1):
                if k_ == len(seg) or seg[k_] != seg[st]:
                    if seg[st] > 0 and 2 <= k_ - st:
                        wmm_ = (k_ - st) * mmpx
                        if wmm_ < 8.0:
                            runs.append((wmm_, row * mmpx, (cx0_ + st) * mmpx))
                    st = k_
        if runs:
            ws = np.array([r_[0] for r_ in runs])
            lo = runs[int(np.argmin(ws))]
            leg = dict(narrowest_mm=float(np.percentile(ws, 2)), median_mm=float(np.median(ws)), at_y_mm=lo[1], at_x_mm=lo[2], samples=len(runs))
    leg_cells = [leg] if leg else []

    # ---- colour-plan raster
    lut = np.zeros((int(ids.max()) + 1, 3), np.uint8)
    lut[:] = 255
    for c, j in cell_jar.items():
        if c < len(lut):
            lut[c] = hex2rgb(j["hex"])
    rgb = lut[ids]
    wire_px = ids == 0
    if wire_px.any():
        idx = distance_transform_edt(wire_px, return_distances=False, return_indices=True)
        rgb = rgb[idx[0], idx[1]]
    fill_img = Image.fromarray(rgb).resize((1200, 1200), Image.LANCZOS)

    paths_sm = [t["pts"] for t in items]

    # =============================================================== SVG
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIN:g}mm" height="{WIN:g}mm" viewBox="0 0 {WIN:g} {WIN:g}">',
           f'<title>{name} {a.title} - full-size pattern, 300 x 300 mm</title>',
           f'<g fill="none" stroke="#000" stroke-width="{LINE_MM}" stroke-linecap="round" stroke-linejoin="round">']
    for t in items:
        if t["group"] == "frame":
            svg.append(f'<rect id="frame" x="0" y="0" width="{WIN:g}" height="{WIN:g}"/>')
        else:
            pts = " ".join(f"{x:.3f},{y:.3f}" for x, y in t["pts"])
            svg.append(f'<polyline id="wire{t["n"]}" points="{pts}"/>')
    svg.append("</g></svg>")
    open(os.path.join(a.out, f"{name}_pattern.svg"), "w").write("\n".join(svg))

    # =============================================================== full-size PDF
    def draw_lines(P, tf, w_pt, col="#000000", clip=None):
        for t in items:
            P.poly(t["pts"], tf, w_pt, col, closed=(t["group"] == "frame"))

    FW, FH = 13 * IN, 19 * IN
    c = rl_canvas.Canvas(os.path.join(a.out, f"{name}_pattern_fullsize.pdf"), pagesize=(FW * MM, FH * MM))
    c.setTitle(f"{name} full-size pattern")
    try:
        c.setViewerPreference("PrintScaling", "None")
    except Exception:
        pass
    P = Page(c, FH)
    fx, fy = (FW - WIN) / 2, 40.0
    tf = lambda x, y: (fx + x, fy + y)
    draw_lines(P, tf, LINE_MM * MM)
    for cx_, cy_ in CORNER_MARKS:
        cross(P, fx + cx_, fy + cy_, 3.0)
    P.text(FW / 2, 21, f"{name}  -  {a.title}", 18, FONTB, anchor="c")
    P.text(FW / 2, 30, "PRINT AT ACTUAL SIZE (100%).  Do not 'fit to page' or 'shrink to printable area'.", 11, FONTB, anchor="c")
    by = fy + WIN + 22
    draw_bar(P, fx, by, 100.0, "100 mm scale-check bar")
    draw_bar(P, fx + 120, by, 4 * IN, "4 in scale-check bar")
    P.text(fx, by + 22, "Check both bars with a ruler after printing. The frame is 300 x 300 mm (line centre to line centre).", 10)
    P.text(fx, by + 29, "The four crosses sit 8 mm outside the frame corners, in line with the frame edges. Everything inside the frame is pattern line only.", 10)
    P.text(fx, by + 36, f"Page 13 x 19 in (Super B / A3+).  Line width {LINE_MM} mm.  {name}", 10)
    c.showPage()
    c.save()

    # =============================================================== tiles
    LW, LH = 8.5 * IN, 11 * IN
    mg = 0.5 * IN
    pw, ph = LW - 2 * mg, LH - 2 * mg      # printable 190.5 x 254
    ov = 15.0
    pad_out = 12.0
    cover = WIN + 2 * pad_out
    nc = max(1, math.ceil((cover - ov) / (pw - ov)))
    nr = max(1, math.ceil((cover - ov) / (ph - ov)))
    tw = (cover + ov * (nc - 1)) / nc
    th = (cover + ov * (nr - 1)) / nr
    tiles = []
    for r in range(nr):
        for k in range(nc):
            x0 = -pad_out + k * (tw - ov)
            y0 = -pad_out + r * (th - ov)
            tiles.append(dict(id=f"{chr(65 + r)}{k + 1}", r=r, k=k, x0=x0, y0=y0, x1=x0 + tw, y1=y0 + th))
    ct = rl_canvas.Canvas(os.path.join(a.out, f"{name}_pattern_letter_tiles.pdf"), pagesize=(LW * MM, LH * MM))
    ct.setTitle(f"{name} letter tiles")
    try:
        ct.setViewerPreference("PrintScaling", "None")
    except Exception:
        pass
    P = Page(ct, LH)
    # assembly page
    P.text(mg, mg + 6, f"{name}  -  {a.title}: assembly map", 14, FONTB)
    P.text(mg, mg + 13, f"{len(tiles)} Letter pages ({nc} across x {nr} down), printed at actual size (100%).", 10)
    ms = 120.0 / cover
    mx, my = (LW - 120.0) / 2, mg + 20
    mtf = lambda x, y: (mx + (x + pad_out) * ms, my + (y + pad_out) * ms)
    cols = ["#e8f0fb", "#fdf1dc", "#e9f6e6", "#f6e6f2"]
    for t in tiles:
        x0, y0 = mtf(t["x0"], t["y0"])
        P.rect(x0, y0, tw * ms, th * ms, 1, 1, 0.8, "#555555", cols[(t["r"] + t["k"]) % 2 + 2 * (t["r"] % 2)] if False else cols[(t["r"] * nc + t["k"]) % 4])
    for t in tiles:       # overlap strips
        x0, y0 = mtf(t["x0"], t["y0"])
        if t["k"] < nc - 1:
            P.rect(x0 + (tw - ov) * ms, y0, ov * ms, th * ms, 1, 1, 0.3, "#cc6666", "#f4c9c9")
        if t["r"] < nr - 1:
            P.rect(x0, y0 + (th - ov) * ms, tw * ms, ov * ms, 1, 1, 0.3, "#cc6666", "#f4c9c9")
    P.c.setLineWidth(0.4)
    for t in items:
        P.poly(t["pts"], mtf if False else (lambda x, y: (mx + (x + pad_out) * ms, my + (y + pad_out) * ms)), 0.5, "#777777",
               closed=(t["group"] == "frame"))
    for t in tiles:
        x0, y0 = mtf(t["x0"], t["y0"])
        P.text(x0 + 3, y0 + 11, t["id"], 20, FONTB, "#222222")
    yy = my + 120 + 8
    yy = P.wrap(mg, yy, "How to assemble", 190, 11, FONTB) + 1
    steps = [
        "1. Print every page at actual size (100%): in the print dialog choose 'Actual size' or 'Scale 100%', never 'Fit'. Check the 100 mm and 4 in bars on each page with a ruler.",
        "2. Pages are lettered by row (A, B) and numbered by column (1, 2). Each page carries its label and a small page map showing where it sits.",
        "3. The grey corner marks on each page show the edge of its printed area. On a page that has a neighbour to its left or above (A2, B1, B2 here), trim the white paper off that side along the grey marks, then lay it over its neighbour.",
        "4. Inside the frame, pages are aligned by laying the pattern lines on top of each other: the pink strips are the 15 mm overlaps, and the same lines are printed on both pages. There are no alignment marks inside the frame, because carbon transfer would copy them.",
        "5. Outside the frame, small crosses mark where each seam meets the frame edge. Match the crosses on neighbouring pages too, then tape the pages together on the back.",
        "6. The four crosses at the frame corners match the ones on the full-size sheet. 'joins X' beside the right or bottom edge of a page names the neighbour on that side.",
        "7. Prefer the full-size print for transfer. The tiles work too, but check the joins against a ruler: the frame should measure 300 mm.",
    ]
    for s_ in steps:
        yy = P.wrap(mg, yy, s_, 190, 9, FONT) + 1.2
    P.text(mg, LH - mg + 2, "Tile size %.1f x %.1f mm. Overlap %g mm. Pages printed at 100%%." % (tw, th, ov), 8.5, FONT, "#444444")
    ct.showPage()

    # tile pages
    ov_x_c = {t["k"]: t["x0"] + (tw - ov) + ov / 2 for t in tiles if t["k"] < nc - 1}   # centre of overlap with next col
    ov_y_c = {t["r"]: t["y0"] + (th - ov) + ov / 2 for t in tiles if t["r"] < nr - 1}
    tile_cross_log = []
    for t in tiles:
        P = Page(ct, LH)
        bx, by0 = mg, mg
        ttf = lambda x, y, t=t: (bx + (x - t["x0"]), by0 + (y - t["y0"]))
        ct.saveState()
        p = ct.beginPath()
        p.rect(P.X(bx), P.Y(by0 + th), tw * MM, th * MM)
        ct.clipPath(p, stroke=0, fill=0)
        draw_lines(P, ttf, LINE_MM * MM)
        marks = list(CORNER_MARKS)
        for xc in {tt["x0"] + (tw - ov) + ov / 2 for tt in tiles if tt["k"] < nc - 1}:
            marks += [(xc, -MARK_OUT), (xc, WIN + MARK_OUT)]
        for yc in {tt["y0"] + (th - ov) + ov / 2 for tt in tiles if tt["r"] < nr - 1}:
            marks += [(-MARK_OUT, yc), (WIN + MARK_OUT, yc)]
        for xx, yy_ in marks:
            if t["x0"] + 3 <= xx <= t["x1"] - 3 and t["y0"] + 3 <= yy_ <= t["y1"] - 3:
                x_, y_ = ttf(xx, yy_)
                cross(P, x_, y_, 3.0, 0.5)
                tile_cross_log.append((t["id"], xx, yy_))
        ct.restoreState()
        for sx, sy in ((0, 0), (1, 0), (0, 1), (1, 1)):    # crop corner marks, outside the box
            cx_, cy_ = bx + sx * tw, by0 + sy * th
            dx, dy = (-1 if sx == 0 else 1), (-1 if sy == 0 else 1)
            P.line(cx_ + dx * 1, cy_, cx_ + dx * 6, cy_, 0.4, "#888888")
            P.line(cx_, cy_ + dy * 1, cx_, cy_ + dy * 6, 0.4, "#888888")
        iy0 = by0 + th + 14
        P.text(bx, iy0 + 6, t["id"], 40, FONTB)
        P.text(bx + 34, iy0 - 2, f"{name}  -  {a.title}", 11, FONTB)
        P.text(bx + 34, iy0 + 5, f"Tile {t['id']} of {len(tiles)}  (row {chr(65 + t['r'])}, column {t['k'] + 1})", 10)
        P.text(bx + 34, iy0 + 12, "PRINT AT ACTUAL SIZE (100%)", 10, FONTB)
        if t["k"] < nc - 1:
            P.text(bx + tw + 2, by0 + th / 2, "joins", 8.5, FONT, "#444444")
            P.text(bx + tw + 2, by0 + th / 2 + 4, chr(65 + t["r"]) + str(t["k"] + 2), 8.5, FONTB, "#444444")
        if t["r"] < nr - 1:
            P.text(bx + tw / 2 - 12, by0 + th + 5, f"joins {chr(65 + t['r'] + 1)}{t['k'] + 1} below", 8.5, FONT, "#444444")
        # page map
        pm = 44.0
        pmx, pmy = bx + pw - pm, iy0 - 8
        s2 = pm / cover
        P.rect(pmx, pmy, pm, pm, 1, 0, 0.6, "#000000")
        P.poly(frame_pts, lambda x, y: (pmx + (x + pad_out) * s2, pmy + (y + pad_out) * s2), 0.5, "#555555", closed=True)
        for u in tiles:
            P.rect(pmx + (u["x0"] + pad_out) * s2, pmy + (u["y0"] + pad_out) * s2, tw * s2, th * s2, 1,
                   1 if u is t else 0, 0.4, "#555555", "#c8d8f4")
            if u is t:
                pass
        for u in tiles:
            P.text(pmx + (u["x0"] + pad_out) * s2 + tw * s2 / 2, pmy + (u["y0"] + pad_out) * s2 + th * s2 / 2 + 1.5, u["id"], 8,
                   FONTB if u is t else FONT, "#000000", "c")
        P.text(pmx, pmy + pm + 4, "page map (you are here)", 8)
        by_ = iy0 + 30
        draw_bar(P, bx, by_, 100.0, "100 mm scale-check bar", 9)
        draw_bar(P, bx, by_ + 18, 4 * IN, "4 in scale-check bar", 9)
        P.text(bx, by_ + 36, "Align crosses with the neighbouring tile, then tape. Crosses are not pattern.", 8.5, FONT, "#444444")
        ct.showPage()
    ct.save()

    # =============================================================== build sheet
    bs = rl_canvas.Canvas(os.path.join(a.out, f"{name}_build_sheet.pdf"), pagesize=(LW * MM, LH * MM))
    bs.setTitle(f"{name} build sheet")
    P = Page(bs, LH)
    M = 15.0
    CW = LW - 2 * M
    npg = [0]

    def head(title):
        npg[0] += 1
        P.text(M, M, f"{name}  -  {a.title}", 9, FONTB)
        P.text(LW - M, M, f"Build sheet  |  page {npg[0]}", 9, FONT, "#444444", "r")
        P.line(M, M + 2, LW - M, M + 2, 0.5, "#888888")
        P.text(M, M + 11, title, 15, FONTB)
        return M + 22

    def foot():
        P.text(M, LH - 9, "Nothing here is bench-tested. Every number is measured in software, calculated, or marked ASSUMED.", 8, FONT, "#444444")

    def next_page():
        foot()
        bs.showPage()

    def table(y, cols, header, rows, rowh=5.6, pt=8.5, newpage=None, bold_last=False, zebra=True):
        """cols: list of (width_mm, align). cells may be str or ('sw', hex)."""
        def hdr(y):
            P.rect(M, y - 4.2, CW, rowh + 0.6, 1, 1, 0.3, "#999999", "#e6e6e6")
            x = M
            for (wc, al), h in zip(cols, header):
                P.text(x + (1.2 if al == "l" else (wc - 1.2 if al == "r" else wc / 2)), y, h, pt, FONTB, anchor=al)
                x += wc
            return y + rowh + 0.6
        y = hdr(y)
        for ri, row in enumerate(rows):
            if y > LH - 22:
                y = newpage()
                y = hdr(y)
            if zebra and ri % 2:
                P.rect(M, y - 4.2, CW, rowh, 0, 1, 0, "#ffffff", "#f5f5f5")
            x = M
            last = bold_last and ri == len(rows) - 1
            for (wc, al), cell in zip(cols, row):
                if isinstance(cell, tuple):
                    P.rect(x + 1.2, y - 3.7, wc - 2.4, rowh - 1.2, 1, 1, 0.4, "#444444", cell[1])
                else:
                    P.text(x + (1.2 if al == "l" else (wc - 1.2 if al == "r" else wc / 2)), y, str(cell), pt,
                           FONTB if last else FONT, anchor=al)
                x += wc
            P.line(M, y + rowh - 4.2, M + CW, y + rowh - 4.2, 0.2, "#cccccc")
            y += rowh
        return y

    # ---- a) cover
    y = head("Cover")
    rimg = ImageReader(a.render)
    side = 120.0
    rx = M + (CW - side) / 2
    bs.drawImage(rimg, P.X(rx), P.Y(y + side), side * MM, side * MM)
    P.rect(rx, y, side, side, 1, 0, 0.6, "#000000")
    P.text(M + CW / 2, y + side + 5, "Simulated render (computer picture, not a photo of a built piece)", 8, FONT, "#444444", "c")
    y += side + 13
    P.text(M, y, f"{a.title}   ({name})", 14, FONTB)
    y += 7
    facts = [
        ("Size", "300 x 300 mm pattern frame, on a 12 in (305 mm) copper sheet (frame sits about 2.5 mm in from each edge, if centred)"),
        ("Cells / jars", f"{n_cells} cells, {len(jars)} sand colours (jars)   [measured in software]"),
        ("Wires", f"{len(items)} wires including the 300 mm frame   [measured in software]"
                  + ("" if not border_in_wires else "  (window border was already in the wire list)")),
        ("Wire, measured", f"{fmt(tot_len / 1000, 2)} m total centre-line length of the printed pattern lines   [measured in software]"),
        ("Wire, cut", f"{fmt(tot_cut / 1000, 2)} m = each wire + {CUT_PCT * 100:g}% + {CUT_ADD:g} mm   [ASSUMED allowance]"),
        ("Wire to buy", f"{fmt(buy / 1000, 2)} m = cut total + {BUY_MARGIN * 100:g}% margin   [ASSUMED margin]"),
        ("Sand", f"about {fmt(tot_sand_1mm, 0)} g per 1 mm of fill depth; {fmt(tot_sand, 0)} g at an ASSUMED {FILL_DEPTH_MM} mm depth, at an ASSUMED {BULK_G_CM3} g/cm3"),
    ]
    for k, v in facts:
        P.text(M, y, k, 9, FONTB)
        y = P.wrap(M + 32, y, v, CW - 32, 9, FONT) + 1.2
    y += 3
    P.text(M, y, "Materials  (all are suggestions, nothing is bench-tested)", 10, FONTB)
    y += 5.5
    mats = [
        f"Copper sheet, 12 in (305 mm) square, flat and clean.",
        f"Gold-colour wire, about {fmt(buy / 1000, 1)} m to buy. Wire height: use what you have (not specified); sand quantities scale with fill depth.",
        f"Coloured sand, one jar per colour: " + ", ".join(f"{j['letter']} {j['name']} {fmt(j['grams'], 0)} g" for j in jars) + " (at the assumed 1.5 mm depth, see Colour plan).",
        "Glue for the wire (suggestion: clear epoxy or gel-type superglue) and a thin clear glue for the sand (suggestion: diluted PVA).",
        "Graphite transfer paper (preferred over waxy carbon paper, which can weaken glue), painter's tape, a hard pencil or stylus, two straight strips for a corner fence, a square.",
        "Tweezers, round-nose pliers, flush cutters, a fine brush or pointed stick for the sand, clear sealer (spray or brush-on).",
        "A second paper copy of the pattern to bend wires on (print the full-size sheet twice, or tile the Letter pages twice).",
    ]
    for m_ in mats:
        P.text(M + 1, y, "-", 9)
        y = P.wrap(M + 5, y, m_, CW - 5, 9, FONT) + 1.0
    next_page()

    # ---- b) colour plan
    occ_w = rasterise_wires(paths_sm, 1.2)

    def colour_map(y, region, scale):
        rx0, ry0, rx1, ry1 = region
        wpg, hpg = (rx1 - rx0) * scale, (ry1 - ry0) * scale
        cx0 = M + (CW - wpg) / 2
        cpt = lambda x, y_: (cx0 + (x - rx0) * scale, y + (y_ - ry0) * scale)
        bs.saveState()
        pth = bs.beginPath()
        pth.rect(P.X(cx0), P.Y(y + hpg), wpg * MM, hpg * MM)
        bs.clipPath(pth, stroke=0, fill=0)
        full = (rx0 <= 0 and ry0 <= 0 and rx1 >= WIN and ry1 >= WIN)
        crop = fill_img.crop((int(max(rx0, 0) * 4), int(max(ry0, 0) * 4), int(min(rx1, WIN) * 4), int(min(ry1, WIN) * 4)))
        px0, py0 = cpt(max(rx0, 0), max(ry0, 0))
        bs.drawImage(ImageReader(crop), P.X(px0), P.Y(py0 + crop.size[1] / 4 * scale), crop.size[0] / 4 * scale * MM, crop.size[1] / 4 * scale * MM)
        for t in items:
            P.poly(t["pts"], cpt, 1.3, "#4a3600", closed=(t["group"] == "frame"))
            P.poly(t["pts"], cpt, 0.7, "#e0b020", closed=(t["group"] == "frame"))
        bs.restoreState()
        P.rect(cx0, y, wpg, hpg, 1, 0, 0.5, "#444444")
        bnd = (-8, -8, 308, 308) if full else region
        cl = place_cell_labels(grid, occ_w, letters, area, scale, pt=9, bounds=bnd)
        for cid, L in cl.items():
            fillhex = cell_jar[cid]["hex"]
            bx_, by_ = cpt(L["x"], L["y"])
            base = by_ + 9 * 0.36 / MM * 0.5 + 0.1
            if L["leader"]:
                lx, ly = cpt(*L["leader"])
                P.line(bx_, by_, lx, ly, 2.0, "#ffffff", 1)
                P.line(bx_, by_, lx, ly, 0.6, "#000000", 1)
                bs.setFillColor("#000000")
                bs.circle(P.X(lx), P.Y(ly), 0.6 * MM, stroke=0, fill=1)
                P.rect(bx_ - L["w"] * scale / 2, by_ - L["h"] * scale / 2, L["w"] * scale, L["h"] * scale, 1, 1, 0.5, "#000000", "#ffffff")
                P.text(bx_, base, L["text"], 9, FONTB, "#000000", "c")
            else:
                P.text(bx_, base, L["text"], 9, FONTB, "#ffffff" if lum(fillhex) < 140 else "#000000", "c")
        return y + hpg, cl

    y = head("Colour plan: which jar goes in which cell")
    y, cl_main = colour_map(y, (0, 0, WIN, WIN), 175.0 / WIN)
    y += 14
    P.text(M, y, "Letter = jar. A label in a white box with a line goes to the dot on the (small) cell it names. Gold lines are the wires.", 8.5, FONT, "#444444")
    zl = [L["leader"] for L in cl_main.values() if L["leader"]]
    zoom = None
    if len(zl) >= 4:
        zl = np.array(zl)
        zl = zl[np.hypot(*(zl - np.median(zl, axis=0)).T) < 80]      # ignore far-off outliers (kept on the main map)
        pad_z = 14.0
        zoom = (max(0.0, zl[:, 0].min() - pad_z), max(0.0, zl[:, 1].min() - pad_z),
                min(WIN, zl[:, 0].max() + pad_z), min(WIN, zl[:, 1].max() + pad_z))
        zs = min(180.0 / (zoom[2] - zoom[0]), 200.0 / (zoom[3] - zoom[1]), 4.0)
    if zoom:
        P.text(M, y + 5, "Crowded areas are enlarged on the next page.", 8.5, FONT, "#444444")
    next_page()
    if zoom:
        y = head("Colour plan: zoom on the small cells")
        y, _ = colour_map(y, zoom, zs)
        y += 6
        P.text(M, y, f"Zoom of the region x {zoom[0]:.0f}-{zoom[2]:.0f} mm, y {zoom[1]:.0f}-{zoom[3]:.0f} mm (from the top-left corner of the frame); scale {zs:.1f}x the colour-plan page.", 8.5, FONT, "#444444")
        next_page()

    y = head("Colour plan: jar table")
    cols = [(9, "c"), (13, "c"), (19, "l"), (30, "l"), (12, "r"), (19, "r"), (34, "r"), (44, "r")]
    hdr_ = ["Jar", "Swatch", "Hex", "Colour name", "Cells", "Area cm2", "Sand g per 1 mm", "Sand g at 1.5 mm (assumed)"]
    rows = [[j["letter"], ("sw", j["hex"]), j["hex"], j["name"], str(len(j["cells"])), fmt(j["area_cm2"], 1),
             fmt(j["g_per_mm"], 1), fmt(j["grams"], 1)] for j in jars]
    rows.append(["", "", "", "Total", str(sum(len(j["cells"]) for j in jars)), fmt(sum(j["area_cm2"] for j in jars), 1),
                 fmt(tot_sand_1mm, 1), fmt(tot_sand, 1)])
    y = table(y, cols, hdr_, rows, rowh=7.5, pt=9, newpage=lambda: (next_page(), head("Colour plan: jar table (cont.)"))[1], bold_last=True)
    y += 5
    for s in [
        "Area is measured in software from the cell map, out to the wire centre lines: all jars together add up to the 900 cm2 of the 300 x 300 mm window. "
        "The sand really sits between the wire edges, so the true area is a little smaller and these amounts lean slightly high.",
        f"Fill to just below the top of the wire. The wire height is not known (use the wire you have), so the table gives sand per 1 mm of depth; multiply by your depth in mm. "
        f"The last column uses an ASSUMED {FILL_DEPTH_MM} mm depth. Grams use an ASSUMED bulk density of {BULK_G_CM3} g/cm3. Weigh a test fill before buying sand.",
        "The jar letters come from the colour plan file. Colour names are plain descriptions chosen for this sheet; match them by eye to your sand.",
        f"Smallest cell: {fmt(min(area.values()), 1)} mm2 (measured).  Largest: {fmt(max(area.values()) / 100, 1)} cm2.",
    ]:
        y = P.wrap(M, y, s, CW, 9, FONT) + 2
    next_page()

    # ---- c) wire map + table
    def wire_map(y, region, scale):
        rx0, ry0, rx1, ry1 = region
        wpg, hpg = (rx1 - rx0) * scale, (ry1 - ry0) * scale
        cx0 = M + (CW - wpg) / 2
        cpt = lambda x, y_: (cx0 + (x - rx0) * scale, y + (y_ - ry0) * scale)
        full = (rx0 <= 0 and ry0 <= 0 and rx1 >= WIN and ry1 >= WIN)
        bs.saveState()
        pth = bs.beginPath()
        pth.rect(P.X(cx0), P.Y(y + hpg), wpg * MM, hpg * MM)
        bs.clipPath(pth, stroke=0, fill=0)
        for t in items:
            P.poly(t["pts"], cpt, 1.2 if t["group"] != "frame" else 1.5, GROUP_COL[t["group"]], closed=(t["group"] == "frame"))
        bs.restoreState()
        P.rect(cx0, y, wpg, hpg, 1, 0, 0.3, "#bbbbbb")
        wl = place_wire_labels(paths_sm, None, scale, pt=8.5, bounds=((-8, -8, 308, 308) if full else region))
        for t, L in zip(items, wl):
            if L is None:
                continue
            bx_, by_ = cpt(L["x"], L["y"])
            ax, ay = cpt(*L["anchor"])
            col = GROUP_COL[t["group"]]
            P.line(bx_, by_, ax, ay, 0.4, col)
            P.rect(bx_ - L["w"] * scale / 2, by_ - L["h"] * scale / 2, L["w"] * scale, L["h"] * scale, 1, 1, 0.6, col, "#ffffff")
            P.text(bx_, by_ + 8.5 * 0.36 / MM * 0.5 + 0.1, L["text"], 8.5, FONTB, "#000000", "c")
        return y + hpg

    def legend(y):
        lx = M
        for g in ["frame", "horizon/water", "scenery", "subject", "detail"]:
            P.line(lx, y - 1, lx + 8, y - 1, 2, GROUP_COL[g])
            P.text(lx + 10, y, g, 9)
            lx += 12 + stringWidth(g, FONT, 9) / MM + 6

    y = head("Wire map: every wire numbered")
    y = wire_map(y, (0, 0, WIN, WIN), 175.0 / WIN) + 14
    legend(y)
    y += 7
    y = P.wrap(M, y, "Numbers are the placement order (the frame is wire 1). A number sits beside its wire; a short line points to the wire it names.", CW, 8.5, FONT, col="#444444")
    if any(t["group"] == "scenery" for t in items):
        P.wrap(M, y + 1, REED_NOTE, CW, 8.5, FONT, col="#444444")
    next_page()
    if zoom:
        y = head("Wire map: zoom on the crowded region")
        y = wire_map(y, zoom, zs) + 8
        legend(y)
        P.wrap(M, y + 7, REED_NOTE, CW, 8.5, FONT, col="#444444")
        next_page()

    y = head("Wire table")
    hdr_ = ["No.", "Group", "Length mm", "Cut mm (assumed)", "Open/closed", "Tightest bend r mm", "Ends (open wires)", "Flag"]
    rows = []
    for t in items:
        if t["group"] == "frame":
            rs = "4 square corners"
        elif t.get("ring"):
            rs = f"ring, {fmt(t['ring'], 1)} mm across"
        elif t["rad"] is None or t["rad"] > 500:
            rs = "straight"
        elif t["rad"] < 1.0:
            rs = "sharp tip"
        elif t["rad"] < 2.0:
            rs = "<2 (sharp)"
        else:
            rs = fmt(t["rad"], 1)
        ends = "start/end mid-bottom" if t["group"] == "frame" else t["ends"]
        rows.append([t["n"], t["group"], fmt(t["len"], 1), fmt(t["cut"], 0), "closed" if t["closed"] else "open", rs, ends,
                     "short*" if t["short"] else ""])
    cols = [(9, "c"), (23, "l"), (22, "r"), (31, "r"), (19, "c"), (32, "c"), (34, "l"), (10, "l")]
    y = table(y, cols, hdr_, rows, rowh=5.3, pt=8.5,
              newpage=lambda: (next_page(), head("Wire table (cont.)"))[1])
    y += 4
    if y > LH - 95:
        next_page()
        y = head("Wire table notes")
    P.line(M, y - 3, M + CW, y - 3, 0.5)
    tl = [
        f"Totals: {len(items)} wires.  Measured length {fmt(tot_len, 0)} mm ({fmt(tot_len / 1000, 2)} m).  "
        f"Cut length {fmt(tot_cut, 0)} mm ({fmt(tot_cut / 1000, 2)} m).",
        f"Wire to buy with a {BUY_MARGIN * 100:g}% margin (ASSUMED): {fmt(buy, 0)} mm = {fmt(buy / 1000, 2)} m.",
        f"Cut length = measured length + {CUT_PCT * 100:g}% + {CUT_ADD:g} mm.  This allowance is ASSUMED (it is meant for trimming after bending); nothing here is bench-tested.",
        "Length: centre-line of the pattern line as printed (lightly smoothed, 0.75 mm), measured in software. "
        "Tightest bend: smallest radius of the line after smoothing over 1.5 mm, so pixel steps do not count; "
        "'<2 (sharp)' means a corner or fold tighter than the smoothing can resolve. Sharp folds are easy to make and are not a problem in this build method.",
        f"* short (under {SHORT_MM:g} mm): cut from a straight offcut, place with tweezers. {n_short} of {len(items)} wires are short. "
        "A 'ring' is a small closed circle: suggestion, wrap it around a rod of about the diameter shown.",
        "Ends: 'joined' = the wire end lies within 1.6 mm of another wire or the frame; 'free' = a dead end (a line that ends on its own), "
        "which needs no closing but is a place where sand can pass if the wire was meant to close a cell.",
    ]
    for s in tl:
        y = P.wrap(M, y, s, CW, 8.5, FONTB if s.startswith("Totals") else FONT) + 1.6
    next_page()

    # ---- d) steps
    y = head("Build steps")
    P.text(M, y + 1, "None of these steps has been bench-tested on this piece. Each is tagged [ASSUMED] or [SUGGESTION].", 9, FONTB, "#aa0000")
    y += 8
    tcol = lambda tag: "#aa5500" if tag == "ASSUMED" else "#005599"
    if leg:
        narrow_txt = (f"The legs are the tightest cells on this plate: along the leg zone, the narrow parts are typically {leg['median_mm']:.1f} mm wide and as narrow as about "
                      f"{leg['narrowest_mm']:.1f} mm between wire edges (measured in software from this plate's own cell map, horizontal widths, 2nd percentile). "
                      "Fill the legs with a fine-tip applicator (suggestion).")
    else:
        nr_ = narrow[0]
        narrow_txt = (f"The narrowest cell on this plate is about {nr_['width_mm']:.1f} mm between wire edges (measured in software, near x {nr_['x']:.0f}, y {nr_['y']:.0f} mm). "
                      "Fill narrow cells with a fine-tip applicator (suggestion).")
    steps = [
        ("1. Prepare the copper", "SUGGESTION",
         "Use a flat 12 in (305 mm) copper sheet. Wipe it with isopropyl alcohol or acetone to take off grease, then rub it lightly with fine "
         "steel wool or fine sandpaper so glue can grip. Wipe again. From here on handle the sheet by its edges and wear clean gloves (or wipe it again before you touch the middle), "
         "so fingerprints do not tarnish the copper."),
        ("2. Transfer the pattern against a corner fence", "SUGGESTION",
         "Prefer the full-size print for transfer; the tiles work too, but check the joins against a ruler. Tape two straight strips to the bench at 90 degrees (check with a square) "
         "and push the copper sheet hard into the corner. Lay graphite transfer paper on the copper, graphite side down (preferred over waxy carbon paper, which can weaken glue), "
         "then the paper pattern on top. Slide the paper until the frame sits about 2.5 mm in from every edge of the copper (sheet 305 mm, frame 300 mm) and tape it along its top edge only, "
         "like a hinge. Trace every line with a hard pencil or stylus. Lift a corner to check the lines came through. The line on the copper is your reference for placing every wire."),
        ("3. Bend each wire on the paper pattern and glue it down, in order", "ASSUMED",
         f"The wire number is the placement order: frame, long scenery and water, subject outline, then small pieces and details. Use a second paper copy of the pattern. "
         f"Cut each wire to the cut length in the Wire table (measured length + {CUT_PCT * 100:g}% + {CUT_ADD:g} mm, an assumed allowance; trim extra at the end). "
         "Press the wire onto its line on the paper copy and bend it with tweezers and pliers until it follows the line (sharp folds are fine). Lift it, run a thin line of glue on the copper "
         "along the transferred line, and press it into place. Frame (wire 1): bend the four corners square; start and end at the middle of the bottom edge, where the join shows least; "
         "butt the two ends and glue them (suggestion). Wires flagged short are cut from a straight offcut and placed with tweezers. A ring (the eye) can be wrapped around a rod of about its diameter (suggestion)."),
        ("4. Check that every cell is closed", "SUGGESTION",
         "Look along every wire with a magnifier and a low, raking light. There must be no gap between a wire and the copper, and none where two wires or a wire and the frame meet. "
         "Use the Colour plan to count the cells and check that each is fully enclosed. Fix any gap with a small dab of glue or a short piece of wire before any sand goes in. "
         "Free ends marked in the Wire table are dead-end lines and do not need to join."),
        ("5. Fill one colour at a time", "ASSUMED",
         "Let the wire glue cure fully before any sand goes in (the time comes from the glue maker). Then take one jar at a time, with the jar table beside you. Brush a thin layer of clear glue into one cell, "
         "sprinkle that jar's sand on it, tap the sheet so the sand settles against the wires, and tip the extra onto paper to pour back into the jar. Fill to just below the top of the wire. "
         f"The wire height is not known, so the jar table gives sand per 1 mm of depth, and a total at an assumed {FILL_DEPTH_MM} mm: test on a small cell first. "
         "Finish all cells of one colour, let the glue go off, then do the next colour. Starting with the smallest cells is a suggestion: it keeps mistakes small and loose sand off finished areas. "
         + narrow_txt),
        ("6. Seal", "SUGGESTION",
         "Let the glue dry fully (follow the glue maker's time, the time here is unknown). Brush loose sand off with a soft brush, then seal with a clear spray "
         "or brush-on sealer in several light coats, letting each dry. Do not soak the sand in one go: it can shift or darken. Let the sealer cure before handling."),
    ]
    for ttl, tag, body in steps:
        P.text(M, y, ttl, 10.5, FONTB)
        P.text(LW - M, y, f"[{tag}]", 9, FONTB, tcol(tag), "r")
        y = P.wrap(M + 3, y + 4.5, body, CW - 3, 8.5, FONT) + 3.5
    next_page()
    bs.save()

    # =============================================================== package json
    def rnd(v, n=3):
        return None if v is None else round(float(v), n)
    pkg = dict(
        wire_chaining=dict(harness_wires=harness_n, harness_wires_under_10mm=harness_short,
                           harness_polyline_total_mm=round(harness_len, 1), unique_wall_total_mm=round(wall_len, 1),
                           rebuilt_wires=len(items) - 1, rebuilt_under_10mm=n_short,
                           note="the harness 'wires' list retraces some walls, so its polylines are longer than the true wall length; wires were rebuilt from 'walls' (each wall once), chaining straight through junctions (<=45 deg deviation, junction clusters within 3 mm)"),
        absorbed_walls_under_2mm=absorbed, narrowest_cells=narrow[:5], narrowest_leg_zone=leg,
        name=name, title=a.title, window_mm=[WIN, WIN], copper_sheet_mm=SHEET_MM,
        status="Nothing here is bench-tested. 'measured' = measured in software, 'calculated', 'assumed'.",
        inputs={k: os.path.abspath(getattr(a, k)) for k in ("wires", "labels", "plan", "render")},
        assumptions=dict(fill_depth_mm=FILL_DEPTH_MM, bulk_density_g_cm3=BULK_G_CM3, cut_allowance_pct=CUT_PCT * 100,
                         cut_allowance_add_mm=CUT_ADD, wire_buy_margin_pct=BUY_MARGIN * 100, render_line_width_mm_not_wire_height=0.8, wire_height="not specified; sand scales with fill depth",
                         line_width_mm_print=LINE_MM),
        measured_how=dict(length="polyline length of the printed (0.75 mm Gaussian smoothed) line, software",
                          bend_radius="min radius after 1.5 mm Gaussian smoothing, software; values <2 mm are below the smoothing resolution",
                          area="cell area from the label map, software"),
        border_was_in_wire_list=bool(border_in_wires),
        totals=dict(cells=n_cells, jars=len(jars), wires_incl_frame=len(items), wire_measured_mm=rnd(tot_len, 1),
                    wire_cut_mm=rnd(tot_cut, 1), wire_to_buy_mm=rnd(buy, 1), sand_grams_assumed_1p5mm=rnd(tot_sand, 1), sand_g_per_1mm_depth=rnd(tot_sand_1mm, 1),
                    smallest_cell_mm2=rnd(min(area.values()), 2)),
        wires=[dict(number=t["n"], source_id=t["src_id"], group=t["group"], closed=t["closed"], length_mm=rnd(t["len"], 2),
                    source_length_mm=rnd(t["src_len"], 2), cut_mm_assumed=rnd(t["cut"], 1),
                    min_bend_radius_mm=rnd(t["rad"], 2), ends=t["ends"], short=bool(t["short"]),
                    ring_diameter_mm=rnd(t.get("ring"), 2)) for t in items],
        jars=[dict(letter=j["letter"], hex=j["hex"], name=j["name"], cells=j["cells"], n_cells=len(j["cells"]),
                   area_cm2=rnd(j["area_cm2"], 2), sand_g_per_1mm_depth=rnd(j["g_per_mm"], 2), sand_cm3_assumed_1p5mm=rnd(j["vol_cm3"], 2), grams_assumed=rnd(j["grams"], 2)) for j in jars],
        tiles=dict(page="US Letter portrait", printable_mm=[pw, ph], overlap_mm=ov, cols=nc, rows=nr, tile_mm=[round(tw, 2), round(th, 2)],
                   ids=[t["id"] for t in tiles], pattern_margin_mm=pad_out),
        files=[f"{name}_pattern_fullsize.pdf", f"{name}_pattern_letter_tiles.pdf", f"{name}_pattern.svg",
               f"{name}_build_sheet.pdf", f"{name}_package.json"],
    )
    pkg["tile_cross_positions_mm"] = [dict(tile=t, x=round(x, 2), y=round(y_, 2)) for t, x, y_ in tile_cross_log]
    json.dump(pkg, open(os.path.join(a.out, f"{name}_package.json"), "w"), indent=1)
    print(name, "wires", len(items), "cut_total_mm", round(tot_cut), "jars", len(jars), "tiles", len(tiles))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for k in ("wires", "labels", "plan", "render", "name", "title", "out"):
        ap.add_argument("--" + k, required=True)
    build(ap.parse_args())
