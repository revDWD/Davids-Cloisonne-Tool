import json,glob,collections,sys,numpy as np
D="/tmp/claude-0/s/847422254891/scratchpad/dct/bench_seg"
rows=[json.loads(l) for f in sorted(glob.glob(D+"/out/res_*.jsonl")) for l in open(f)]
def sel(**kw): return [r for r in rows if all(r.get(k)==v for k,v in kw.items())]
keys=sorted({(r["model"],r["prompt"]) for r in rows if r["group"] in("comp","logo")})
print("| model | prompt | n | IoU comp | BF2 comp | BF1% comp | IoU logo | enc s | dec s | load s | IoU min comp |")
out=[]
for m,p in keys:
    c=[r for r in rows if r["model"]==m and r["prompt"]==p and r["group"]=="comp"]; l=[r for r in rows if r["model"]==m and r["prompt"]==p and r["group"]=="logo"]
    f=lambda x,k: (np.mean([r[k] for r in x]) if x else float("nan"))
    allr=c+l
    out.append((m,p,len(c),f(c,"iou"),f(c,"bf2"),f(c,"bf1pct"),f(l,"iou"),f(allr,"enc_s"),f(allr,"dec_s"),(allr[0]["load_s"] if allr else 0),min([r["iou"] for r in c] or [0])))
for o in out: print("| %s | %s | %d | %.3f | %.3f | %.3f | %.3f | %.1f | %.2f | %.1f | %.2f |"%o)
print("\nPartition (SVG art/logos): mean best-match IoU over true regions; frac>=0.7; n_masks vs n_true")
agg=collections.defaultdict(list)
for r in rows:
    if r["group"]=="partition": agg[(r["model"],r["prompt"])].append(r)
for k,v in sorted(agg.items()): print(k, "mean_best_iou %.3f frac>=0.7 %.2f frac>=0.5 %.2f  n_masks/n_true %d/%d"%(np.mean([x["mean_best_iou"] for x in v]),np.mean([x["frac_ge07"] for x in v]),np.mean([x["frac_ge05"] for x in v]),sum(x["n_masks"] for x in v),sum(x["n_true"] for x in v)))
json.dump(out,open(D+"/out/summary.json","w"))
