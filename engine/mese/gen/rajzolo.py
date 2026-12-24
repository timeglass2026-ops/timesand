"""Draws film stills in the style of reference pictures, on the CPU: FLUX.2 klein 4B (Apache 2.0), 4 steps, ~2.5 min each.
python rajzolo.py OUT_PREFIX W H SEED... < lines of  name|reference,reference|prompt   (references: picture files; REF_SIZE=1024 keeps them sharp
and in place when a picture is only to be changed)"""
import os,sys,time,gc,torch;from PIL import Image
torch.set_num_threads(4)
from diffusers import Flux2KleinPipeline as P
from transformers import AutoTokenizer
pre=sys.argv[1];W,H=int(sys.argv[2]),int(sys.argv[3]);seeds=[int(s) for s in sys.argv[4:]]
def small(x,k=int(os.environ.get('REF_SIZE',512))):
    w,h=Image.open(x).size;s=k/max(w,h);return round(w*s/16)*16,round(h*s/16)*16
pr=[l.strip().split('|',2) for l in sys.stdin if '|' in l]
t=time.time();D=os.environ.get('KLEIN','/tmp/g/klein')
p=P.from_pretrained(D,transformer=None,vae=None,torch_dtype=torch.bfloat16)
with torch.inference_mode(): E=[(n,p.encode_prompt(q)[0]) for n,_,q in pr];R={n:[Image.open(x).convert('RGB').resize(small(x),3) for x in r.split(',') if x] for n,r,_ in pr}
del p;gc.collect();print('text',time.time()-t,flush=True)
p=P.from_pretrained(D,text_encoder=None,tokenizer=None,torch_dtype=torch.bfloat16)
for n,e in E:
    for s in seeds:
        if os.path.exists(f'{pre}{n}_{s}.png'):continue
        t=time.time();im=p(image=R[n] or None,prompt_embeds=e,height=H,width=W,num_inference_steps=4,guidance_scale=1.0,generator=torch.Generator().manual_seed(s)).images[0];im.save(f'{pre}{n}_{s}.png');print(n,s,time.time()-t,flush=True)
