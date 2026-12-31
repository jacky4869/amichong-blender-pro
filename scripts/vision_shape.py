# SPDX-License-Identifier: GPL-3.0-or-later
"""17–22. Matched camera and pixel grid required. Silhouettes must use clean object masks."""
import numpy as np
from vision_photo import cv,rgb,M,gray8,camera

def binary(mask):
    x=M.unit(mask)
    if x.ndim!=2 or min(x.shape)<8 or not (x>.5).any():raise ValueError('Nonempty object mask')
    return (x>.5).astype(np.uint8)

def outline(mask):
    """17. Preserve separate components, openings and nested contours."""
    x=binary(mask)
    paths,h=cv.findContours(x,cv.RETR_TREE,cv.CHAIN_APPROX_SIMPLE)
    return paths,h.reshape(-1,4),cv.drawContours(np.zeros_like(x),paths,-1,1,1)

def lines(a,minimum=35):
    """18. Finite vanishing point candidates supported by at least three long segments."""
    y=gray8(a);edges=cv.Canny(y,40,120)
    v=cv.HoughLinesP(edges,1,np.pi/360,threshold=max(15,minimum//2),minLineLength=minimum,maxLineGap=5)
    if v is None:return [],[]
    data=v.reshape(-1,4).astype(float)
    data=data[np.argsort(-np.linalg.norm(data[:,:2]-data[:,2:],axis=1))[:64]]
    coeff=np.cross(np.c_[data[:,:2],np.ones(len(data))],np.c_[data[:,2:],np.ones(len(data))])
    coeff/=np.linalg.norm(coeff[:,:2],axis=1)[:,None]
    keep=[]
    for i,row in enumerate(coeff):
        for other in coeff[i+1:]:
            point=np.cross(row,other)
            if abs(point[2])<.075:continue
            point/=point[2]
            support=int((abs(coeff @ point)<max(3.,min(y.shape)*.008)).sum())
            if support>=3:keep.append((support,point[:2].tolist()))
    result=[]
    for support,pt in sorted(keep,reverse=True):
        if all(np.linalg.norm(np.subtract(t['px'],pt))>minimum for t in result):
            result.append(dict(px=pt,support=support))
        if len(result)==3:break
    return data.tolist(),result

def ellipses(mask):
    """19. Fit complete approximately elliptical contours only."""
    contours,_,_=outline(mask);found=[]
    for path in contours:
        if len(path)<6:continue
        (x,y),(a,b),turn=cv.fitEllipse(path)
        if min(a,b)<6:continue
        ratio=cv.contourArea(path)/(.25*np.pi*a*b)
        if abs(1-ratio)<.08 and cv.isContourConvex(cv.approxPolyDP(path,.025*min(a,b),True)):
            found.append(dict(center=[x,y],diameters=[a,b],angle=turn,circle=abs(a-b)/max(a,b)<.06))
    return found

def pose(xyz,uv,K,*,tol_px=2.):
    """20. OpenCV world-to-camera rotation and translation. Use undistorted pixel landmarks."""
    x,y=np.ascontiguousarray(xyz,np.float64),np.ascontiguousarray(uv,np.float64)
    k=camera(K)
    if (x.ndim!=2 or x.shape[1]!=3 or len(x)<6 or y.shape!=(len(x),2)
            or not np.isfinite(x).all() or not np.isfinite(y).all() or np.linalg.matrix_rank(x-x.mean(0))!=3):
        raise ValueError('Six or more noncoplanar points required')
    ok,r,t,indices=cv.solvePnPRansac(x,y,k,None,reprojectionError=tol_px,iterationsCount=200)
    if not ok or indices is None or len(indices)<max(6,int(.75*len(x))):raise ValueError('Pose rejected')
    pred=cv.projectPoints(x,r,t,k,None)[0].reshape(-1,2)
    R=cv.Rodrigues(r)[0];res=np.linalg.norm(y-pred,axis=1)
    if ((x @ R.T+t.ravel())[:,2]<=0).any() or not np.isfinite(res).all() or res.max()>tol_px:
        raise ValueError('Verify landmarks')
    return dict(R=R.tolist(),t=t.ravel().tolist(),max_px=float(res.max()),inliers=len(indices))

def overlay(reference,candidate):
    """21. Green match, orange missing, blue excess."""
    a=binary(reference);b=binary(candidate)
    if a.shape!=b.shape:raise ValueError('Different cameras or grids')
    image=np.array([[1.,1.,1.],[1.,.35,.08],[.08,.5,.92],[.22,.58,.42]],np.float32)[a+2*b]
    return image,float(np.sum(a&b)/np.sum(a|b))

def deviation(reference,candidate):
    """22. Signed distances in pixels, measured to the other silhouette."""
    a=binary(reference);b=binary(candidate)
    if a.shape!=b.shape:raise ValueError('Different grids')
    dist=lambda v:cv.distanceTransform(1-v,cv.DIST_L2,cv.DIST_MASK_PRECISE)
    field=b*dist(a)-a*dist(b)
    return field,dict(missing_px=int(np.sum(a>b)),excess_px=int(np.sum(b>a)),peak_px=float(np.max(abs(field))))

