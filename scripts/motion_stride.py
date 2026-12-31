# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline biped planning. SI units, +Z up. Front, left and up are explicit.
No scene access. Each profile row is frame, steps/min, single step m, stance
fraction, lean deg and clearance m. A full cycle contains two steps.
"""
import math
import numpy as np


def array(x, shape=None):
    a = np.asarray(x, dtype=float)
    if (shape is not None and a.shape != shape) or not np.isfinite(a).all():
        raise ValueError("Check dimensions and finite inputs")
    return a


def unit(v):
    n = np.linalg.norm(v)
    if not np.isfinite(n) or n < 1e-8:
        raise ValueError("Degenerate direction")
    return v/n


def ease(x):
    t = np.clip(x, 0., 1.)
    return t*t*t*(10+t*(6*t-15))


def _profile(keys, times):
    f = keys[:, 0]
    i = np.clip(np.searchsorted(f, times)-1, 0, len(f)-2)
    w = ease((times-f[i])/(f[i+1]-f[i]))
    return keys[i, 1:] + w[:, None]*(keys[i+1, 1:]-keys[i, 1:])


def sole(ankle, pitch, shoe):
    """Project heel, ball and tip in a sagittal plane. Positive pitch lifts toes."""
    h, b, t, z = array(shoe, (4,))
    if not 0 < b < t or min(h,z) <= 0:
        raise ValueError("Measure heel, ball, toe and ankle height")
    c, s = math.cos(pitch), math.sin(pitch)
    return array(ankle,(2,)) + np.array([[c*x+s*z, s*x-c*z] for x in (-h,b,t)])


def _roll(progress, shoe, amount):
    heel, ball, toe, high = shoe
    angle = math.radians(amount*(10*(1-ease(progress/.21))-22*ease((progress-.68)/.32)))
    pivot = -heel if angle > 0 else toe
    c, s = math.cos(angle), math.sin(angle)
    return np.array([pivot*(1-c)-high*s, high*c-pivot*s, angle])


def stride(keys, fps, *, forward=(0,-1,0), shoe=(.06,.12,.20,.09),
           upper_lead=.085, arm_lag=.035, phase=0., mode="root"):
    """C2 parameter envelopes with a continuous shared step clock and exact planted pivots."""
    k = array(keys)
    if (k.ndim != 2 or len(k)<2 or k.shape[1]!=6 or (np.diff(k[:,0])<=0).any()
            or (k[:,0]!=k[:,0].astype(int)).any() or mode not in ('root','in_place')):
        raise ValueError("Use increasing integral profile frames and an explicit travel mode")
    array([fps,upper_lead,arm_lag,phase])
    if (not 1<=fps<=480 or np.min(k[:,1])<20 or np.max(k[:,1])>min(360,30*fps)
            or np.min(k[:,2])<0 or np.min(k[:,5])<0 or np.min(k[:,3])<.2
            or np.max(k[:,3])>.8 or np.max(np.abs(k[:,4]))>=80):
        raise ValueError("Invalid cadence, stance, step, clearance, lean or rate")
    front = unit(array(forward,(3,)))
    if abs(front[2])>1e-8:
        raise ValueError("Level travel only")
    sole([0.,0.],0.,shoe)
    first,last = map(int,k[[0,-1],0])
    pad = math.ceil(2*120*fps/min(k[:,1]))+3
    times = np.arange(first-pad,last+pad+1)
    gait = _profile(k,times)
    def accumulate(v):
        x = np.r_[0., np.cumsum((v[:-1]+v[1:])/(2*fps))]
        return x-x[pad]
    clock = phase + accumulate(gait[:,0]/120)
    travel = accumulate(gait[:,0]*gait[:,1]/60)
    take = slice(pad,-pad)
    cycles = clock[take]
    distance = travel[take]
    track = distance[:,None]*front
    active = gait[take]
    shoulders = _profile(k,times[take]+upper_lead*fps)
    shift = np.zeros_like(track) if mode=='root' else track
    out = dict(frames=times[take].tolist(),fps=fps,mode=mode,forward=front,
               phase=cycles,root=track-shift,carrier=shift,lean=shoulders[:,3],
               speed=active[:,0]*active[:,1]/60,legs={},shoe=tuple(shoe))
    upper = (shoulders[:,0]/130)*np.minimum(1.,shoulders[:,1]/.40)
    out['swing'] = upper*np.cos(math.tau*np.interp(times[take]-arm_lag*fps,times,clock))
    out['yaw'] = np.cos(math.tau*cycles)*np.minimum(1.,active[:,1]/.35)
    for side,offset in [('L',0.),('R',.5)]:
        def at(col,p):
            return np.interp(p,clock,col)
        def step(p):
            support = at(gait[:,2],p)
            motion = min(1.,at(gait[:,1],p)/.32)
            return support, at(travel,p+support/2), motion
        poses,marks,points = [],[],[]
        for i,c in enumerate(cycles):
            start = math.floor(c+offset+1e-9)-offset
            u = max(c-start,0.)
            d,footprint,motion = step(start)
            if u <= d+1e-10:
                pose = _roll(u/d,shoe,motion)
                pose[0] += footprint
            else:
                _,nextprint,strength = step(start+1)
                z = (u-d)/(1-d)
                a = _roll(1.,shoe,motion)
                b = _roll(0.,shoe,strength)
                a[0] += footprint
                b[0] += nextprint
                pose = a+(b-a)*ease(z)
                # A straight chord between rotated ankle poses can cut through the
                # floor on the last swing. Recompute the shell bound at this angle.
                lift=max(active[i,4]*min(1.,active[i,1]/.32),
                         .35*at(gait[:,4],start)*motion, .35*at(gait[:,4],start+1)*strength)
                floor=-sole([0.,0.],pose[2],shoe)[:,1].min()
                pose[1]=max(pose[1],floor)+16*z*z*(1-z)**2*lift
            contacts = sole(pose[:2],pose[2],shoe)
            poses.append([pose[0]-(shift[i]@front),pose[1],pose[2]])
            points.append(contacts)
            marks.append([bool(x<1e-6) for x in contacts[:,1]])
        out['legs'][side]=dict(ankle=array(poses),contacts=np.array(marks),sole=array(points))
    return out


def bend(a,b,target,normal,l1,l2):
    """Joint solution with a projected pole direction, preserving both link lengths."""
    a,b,target,normal=(array(x,(3,)) for x in (a,b,target,normal))
    array([l1,l2])
    length = np.linalg.norm(target-a)
    if min(l1,l2)<=0 or length>l1+l2+1e-7 or length<=abs(l1-l2)+1e-7:
        raise ValueError("Unreachable chain")
    axis = unit(target-a)
    pole = normal-axis*(normal@axis)
    if np.linalg.norm(pole)<1e-7:
        pole = (b-a)-axis*((b-a)@axis)
    reach = (length**2+l1*l1-l2*l2)/(2*length)
    return a+reach*axis+math.sqrt(max(0.,l1*l1-reach*reach))*unit(pole)


def fit_height(hips, ankles, lengths, *, bend_deg=12., budget=.15, passes=12, cycle=False):
    """One bounded vertical correction per frame. Respect both legs and smooth in time."""
    hips = array(hips)
    if hips.ndim!=3 or hips.shape[1:]!=(2,3) or len(hips)<2:
        raise ValueError("Need two hip sockets and two ankle targets per frame")
    delta=hips-array(ankles,hips.shape)
    a,b=array(lengths,(2,2)).T
    array([bend_deg,budget])
    if np.min([a,b])<=0 or not 0<bend_deg<110 or budget<0 or not 0<=passes<=200:
        raise ValueError("Invalid leg lengths, correction limits or smoothing")
    reach2=a*a+b*b+2*a*b*math.cos(math.radians(bend_deg))
    h2=reach2-np.sum(delta[:,:,:2]**2,axis=2)
    if np.min(h2)<=0:
        raise ValueError("Reduce step distance or shorten the contact")
    bound=np.minimum(budget,np.min(np.sqrt(h2)-delta[:,:,2],axis=1))
    if bound.min() < -budget-1e-8:
        raise ValueError("Correction exceeds pelvis budget")
    # Smooth absolute height, then project back onto the shared feasible interval.
    base=hips[:,:,2].mean(axis=1)
    top=base+bound
    height=np.minimum(base,top)
    if cycle and not np.allclose(delta[0],delta[-1],atol=1e-5):
        raise ValueError("Loop needs one duplicate endpoint")
    for _ in range(passes):
        if cycle:
            h=np.r_[height[-2],height,height[1]]
        else:
            h=np.pad(height,1,mode='edge')
        height=np.clip(.035*base+.965*(h[:-2]+2*h[1:-1]+h[2:])/4,base-budget,top)
    z=height-base
    final=delta.copy()
    final[:,:,2]+=z[:,None]
    cosk=(np.sum(final**2,axis=2)-a*a-b*b)/(2*a*b)
    if cosk.min()<=-1 or cosk.max()>1.000001:
        raise ValueError("Infeasible leg configuration")
    return z,np.degrees(np.arccos(np.clip(cosk,-1,1)))


def root_track(points, forward, speed, fps, *, mode='root'):
    """Correct longitudinal speed per interval. Preserve lateral and vertical motion."""
    p=array(points)
    if p.ndim!=2 or p.shape[1]!=3 or len(p)<2 or not math.isfinite(fps) or fps<=0:
        raise ValueError("Invalid trajectory")
    axis=unit(array(forward,(3,)))
    if abs(axis[2])>1e-8 or mode not in ('root','in_place'):
        raise ValueError("Use a level direction with one travel mode")
    s=array(speed,(len(p),))
    expected=(s[1:]+s[:-1])/2 if mode=='root' else np.zeros(len(p)-1)
    errors=np.diff(p,axis=0)@axis*fps-expected
    return p-np.r_[0.,np.cumsum(errors)/fps][:,None]*axis,errors


def support_track(platform, contact, *, local=None):
    """Transform a fixed sole or palm anchor with a moving, rotating rigid support."""
    matrices=array(platform)
    if matrices.ndim!=3 or matrices.shape[1:]!=(4,4) or not len(matrices):
        raise ValueError("Supply rigid transforms")
    for seq in (matrices,array(contact,matrices.shape)):
        r=seq[:,:3,:3]
        if (not np.allclose(r.swapaxes(1,2)@r,np.eye(3),atol=2e-5) or
                not np.allclose(np.linalg.det(r),1.,atol=2e-5) or not np.allclose(seq[:,3,:],[0,0,0,1],atol=1e-6)):
            raise ValueError("Bake unit scale first")
    actual=np.linalg.inv(matrices)@contact
    anchor=array(local,(4,4)) if local is not None else actual[0]
    if not np.allclose(anchor[:3,:3].T@anchor[:3,:3],np.eye(3),atol=3e-5) or np.linalg.det(anchor[:3,:3])<0 or not np.allclose(anchor[3],[0,0,0,1]):
        raise ValueError("Contact offset must be rigid")
    relative=actual[:,:3,:3]@anchor[:3,:3].T
    # Single precision FK accumulation can bias trace near zero rotation.
    u,_,vt=np.linalg.svd(relative)
    relative=u@vt
    angles=np.degrees(np.arccos(np.clip((np.trace(relative,axis1=1,axis2=2)-1)/2,-1,1)))
    return dict(target=matrices@anchor,error_mm=np.linalg.norm(actual[:,:3,3]-anchor[:3,3],axis=1)*1000,
                error_deg=angles)

