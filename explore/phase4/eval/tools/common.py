"""Shared helpers for the phase 4 measurement tools."""
import json, os, glob, sys
P4 = "/tmp/claude-0/s/847422254891/scratchpad/dct/phase4"
P3 = "/tmp/claude-0/s/847422254891/scratchpad/dct/phase3"
PY = "/tmp/claude-0/s/847422254891/scratchpad/dct/venv/bin/python"
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
os.environ.setdefault("HF_HOME", "/tmp/claude-0/s/847422254891/scratchpad/dct/hf_cache")
os.environ.setdefault("OMP_NUM_THREADS", "2")
STYLES = ["minimalist", "japanese", "nouveau"]
FAMILY_GROUP = {"ungulate": "animal", "canid": "animal", "ursid": "animal", "felid": "animal",
                "rodent": "animal", "owl": "bird", "raptor": "bird", "wader": "bird",
                "songbird": "bird", "flower": "plant", "leaf": "plant", "tree": "plant",
                "branch": "plant", "landscape": "landscape"}
# Brief's category list, used when no manifest exists (phase 3 validation).
BRIEF_LABELS = ["deer", "elk", "moose", "fox", "wolf", "bear", "owl", "eagle", "heron", "hawk",
                "forest", "river", "mountain", "waterfall", "prairie", "flowers", "leaves",
                "trees", "branches", "illustration", "woodcut", "ink", "vintage"]
P3MAP = {"leopard": "leopard_painting", "squirrel": "squirrel_photo", "heron": "heron_flat", "fox": "fox_flat"}
P3INFO = {"leopard_painting": ("leopard", "animal"), "squirrel_photo": ("squirrel", "animal"),
          "heron_flat": ("heron", "bird"), "fox_flat": ("fox", "animal")}
P3_EXTRA_LABELS = ["leopard", "squirrel"]   # phase 3 subjects not in the brief's list


def mode():
    """'phase3' if --phase3 is on the command line, else phase 4."""
    return "phase3" if "--phase3" in sys.argv else "phase4"


def out_dir(sub):
    d = os.path.join(P4, "eval", sub)
    if mode() == "phase3":
        d = os.path.join(P4, "eval", "tools", "validation", sub)
    os.makedirs(d, exist_ok=True)
    return d


def load_manifest():
    p = os.path.join(P4, "testset", "manifest.json")
    return json.load(open(p)) if os.path.exists(p) else None


def label_info():
    """Return (info, labels). info[id] = dict(label, group, source, kind). labels = candidate list."""
    if mode() == "phase3":
        info = {}
        for k, i in P3MAP.items():
            lab, grp = P3INFO[i]
            info[i] = dict(label=lab, group=grp, family="", source=f"{P3}/scenes/{k}/source.png", category=lab)
        labs = [l for l in BRIEF_LABELS if l not in ("illustration", "woodcut", "ink", "vintage")] + P3_EXTRA_LABELS
        if "--confusers" in sys.argv:   # validation only: the species the reviewer thought she saw
            labs += ["badger", "anteater", "dog", "rabbit", "cat", "crane"]
        return info, labs
    m = load_manifest()
    if m is None:
        sys.exit("testset/manifest.json not found (use --phase3 for the validation set)")
    info, labs = {}, []
    for e in m:
        grp = FAMILY_GROUP.get(e.get("family"), e.get("kind", "?"))
        info[e["id"]] = dict(label=e["label"], group=grp, family=e.get("family", ""),
                             source=f"{P4}/testset/{e['id']}/source.png", category=e.get("category", ""),
                             manifest_group=e.get("group", ""))
        for v in (e["label"], e.get("category") if e.get("kind") == "landscape" else None):
            if v and v not in labs:
                labs.append(v)
    return info, labs


def plates():
    """List of dict(id, style, render, dir) for every plate that exists."""
    out = []
    if mode() == "phase3":
        inv = {v: k for k, v in P3MAP.items()}
        for s in STYLES:
            for i, k in inv.items():
                d = f"{P3}/style_{s}/out/{k}"
                if os.path.exists(d + "/plate_render.png"):
                    out.append(dict(id=i, style=s, render=d + "/plate_render.png", dir=d))
    else:
        for s in STYLES:
            for r in sorted(glob.glob(f"{P4}/plates/{s}/*/plate_render.png")):
                d = os.path.dirname(r)
                out.append(dict(id=os.path.basename(d), style=s, render=r, dir=d))
    return out


_clip = None
def clip():
    """Load CLIP ViT-B/16 (openai/clip-vit-base-patch16, ~600 MB pytorch_model.bin) once."""
    global _clip
    if _clip is None:
        import torch
        torch.set_num_threads(2)
        from transformers import CLIPModel, CLIPProcessor
        n = "openai/clip-vit-base-patch16"
        _clip = (CLIPModel.from_pretrained(n).eval(), CLIPProcessor.from_pretrained(n))
    return _clip


def embed_images(paths, bs=8):
    import torch
    from PIL import Image
    m, p = clip()
    outs = []
    for i in range(0, len(paths), bs):
        ims = [Image.open(x).convert("RGB") for x in paths[i:i + bs]]
        with torch.no_grad():
            f = m.get_image_features(**p(images=ims, return_tensors="pt"))
        f = f.pooler_output if hasattr(f, "pooler_output") else f
        outs.append(torch.nn.functional.normalize(f, dim=-1))
    return torch.cat(outs)


def embed_texts(texts, bs=64):
    import torch
    m, p = clip()
    outs = []
    for i in range(0, len(texts), bs):
        with torch.no_grad():
            f = m.get_text_features(**p(text=texts[i:i + bs], return_tensors="pt", padding=True))
        f = f.pooler_output if hasattr(f, "pooler_output") else f
        outs.append(torch.nn.functional.normalize(f, dim=-1))
    return torch.cat(outs)
