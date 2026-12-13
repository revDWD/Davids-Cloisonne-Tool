"""Re-fetch HF-datasets-backed phase4 source pictures by recorded provenance in
explore/phase4/testset/manifest.json "source". Generalises the original fetch_hf.py
(which only handled 4 hardcoded ids) to any id backed by:
  - lucabaggi/animal-wildlife (Kaggle Animal Image Dataset 90), by "label X, row N"
  - haideraltahan/wds_inaturalist (webdataset), by "test/<shard>.tar, sample <key>"
  - Tzechung/landscapephotos, by "file <name>.jpg"
Saves to scratch/session-external/images/<id>/source.png, resized to the manifest
width/height so maker.json box/click prompts (recorded in source pixels) still align.
Never fabricates an image when provenance does not resolve; prints NOT FOUND instead.
"""
import json, os, re, sys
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

_wildlife_ds = None
def fetch_wildlife(id_, label, row, want_w, want_h):
    global _wildlife_ds
    from datasets import load_dataset
    if _wildlife_ds is None:
        _wildlife_ds = load_dataset("lucabaggi/animal-wildlife", split="test", streaming=True)
    names = getattr(_wildlife_ds.features.get("label"), "names", None)
    target = names.index(label) if names else label
    count = 0
    for r in _wildlife_ds:
        lab = r.get("label")
        matches = (lab == target) or (str(lab) == str(label))
        if matches:
            if count == row:
                save(id_, r["image"], want_w, want_h)
                return True
            count += 1
    print(id_, "NOT FOUND (wildlife label", label, "row", row, ")")
    return False

def fetch_inat_batch(targets):
    """Single pass over the inaturalist webdataset stream, matching every requested
    (id, sample_key, want_w, want_h) in one sweep instead of re-streaming from the start
    per id (the dataset has no random access/index; re-streaming per id was measured too
    slow to finish any id past shard 0)."""
    from datasets import load_dataset
    pending = dict(targets)  # sample_key -> (id_, want_w, want_h)
    if not pending:
        return {}
    ds = load_dataset("haideraltahan/wds_inaturalist", split="test", streaming=True)
    found = {}
    for r in ds:
        if not pending:
            break
        key = r.get("__key__", "")
        for sample, (id_, want_w, want_h) in list(pending.items()):
            if sample in key:
                img = r.get("0.webp") or r.get("jpg") or r.get("png") or r.get("image")
                save(id_, img, want_w, want_h)
                found[sample] = id_
                del pending[sample]
                break
    for sample, (id_, _, _) in pending.items():
        print(id_, "NOT FOUND in inaturalist stream (sample", sample, ")")
    return found

def fetch_landscape(id_, filename, want_w, want_h):
    # This dataset repo holds raw jpg files (not a parquet table with path metadata
    # preserved under streaming decode), so fetch the named file directly by path.
    from huggingface_hub import hf_hub_download
    path = hf_hub_download(repo_id="Tzechung/landscapephotos", repo_type="dataset", filename=filename)
    save(id_, Image.open(path), want_w, want_h)
    return True

def parse(src):
    if "animal-wildlife" in src:
        m = re.search(r"label (\w+), row (\d+)", src)
        if m:
            return ("wildlife", m.group(1), int(m.group(2)))
    if "wds_inaturalist" in src:
        m = re.search(r"sample (s\d+)", src)
        if m:
            return ("inat", m.group(1))
    if "landscapephotos" in src:
        m = re.search(r"file (\S+\.jpg)", src)
        if m:
            return ("landscape", m.group(1))
    return None

def main():
    man = json.load(open(MANIFEST, encoding="utf-8"))
    mi = {m["id"]: m for m in man}
    ids = sys.argv[1:] or list(mi.keys())
    ok, fail, skip = [], [], []
    inat_targets = {}  # sample_key -> (id_, want_w, want_h)
    for id_ in ids:
        m = mi.get(id_)
        if not m:
            print(id_, "not in manifest"); fail.append(id_); continue
        dest = os.path.join(OUT, id_, "source.png")
        if os.path.exists(dest):
            skip.append(id_); continue
        parsed = parse(m.get("source") or "")
        if not parsed:
            continue  # not an HF-datasets id handled by this script; leave for other scripts
        kind = parsed[0]
        try:
            if kind == "wildlife":
                done = fetch_wildlife(id_, parsed[1], parsed[2], m["width"], m["height"])
                (ok if done else fail).append(id_)
            elif kind == "inat":
                inat_targets[parsed[1]] = (id_, m["width"], m["height"])
            elif kind == "landscape":
                done = fetch_landscape(id_, parsed[1], m["width"], m["height"])
                (ok if done else fail).append(id_)
        except Exception as e:
            print(id_, "ERROR", e)
            fail.append(id_)
    if inat_targets:
        try:
            found = fetch_inat_batch(inat_targets)
            for sample, (id_, _, _) in inat_targets.items():
                (ok if sample in found else fail).append(id_)
        except Exception as e:
            print("inat batch ERROR", e)
            fail.extend(id_ for id_, _, _ in inat_targets.values())
    print("ALREADY HAD:", skip)
    print("OK:", ok)
    print("FAILED:", fail)

if __name__ == "__main__":
    main()




