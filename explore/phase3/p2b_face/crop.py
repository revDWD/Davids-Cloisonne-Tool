import sys, cv2, numpy as np
sys.path.insert(0, '../p2_line'); import designline as dl
s = dl.load_subjects()
def crop(nm, x0, y0, x1, y1, scale, out, kp=None):
    v = s[nm]; im = cv2.cvtColor(v['img'], cv2.COLOR_RGB2BGR)[y0:y1, x0:x1]
    im = cv2.resize(im, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    cs, _ = cv2.findContours(v['mask'], cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    for c in cs: cv2.polylines(im, [((c[:,0,:]-[x0,y0])*scale).astype(np.int32).reshape(-1,1,2)], True, (0,255,255), 1)
    step = 20 if (x1-x0) < 300 else 50
    for x in range((x0//step+1)*step, x1, step):
        cv2.line(im, (int((x-x0)*scale),0), (int((x-x0)*scale), im.shape[0]), (255,255,255), 1); cv2.putText(im, str(x), (int((x-x0)*scale)+2, 12), 0, 0.4, (255,255,255), 1)
    for y in range((y0//step+1)*step, y1, step):
        cv2.line(im, (0,int((y-y0)*scale)), (im.shape[1], int((y-y0)*scale)), (255,255,255), 1); cv2.putText(im, str(y), (2, int((y-y0)*scale)-2), 0, 0.4, (255,255,255), 1)
    cv2.imwrite(out, im)
if __name__ == '__main__':
    a = sys.argv; crop(a[1], *map(int, a[2:6]), float(a[6]), a[7])
