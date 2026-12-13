"""Regenerate phase4 "generated" source pictures from their recorded sd-turbo prompt
and seed in explore/phase4/testset/manifest.json "source" (e.g. deer_flat, elk_flat,
illus_owl_nouveau). CPU-only, 4 steps, guidance 0, matching the recorded parameters
exactly. Saves to scratch/session-external/images/<id>/source.png, resized to the
manifest width/height (the manifest records 1024x1024 upscaled from the 512x512
generation, so this upsamples with LANCZOS to match pixel alignment with maker.json).
Does NOT regenerate ids whose manifest "source" is empty (no prompt/seed recorded) --
those are a genuine provenance gap, not reproducible, and must not be fabricated.
"""
import json, os, re, sys
import torch
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
MANIFEST = os.path.join(ROOT, "explore", "phase4", "testset", "manifest.json")
OUT = os.path.join(ROOT, "scratch", "session-external", "images")

_pipe = None
def get_pipe():
    global _pipe
    if _pipe is None:
        from diffusers import AutoPipelineForText2Image
        _pipe = AutoPipelineForText2Image.from_pretrained(
            "stabilityai/sd-turbo", torch_dtype=torch.float32
        )
        _pipe.to("cpu")
    return _pipe

def parse_generated(src):
    m = re.search(r'prompt "([^"]+)", seed (\d+)', src)
    if not m:
        return None
    return m.group(1), int(m.group(2))

def main():
    man = json.load(open(MANIFEST, encoding="utf-8"))
    mi = {m["id"]: m for m in man}
    ids = sys.argv[1:] or [m["id"] for m in man if m.get("medium") == "generated"]
    ok, fail, skip, blocked = [], [], [], []
    for id_ in ids:
        m = mi.get(id_)
        if not m:
            print(id_, "not in manifest"); fail.append(id_); continue
        dest_dir = os.path.join(OUT, id_)
        dest = os.path.join(dest_dir, "source.png")
        if os.path.exists(dest):
            skip.append(id_); continue
        parsed = parse_generated(m.get("source") or "")
        if not parsed:
            print(id_, "BLOCKED: no prompt/seed recorded in manifest source")
            blocked.append(id_); continue
        prompt, seed = parsed
        pipe = get_pipe()
        gen = torch.Generator(device="cpu").manual_seed(seed)
        image = pipe(
            prompt=prompt, num_inference_steps=4, guidance_scale=0.0,
            generator=gen, width=512, height=512,
        ).images[0]
        image = image.resize((m["width"], m["height"]), Image.LANCZOS)
        os.makedirs(dest_dir, exist_ok=True)
        image.save(dest)
        print(id_, "saved", image.size, "seed", seed)
        ok.append(id_)
    print("ALREADY HAD:", skip)
    print("OK:", ok)
    print("BLOCKED (no provenance):", blocked)
    print("FAILED:", fail)

if __name__ == "__main__":
    main()
