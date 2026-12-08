import sys; sys.path.insert(0,"/tmp/claude-0/s/847422254891/scratchpad/dct/bench_gen")
from lib import *
import glob, json, re
LT={}
for l in open(f"{BG}/learned.log"):
    m=re.match(r"(\w+) (hed|pidi|lineart_anime|lineart) ([\d.]+) ",l)
    if m: LT[(m[1],m[2])]=float(m[3])
for l in os.popen(f"cd {BG}; ../venv/bin/python -I -c 'pass'"): pass
TEED={"ill_fox_forest":1.1,"ill_heron_reeds":1.72,"ill_owl_branch":1.42,"hand_fox_ferns":.94,"photo_deer_clearing":.96,"svg_leaf_branch":.76}
GT=json.load(open(f"{BG}/gen/times.json")) if os.path.exists(f"{BG}/gen/times.json") else {}
MET={}
if os.path.exists(f"{BG}/metrics.jsonl"):
    for l in open(f"{BG}/metrics.jsonl"):
        try: d=json.loads(l); MET[d["name"]]=d
        except: pass
rows=[]
for n in IMGS:
  for k in ["adapt","canny","km4","km8","km12","slic","felz","ms8","hed","pidi","lineart","lineart_anime","teed","sd_minimal","sd_ukiyo","sd_nouveau"]:
    j=f"{BG}/out/{n}__{k}.json"
    if not os.path.exists(j): continue
    s=json.load(open(j))
    if "error" in s: rows.append(f"| {n} | {k} | ERROR {s['error'][:30]} |"); continue
    if k.startswith("sd_"): t=GT.get(f"{n}__{k[3:]}","")
    elif k=="teed": t=TEED[n]
    elif (n,k) in LT: t=LT[(n,k)]
    else:
        tj=f"{BG}/ink/{n}__{k}.time.json"; t=round(json.load(open(tj))["secs"],1) if os.path.exists(tj) else ""
    m=MET.get(f"{n}__{k}",{}); sm=m.get("smooth",{}); rw=m.get("raw",{})
    rows.append(f"| {n} | {k} | {s['cells']} | {s['wires']} | {s['total_wire_length_mm']/1000:.1f} | {s['smallest_cell_mm2']} | {s['median_cell_mm2']} | {s['cells_under_3mm2']} | {sm.get('corners_per_m','')} | {sm.get('tight_per_m','')} | {rw.get('tight_per_m','')} | {t if t=='' else round(t,1)} |")
print("| image | method | cells | wires | wire m | min cell mm2 | median mm2 | <3mm2 | corners/m (out) | tight mm/m (out) | tight mm/m (raw trace) | gen s |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|")
print("\n".join(rows))
