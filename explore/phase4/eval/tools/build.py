"""Manufacturability per plate -> eval/measured/build.csv

Inputs per plate dir: plate.json (keys differ between style agents; all known spellings are read)
and h/plate_wires.json (written by the harness: cells with area_mm2, wires with length_mm, walls with free).
Where h/plate_wires.json exists it is the source of truth for the counts; plate.json fills the gaps.
--rerun: if h/plate_wires.json is missing, run the harness again from plate_ink.png
         (npx tsx run.mjs --size 300x300 --level 1.5, in gallery/render).

BAND THRESHOLDS ARE ASSUMED (not bench-tested). From DCT experience: phase 3 plates had no cell under
3 mm2; Minimalist 6-31 wires; Nouveau up to ~250 wires and 13.5 m; a first-build heron package (J3a:
37 wires, 3 pieces under 10 mm) was judged hard but buildable by the owner.
  fail if: any cell < 3 mm2, OR wires > 300, OR wire_m > 16, OR pieces_under_10mm > 40, OR free_ends > 12
  warn if: wires > 120, OR wire_m > 8, OR cells_under_6mm2 > 0, OR pieces_under_10mm > 8, OR free_ends > 3
  else pass.
A band is a crude triage, not a judgement of buildability.
"""
import csv, json, os, subprocess, sys
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
from common import *

T = dict(fail_cell=3, fail_wires=300, fail_m=16, fail_short=40, fail_free=12,
         warn_wires=120, warn_m=8, warn_small=0, warn_short=8, warn_free=3)

def g(d, *names):
    """First present key among names, searching the dict and its sub-dicts (stats, harness)."""
    for n in names:
        for src in (d, d.get("stats", {}), d.get("harness", {})):
            if isinstance(src, dict) and n in src and not isinstance(src[n], (dict, list)):
                return src[n]
    return None

def band(r):
    f = lambda k: r.get(k) if r.get(k) not in (None, "") else None
    why = []
    c, w, m, sh, fr, u6 = f("smallest_cell_mm2"), f("wires"), f("wire_m"), f("pieces_under_10mm"), f("free_ends"), f("cells_under_6mm2")
    if c is not None and c < T["fail_cell"]: why.append("cell<3mm2")
    if w is not None and w > T["fail_wires"]: why.append("wires>300")
    if m is not None and m > T["fail_m"]: why.append("wire>16m")
    if sh is not None and sh > T["fail_short"]: why.append("short>40")
    if fr is not None and fr > T["fail_free"]: why.append("free>12")
    if why: return "fail", ";".join(why)
    if w is not None and w > T["warn_wires"]: why.append("wires>120")
    if m is not None and m > T["warn_m"]: why.append("wire>8m")
    if u6: why.append("cells<6mm2")
    if sh is not None and sh > T["warn_short"]: why.append("short>8")
    if fr is not None and fr > T["warn_free"]: why.append("free>3")
    return ("warn", ";".join(why)) if why else ("pass", "")

def rerun(d):
    src = f"{d}/plate_ink.png"
    if not os.path.exists(src): return
    G = "/tmp/claude-0/s/847422254891/scratchpad/dct/gallery/render"
    subprocess.run(f"npx tsx run.mjs --ink {src} --size 300x300 --level 1.5 --name plate --out {d}/h",
                   shell=True, cwd=G, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def row(p):
    d = p["dir"]
    pj = json.load(open(f"{d}/plate.json")) if os.path.exists(f"{d}/plate.json") else {}
    wf = f"{d}/h/plate_wires.json"
    if not os.path.exists(wf) and "--rerun" in sys.argv:
        rerun(d)
    r = dict(id=p["id"], style=p["style"], source_of_numbers="plate.json")
    r["cells"] = g(pj, "cells")
    r["wires"] = g(pj, "wires")
    r["wire_m"] = g(pj, "wire_metres", "harness_wire_m", "wire_m", "total_wire_m")
    r["smallest_cell_mm2"] = g(pj, "smallest_cell_mm2")
    r["cells_under_6mm2"] = g(pj, "cells_under_6mm2")
    r["pieces_under_10mm"] = g(pj, "short_pieces_under_10mm", "pieces_under_10mm")
    r["free_ends"] = g(pj, "free_walls", "free_ends")
    nc = g(pj, "n_colours", "jars")
    if nc is None:
        for src in (pj.get("palette"), pj.get("colours_used"), (pj.get("decisions") or {}).get("colours")):
            if src: nc = len(src); break
    r["colours"] = nc
    if os.path.exists(wf):
        w = json.load(open(wf))
        cells, wires, walls = w.get("cells", []), w.get("wires", []), w.get("walls", [])
        if cells:
            r["cells"] = len(cells)
            r["smallest_cell_mm2"] = round(min(c["area_mm2"] for c in cells), 2)
            r["cells_under_6mm2"] = sum(c["area_mm2"] < 6 for c in cells)
        if wires:
            r["wires"] = len(wires)
            r["wire_m"] = round(sum(x["length_mm"] for x in wires) / 1000, 2)
            r["pieces_under_10mm"] = sum(x["length_mm"] < 10 for x in wires)
        if walls:
            r["free_ends"] = sum(1 for x in walls if x.get("free"))
        r["source_of_numbers"] = "h/plate_wires.json"
    r["band"], r["band_reason"] = band(r)
    r["missing"] = ";".join(k for k in ("cells", "wires", "wire_m", "smallest_cell_mm2", "cells_under_6mm2",
                                         "pieces_under_10mm", "free_ends", "colours") if r.get(k) is None)
    return r

def main():
    rows = [row(p) for p in plates()]
    cols = ["id", "style", "cells", "wires", "wire_m", "smallest_cell_mm2", "cells_under_6mm2",
            "pieces_under_10mm", "free_ends", "colours", "band", "band_reason", "missing", "source_of_numbers"]
    out = os.path.join(out_dir("measured"), "build.csv")
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, cols); w.writeheader(); w.writerows(rows)
    print("wrote", out, len(rows), "rows")

main()
