"""Shared paths and environment setup for the DCT23 segmentation-ablation runner
(Workstream 1). Reusable code only; no images/models/derived outputs are committed —
everything this module writes goes under scratch/session-external/ (gitignored).

Import this before any transformers/torch import so HF_HOME/HF_HUB_OFFLINE take effect.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))  # repo root

TESTSET = os.path.join(ROOT, "explore", "phase4", "testset")
MANIFEST = os.path.join(TESTSET, "manifest.json")
HARNESS_DIR = os.path.join(ROOT, "explore", "harness")

SCRATCH = os.path.join(ROOT, "scratch", "session-external")
HF_CACHE = os.path.join(SCRATCH, "hf_cache")
IMAGES_DIR = os.path.join(SCRATCH, "images")          # <id>/source.png, re-fetched pictures
OUT_DIR = os.path.join(SCRATCH, "p4ablation")          # this workstream's outputs

# Set before any transformers import: use the already-verified local cache, never touch
# the network during a run (every id this runner can process must already be cached).
os.environ.setdefault("HF_HOME", HF_CACHE)
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
os.environ.setdefault("OMP_NUM_THREADS", "2")

ARMS = ("slimsam", "sam2_large", "birefnet")
ARM_MODEL_ID = {
    "slimsam": "nielsr/slimsam-77-uniform",
    "sam2_large": "facebook/sam2.1-hiera-large",
    "birefnet": "ZhengPeng7/BiRefNet_lite",
}
ARM_LABEL = {
    "slimsam": "SlimSAM (current)",
    "sam2_large": "SAM 2.1 Large",
    "birefnet": "BiRefNet (no-prompt salient object)",
}


def load_manifest():
    with open(MANIFEST, encoding="utf-8") as f:
        man = json.load(f)
    return {m["id"]: m for m in man}


def all_ids():
    """All 71 phase4 test-set ids, in manifest order."""
    with open(MANIFEST, encoding="utf-8") as f:
        man = json.load(f)
    return [m["id"] for m in man]


def maker_path(id_):
    return os.path.join(TESTSET, id_, "maker.json")


def source_path(id_):
    """Where a locally re-fetched source picture would live for this id (never the
    testset dir itself — testset/<id>/source.png is intentionally not populated in this
    repo; pictures are fetched into the gitignored scratch/ tree per the handoff)."""
    return os.path.join(IMAGES_DIR, id_, "source.png")


def load_maker(id_):
    p = maker_path(id_)
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        mk = json.load(f)
    box = mk.get("box")
    clicks = [(c["name"], tuple(c["xy"])) for c in mk.get("clicks", [])]
    return {"box": box, "clicks": clicks, "label": mk.get("label")}


def availability(id_):
    """Report exactly what is present for this id, without fabricating anything."""
    mk = maker_path(id_)
    src = source_path(id_)
    return {
        "id": id_,
        "has_maker": os.path.exists(mk),
        "has_source": os.path.exists(src),
        "maker_path": mk,
        "source_path": src,
    }
