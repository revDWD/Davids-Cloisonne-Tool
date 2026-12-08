"""DEV ONLY: make a canon dir (source.png, layers/*) from a test image + a maker's box, until the real layer contract exists.
usage: make_layers.py <image> <outdir> --box x0,y0,x1,y1 [--crop x0,y0,x1,y1] [--eye x,y] [--horizon y]   (coords in the (cropped) source px)"""
import sys,os,json,argparse,types,importlib.util,time
sys.path.insert(0,'/tmp/claude-0/s/847422254891/scratchpad/dct/bench_seg/scripts')
import numpy as np,cv2,torch
torch.set_num_threads(2)
from PIL import Image
ap=argparse.ArgumentParser(); ap.add_argument('image'); ap.add_argument('out'); ap.add_argument('--box',required=True)
ap.add_argument('--crop'); ap.add_argument('--pos',default=''); ap.add_argument('--eye'); ap.add_argument('--horizon',type=float,default=0.8); a=ap.parse_args()
im=Image.open(a.image).convert('RGB')
if a.crop: im=im.crop(tuple(map(int,a.crop.split(','))))
if max(im.size)>1024: im=im.resize((round(im.width*1024/max(im.size)),round(im.height*1024/max(im.size))),Image.LANCZOS)
os.makedirs(a.out+'/layers',exist_ok=True); im.save(a.out+'/source.png'); W,H=im.size; arr=np.array(im)
box=list(map(float,a.box.split(',')))
from models import SamFam
t=time.time(); M=SamFam('nielsr/slimsam-77-uniform'); M.embed(arr); pp=[list(map(float,q.split(','))) for q in a.pos.split(';') if q]
if pp: m,_=M._run(False,input_boxes=[[box]],input_points=[[pp]],input_labels=[[[1]*len(pp)]]); m=m[0]
else: m=M.box(box)
print('slimsam',time.time()-t)
m=m.astype(np.uint8); cv2.imwrite(a.out+'/layers/subject.png',m*255)
# PiDiNet (loaded without importing the controlnet_aux package __init__)
P='/tmp/claude-0/s/847422254891/scratchpad/dct/gallery/minimalist/pylib/controlnet_aux'
for n,p in (('controlnet_aux',P),('controlnet_aux.pidi',P+'/pidi')):
    mod=types.ModuleType(n); mod.__path__=[p]; sys.modules[n]=mod
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path); mo=importlib.util.module_from_spec(s); sys.modules[name]=mo; s.loader.exec_module(mo); return mo
load('controlnet_aux.util',P+'/util.py'); pm=load('controlnet_aux.pidi.model',P+'/pidi/model.py')
from huggingface_hub import hf_hub_download
wp=hf_hub_download('lllyasviel/Annotators','table5_pidinet.pth')
net=pm.pidinet(); net.load_state_dict({k.replace('module.',''):v for k,v in torch.load(wp,map_location='cpu')['state_dict'].items()}); net.eval()
t=time.time(); x=cv2.resize(arr,(512,512))[:,:,::-1].copy(); 
with torch.no_grad(): e=net(torch.from_numpy(x).float()[None].permute(0,3,1,2)/255.)[-1][0,0].numpy()
e=cv2.resize(e,(W,H)); cv2.imwrite(a.out+'/layers/subject_lines.png',(e.clip(0,1)*255).astype(np.uint8)); print('pidinet',time.time()-t)
js={'maker_box_px':box,'eye_norm':[float(v)/s for v,s in zip(a.eye.split(','),(W,H))] if a.eye else None,'horizon_polyline_norm':[[0,a.horizon+.005],[.3,a.horizon-.004],[.6,a.horizon+.004],[1,a.horizon-.003]]}
json.dump(js,open(a.out+'/layers/horizon.json','w'),indent=1)
