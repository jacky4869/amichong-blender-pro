# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline registered material fields. Linear RGB, scalar data, +Y tangent normals.
All distance arguments in metres. The numerical core runs in Blender or NumPy.
"""
import math
from pathlib import Path
import numpy as np

FIELDS=('base','height','roughness','metallic','ao')
def unit(a):
    a=np.asarray(a,dtype=np.float32)
    if not a.size or not np.isfinite(a).all() or a.min()<0 or a.max()>1:
        raise ValueError("Finite unit samples required")
    return a
def sat(a):
    return np.clip(a,0,1).astype(np.float32)
def linear(s):
    s=unit(s)
    return np.where(s<=.04045,s/12.92,((s+.055)/1.055)**2.4).astype(np.float32)
def srgb(x):
    x=unit(x)
    return sat(np.where(x<=.0031308,12.92*x,1.055*x**(1/2.4)-.055))
def luma(x):
    return x @ np.array([.2126,.7152,.0722],np.float32)
def read(path,*,color=False):
    """Optional desktop Pillow reader. Ignores metadata and applies no implicit rotation."""
    from PIL import Image
    with Image.open(path) as im:
        if im.width*im.height>67108864 or im.format not in {'PNG','JPEG','TIFF'}:
            raise ValueError("Use a local decoded raster up to 64 megapixels")
        if im.getexif().get(274,1)!=1:raise ValueError("Normalize orientation explicitly first")
        if im.mode in ('I;16','I;16L','I;16B','I') and not color:
            return unit(np.asarray(im,dtype=np.float32)/65535)
        if im.mode not in ('L','RGB','RGBA'):raise ValueError('Convert to RGB or L first')
        a=np.asarray(im,dtype=np.float32)/255
        if a.ndim==3:a=a[:,:,:3]
        if color and a.ndim==2:a=np.repeat(a[:,:,None],3,2)
        return linear(a) if color else a
def write(path,a,*,color=False,high=False):
    from PIL import Image
    p=Path(path)
    if p.suffix.lower()!='.png':raise ValueError("PNG required")
    x=srgb(a) if color else unit(a)
    if high and x.ndim!=2:raise ValueError('16 bit scalar only')
    arr=(x*(65535 if high else 255)).round().astype(np.uint16 if high else np.uint8)
    with p.open('xb') as stream:Image.fromarray(arr).save(stream,format='PNG',compress_level=4)
def export(folder,maps):
    geometry(maps)
    d=Path(folder)
    d.mkdir(exist_ok=False,parents=True)
    n=unit(maps['normal'])
    if n.shape!=maps['base'].shape:raise ValueError('normal layout')
    dx=n.copy()
    dx[:,:,1]=1-n[:,:,1]
    write(d/'BaseColor.png',maps['base'],color=True)
    write(d/'Normal_GL.png',n)
    write(d/'Normal_DX.png',dx)
    write(d/'Height.png',maps['height'],high=True)
    write(d/'ORM.png',np.stack([maps[k] for k in ('ao','roughness','metallic')],2))
    return d
def load(folder):
    d=Path(folder)
    orm=read(d/'ORM.png')
    return dict(base=read(d/'BaseColor.png',color=True),height=read(d/'Height.png'),
                normal=read(d/'Normal_GL.png'),ao=orm[:,:,0],roughness=orm[:,:,1],metallic=orm[:,:,2])
def geometry(maps):
    shape=unit(maps['base']).shape
    if len(shape)!=3 or shape[2]!=3 or min(shape[:2])<16:raise ValueError("RGB layout")
    for k in FIELDS[1:]:
        if unit(maps[k]).shape!=shape[:2]:raise ValueError("Scalar layout "+k)
    return shape[:2]
def rectify(image,quad,size):
    """Rectify four measured pixel centres in TL TR BR BL order. No inferred camera."""
    a=unit(image)
    q=np.asarray(quad,float)
    if q.shape!=(4,2) or not np.isfinite(q).all() or np.any(q<0) or np.any(q>np.array(a.shape[1::-1])-1):
        raise ValueError("Corners outside image")
    vec=np.roll(q,-1,0)-q
    area=vec[:,0]*np.roll(vec[:,1],-1)-vec[:,1]*np.roll(vec[:,0],-1)
    if min(area)<1:raise ValueError("Convex clockwise pixel corners required")
    if not 16<=size<=8192:raise ValueError("Invalid output size")
    A=[];b=[]
    for (x,y),(u,v) in zip(((0,0),(1,0),(1,1),(0,1)),q):
        A.extend([[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]])
        b.extend([u,v])
    H=np.r_[np.linalg.solve(A,b),1].reshape(3,3).astype(np.float32)
    y,x=np.indices((size,size),dtype=np.float32)/(size-1)
    f=lambda k:H[k,0]*x+H[k,1]*y+H[k,2]
    den=f(2)
    if den.min()<=1e-6:raise ValueError('Degenerate projective mapping')
    u=np.clip(f(0)/den,0,a.shape[1]-1)
    v=np.clip(f(1)/den,0,a.shape[0]-1)
    i=u.astype(int);j=v.astype(int)
    nx=np.minimum(i+1,a.shape[1]-1);ny=np.minimum(j+1,a.shape[0]-1)
    return mix(mix(a[j,i],a[j,nx],u-i),mix(a[ny,i],a[ny,nx],u-i),v-j)
def blur(a,s,wrap=True):
    """Separable Gaussian in Fourier space, with reflected boundaries for photographs."""
    if a.ndim!=2 or s<=0:raise ValueError('Scalar field and positive sigma required')
    p=0 if wrap else min(int(math.ceil(s*3)),min(a.shape)-1)
    b=np.pad(a,p,mode='reflect') if p else a
    h,w=b.shape
    kernel=np.exp(-2*(math.pi*s)**2*(np.fft.fftfreq(h)[:,None]**2+np.fft.rfftfreq(w)**2))
    r=np.fft.irfft2(np.fft.rfft2(b)*kernel,s=(h,w),axes=(-2,-1)).astype(np.float32)
    return r[p:p+h-2*p,p:p+w-2*p]
def delight(base, strength=.78):
    """Remove low-frequency gain only. Preserve chromatic veins. Hard shadows need a review."""
    x=unit(base);a=np.log(luma(x)+.015)
    field=blur(a,max(2,min(a.shape)*.067),False)
    gain=np.exp(np.clip((np.median(field)-field)*unit(strength),-1.1,1.1))
    return sat(x*gain[...,None])
def mix(a,b,w):
    w=np.asarray(w,np.float32)
    if a.ndim==3 and w.ndim==2:w=w[:,:,None]
    return ((1-w)*a+w*b).astype(np.float32)
def periodic(fields,blend=.085):
    """Wrap stochastic samples by replacing only edge bands with continuous interior strips.
    Keep a pre-aligned period for brick courses. Never rotate individual data channels.
    """
    if not 0<blend<.4:raise ValueError("Invalid band")
    size=next(iter(fields.values())).shape[:2]
    d={k:unit(a) for k,a in fields.items()}
    if any(a.shape[:2]!=size for a in d.values()):raise ValueError('Layout mismatch')
    for ax,n in enumerate(size):
        t=np.minimum(np.arange(n)+.5,n-.5-np.arange(n))
        t=sat((t-1.5)/max(1,blend*n))
        fade=(t*t*(3-2*t)).reshape((-1,1) if not ax else (1,-1))
        for key,a in d.items():d[key]=mix(np.roll(a,n//2,ax),a,fade)
    return d
def standard(a):
    return np.clip((a-np.mean(a))/max(.0001,np.std(a)),-3,3).astype(np.float32)
def grain(size,seed,bands=(4,15,60)):
    """Periodic random field with independent broad, meso and fine frequencies."""
    rng=np.random.default_rng(seed)
    z=np.zeros(size,np.float32)
    for f,w in zip(bands,(.56,.31,.13)):
        z+=w*standard(blur(rng.standard_normal(size,dtype=np.float32),max(.45,min(size)/f/3)))
    return sat(.5+standard(z)*.195)
def scale_metres(covered_m,repeat_m):
    if not all(math.isfinite(t) and t>0 for t in (covered_m,repeat_m)):raise ValueError("Metric size")
    return covered_m/repeat_m
def normal(height,width_m,relief_m):
    a=unit(height)
    if a.ndim!=2 or relief_m<0 or not np.isfinite(relief_m):raise ValueError('Invalid relief')
    grad=scale_metres(a.shape[1],width_m)*.5*relief_m
    dx=(np.roll(a,-1,1)-np.roll(a,1,1))*grad
    dy=(np.roll(a,-1,0)-np.roll(a,1,0))*grad
    v=np.stack([-dx,dy,np.ones_like(a)],2)
    return sat(.5+.5*v/np.sqrt((v*v).sum(2,keepdims=True)))
def finish(fields,width_m,relief_m):
    geometry(fields)
    return dict(fields,normal=normal(fields['height'],width_m,relief_m))
def photo(base,width_m,relief_m,*,rough=.7,metal=0.,correct=.78,wrap=True,
          appearance=None,depth=None):
    """Photo to a provisional dielectric PBR set. An approved IID estimate can replace the base.
    Optional depth is a registered near-white relative relief, not a distance in metres."""
    c=delight(base,correct) if correct else unit(base)
    if appearance is not None:
        c=unit(appearance['base'])
        if c.shape!=base.shape:raise ValueError("Unregistered appearance")
        rough=unit(appearance['roughness']);metal=unit(appearance['metallic'])
        if rough.shape!=c.shape[:2] or metal.shape!=rough.shape:raise ValueError('Unregistered IID')
    raw={'base':c}
    if depth is not None and np.shape(depth)!=c.shape[:2]:raise ValueError("Unregistered depth")
    for k,v in (('roughness',rough),('metallic',metal),('depth',depth)):
        if v is not None:
            if np.shape(v) not in ((),c.shape[:2]):raise ValueError("Unregistered scalar map")
            raw[k]=np.broadcast_to(unit(v),c.shape[:2]).copy()
    x=periodic(raw) if wrap else raw
    y=np.sqrt(luma(x['base']))
    a=blur(y,.84);b=blur(y,max(2,min(y.shape)/128));z=blur(y,max(4,min(y.shape)/34))
    micro=standard(y-a);meso=standard(a-b)
    broad=standard(b-z) if depth is None else standard(x['depth'])
    h=sat(.5+.032*micro+.073*meso+.119*broad)
    roughness=x['roughness'] if appearance is not None else sat(x['roughness']+.025*standard(blur(abs(y-b),1.2))-.012*meso)
    cavity=sat(1.-.32*np.maximum(0,blur(h,3)-h))
    return finish(dict(base=x['base'],roughness=roughness,metallic=x['metallic'],height=h,ao=cavity),width_m,relief_m)
def layer(base,overlay,mask,width_m,relief_m):
    size=geometry(base)
    if geometry(overlay)!=size or unit(mask).shape!=size:raise ValueError('Registered mask required')
    return finish({k:mix(base[k],overlay[k],mask) for k in FIELDS},width_m,relief_m)
def remix(src,width_m,relief_m,seed,*,multiple=2):
    """Reorganize registered patches with one shared map, expanding the physical repeat.
    Preserve the texel pitch. Do not use on directional joins or identifiable lettering.
    """
    h,w=geometry(src)
    if multiple not in (1,2,3) or h!=w or multiple*h>4096:raise ValueError("Patch budget or aspect")
    size=h*multiple
    y,x=np.indices((size,size),dtype=np.int32)
    rng=np.random.default_rng(seed)
    jitter=grain((size,size),seed+1)
    field=grain((size,size),seed+2)
    d={}
    for i,mask in enumerate((jitter,field)):
        oy,ox=rng.integers(0,h,size=2)
        t=sat((mask-.41)/.18);t=t*t*(3-2*t)
        for k in FIELDS:
            a=src[k]
            d[k]=mix(d.get(k,a[y%h,x%w]),a[(y+oy)%h,(x+ox)%w],t)
    return finish(d,width_m*multiple,relief_m)
def weather(clean,wear_fn,*,up,wet,sheltered,edge,contact,seed,width_m,relief_m,amount=.28,iron=False,kind='moss'):
    """Keep clean material. Object masks must be supplied in the same layout."""
    shape=geometry(clean)
    if kind=='rust' and not iron:raise ValueError("Rust requires a declared iron substrate")
    if any(np.shape(x)!=shape for x in (up,wet,sheltered,edge,contact)):raise ValueError("Object masks missing")
    col={'moss':(.06,.084,.027),'dust':(.41,.33,.215),'rust':(.24,.063,.023),'rub':(.36,.33,.31),'streak':(.06,.053,.044)}[kind]
    f=grain(shape,seed)
    mask=unit(amount)*wear_fn(kind,up=up,wet=wet,sheltered=sheltered,edge=edge,contact=contact,noise=f)
    a={k:clean[k] for k in FIELDS}
    a.update(base=sat((.5+f[...,None])*np.array(col)),roughness=sat(f*.14+(.18 if kind=='rub' else .7)),
             metallic=clean['metallic'] if kind=='rub' else np.zeros_like(f),height=sat(clean['height']+(.12 if kind=='moss' else -.02)*f))
    return layer(clean,a,mask,width_m,relief_m),mask

