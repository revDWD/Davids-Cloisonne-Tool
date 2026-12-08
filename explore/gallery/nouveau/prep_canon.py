"""Make a canon dir from one picture and a maker's box:  prep_canon.py --img pic.png --box x0,y0,x1,y1 --out dir
   Writes source.png, box.json, layers/subject.png (SlimSAM, white = subject), layers/subject_lines.png (PiDiNet, white lines on black)."""
import argparse, json, os, time, numpy as np, cv2, torch
torch.set_num_threads(2)
def slimsam(img_rgb, box_px):
    from transformers import SamModel, SamProcessor
    from PIL import Image
    m = SamModel.from_pretrained("nielsr/slimsam-77-uniform"); p = SamProcessor.from_pretrained("nielsr/slimsam-77-uniform")
    inp = p(Image.fromarray(img_rgb), input_boxes=[[list(map(float, box_px))]], return_tensors="pt")
    with torch.no_grad(): out = m(**inp)
    masks = p.image_processor.post_process_masks(out.pred_masks, inp["original_sizes"], inp["reshaped_input_sizes"])[0][0]
    sc = out.iou_scores[0][0].numpy(); k = int(sc.argmax())
    return masks[k].numpy().astype(np.uint8)*255, float(sc[k])
def pidi(img_rgb):
    from controlnet_aux import PidiNetDetector
    from PIL import Image
    d = PidiNetDetector.from_pretrained("lllyasviel/Annotators")
    h = img_rgb.shape[0]
    o = d(Image.fromarray(img_rgb), detect_resolution=512, image_resolution=h, safe=False)
    return np.array(o.convert("L"))
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--img"); a.add_argument("--box"); a.add_argument("--out"); a = a.parse_args()
    os.makedirs(a.out + "/layers", exist_ok=True)
    im = cv2.imread(a.img); h, w = im.shape[:2]; cv2.imwrite(a.out + "/source.png", im)
    bx = [float(v) for v in a.box.split(",")]; json.dump({"box": bx}, open(a.out + "/box.json", "w"))
    rgb = cv2.cvtColor(im, cv2.COLOR_BGR2RGB)
    t = time.time(); S, iou = slimsam(rgb, (bx[0]*w, bx[1]*h, bx[2]*w, bx[3]*h)); t1 = time.time()-t
    cv2.imwrite(a.out + "/layers/subject.png", S)
    t = time.time(); L = pidi(rgb); t2 = time.time()-t
    cv2.imwrite(a.out + "/layers/subject_lines.png", L)
    print(f"slimsam {t1:.1f}s iou {iou:.2f} area {(S>0).mean():.2f}; pidinet {t2:.1f}s")
