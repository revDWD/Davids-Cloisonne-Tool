"""FIXTURES ONLY: robustness variants (broken inputs) derived from the phase-3 heron drawing. Not results."""
import json, os, shutil
H = os.path.dirname(os.path.abspath(__file__)) + "/"; P3 = "/tmp/claude-0/s/847422254891/scratchpad/dct/phase3/"
dr = json.load(open(P3 + "p2b_face/out/heron_japanese.json")); sc = json.load(open(P3 + "scenes/heron/scene.json"))
def w(name, entry, scene, drawing):
    d = H + name + "/"; os.makedirs(d, exist_ok=True)
    for f, o in (("manifest_entry.json", entry), ("scene.json", scene), ("japanese.json", drawing), ("meta.json", {"quality": "fixture"})): json.dump(o, open(d + f, "w"))
e = dict(id="r", kind="animal", family="wader", habitat="sky", label="heron")
w("robust_noscene_sky", e, {}, dr)                                                                       # no scene at all, habitat sky
s2 = json.loads(json.dumps(sc)); s2["subject"]["pose"] = "flying"; s2["subject"]["gaze"] = None; s2["subject"]["facing"] = "viewer"; s2["subject"]["eye"] = None; s2["subject"]["head"] = None
w("robust_flying_frontal_nohead", e, s2, dr)                                                              # flying, frontal, no eye, no head
w("robust_no_silhouette", e, sc, dict(dr, curves=[c for c in dr["curves"] if c["kind"] != "silhouette"]))  # drawing without a silhouette
w("robust_unknown_habitat", dict(e, habitat="tundra", kind="animal"), sc, dr)
for hab, sup in [("mountain", "rock"), ("snow", "ground"), ("garden", "branch"), ("river", "water"), ("forest", "ground"), ("none", "none")]:
    s3 = json.loads(json.dumps(sc)); s3["support"] = dict(s3.get("support") or {}, label=sup)
    w("habitat_" + hab, dict(e, habitat=hab), s3, dr)                                  # every habitat path, driven with the heron drawing (code-path test, not a result)
