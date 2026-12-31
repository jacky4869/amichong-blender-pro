# SPDX-License-Identifier: GPL-3.0-or-later
"""Local, optional SDXL adapter. Use a dedicated, audited interpreter. No UI, custom nodes or servers.
Store the checkpoint outside the skill. Do not call inside Blender.
"""
from pathlib import Path
from contextlib import contextmanager
import time, os, sys, math, hashlib, json, runpy

BASE_SHA='31e35c80fc4829d14f90153f4c74cd59c90b779f6afe05a74cd6120b893f7e5b'
OFFICIAL={'sdxl-base-1.0':('OpenRAIL++-M',BASE_SHA)}
def fingerprint(file):
    s=hashlib.sha256()
    with Path(file).open('rb') as fp:
        for block in iter(lambda:fp.read(4*1024*1024),b''):s.update(block)
    return s.hexdigest()
def select(profile,registry,*,approved):
    """A registry entry names one manually reviewed SDXL file. No search or fallback."""
    if profile not in registry or profile not in approved:raise PermissionError("Unapproved profile")
    license_id,digest=approved[profile]
    if license_id not in ('OpenRAIL++-M','Apache-2.0','CC0-1.0') or len(digest)!=64:
        raise PermissionError("Model license not cleared")
    if profile in OFFICIAL and (license_id,digest)!=OFFICIAL[profile]:raise PermissionError("Official lock changed")
    p=Path(registry[profile])
    if not p.is_file() or p.suffix!='.safetensors' or p.is_symlink() or p.resolve()!=p.absolute():
        raise FileNotFoundError("Exact local safetensors model required")
    if fingerprint(p)!=digest:raise PermissionError("Weight hash mismatch")
    return p.resolve()
def offline():
    if 'bpy' in sys.modules:raise RuntimeError("Use the isolated inference worker")
    for k in ('HF_HUB_OFFLINE','HF_HUB_DISABLE_TELEMETRY','DO_NOT_TRACK','TRANSFORMERS_OFFLINE','HF_HUB_DISABLE_IMPLICIT_TOKEN'):
        os.environ[k]='1'
    os.environ['NO_ALBUMENTATIONS_UPDATE']='1'
    os.environ['TOKENIZERS_PARALLELISM']='false'
    events=[]
    def block(event,args):
        if event in {'socket.connect','socket.getaddrinfo','socket.sendto','socket.bind','http.client.connect','urllib.Request'}:
            events.append(event)
            raise PermissionError('External I/O disabled')
    sys.addaudithook(block)
    return events
def wait_for_budget(read,required,wait):
    if type(required)!=int or required<=0 or not math.isfinite(wait) or wait<0:raise ValueError("Budget")
    start=time.monotonic()
    while True:
        free=read()
        if free is not None and free>=required:return free
        remaining=wait-(time.monotonic()-start)
        if remaining<=0:raise RuntimeError("WAIT_FOR_VRAM")
        time.sleep(min(1.,remaining))
@contextmanager
def slot(seconds):
    if not math.isfinite(seconds) or seconds<0:raise ValueError('Bounded wait required')
    rr=runpy.run_path(str(Path(__file__).with_name('render_resources.py')))
    p=rr['_lock_path']()
    p.parent.mkdir(exist_ok=True,parents=True)
    with p.open("a+b") as f:
        rr['_wait'](lambda:rr['_try_lock'](f),seconds,"WAIT_FOR_GPU",{"queue_s":0.},"queue_s")
        yield
@contextmanager
def wrap_convolutions(torch):
    """Use periodic spatial boundaries for denoising and decoding. Worker-scoped."""
    F=torch.nn.functional
    old=F.conv2d
    def conv(x,w,bias=None,stride=1,padding=0,dilation=1,groups=1):
        if isinstance(padding,str):
            if padding!='valid':raise ValueError("Unknown padding")
            padding=0
        y,xpad=(padding,padding) if isinstance(padding,int) else padding
        if y or xpad:x=F.pad(x,(xpad,xpad,y,y),mode='circular')
        return old(x,w,bias,stride,0,dilation,groups)
    F.conv2d=conv
    try:yield
    finally:F.conv2d=old
def generate(checkpoint,prompt,negative,*,seed,size=1024,steps=24,reference=None,mask=None,
             strength=.42,required_mib=6800,wait=90,report=None):
    """Call inside slot with a checkpoint verified by select. RGB floats in sRGB. Full-res GPU only."""
    import torch
    import numpy as np
    if not isinstance(prompt,str) or not prompt.strip() or size not in (512,768,1024) or not 4<=steps<=80 or not 0<strength<=1:
        raise ValueError("Prompt, steps, strength or SDXL size")
    if mask is not None and reference is None:raise ValueError('Missing repair source')
    for a,shp in ((reference,(size,size,3)),(mask,(size,size))):
        if a is not None and (a.shape!=shp or not np.isfinite(a).all() or a.min()<0 or a.max()>1):
            raise ValueError("Check registered input")
    if not torch.cuda.is_available():raise RuntimeError('GPU_UNAVAILABLE')
    free=wait_for_budget(lambda:torch.cuda.mem_get_info(0)[0]//1048576,required_mib,wait)
    torch.cuda.reset_peak_memory_stats(0)
    if report is None:report={}
    report.update(free_mib=int(free),device=torch.cuda.get_device_name(0),seed=seed,steps=steps,size=size)
    old=sys.argv
    try:
        if 'comfy.cli_args' in sys.modules:raise RuntimeError("Fresh worker required")
        sys.argv=[old[0],'--offline','--disable-all-custom-nodes','--disable-metadata','--fp32-vae','--disable-dynamic-vram','--disable-pinned-memory']
        import comfy.options
        comfy.options.enable_args_parsing()
        import comfy.cli_args
        import comfy.sd, comfy.sample, comfy.model_management as mm
    finally:sys.argv=old
    if not comfy.cli_args.args.offline or not comfy.cli_args.args.disable_all_custom_nodes:
        raise RuntimeError("Offline preflight")
    if any(dev.type!='cuda' or dev.index not in (None,0) for dev in [mm.get_torch_device(),mm.text_encoder_device(),mm.vae_device()]):
        raise RuntimeError("GPU_ONLY")
    counter={}
    def check(module,inputs):
        if isinstance(module,(torch.nn.Linear,torch.nn.Conv2d)) and inputs:
            if inputs[0].device.type!='cuda':raise RuntimeError("CPU_DENIED")
            key=module.__class__.__name__
            counter[key]=counter.get(key,0)+1
    hook=torch.nn.modules.module.register_module_forward_pre_hook(check)
    def encode(text):
        data=clip.encode_from_tokens(clip.tokenize(text),return_pooled=True,return_dict=True)
        emb=data.pop('cond')
        data.update(width=size,height=size,target_width=size,target_height=size,crop_w=0,crop_h=0)
        return [[emb,data]]
    try:
        with torch.inference_mode():
            model,clip,vae,_=comfy.sd.load_checkpoint_guess_config(str(checkpoint),embedding_directory=None,disable_dynamic=True)
            if not all([model,clip,vae]):raise RuntimeError("Incomplete SDXL")
            pos,neg=encode(prompt),encode(negative)
            mm.unload_all_models()
            del clip
            torch.cuda.empty_cache()
            with wrap_convolutions(torch):
                lat=torch.zeros((1,4,size//8,size//8),device='cuda')
                m=None
                if reference is not None:
                    lat=vae.encode(torch.tensor(reference,dtype=torch.float32,device='cuda')[None]).to('cuda')
                    if mask is not None:m=torch.tensor(mask,dtype=torch.float32,device='cuda')[None]
                    mm.unload_all_models()
                rng=torch.Generator(device='cuda').manual_seed(seed)
                eps=torch.randn(lat.shape,device='cuda',generator=rng)
                def run(z,noise,n,denoise,mask_lat=None):
                    return comfy.sample.sample(model,noise,n,5.3,'euler','normal',pos,neg,z,denoise=denoise,
                            noise_mask=mask_lat,disable_pbar=True,seed=seed)
                test=run(lat[:,:,:48,:48],eps[:,:,:48,:48],2,1.)
                if not bool(torch.isfinite(test).all()):raise RuntimeError("GPU preflight failed")
                report['sample']='OK'
                del test
                out=run(lat,eps,steps,1. if reference is None else strength,m)
                mm.unload_all_models()
                del model
                torch.cuda.empty_cache()
                pixels=vae.decode(out.to('cuda'))[0].detach().cpu().float().numpy()
            if pixels.shape!=(size,size,3) or not np.isfinite(pixels).all() or pixels.std()<.004:
                raise RuntimeError("Invalid result")
            if mask is not None:pixels=reference*(1-mask[:,:,None])+mask[:,:,None]*pixels
            if not counter:raise RuntimeError("No GPU model calls")
            report.update(gpu_layers=counter,peak_mib=int(torch.cuda.max_memory_allocated()//1048576))
            return pixels.clip(0,1)
    finally:
        hook.remove()
        mm.unload_all_models()
def worker(folder,profile,registry,*,prompt,negative,seed,approved=None,reference=None,mask=None,
           steps=24,size=1024,strength=.42,required_mib=6800,wait=90):
    """One trusted Python process per request. No prompts or source paths in the receipt."""
    events=offline()
    from PIL import Image
    start=time.monotonic()
    catalog=OFFICIAL if approved is None else approved
    p=select(profile,registry,approved=catalog)
    out=Path(folder)
    out.mkdir(parents=True,exist_ok=False)
    info=dict(status='STOP',sha256=catalog[profile][1],license=catalog[profile][0],
              mode='masked' if mask is not None else 'image' if reference is not None else 'text')
    try:
        with slot(wait):
            info['queue_and_verify_s']=round(time.monotonic()-start,3)
            result=generate(p,prompt,negative,seed=seed,size=size,steps=steps,reference=reference,mask=mask,
                            strength=strength,report=info,required_mib=required_mib,wait=wait)
        if events:raise RuntimeError("Network attempts during inference")
        with (out/'candidate.png').open('xb') as fp:Image.fromarray((result*255).round().astype('uint8')).save(fp)
        info['status']='OK'
    finally:
        info.update(elapsed_s=round(time.monotonic()-start,3),network_attempts=len(events))
        (out/'receipt.json').write_text(json.dumps(info,indent=2),encoding='utf8')
    return info

