# SPDX-License-Identifier: GPL-3.0-or-later
"""23–30. Measurements on known correspondences. Evidence is not artistic approval."""
import numpy as np
from vision_photo import cv,M,gray8,rgb,region

def registration(fields,*,tol_px=.75,min_response=.25):
    """23. Phase shift of like features. Require two scalar maps with shared edge structure."""
    if len(fields)<2:raise ValueError('Need corresponding features')
    results={};base=None
    for name,v in fields.items():
        a=M.unit(v)
        if a.ndim!=2 or min(a.shape)<16:raise ValueError('Scalar fields')
        g=cv.magnitude(cv.Sobel(a,cv.CV_32F,1,0),cv.Sobel(a,cv.CV_32F,0,1))
        if base is None:base=g;continue
        if g.shape!=base.shape:raise ValueError('Size mismatch')
        if min(g.std(),base.std())<1e-5:
            results[name]=dict(state='UNVERIFIED');continue
        shift,response=cv.phaseCorrelate(base,g)
        state='UNVERIFIED' if not np.isfinite([*shift,response]).all() or response<min_response else (
            'REVIEW' if np.linalg.norm(shift)>tol_px else 'PASS')
        results[name]=dict(state=state,shift_px=list(shift),response=response) if np.isfinite(response) and np.isfinite(shift).all() else dict(state=state)
    return results

def normal_height(norm,height,width_m,relief_m,*,dx=False):
    """24. Spatial field and angular discrepancy, with explicit green-axis convention."""
    n=rgb(norm).copy();h=M.unit(height)
    if h.shape!=n.shape[:2] or relief_m<=0:raise ValueError('Layout or scale')
    if dx:n[:,:,1]=1.-n[:,:,1]
    v=2*n-1;u=2*M.normal(h,width_m,relief_m)-1
    length=np.linalg.norm(v,axis=2)
    angle=np.rad2deg(np.arccos(np.clip((v*u).sum(2)/np.maximum(length,1.e-8),-1,1)))
    p=float(np.percentile(angle,99))
    return angle,dict(p99_deg=p,state='REVIEW' if p>2 or np.max(abs(length-1))>.025 else 'PASS')

def boundary(a,expected,*,allow=None):
    """25. Excess edge energy along explicitly marked joins versus their neighbourhood."""
    y=M.luma(rgb(a));hit=region(expected,y.shape)>.5
    valid=np.ones_like(hit) if allow is None else region(allow,y.shape)==0
    hit&=valid
    near=cv.dilate(hit.astype('uint8'),np.ones((15,15),np.uint8)).astype(bool)
    zone=near&valid&~cv.dilate(hit.astype('uint8'),np.ones((5,5),np.uint8)).astype(bool)
    if min(hit.sum(),zone.sum())<8:return None,dict(state='UNVERIFIED')
    e=cv.magnitude(cv.Sobel(y,cv.CV_32F,1,0),cv.Sobel(y,cv.CV_32F,0,1))
    ratio=float(np.percentile(e[hit],90)/max(.03,np.percentile(e[zone],90)))
    return e*hit,dict(state='REVIEW' if ratio>1.8 else 'PASS',ratio=ratio)

def difference(a,b):
    """26. Return maximum absolute RGB change per pixel and an RGB heatmap."""
    a=rgb(a);b=rgb(b)
    if a.shape!=b.shape:raise ValueError('Grid mismatch')
    d=cv.absdiff(a,b).max(2)
    img=cv.applyColorMap(np.rint(255*np.sqrt(d)).astype('uint8'),cv.COLORMAP_INFERNO)
    return d,cv.cvtColor(img,cv.COLOR_BGR2RGB)

def detail_loss(a,b,*,radius=7):
    """27. Flag a loss in local high-frequency energy. Use same view, lighting and sampling."""
    a=rgb(a);b=rgb(b)
    if a.shape!=b.shape or not 1<=radius<=64:raise ValueError('Shape or radius')
    def energy(x):
        y=M.luma(x);fine=abs(y-cv.GaussianBlur(y,(5,5),1.))
        return cv.blur(fine,(2*radius+1,)*2)
    x,y=energy(a),energy(b)
    valid=x>.004
    loss=M.sat(1-y/np.maximum(.0001,x))*valid
    return loss,dict(valid=int(valid.sum()),fraction=float((loss[valid]>.35).mean()) if valid.any() else None)

def outside(a,b,allowed,*,tol=0.):
    """28. Exact by default. Every authorized channel uses the same spatial mask."""
    x=M.unit(a);y=M.unit(b)
    if x.shape!=y.shape or x.ndim not in (2,3) or not 0<=tol<1:raise ValueError('Shape or tolerance')
    keep=region(allowed,x.shape[:2])==0
    if not keep.any():return dict(state='UNVERIFIED')
    delta=abs(x-y)
    if delta.ndim==3:delta=delta.max(2)
    hits=int(np.sum(delta[keep]>tol))
    return dict(state='FAIL' if hits else 'PASS',count=hits,maximum=float(delta[keep].max()))

def _track(a,b,pts):
    opts=dict(winSize=(15,15),maxLevel=3,criteria=(cv.TERM_CRITERIA_EPS|cv.TERM_CRITERIA_COUNT,25,.01))
    r,ok,_=cv.calcOpticalFlowPyrLK(a,b,pts,None,**opts)
    back,status,_=cv.calcOpticalFlowPyrLK(b,a,r,None,**opts)
    pts,r,back=[v.reshape(-1,1,2) for v in (pts,r,back)]
    mask=((ok.ravel()>0)&(status.ravel()>0)&(np.linalg.norm(back-pts,axis=2).ravel()<.8)
          &(r[:,0,0]>=0)&(r[:,0,0]<a.shape[1])&(r[:,0,1]>=0)&(r[:,0,1]<a.shape[0]))
    return r[mask],pts[mask]

def flow(frames,support,*,tolerance=1.25):
    """29. Fixed camera and declared contact interval. Report drift, jumps and track loss."""
    if len(frames)<2:raise ValueError('At least two frames')
    a=gray8(frames[0]);zone=(region(support,a.shape)>.5).astype('uint8')
    pts=cv.goodFeaturesToTrack(a,maxCorners=100,qualityLevel=.02,minDistance=4,mask=zone,blockSize=5)
    if pts is None or len(pts)<4:return dict(state='UNVERIFIED',reason='texture')
    track=[];pos=np.zeros(2);distances=[]
    for f in frames[1:]:
        b=gray8(f)
        if b.shape!=a.shape:raise ValueError('Frame geometry')
        pts,old=_track(a,b,pts)
        if len(pts)<4:return dict(state='UNVERIFIED',reason='lost')
        delta=np.median((pts-old)[:,0,:],axis=0);pos+=delta
        track.append(delta.tolist());distances.append(float(np.linalg.norm(pos)));a=b
    accel=np.linalg.norm(np.diff(track,axis=0),axis=1)
    peak=float(accel.max()) if len(accel) else 0.
    return dict(state='REVIEW' if max(distances)>tolerance or peak>tolerance else 'PASS',
                peak_drift_px=max(distances),peak_step_delta_px=peak,steps=track,remaining=len(pts))

def loop(frames,roi,*,duplicate_endpoint=True,tol=.02):
    """30. Compare seam and adjacent steps. Endpoint duplicates are explicitly declared."""
    if len(frames)<4:raise ValueError('Need boundary neighbours')
    a,b,y,z=(rgb(frames[i]) for i in (0,1,-2,-1))
    if len({v.shape for v in (a,b,y,z)})!=1:raise ValueError('Grid mismatch')
    m=region(roi,a.shape[:2])>.5
    if m.sum()<16:raise ValueError('Empty loop mask')
    mae=lambda val:float(np.mean(np.abs(val[m])))
    diff=mae(z-a);local=(mae(b-a)+mae(z-y))/2
    tangent=mae((b-a)-(z-y))
    error=diff if duplicate_endpoint else abs(diff-local)
    return dict(state='REVIEW' if error>tol or tangent>max(2*tol,1.8*local) else 'PASS',
                seam=diff,neighbor=local,step_change=tangent,duplicate=duplicate_endpoint)

