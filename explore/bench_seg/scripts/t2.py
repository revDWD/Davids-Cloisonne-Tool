import sys,time; sys.path.insert(0,"/tmp/claude-0/s/847422254891/scratchpad/dct/bench_seg/scripts")
from common import *; import torch; torch.set_num_threads(2)
from PIL import Image
img=load_rgb(T+"/ill_fox_forest.png"); pil=Image.fromarray(img)
which=sys.argv[1]
if which=="dino":
    from transformers import AutoProcessor, AutoModelForZeroShotObjectDetection
    r="IDEA-Research/grounding-dino-tiny"; t=time.time()
    p=AutoProcessor.from_pretrained(r); m=AutoModelForZeroShotObjectDetection.from_pretrained(r).eval(); print("load",time.time()-t)
    t=time.time(); inp=p(images=pil,text="a fox.",return_tensors="pt")
    with torch.no_grad(): out=m(**inp)
    print("t",time.time()-t)
    res=p.post_process_grounded_object_detection(out,inp.input_ids,threshold=0.3,text_threshold=0.25,target_sizes=[pil.size[::-1]])
    print(res)
if which=="flor":
    from transformers import AutoProcessor, Florence2ForConditionalGeneration
    r="florence-community/Florence-2-large"; t=time.time()
    p=AutoProcessor.from_pretrained(r); m=Florence2ForConditionalGeneration.from_pretrained(r).eval(); print("load",time.time()-t)
    for task,txt in [("<CAPTION_TO_PHRASE_GROUNDING>","fox"),("<OD>",""),("<REFERRING_EXPRESSION_SEGMENTATION>","fox")]:
        t=time.time(); inp=p(text=task+txt,images=pil,return_tensors="pt")
        with torch.no_grad(): g=m.generate(**inp,max_new_tokens=256,num_beams=3,do_sample=False)
        txt_out=p.batch_decode(g,skip_special_tokens=False)[0]
        print(task,round(time.time()-t,1)); r2=p.post_process_generation(txt_out,task=task,image_size=pil.size); print(str(r2)[:300])
if which=="depth":
    from transformers import AutoImageProcessor, AutoModelForDepthEstimation
    r="depth-anything/Depth-Anything-V2-Small-hf"; p=AutoImageProcessor.from_pretrained(r); m=AutoModelForDepthEstimation.from_pretrained(r).eval()
    t=time.time(); inp=p(images=pil,return_tensors="pt")
    with torch.no_grad(): d=m(**inp).predicted_depth
    print(d.shape,time.time()-t)
if which=="bir":
    import onnxruntime as ort, glob
    f=glob.glob("../hf_cache/hub/models--onnx-community--BiRefNet_lite-ONNX/snapshots/*/onnx/model_fp16.onnx")[0]
    t=time.time(); s=ort.InferenceSession(f,providers=["CPUExecutionProvider"]); print("load",time.time()-t,[(i.name,i.shape,i.type) for i in s.get_inputs()],[(o.name,o.shape) for o in s.get_outputs()])
if which=="bir":
    x=cv2.resize(img,(1024,1024)).astype(np.float32)/255; x=(x-[0.485,0.456,0.406])/[0.229,0.224,0.225]; x=x.transpose(2,0,1)[None].astype(np.float32)
    t=time.time(); o=s.run(None,{"input_image":x})[0]; print("run",time.time()-t,o.shape,o.min(),o.max())
