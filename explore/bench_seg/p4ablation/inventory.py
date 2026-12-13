"""Build an inventory of phase4 source-image recovery status across all 71 manifest ids.
Outputs JSON to scratch/session-external/inventory.json (outside the repo; never
committed). For each id reports: medium, provenance kind, fetch status (fetched/
blocked/not_attempted), the local path if fetched, pixel dimensions, file size, and for
blocked ids the exact reason. Read-only with respect to the manifest; does not fetch or
fabricate anything.
"""
import json, os, re
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
MANIFEST = os.path.join(ROOT, "explore", "phase4", "testset", "manifest.json")
IMAGES = os.path.join(ROOT, "scratch", "session-external", "images")
OUT_JSON = os.path.join(ROOT, "scratch", "session-external", "inventory.json")

def met_object_id(source):
    m = re.search(r"Object ID (\d+)", source or "")
    return m.group(1) if m else None

def classify(m):
    src = m.get("source") or ""
    if met_object_id(src):
        return "met_openaccess"
    if "animal-wildlife" in src:
        return "hf_animal_wildlife"
    if "wds_inaturalist" in src:
        return "hf_wds_inaturalist"
    if "landscapephotos" in src:
        return "hf_landscapephotos"
    if re.search(r'prompt "[^"]+", seed \d+', src):
        return "generated_sdturbo_recorded"
    if m.get("medium") == "generated" and not src:
        return "generated_no_provenance"
    if "phase 3 reference picture" in src:
        return "phase3_reference_no_url"
    return "unknown"

BLOCK_REASONS = {
    "generated_no_provenance": "manifest source is empty: no prompt/seed recorded, cannot reproduce",
    "phase3_reference_no_url": "manifest source says 'phase 3 reference picture, copied unchanged' with no original URL/seed recorded, cannot reproduce",
}

def main():
    man = json.load(open(MANIFEST, encoding="utf-8"))
    entries = []
    counts = {"fetched": 0, "blocked": 0, "not_attempted": 0}
    for m in man:
        id_ = m["id"]
        kind = classify(m)
        dest = os.path.join(IMAGES, id_, "source.png")
        entry = {
            "id": id_,
            "medium": m.get("medium"),
            "provenance_kind": kind,
            "manifest_width": m.get("width"),
            "manifest_height": m.get("height"),
        }
        if os.path.exists(dest):
            with Image.open(dest) as im:
                entry["status"] = "fetched"
                entry["local_path"] = dest
                entry["fetched_width"], entry["fetched_height"] = im.size
                entry["bytes"] = os.path.getsize(dest)
            counts["fetched"] += 1
        elif kind in BLOCK_REASONS:
            entry["status"] = "blocked"
            entry["blocker"] = BLOCK_REASONS[kind]
            counts["blocked"] += 1
        else:
            entry["status"] = "not_attempted"
            counts["not_attempted"] += 1
        entries.append(entry)
    out = {"total_ids": len(man), "counts": counts, "entries": entries}
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print("total", len(man))
    print("counts", counts)
    print("written to", OUT_JSON)
    not_attempted = [e["id"] for e in entries if e["status"] == "not_attempted"]
    if not_attempted:
        print("NOT ATTEMPTED / UNRESOLVED:", not_attempted)
    blocked = [e["id"] for e in entries if e["status"] == "blocked"]
    print("BLOCKED:", blocked)

if __name__ == "__main__":
    main()
