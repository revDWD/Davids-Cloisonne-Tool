import json,numpy as np,sys
from PIL import Image
from scipy import ndimage as ndi
from skimage.morphology import skeletonize
G="/tmp/claude-0/s/847422254891/scratchpad/dct/gallery/"
def stats(hj,wj,subj_layer_png,name):
    s=json.load(open(hj)); w=json.load(open(wj))
    free=sum(1 for x in w['walls'] if x['free'])
    lab=np.array(Image.open(hj.replace('.json','_labels.png')).convert('RGB')).astype(int); L=lab[...,0]+256*lab[...,1]+65536*lab[...,2]
    mm=w['mm_per_px']
    sm=np.array(Image.open(subj_layer_png).convert('L').resize((L.shape[1],L.shape[0]),0))>127
    ids=np.bincount(L[sm]); cid=ids[1:].argmax()+1 if len(ids)>1 else 0
    cell=(L==cid)
    xs0=np.where(cell)[1]; cell[:, int((xs0.min()+0.78*(xs0.max()-xs0.min())))]=False; cell[:, int((xs0.min()+0.78*(xs0.max()-xs0.min()))):]=False
    ys,xs=np.where(cell); bbox=[xs.min()*mm,ys.min()*mm,xs.max()*mm,ys.max()*mm]
    # legs: rows in lower 18% of bird height, left part
    y1=ys.max(); y0=y1-int(55/mm)   # last 55 mm = below body
    d=ndi.distance_transform_edt(cell)*mm*2
    sk=skeletonize(cell); out={}
    sub=np.zeros_like(cell); sub[y0:y1-int(4/mm)]=True   # skip foot tip + water line
    leg=sk&sub; lab2,n=ndi.label(leg,structure=np.ones((3,3)))
    legs=[(np.where(lab2==i)[1].mean(),d[lab2==i].min(),(lab2==i).sum()) for i in range(1,n+1) if (lab2==i).sum()>20]
    print(name,'cells',len(w['cells']),'wires',len(w['wires']),'len',round(sum(x['length_mm'] for x in w['wires'])),'smallest',s['smallest_cell_mm2'],'<3',s['cells_under_3mm2'],'free',free,'bbox',[round(b,1) for b in bbox],'legs(x,minwidth_mm,len)',[(round(a*mm),round(b,2),c) for a,b,c in legs],'json total',s['total_wire_length_mm'],s['wires'])
for nm,old,new,sl in [('M3',G+'minimalist/heron_s7/h_M3/M3',G+'minimalist/heron_s7_clean/h_M3/M3','M3_mask_subject.png'),('J3a',G+'japanese/heron_s7/h/J3a',G+'japanese/heron_s7_clean/h/J3a','J3a_layers/subject.png')]:
    for tag,p,d in [('before',old,None),('after',new,None)]:
        import os; base=os.path.dirname(os.path.dirname(p)); sp=base+'/'+(sl if nm=='J3a' else 'M3_mask_subject.png')

        stats(p+'.json',p+'_wires.json',sp,nm+' '+tag)
