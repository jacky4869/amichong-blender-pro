# SPDX-License-Identifier: GPL-3.0-or-later
"""09–16. Distinguish similarity inside a sample from contrast when that sample tiles."""
import numpy as np
from vision_photo import cv,M,rgb,region

def matches(y,patch,*,limit=14,threshold=.84):
    """09. Multiple high-variance anchors and spatial suppression in one untiled sample."""
    a=M.unit(y)
    if a.ndim!=2 or not 6<=patch<=min(a.shape)//3 or not 0<threshold<=1 or not 1<=limit<=128:
        raise ValueError('Match geometry')
    a=np.ascontiguousarray(a);p=int(patch);h,w=a.shape
    # Squared integral images keep anchor selection independent of the number of tiles.
    integral,squared=cv.integral2(a,sdepth=cv.CV_64F,sqdepth=cv.CV_64F)
    sums=lambda b:(b[p:,p:]-b[:-p,p:]-b[p:,:-p]+b[:-p,:-p])/(p*p)
    energy=sums(squared)-sums(integral)**2
    pairs=[];heat=np.zeros_like(a)
    for _ in range(limit):
        j,i=np.unravel_index(energy.argmax(),energy.shape)
        j=int(j);i=int(i)
        if energy[j,i]<.0001:break
        energy[max(0,j-p):j+p+1,max(0,i-p):i+p+1]=-1
        t=a[j:j+p,i:i+p]
        sim=cv.matchTemplate(a,t,cv.TM_CCOEFF_NORMED)
        sim[max(0,j-p+1):j+p,max(0,i-p+1):i+p]=-1
        for _ in range(3):
            _,v,_,(u,r)=cv.minMaxLoc(sim)
            if v<threshold:break
            if not any(abs(i-d['to'][0])+abs(j-d['to'][1])<p//2 and
                       abs(u-d['at'][0])+abs(r-d['at'][1])<p//2 for d in pairs):
                pairs.append(dict(at=[i,j],to=[u,r],size=p,ncc=round(float(v),6)))
                for x,z in [(i,j),(u,r)]:np.maximum(heat[z:z+p,x:x+p],v,out=heat[z:z+p,x:x+p])
            sim[max(0,r-p):r+p+1,max(0,u-p):u+p+1]=-1
    return pairs,heat

def repetition(a,*,patches=(12,24,48),side=384,threshold=.84):
    """10. Coordinates in the returned analysis grid, not the original image."""
    y=M.luma(rgb(a));h,w=y.shape
    if not 48<=side<=1024:raise ValueError('Analysis size')
    k=min(1.,side/max(h,w))
    v=cv.resize(y,(round(w*k),round(h*k)),interpolation=cv.INTER_AREA)
    heat=np.zeros_like(v);rows=[]
    for p in patches:
        pairs,m=matches(v,p,threshold=threshold)
        rows.append(dict(pixels=p,pairs=pairs));heat=np.maximum(heat,m)
    if not rows:raise ValueError('At least one scale required')
    broad=M.blur(v,min(v.shape)/16)
    strength=abs(broad-np.median(broad))
    peaks=(strength>=cv.dilate(strength,np.ones((9,9),np.uint8))) & (strength>.012)
    n,_,_,centres=cv.connectedComponentsWithStats(peaks.astype('uint8'))
    return dict(grid=list(v.shape),scales=rows,macro_p95=float(np.percentile(strength,95)),
                spots=np.rint(centres[1:n]).astype(int).tolist()),heat,strength

def seam(a,b,*,axis=0):
    """11. Minimum-cost connected cut across two aligned overlap strips."""
    a=rgb(a);b=rgb(b)
    if a.shape!=b.shape or axis not in (0,1):raise ValueError('Overlap')
    cost=np.mean(abs(a-b),axis=2)
    if axis:cost=cost.T
    h,w=cost.shape;prev=cost[0].copy();back=np.zeros((h,w),np.int8)
    for y in range(1,h):
        row=np.pad(prev,1,constant_values=np.inf)
        options=np.stack([row[:-2],row[1:-1],row[2:]])
        back[y]=options.argmin(0).astype(np.int8)-1
        prev=cost[y]+options.min(0)
    path=np.zeros(h,dtype=int);path[-1]=prev.argmin()
    for j in range(h-1,0,-1):path[j-1]=path[j]+back[j,path[j]]
    mask=(np.arange(w)[None,:]>=path[:,None]).astype('float32')
    return mask.T if axis else mask,path,float(prev.min()/h)

def multiband(a,b,mask,*,levels=4):
    """12. Laplacian blend with wrap padding. Same masks for registered scalar maps."""
    a=M.unit(a);b=M.unit(b);z=region(mask,a.shape[:2])
    if a.shape!=b.shape or a.ndim not in (2,3) or not 1<=levels<=6 or min(a.shape[:2])<2**levels:
        raise ValueError('Pyramid layout')
    def smooth(t,s):
        r=int(3*s)
        v=cv.copyMakeBorder(t,r,r,r,r,cv.BORDER_WRAP)
        return cv.GaussianBlur(v,(2*r+1,2*r+1),s)[r:-r,r:-r]
    out=np.zeros_like(a)
    for i in range(levels):
        s=2**i;u,v=smooth(a,s),smooth(b,s)
        z=smooth(z,s)
        out+=M.mix(a-u,b-v,z)
        a,b=u,v
    return M.sat(out+M.mix(a,b,z))

def regularity(a):
    """13. Non-DC spectral concentration, directional energy and mirror similarity. Advisory."""
    y=M.luma(rgb(a));v=y-y.mean()
    sp=np.square(abs(np.fft.rfft2(v)))
    sp[0,0]=0
    x=cv.Sobel(y,cv.CV_32F,1,0);z=cv.Sobel(y,cv.CV_32F,0,1)
    energy=float(np.sum(x*x+z*z))
    return dict(peak=float(sp.max()/max(1e-9,sp.sum())),
                directional=float(np.hypot(np.sum(x*x-z*z),2*np.sum(x*z))/max(energy,1.e-9)),
                mirror=float((v*v[:,::-1]).sum()/max(1e-9,float((v*v).sum()))))

def sharpening(a):
    """14. High-frequency residual relative to total variation, with the affected pixels."""
    y=M.luma(rgb(a));x=np.abs(y-cv.GaussianBlur(y,(5,5),1.1))
    return float(x.std()/max(.005,float(y.std()))),x

def compare(reference,a):
    """15. Compare linear colour and log-scale texture energy, not an AI detector."""
    def descriptor(t):
        y=M.luma(rgb(t))
        return np.array([float((y-cv.GaussianBlur(y,(0,0),s)).std()) for s in (.8,2.5,7.,18.)])
    if rgb(a).shape!=rgb(reference).shape:raise ValueError('Match scale and shape')
    x,y=descriptor(reference),descriptor(a)
    return dict(colour_delta=np.abs(reference.mean((0,1),dtype=np.float64)-a.mean((0,1),dtype=np.float64)).tolist(),
                frequency_ratio=((y+.0001)/(x+.0001)).tolist(),rms=float(np.sqrt(np.mean((x-y)**2))))

def repair_mask(proposal,allowed,protected,*,grow=2,feather=2):
    """16. Return a bounded mask only. No inference is started."""
    x=M.unit(proposal)
    if x.ndim!=2 or not 0<=grow<=64 or not 0<=feather<=64:raise ValueError('Mask geometry')
    z=region(allowed,x.shape)*(region(protected,x.shape)==0)
    m=cv.dilate(x*(z>0),cv.getStructuringElement(cv.MORPH_ELLIPSE,(grow*2+1,)*2))
    if feather:m=cv.GaussianBlur(m,(0,0),feather)
    return M.sat(m*z)

def attenuate(fields,width_m,relief_m,*,amount=.55,radius=.06):
    """Optional local control of visible broad veins on unmarked natural stone.
    Preserve the pixel coordinates, fine residual, material data and mean colour as far as gamut allows.
    """
    M.geometry(fields)
    if not 0<=amount<=1 or not .012<=radius<=.2:raise ValueError('Strength')
    colour=fields['base']
    if not amount:return M.finish(dict(fields),width_m,relief_m)
    s=min(colour.shape[:2])*radius
    def wrapped(image,sigma):
        r=int(np.ceil(3*sigma))
        a=cv.copyMakeBorder(image,r,r,r,r,cv.BORDER_WRAP)
        return cv.GaussianBlur(a,(2*r+1,)*2,sigma)[r:-r,r:-r]
    low=wrapped(colour,s)
    # A bounded low-frequency correction leaves sharp crystals in the same location.
    delta=low.mean((0,1),dtype=np.float64).astype('float32')-low
    target=M.sat(colour+amount*delta)
    return M.finish(dict(fields,base=target),width_m,relief_m)

