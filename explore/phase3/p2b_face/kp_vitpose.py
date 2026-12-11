"""ViTPose++ (AP-10K head) keypoints from a subject bbox. Writes kp_<name>.json and an overlay."""
import sys, json, numpy as np, torch, cv2
from PIL import Image
from transformers import AutoProcessor, VitPoseForPoseEstimation
sys.path.insert(0, '/tmp/claude-0/s/847422254891/scratchpad/dct/phase3/p2_line')
import designline as dl
AP10K = ['L_eye','R_eye','nose','neck','tail_root','L_shoulder','L_elbow','L_fpaw','R_shoulder','R_elbow','R_fpaw','L_hip','L_knee','L_bpaw','R_hip','R_knee','R_bpaw']
rep = 'usyd-community/vitpose-plus-base'
proc = AutoProcessor.from_pretrained(rep); model = VitPoseForPoseEstimation.from_pretrained(rep).eval()
subs = dl.load_subjects(); out = {}
for nm in sys.argv[1:]:
    s = subs[nm]; img = s['img']; m = s['mask']
    ys, xs = np.nonzero(m); pad = 0.05
    x0,y0,x1,y1 = xs.min(), ys.min(), xs.max(), ys.max(); w,h = x1-x0, y1-y0
    box = [x0-pad*w, y0-pad*h, w*(1+2*pad), h*(1+2*pad)]
    inp = proc(Image.fromarray(img), boxes=[[box]], return_tensors='pt')
    with torch.no_grad():
        o = model(**inp, dataset_index=torch.tensor([3]))
    res = proc.post_process_pose_estimation(o, boxes=[[box]])[0][0]
    kp = res['keypoints'].numpy(); sc = res['scores'].numpy()
    out[nm] = {k: [float(p[0]), float(p[1]), float(c)] for k, p, c in zip(AP10K, kp, sc)}
    vis = cv2.cvtColor(img, cv2.COLOR_RGB2BGR).copy()
    for k, (x, y, c) in out[nm].items():
        cv2.circle(vis, (int(x), int(y)), max(3, int(0.006*w)), (0,0,255), -1); cv2.putText(vis, k, (int(x)+6, int(y)), cv2.FONT_HERSHEY_SIMPLEX, max(0.4, w/1500), (255,0,0), 1)
    cv2.imwrite(f'out/kp_{nm}.png', vis[int(max(y0-0.05*h,0)):int(y1+0.05*h), int(max(x0-0.05*w,0)):int(x1+0.05*w)])
    print(nm, {k: (round(v[0]), round(v[1]), round(v[2],2)) for k, v in out[nm].items()})
json.dump(out, open('kp_vitpose.json', 'w'), indent=1)
