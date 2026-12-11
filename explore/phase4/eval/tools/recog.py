"""Zero-shot recognisability with CLIP ViT-B/16 (openai/clip-vit-base-patch16).

Usage: recog.py [--phase3]   -> eval/measured/recog.csv (phase3: eval/validation/measured/)
Templates (ensembled by averaging normalised text embeddings, then softmax at CLIP's logit scale):
  "a cloisonne enamel picture of a {x}", "a photo of a {x}", "an illustration of a {x}",
  "a flat colour design of a {x}"
Rank/prob refer to the true label among all labels of the test set (landscape scene labels included).
"""
import csv, os, sys
import torch
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
from common import *

TEMPLATES = ["a cloisonné enamel picture of a {}", "a photo of a {}",
             "an illustration of a {}", "a flat colour design of a {}"]

def main():
    info, labels = label_info()
    rows_in = [(i, "source", v["source"]) for i, v in info.items() if os.path.exists(v["source"])]
    rows_in += [(p["id"], p["style"], p["render"]) for p in plates() if p["id"] in info]
    if not rows_in:
        sys.exit("nothing to do")
    t = torch.stack([embed_texts([T.format(l) for l in labels]) for T in TEMPLATES]).mean(0)
    t = torch.nn.functional.normalize(t, dim=-1)
    m, _ = clip()
    scale = m.logit_scale.exp().item()
    grp_of = {}
    for v in info.values():
        grp_of.setdefault(v["label"], v["group"])
    out = os.path.join(out_dir("measured"), "recog_confusers.csv" if "--confusers" in sys.argv else "recog.csv")
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "style", "true_label", "true_group", "rank", "prob", "top1", "top2", "top3",
                    "top3_labels", "pred_group", "group_ok"])
        for k in range(0, len(rows_in), 8):
            chunk = rows_in[k:k + 8]
            f = embed_images([c[2] for c in chunk])
            pr = (scale * f @ t.T).softmax(-1)
            for (i, s, _), p in zip(chunk, pr):
                lab = info[i]["label"]
                order = p.argsort(descending=True).tolist()
                rank = order.index(labels.index(lab)) + 1
                # group-level: sum probability over labels whose group is known (labels of the test set)
                gp = {}
                for j, l in enumerate(labels):
                    g = grp_of.get(l) or ("landscape" if l in ("forest","river","mountain","waterfall","prairie") else None)
                    if g: gp[g] = gp.get(g, 0) + p[j].item()
                pg = max(gp, key=gp.get)
                top = [labels[j] for j in order[:3]]
                w.writerow([i, s, lab, info[i]["group"], rank, f"{p[labels.index(lab)].item():.4f}",
                            *top, "|".join(top), pg, int(pg == info[i]["group"])])
    print("wrote", out, len(rows_in), "rows,", len(labels), "labels")

main()
