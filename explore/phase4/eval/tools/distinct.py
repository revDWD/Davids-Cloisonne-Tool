"""Style distinctiveness proxy with CLIP ViT-B/16 -> eval/measured/distinct.csv, distinct_summary.csv

Per picture (needs all three plates): mean pairwise cosine similarity of the three plate image embeddings
(high = the three plates look alike to CLIP; low = distinct). Per plate: zero-shot style classification
among the three styles, with two prompt sets (A plain, B descriptive); 'ok' = assigned its own style.
Prompts are ensembled (embedding mean). Chance = 1/3. Set B was written after seeing phase 3 plates, so it is
mildly tuned to them; report A and B both and treat B on phase 3 as optimistic.
"""
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
import csv, itertools, os, sys
import torch
from common import *

PROMPTS = {
 "A": {"minimalist": ["a minimalist flat design", "a minimalist picture of {}"],
       "japanese": ["a Japanese woodblock print", "a Japanese-style picture of {}"],
       "nouveau": ["an Art Nouveau stained glass design", "an Art Nouveau picture of {}"]},
 "B": {"minimalist": ["a minimalist picture with a few large flat colour shapes and plain empty background",
                      "simple flat shapes, plain background, very few elements"],
       "japanese": ["a Japanese ukiyo-e woodblock print with a red sun, cloud bands and a cream paper ground",
                    "Japanese-inspired art with asymmetric composition, sun disc and reeds"],
       "nouveau": ["an Art Nouveau decorative panel with an ornate arch frame, jewel colours and flowing vine border",
                   "a stained glass medallion in Art Nouveau style with symmetric ornamental frame"]},
}

def main():
    info, _ = label_info()
    ps = [p for p in plates() if p["id"] in info]
    if not ps: sys.exit("no plates")
    f = embed_images([p["render"] for p in ps])
    m, _m = clip(); scale = m.logit_scale.exp().item()
    byid = {}
    for i, p in enumerate(ps): byid.setdefault(p["id"], {})[p["style"]] = i
    rows, acc = [], {k: [0, 0, {s: [0, 0] for s in STYLES}] for k in PROMPTS}
    for pid, d in byid.items():
        sim = ""
        if len(d) == 3:
            c = [float(f[d[a]] @ f[d[b]]) for a, b in itertools.combinations(STYLES, 2)]
            sim = round(sum(c) / 3, 4)
        for s, i in d.items():
            r = dict(id=pid, style=s, mean_pairwise_cos=sim)
            for k in PROMPTS:
                lab = info[pid]["label"]
                T = torch.stack([torch.nn.functional.normalize(embed_texts([x.format(lab) for x in PROMPTS[k][t]]).mean(0), dim=-1) for t in STYLES])
                pr = (scale * f[i] @ T.T).softmax(-1)
                j = int(pr.argmax())
                r[f"pred_{k}"] = STYLES[j]; r[f"p_own_{k}"] = round(float(pr[STYLES.index(s)]), 3)
                r[f"ok_{k}"] = int(STYLES[j] == s)
                acc[k][0] += r[f"ok_{k}"]; acc[k][1] += 1
                acc[k][2][s][0] += r[f"ok_{k}"]; acc[k][2][s][1] += 1
            rows.append(r)
    o = out_dir("measured")
    with open(os.path.join(o, "distinct.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
    sims = [r["mean_pairwise_cos"] for r in rows if r["mean_pairwise_cos"] != ""]
    with open(os.path.join(o, "distinct_summary.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["prompt_set", "n_plates", "accuracy", "minimalist", "japanese", "nouveau", "mean_pairwise_cos_all_pictures"])
        for k, (ok, n, per) in acc.items():
            w.writerow([k, n, round(ok / n, 3), *[round(per[s][0] / max(per[s][1], 1), 3) for s in STYLES],
                        round(sum(sims) / len(sims), 4) if sims else ""])
    print(open(os.path.join(o, "distinct_summary.csv")).read())

main()
