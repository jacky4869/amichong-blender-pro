# SPDX-License-Identifier: GPL-3.0-or-later
"""01–08. Local arrays only. Linear RGB float32 in [0,1], pixel centres, explicit masks."""
import numpy as np
import material_build as M
from vision_runtime import library
cv=library()

def rgb(a):
    a=M.unit(a)
    if a.ndim!=3 or a.shape[-1]!=3 or min(a.shape[:2])<8:raise ValueError('RGB required')
    return np.ascontiguousarray(a)

def region(mask,shape):
    z=M.unit(mask)
    if z.shape!=shape:raise ValueError('Mask dimensions')
    return z

def gray8(a):
    return (M.srgb(M.luma(rgb(a)))*255).round().astype('uint8')

def camera(K):
    k=np.asarray(K,np.float64)
    if k.shape!=(3,3) or not np.isfinite(k).all() or min(k[0,0],k[1,1])<=0 or not np.allclose(k[2],[0,0,1]):
        raise ValueError('Camera matrix required')
    return k

def undistort(a,K,coeffs):
    """01. Requires measured intrinsics. Supply the same calibration size as the source."""
    a=rgb(a);k=camera(K);d=np.asarray(coeffs,np.float64).ravel()
    if d.size not in (4,5,8,12,14) or not np.isfinite(d).all():raise ValueError('Lens calibration')
    return M.sat(cv.undistort(a,k,d))

def rectify(a,size,*,corners=None,minimum=.15):
    """02. Automatic large planar quadrilateral or manually verified TL,TR,BR,BL."""
    a=rgb(a);h,w=a.shape[:2]
    if not 0<minimum<1 or not 16<=size<=8192:raise ValueError("Size or minimum")
    if corners is None:
        edge=cv.Canny(cv.GaussianBlur(gray8(a),(5,5),1),35,110)
        found=cv.findContours(edge,cv.RETR_LIST,cv.CHAIN_APPROX_SIMPLE)[0]
        for c in sorted(found,key=cv.contourArea,reverse=True):
            v=cv.approxPolyDP(c,.023*cv.arcLength(c,True),True)
            if len(v)==4 and cv.isContourConvex(v) and cv.contourArea(v)>minimum*h*w:
                q=v.reshape(-1,2).astype('float32')
                t=q-q.mean(0);q=q[np.argsort(np.arctan2(t[:,1],t[:,0]))]
                corners=np.roll(q,-q.sum(1).argmin(),axis=0)
                break
        if corners is None:raise ValueError('No reliable plane. Supply verified corners')
    q=np.asarray(corners,np.float32)
    if (q.shape!=(4,2) or not np.isfinite(q).all() or q.min()<0 or np.any(q>[w-1,h-1])
        or not cv.isContourConvex(q) or cv.contourArea(q,oriented=True)<4):
        raise ValueError('Ordered convex corners required')
    H=cv.getPerspectiveTransform(q,np.array([[0,0],[size-1,0],[size-1,size-1],[0,size-1]],np.float32))
    return M.sat(cv.warpPerspective(a,H,(size,size))),q,H

def white_balance(a,neutral):
    """03. No automatic grey-world assumption for coloured materials."""
    a=rgb(a);active=region(neutral,a.shape[:2])>.5
    samples=a[active & (a.max(2)<.99) & (a.min(2)>.005)]
    if len(samples)<16:raise ValueError('Insufficient neutral area')
    med=np.median(samples,axis=0)
    gain=np.clip(med.mean()/med,.5,2.)
    return M.sat(a*gain),gain

def lighting(a,*,periodic=False):
    """04. Estimate broad variation. Mineral colour is a confounder."""
    y=M.luma(rgb(a))
    field=M.blur(y,max(2,min(y.shape)/9),wrap=periodic)
    return field,float(np.ptp(field)/max(.025,float(y.mean())))

def highlights(a,*,white=.94,rise=.12):
    """05. Mark saturated or near-neutral bright peaks for review, not deletion."""
    x=rgb(a);y=M.luma(x)
    avg=cv.GaussianBlur(y,(0,0),3)
    return ((x.max(2)>=.997)|((y>=white)&(y-avg>rise)&(np.ptp(x,axis=2)<.15))).astype('float32')

def denoise(a,strength=.025):
    """06. Bilateral filtering, radiometric threshold in linear RGB."""
    if not .001<=strength<=.25:raise ValueError('Strength')
    return M.sat(cv.bilateralFilter(rgb(a),5,strength,1.8))

def align(reference,moving,*,tolerance=2.,min_inliers=12):
    """07. Align overlapping photographs of one plane. Return valid area and residuals."""
    ref=gray8(reference);other=gray8(moving)
    detector=cv.ORB_create(nfeatures=3000,edgeThreshold=12,fastThreshold=8)
    r,b=detector.detectAndCompute(ref,None);m,c=detector.detectAndCompute(other,None)
    if b is None or c is None or min(len(r),len(m))<min_inliers:raise ValueError('Insufficient texture')
    matches=[u[0] for u in cv.BFMatcher(cv.NORM_HAMMING).knnMatch(c,b,k=2) if len(u)==2 and u[0].distance<.74*u[1].distance]
    if len(matches)<max(4,min_inliers):raise ValueError('Insufficient matches')
    src=np.float32([m[t.queryIdx].pt for t in matches])
    dst=np.float32([r[t.trainIdx].pt for t in matches])
    H,good=cv.findHomography(src,dst,cv.RANSAC,tolerance)
    if H is None or good.sum()<min_inliers or good.mean()<.55:raise ValueError('Unreliable alignment')
    # A full homography can distort corners when a translation explains the observed pairs.
    if ref.shape==other.shape:
        shift,response=cv.phaseCorrelate(other.astype('float32'),ref.astype('float32'))
        residual=np.linalg.norm(src+np.array(shift)-dst,axis=1)[good.ravel()>0]
        if response>.4 and np.percentile(residual,80)<tolerance:
            H=np.eye(3);H[:2,2]=shift
    fit=cv.perspectiveTransform(src[:,None,:],H).reshape(-1,2)
    err=np.linalg.norm(fit-dst,axis=1)[good.ravel()>0]
    size=ref.shape[::-1]
    valid=cv.warpPerspective(np.ones_like(other),H,size,flags=cv.INTER_NEAREST)>0
    if valid.mean()<.45 or np.median(err)>tolerance:raise ValueError('Insufficient valid area')
    return M.sat(cv.warpPerspective(rgb(moving),H,size)),valid,H,dict(inliers=int(len(err)),median_px=float(np.median(err)))

def repair(a,mask,*,radius=3):
    """08. Small approved defects only. Float single-channel NS avoids RGB quantization."""
    a=rgb(a);z=region(mask,a.shape[:2])
    if not 1<=radius<=12 or np.mean(z>0)>.08:raise ValueError('Small defects only')
    if not z.any():return a.copy()
    b=np.stack([cv.inpaint(np.ascontiguousarray(t),(z>0).astype('uint8'),radius,cv.INPAINT_NS)
                for t in a.transpose(2,0,1)],axis=2)
    return np.where(z[...,None]>0,M.sat(M.mix(a,b,z)),a)

