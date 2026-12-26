"""Makes a still move, on the CPU: FastWan 2.2 TI2V 5B (Apache 2.0), 3 steps; a 2 s shot takes about 15 minutes on 4 cores.
python mozgato.py JOBS.json OUT_DIR W H [steps]     JOBS.json: [{name, image, prompt, frames, seed, last?}], 24 frames a second"""
import sys,json,time,gc,os,torch,numpy as np;from PIL import Image
torch.set_num_threads(4);torch.set_grad_enabled(False)
from diffusers import AutoencoderKLWan,WanTransformer3DModel
from transformers import AutoTokenizer,UMT5EncoderModel
D=os.environ.get('WAN','/tmp/g/wan');J=json.load(open(sys.argv[1]));O=sys.argv[2];W,H=int(sys.argv[3]),int(sys.argv[4]);os.makedirs(O,exist_ok=True)
STEPS=[float(x) for x in (sys.argv[5] if len(sys.argv)>5 else '1000,757,522').split(',')];log=lambda *a:print(*a,flush=True)
t0=time.time();import hashlib;ck=lambda p:O+'/te_'+hashlib.md5(p.encode()).hexdigest()+'.pt'
if any(not os.path.exists(ck(j['prompt'])) for j in J):
    tk=AutoTokenizer.from_pretrained(D+'/tokenizer');te=UMT5EncoderModel.from_pretrained(D+'/text_encoder',dtype=torch.bfloat16)
    for j in J:
        q=tk(j['prompt'],max_length=512,padding='max_length',truncation=True,return_tensors='pt');n=int(q.attention_mask.sum());e=te(q.input_ids,q.attention_mask).last_hidden_state[0];e[n:]=0;torch.save(e.clone(),ck(j['prompt']))
    del te;gc.collect()
log('text',round(time.time()-t0))
vae=AutoencoderKLWan.from_pretrained(D+'/vae',dtype=torch.bfloat16);m=torch.tensor(vae.config.latents_mean).view(1,-1,1,1,1);s=torch.tensor(vae.config.latents_std).view(1,-1,1,1,1)
def enc(p):
    im=Image.open(p).convert('RGB').resize((W,H),3);x=torch.from_numpy(np.array(im)).permute(2,0,1)[None,:,None].to(torch.bfloat16)/127.5-1;return (vae.encode(x).latent_dist.mode().float()-m)/s
Z={j['name']:(enc(j['image']),enc(j['last']) if j.get('last') else None) for j in J};log('enc',round(time.time()-t0))
tr=WanTransformer3DModel.from_pretrained(D+'/transformer',dtype=torch.bfloat16).eval();lat={}
for j in J:
    if os.path.exists(f"{O}/{j['name']}.pt"):continue
    F=(j['frames']-1)//4+1;z,zl=Z[j['name']];g=torch.Generator().manual_seed(j.get('seed',1));e=torch.load(ck(j['prompt']))[None];sh=(1,z.shape[1],F,*z.shape[3:]);x=torch.randn(sh,generator=g)
    mask=torch.ones(1,1,F,*z.shape[3:]);mask[:,:,0]=0;c=torch.zeros(sh);c[:,:,:1]=z
    if zl is not None: mask[:,:,-1]=0;c[:,:,-1:]=zl
    for i,t in enumerate(STEPS):
        a=time.time();xi=x*mask+c*(1-mask);ts=(mask[0,0][:,::2,::2]*t).flatten()[None]
        v=tr(hidden_states=xi.to(torch.bfloat16),timestep=ts,encoder_hidden_states=e,return_dict=False)[0].float();x0=xi-t/1000*v
        n=STEPS[i+1]/1000 if i+1<len(STEPS) else 0;x=(1-n)*x0+n*torch.randn(sh,generator=g);log(j['name'],'step',i,round(time.time()-a))
    x=x*mask+c*(1-mask);torch.save(x,f"{O}/{j['name']}.pt")
del tr;gc.collect()
for j in J:
    d=f"{O}/{j['name']}"
    if os.path.isdir(d):continue
    a=time.time();v=vae.decode((torch.load(d+'.pt')*s+m).to(torch.bfloat16)).sample[0].float();os.makedirs(d)
    for i in range(v.shape[1]): Image.fromarray(((v[:,i].permute(1,2,0).clamp(-1,1)+1)*127.5).round().to(torch.uint8).numpy()).save(f'{d}/{i:04d}.png',compress_level=1)
    log(j['name'],'decode',round(time.time()-a))
