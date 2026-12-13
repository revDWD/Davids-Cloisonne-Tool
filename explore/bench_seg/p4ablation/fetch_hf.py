"""Re-fetch HF-datasets-backed source pictures for phase4 test-set ids (bear_photo_2,
deer_photo_2, moose_photo, flowers_photo). Uses streaming so we don't download whole
dataset shards. Saves to scratch/session-external/images/<id>/source.png resized to the
manifest width/height.
"""
import json, os, sys, re
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
MANIFEST = os.path.join(ROOT, "explore", "phase4", "testset", "manifest.json")
OUT = os.path.join(ROOT, "scratch", "session-external", "images")

def save(id_, im, want_w, want_h):
    dest_dir = os.path.join(OUT, id_)
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, "source.png")
    im = im.convert("RGB").resize((want_w, want_h), Image.LANCZOS)
    im.save(dest)
    print(id_, "saved", im.size)

def fetch_bear(want_w, want_h):
    from datasets import load_dataset
    ds = load_dataset("lucabaggi/animal-wildlife", split="test", streaming=True)
    for i, row in enumerate(ds):
        if row.get("label") == "bear" or str(row.get("label")) == "bear":
            save("bear_photo_2", row["image"], want_w, want_h)
            return
        if i > 2000:
            break
    # labels may be ClassLabel ints; fall back to feature names
    ds2 = load_dataset("lucabaggi/animal-wildlife", split="test", streaming=True)
    features = ds2.features
    names = getattr(features.get("label"), "names", None)
    if names:
        bear_idx = names.index("bear")
        for row in ds2:
            if row["label"] == bear_idx:
                save("bear_photo_2", row["image"], want_w, want_h)
                return
    print("bear_photo_2 NOT FOUND")

def fetch_inat(id_, shard, sample, want_w, want_h):
    from datasets import load_dataset
    ds = load_dataset("haideraltahan/wds_inaturalist", split="test", streaming=True)
    for row in ds:
        key = row.get("__key__", "")
        if sample in key:
            img = row.get("jpg") or row.get("png") or row.get("image")
            save(id_, img, want_w, want_h)
            return
    print(id_, "NOT FOUND in stream (shard", shard, "sample", sample, ")")

def fetch_flowers(want_w, want_h, filename):
    from datasets import load_dataset
    ds = load_dataset("Tzechung/landscapephotos", split="train", streaming=True)
    for row in ds:
        fn = row.get("image", {}).get("path") if isinstance(row.get("image"), dict) else None
        # fallback: datasets Image feature may not expose path when streaming; try all keys
        found_name = None
        for k, v in row.items():
            if isinstance(v, str) and filename in v:
                found_name = v
        if fn and filename in fn:
            save("flowers_photo", row["image"], want_w, want_h)
            return
    print("flowers_photo NOT FOUND by filename; dumping first row keys for debugging")

def main():
    man = json.load(open(MANIFEST, encoding="utf-8"))
    mi = {m["id"]: m for m in man}
    targets = sys.argv[1:] or ["bear_photo_2", "deer_photo_2", "moose_photo", "flowers_photo"]
    for id_ in targets:
        m = mi[id_]
        dest = os.path.join(OUT, id_, "source.png")
        if os.path.exists(dest):
            print(id_, "already fetched"); continue
        src = m["source"]
        if id_ == "bear_photo_2":
            fetch_bear(m["width"], m["height"])
        elif id_ == "flowers_photo":
            fn = src.split("file ")[-1]
            fetch_flowers(m["width"], m["height"], fn)
        else:
            shard = re.search(r"test/(\d+)\.tar", src).group(1)
            sample = re.search(r"sample (s\d+)", src).group(1)
            fetch_inat(id_, shard, sample, m["width"], m["height"])

if __name__ == "__main__":
    main()
