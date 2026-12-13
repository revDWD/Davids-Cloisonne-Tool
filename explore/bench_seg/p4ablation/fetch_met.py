"""Re-fetch Met Open Access (CC0) source pictures for phase4 test-set ids by Object ID,
recorded in explore/phase4/testset/manifest.json "source". Saves to
scratch/session-external/images/<id>/source.png, resized to the manifest width/height so
maker.json boxes/clicks (recorded in source pixels) still line up.
"""
import json, os, re, sys, time
import requests
from PIL import Image
from io import BytesIO

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
MANIFEST = os.path.join(ROOT, "explore", "phase4", "testset", "manifest.json")
OUT = os.path.join(ROOT, "scratch", "session-external", "images")

MET_API_HOST = "collectionapi.metmuseum.org"
MET_API_PATH = "/public/collection/v1/objects/"

def met_object_id(source):
    m = re.search(r"Object ID (\d+)", source or "")
    return int(m.group(1)) if m else None

def fetch_one(id_, obj_id, want_w, want_h):
    dest_dir = os.path.join(OUT, id_)
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, "source.png")
    if os.path.exists(dest):
        print(id_, "already fetched"); return True
    api_url = "https://" + MET_API_HOST + MET_API_PATH + str(obj_id)
    r = requests.get(api_url, timeout=30)
    r.raise_for_status()
    meta = r.json()
    url = meta.get("primaryImage") or meta.get("primaryImageSmall")
    if not url:
        print(id_, "NO IMAGE URL for object", obj_id); return False
    img_r = requests.get(url, timeout=60)
    img_r.raise_for_status()
    im = Image.open(BytesIO(img_r.content)).convert("RGB")
    im = im.resize((want_w, want_h), Image.LANCZOS)
    im.save(dest)
    print(id_, "saved", im.size, "<-", url)
    return True

def main():
    man = json.load(open(MANIFEST, encoding="utf-8"))
    mi = {m["id"]: m for m in man}
    ids = sys.argv[1:] or list(mi.keys())
    ok, fail = [], []
    for id_ in ids:
        m = mi.get(id_)
        if not m:
            print(id_, "not in manifest"); fail.append(id_); continue
        obj_id = met_object_id(m.get("source", ""))
        if obj_id is None:
            fail.append(id_); continue
        try:
            if fetch_one(id_, obj_id, m["width"], m["height"]):
                ok.append(id_)
            else:
                fail.append(id_)
        except Exception as e:
            print(id_, "ERROR", e); fail.append(id_)
        time.sleep(0.3)
    print("OK:", ok)
    print("NOT MET / FAILED:", fail)

if __name__ == "__main__":
    main()
