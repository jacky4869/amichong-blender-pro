# SPDX-License-Identifier: GPL-3.0-or-later
"""Fifteen inspectable checks. Missing observations never imply success.
Run with the skill scripts directory on the isolated interpreter's import path.
"""
from pathlib import Path
import math
import numpy as np
import material_build as M
import material_catalog as C

NAMES=('files','layout','color_roles','normal_y','orm','wrap_xy','mosaic_3','repeat_8',
       'scale','light_residue','high_frequency','response','relief','relighting','rights_privacy')
ROLES={'BaseColor':'sRGB','Normal_GL':'Non-Color','Normal_DX':'Non-Color','ORM':'Non-Color','Height':'Non-Color'}
def status(v,soft=False):return 'PASS' if v else 'REVIEW' if soft else 'FAIL'
def edge_scores(x):
    """Relative wrap gradient against the internal population. Avoid a false zero on flat channels."""
    x=np.asarray(x,np.float32)
    return [float(np.abs(a[0]-a[-1]).mean()/max(2/255,np.abs(np.diff(a,axis=0)).mean())) for a in (x,x.swapaxes(0,1))]
def charts(base,output):
    """Inspect all nine and sixty-four tiles. No synthetic randomization in QA."""
    from PIL import Image
    x=Image.fromarray((M.srgb(base)*255).round().astype('uint8'))
    charts=[]
    for n,size in ((3,256),(8,96)):
        patch=x.resize((size,size),Image.Resampling.LANCZOS)
        img=Image.new('RGB',(size*n,size*n))
        for i in range(n):
            for j in range(n):img.paste(patch,(i*size,j*size))
        if output:
            with (Path(output)/('tile'+str(n)+'.png')).open('xb') as f:img.save(f,format='PNG')
        charts.append(np.asarray(img.convert('L'),np.float32)/255)
    return charts
def join_score(img,period):
    scores=[]
    for a in (img,img.T):
        d=abs(np.diff(a,axis=0))
        at=np.arange(period-1,len(d),period)
        others=np.delete(d,at,axis=0)
        spikes=np.percentile(d[at],90,axis=1)
        scores.append(float(spikes.max()/max(3/255,np.percentile(others,90))))
    return max(scores)
def repeat_score(img):
    """Measure recurring, high-contrast islands on a low-pass tiled view, not just periodicity."""
    macro=M.blur(img,7)
    template=macro[:96,:96]
    med=np.median(macro);delta=abs(template-med)
    j,i=np.unravel_index(np.argmax(delta),delta.shape)
    peaks=abs(macro[j::96,i::96]-med)
    return float(np.mean(peaks)),int((peaks>.065).sum())
def validate(folder,*,expected=None,roles=None,width_m=None,observed_m=None,relief_m=None,
             sources=None,lights=None,dielectric=True,previews=None):
    """expected is the independent pre-export set. lights holds two measured, masked sample arrays."""
    d=Path(folder)
    out={n:dict(state='UNVERIFIED') for n in NAMES}
    def mark(i,v,**kw):out[NAMES[i-1]]=dict(state=v,**kw)
    def done():
        s=[r['state'] for r in out.values()]
        state=next((k for k in ('FAIL','UNVERIFIED','REVIEW') if k in s),'PASS')
        return dict(state=state,checks=out)
    missing=[name for name in C.FILES if not (d/name).is_file()]
    mark(1,status(not missing),missing=missing)
    secure=C.directory_clean(d) if d.is_dir() else False
    mark(15,status(secure and C.verify_sources(sources)),metadata_free=secure)
    if missing or not secure:return done()
    from PIL import Image
    try:
        shapes=[]
        for name in C.FILES:
            with Image.open(d/name) as im:
                if im.format!='PNG' or im.width*im.height>67108864 or im.mode not in (('I;16','I') if name=='Height.png' else ('RGB',)):
                    raise ValueError('Format')
                shapes.append(im.size)
        if len(set(shapes))!=1:raise ValueError('Shape')
        x=M.load(d)
        size=M.geometry(x)
        mark(2,'PASS',pixels=list(shapes[0]))
    except (OSError,ValueError,IndexError,KeyError):
        mark(2,'FAIL')
        return done()
    if roles is not None:mark(3,status(roles==ROLES))
    gl=x['normal'];dx=M.read(d/'Normal_DX.png')
    delta=gl-dx;delta[:,:,1]=gl[:,:,1]+dx[:,:,1]-1
    err=float(np.max(np.abs(delta)))
    length=float(abs(np.linalg.norm(2*gl-1,axis=2)-1).max())
    mark(4,status(err<=1.5/255 and length<.02 and gl[:,:,2].min()>.49),max_diff=err,unit_error=length)
    if expected is not None:
        try:
            if M.geometry(expected)!=size:raise ValueError("Reference mismatch")
            diffs=[float(abs(x[k]-expected[k]).max()) for k in ('ao','roughness','metallic')]
            mark(5,status(max(diffs)<=1.5/255),max_error=diffs)
        except (KeyError,ValueError):mark(5,'FAIL')
    scores={k:edge_scores(a) for k,a in x.items()}
    mark(6,status(max(max(z) for z in scores.values())<=1.9,True),wrap_yx=scores)
    if previews:Path(previews).mkdir(exist_ok=False,parents=True)
    a,b=charts(x['base'],previews)
    j=join_score(a,256);mark(7,status(j<=1.75,True),join_ratio=j)
    amp,count=repeat_score(b)
    mark(8,status(count<24,True),recurrences=count,contrast=amp)
    if width_m is not None and observed_m is not None:
        vals=[width_m,observed_m]
        ok=all(math.isfinite(k) and k>0 for k in vals) and abs(observed_m/width_m-1)<.02
        mark(9,status(ok),m=width_m,measured=observed_m,texels_per_m=size[1]/observed_m if observed_m>0 else None)
    y=M.luma(x['base'])
    lf=M.blur(y,max(1,min(size)/9))
    span=float(np.ptp(lf)/max(.025,np.mean(y)))
    mark(10,status(span<.21,True),broad_gain=span)
    detail=y-M.blur(y,1.15)
    sharp=float(np.mean(abs(detail))/max(.015,np.std(y)))
    clipping=float(np.mean((y<.001)|(y>.997)))
    mark(11,status(sharp<=.74 and clipping<.012,True),energy=sharp,clipped=clipping)
    m,r=x['metallic'],x['roughness']
    badmetal=float(np.mean(m>.08)) if dielectric else float(np.mean((m>.1)&(m<.9)))
    extrema=float(np.mean((r<.025)|(r>.99)))
    mark(12,status(badmetal<.05 and extrema<.1,True),suspect_metal=badmetal,rough_extremes=extrema)
    if width_m and width_m>0 and relief_m is not None:
        predicted=M.normal(x['height'],width_m,relief_m)
        inf=float(np.percentile(np.linalg.norm(gl-predicted,axis=2),99))
        mark(13,status(inf<.02,True),p99_vector_delta=inf)
    if lights is not None:
        if len(lights)<2:return done()
        arrays=[np.asarray(v) for v in lights]
        if not all(v.size>=256 and np.isfinite(v).all() and v.min()>=0 and v.max()<=1 and v.shape==arrays[0].shape for v in arrays):
            mark(14,'FAIL')
        else:
            clipping=[float(np.mean((v<=.003)|(v>=.997))) for v in arrays]
            delta=float(abs(arrays[0]-arrays[1]).mean())
            mark(14,status(max(clipping)<.045 and delta>.005,True),clipping=clipping,change=delta)
    return done()

