# SPDX-License-Identifier: GPL-3.0-or-later
"""Motion planning and analysis, Blender 5.3. Meters, seconds, degrees, real frame rate."""
import math
from pathlib import Path
import runpy
import numpy as np
from contextlib import contextmanager


def plan(*, subject, action, reference, load, support, force_chain, phases,
         fps, mode, cycle, gait=None):
    """A reviewable brief. Never certifies that the reference was consulted."""
    if not all(isinstance(x,str) and x.strip() for x in (subject,action,reference,load,support,force_chain)):
        raise ValueError("Supply reference, load, support and force transfer observations")
    if not phases or len(phases)<2 or not all(label and type(f) is int for f,label in phases):
        raise ValueError("Label key poses")
    if any(a[0]>=b[0] for a,b in zip(phases,phases[1:])) or not math.isfinite(fps) or fps<=0:
        raise ValueError("Invalid timing")
    if mode not in ("root","in_place","stationary") or type(cycle) is not bool:
        raise ValueError("Specify travel and loop intent")
    brief=dict(subject=subject,action=action,reference=reference,load=load,support=support,
               force_chain=force_chain,phases=phases,fps=fps,mode=mode,cycle=cycle,state="WAIT_FOR_USER")
    if gait:
        spm,step,lean=(float(gait[k]) for k in ("steps_min","step_cm","lean_deg"))
        if not all(map(math.isfinite,(spm,step,lean))) or min(spm,step)<=0 or mode=="stationary":
            raise ValueError("Invalid locomotion settings")
        brief["gait"]=dict(steps_min=spm,step_cm=step,lean_deg=lean,
                           speed_cm_s=spm*step/60,step_frames=60*fps/spm,
                           cycle_frames=120*fps/spm,cycle_cm=2*step)
    return brief


def _unit():
    import bpy
    u=bpy.context.scene.unit_settings
    return u.scale_length if u.system!='NONE' else 1.


@contextmanager
def _restore():
    import bpy
    sc=bpy.context.scene
    old=sc.frame_current,sc.frame_subframe
    try:
        yield sc
    finally:
        sc.frame_set(old[0],subframe=old[1])


def sample(rig, bones, first, last):
    """Evaluated world transforms and pose-relative local rotations. Includes both endpoints."""
    import bpy
    from mathutils import Quaternion
    if (rig.type!="ARMATURE" or last<=first or not bones or len(set(bones))!=len(bones)
            or any(k not in rig.pose.bones for k in bones)):
        raise ValueError("Use a real bone mapping and range")
    frames=list(range(first,last+1))
    loc={k:[] for k in bones}
    q={k:[] for k in bones}
    angles={k:[] for k in bones}
    prev={}
    with _restore() as sc:
        fps=sc.render.fps/sc.render.fps_base
        for f in frames:
            sc.frame_set(f)
            e=rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
            for k in bones:
                b=e.pose.bones[k]
                mw=e.matrix_world @ b.matrix
                loc[k].append(list(mw.translation*_unit()))
                q[k].append(list(mw.to_quaternion().normalized()))
                local=e.convert_space(pose_bone=b,matrix=b.matrix,from_space="POSE",to_space="LOCAL")
                a=local.to_euler('XYZ',prev[k]) if k in prev else local.to_euler('XYZ')
                prev[k]=a
                angles[k].append([math.degrees(x) for x in a])
    return dict(frames=frames,fps=fps,xyz=loc,world_q=q,local_deg=angles)


def _span(t,first,last):
    if not t["frames"][0]<=first<=last<=t["frames"][-1]:
        raise ValueError("Outside sampled range")
    return slice(first-t["frames"][0],last-t["frames"][0]+1)


def limits(t, profiles):
    """Profile entries (bone, axis, low, high[, start, end]). Use rig-calibrated local XYZ."""
    if not profiles:
        return dict(state="UNVERIFIED",issues=[])
    issues=[]
    for row in profiles:
        bone,axis,lo,hi,*times=row
        if lo>hi or not np.isfinite([lo,hi]).all() or axis not in ("X","Y","Z"):
            raise ValueError("Invalid limits")
        sl=_span(t,*times) if times else slice(None)
        for f,v in zip(t["frames"][sl],t["local_deg"][bone][sl]):
            value=v["XYZ".index(axis)]
            if not math.isfinite(value) or not lo<=value<=hi:
                issues.append(dict(frame=f,bone=bone,axis=axis,value=value,range=[lo,hi]))
    return dict(state="REVIEW" if issues else "CHECKED",issues=issues)


def _speed(t,p):
    return np.diff(p,axis=0)*t["fps"]


def travel(t,root,mode,forward,*,target_cm_s=None,tol_cm_s=2.):
    """Straight travel only. Use a per-frame carrier track for turns or platforms."""
    fwd=np.array(forward,float,copy=True)
    if fwd.shape!=(3,) or not np.isfinite(fwd).all() or np.linalg.norm(fwd[:2])==0 or fwd[2]:
        raise ValueError("Horizontal world forward required")
    fwd/=np.linalg.norm(fwd)
    p=np.asarray(t["xyz"][root])
    secs=(len(p)-1)/t["fps"]
    delta=p[-1]-p[0]
    actual=float(delta @ fwd*100/secs)
    lateral=float(np.linalg.norm(np.cross(delta[:2].tolist()+[0.],fwd))*100)
    speed=_speed(t,p) @ fwd*100
    if mode not in ("root","in_place","stationary"):
        raise ValueError("Unknown root mode")
    if target_cm_s is not None and not math.isfinite(target_cm_s):
        raise ValueError("Invalid speed")
    expected=target_cm_s if mode=="root" else 0.
    state="UNVERIFIED" if expected is None or (mode=="in_place" and target_cm_s is None) else (
        "REVIEW" if abs(actual-expected)>tol_cm_s or lateral>tol_cm_s*secs else "CHECKED")
    return dict(state=state,along_cm_s=actual,lateral_cm=lateral,expected_root_cm_s=expected,
                target_cm_s=target_cm_s,velocity_seam_cm_s=float(speed[-1]-speed[0]),
                engine="UNVERIFIED")


def planted(t, spans, *, mode, carrier=None, floor_m=0., tolerance_mm=1.):
    """Spans are (heel OR ball marker, start, end). Carrier is missing world displacement in m."""
    if mode not in ("in_place","root","stationary") or tolerance_mm<0:
        raise ValueError("Invalid measurement")
    if not spans or (mode=="in_place" and carrier is None):
        return dict(state="UNVERIFIED",rows=[])
    offsets=np.zeros((len(t["frames"]),3)) if carrier is None else np.asarray(carrier,float)
    if offsets.shape!=(len(t['frames']),3) or not np.isfinite(offsets).all():
        raise ValueError("Provide one displacement vector per frame")
    rows=[]
    for name,start,end in spans:
        if end<=start:
            raise ValueError("Contact requires at least two samples")
        sl=_span(t,start,end)
        p=(np.array(t["xyz"][name])+offsets)[sl]
        horizontal=np.linalg.norm(p[:,:2]-p[0,:2],axis=1)*1000
        vertical=(p[:,2]-floor_m)*1000
        worst=max(horizontal.max(),abs(vertical).max())
        rows.append(dict(marker=name,frames=[start,end],worst_slide_frame=start+int(horizontal.argmax()),
                         slip_mm=float(horizontal.max()),min_height_mm=float(vertical.min()),
                         max_height_mm=float(vertical.max()),flagged=bool(worst>tolerance_mm)))
    return dict(state="REVIEW" if any(r["flagged"] for r in rows) else "CHECKED",rows=rows)


def dynamics(t, bone, *, max_deg_s, max_accel, loop=False, root=None, seam_deg=.5, seam_mm=1.,
             seam_m_s=.1):
    """Quaternion shortest-arc angular velocity. Sample faster for rotations over 180 deg/frame."""
    from mathutils import Quaternion
    q=[Quaternion(v) for v in t["world_q"][bone]]
    def delta(a,b):
        d=b @ a.inverted()
        if d.w<0:
            d.negate()
        return np.degrees(np.array(d.to_exponential_map()))
    w=np.array([delta(a,b) for a,b in zip(q,q[1:])])*t["fps"]
    speed=np.linalg.norm(w,axis=1)
    accel=np.linalg.norm(_speed(t,w),axis=1)
    jumps=sorted(set([int(i)+1 for i in np.where(speed>max_deg_s)[0]]+
                     [int(i)+2 for i in np.where(accel>max_accel)[0]]))
    out=dict(spikes=[t["frames"][i] for i in jumps],peak_deg_s=float(speed.max()),
             state="REVIEW" if jumps else "CHECKED")
    if loop:
        if len(q)<4:
            raise ValueError("Need both endpoints and interior poses")
        p=np.array(t["xyz"][bone])
        if root:
            p[:,:2]-=np.array(t["xyz"][root])[:,:2]
        out["angle_deg"]=float(np.linalg.norm(delta(q[0],q[-1])))
        out["gap_mm"]=float(np.linalg.norm(p[0]-p[-1])*1000)
        out["angular_seam_deg_s"]=float(np.linalg.norm(w[-1]-w[0]))
        out["velocity_seam_m_s"]=float(np.linalg.norm(_speed(t,p)[-1]-_speed(t,p)[0]))
        if (out['angle_deg']>seam_deg or out['gap_mm']>seam_mm
                or out["angular_seam_deg_s"]*t["fps"]>max_accel or out["velocity_seam_m_s"]>seam_m_s):
            out["state"]="REVIEW"
    return out


def vendor(rig,first,last,*,chains=(),feet=(),loop=False,root=None,body=(),cog=None):
    """Read-only adapters, no auto-fix, upload, action switching or control mutation."""
    import bpy
    lib=runpy.run_path(str(Path(__file__).with_name("integration.py")))
    lib["verify"]()
    frames=list(range(first,last+1))
    if len(frames)<5:
        raise ValueError("Use at least five samples")
    results={}
    with _restore(),lib["_imports"]():
        bx=lib["_load"](lib["BX"]["bx_anim"])
        results["limbs"]=[bx.limb_extension(rig,list(pair),frames) for pair in chains]
        results["flips"]=bx.rotation_flips(rig,frames=(first,last))
        results["feet"]=[]
        for ankle,ball in feet:
            ranges=bx.foot_contacts(rig,(ankle,ball),frames,height=.03/_unit())
            results["feet"].append(dict(bone=ankle,ranges=ranges,
                 raw_scene_units=bx.foot_slip(rig,ankle,ranges,ball=ball)))
        if body:
            results["balance"]=bx.balance_report(list(body),frames,cog=(rig,cog) if cog else None)
        if loop:
            mod=lib["_load"](lib["EL"]["loop_check"])
            results["loop"]=mod.run(object=rig.name,frames=(first,last),root_motion=root,
                                    tol_m=.001/_unit(),fix=False)
    return results


def path_report(t, bone, *, release, impact, direction, mass_kg=None):
    """Inspect anticipation and follow-through with a world marker. Momentum is a point estimate."""
    if not t["frames"][0]<release<impact<t["frames"][-1]:
        raise ValueError("Need samples before release and after impact")
    points=np.asarray(t["xyz"][bone])
    axis=np.asarray(direction,float)
    if axis.shape!=(3,) or not np.isfinite(axis).all() or np.linalg.norm(axis)==0:
        raise ValueError("Supply a travel direction")
    along=(points-points[0]) @ (axis/np.linalg.norm(axis))
    i,j=[k-t["frames"][0] for k in (release,impact)]
    v=_speed(t,points)
    speed=np.linalg.norm(v,axis=1)
    accel=np.linalg.norm(_speed(t,v),axis=1)
    turns=[]
    for k,(a,b) in enumerate(zip(v,v[1:]),1):
        norm=np.linalg.norm(a)*np.linalg.norm(b)
        if norm>1e-8:
            turns.append((t["frames"][k],float(np.degrees(np.arccos(np.clip(a @ b/norm,-1,1))))))
    if mass_kg is not None and (not math.isfinite(mass_kg) or mass_kg<=0):
        raise ValueError("Measured or explicitly estimated positive mass required")
    return dict(state="REVIEW",preload_cm=float(-100*along[:i+1].min()),
                follow_cm=float(100*(along[j+1:].max()-along[j])),arc_turns_deg=turns,
                velocity_m_s=v.tolist(),speed_m_s=speed.tolist(),acceleration_m_s2=accel.tolist(),
                momentum_kg_m_s=None if mass_kg is None else (v*mass_kg).tolist())


def grip(t, hand, socket, first,last, *, max_mm=2.,max_deg=3.):
    """Compare co-oriented, co-located grip markers. They may be on different objects."""
    from mathutils import Quaternion
    sl=_span(t,first,last)
    distance=np.linalg.norm(np.array(t["xyz"][hand])[sl]-np.array(t["xyz"][socket])[sl],axis=1)*1000
    angles=[]
    for a,b in zip(t["world_q"][hand][sl],t["world_q"][socket][sl]):
        d=Quaternion(a).rotation_difference(Quaternion(b))
        angles.append(math.degrees(min(d.angle,2*math.pi-d.angle)))
    failures=[f for f,d,a in zip(t["frames"][sl],distance,angles) if d>max_mm or a>max_deg]
    return dict(max_mm=float(distance.max()),max_deg=max(angles),frames=failures,
                state="REVIEW" if failures else "CHECKED")


def socket(t, name, obj, bone=None):
    """Add an actual prop anchor to an existing sample, keeping the original intact."""
    import bpy
    if name in t["xyz"]:
        raise ValueError("Duplicate marker")
    p,q=[],[]
    with _restore() as sc:
        for f in t["frames"]:
            sc.frame_set(f)
            o=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mat=o.matrix_world
            if bone:
                mat=mat @ o.pose.bones[bone].matrix
            p.append(list(mat.translation*_unit()))
            q.append(list(mat.to_quaternion()))
    return {**t,"xyz":{**t["xyz"],name:p},"world_q":{**t["world_q"],name:q}}


def collisions(pairs, frames):
    """Sample actual evaluated triangle surfaces. Use explicit body/gear proxy pairs."""
    from mathutils.bvhtree import BVHTree
    import bpy
    pairs=list(pairs)
    frames=list(frames)
    if not frames or not pairs or any(a==b or a.type!="MESH" or b.type!="MESH" for a,b in pairs):
        raise ValueError("Select distinct mesh pairs and frames")
    rows=[]
    with _restore() as sc:
        for f in frames:
            sc.frame_set(f)
            g=bpy.context.evaluated_depsgraph_get()
            trees={}
            for o in {o for pair in pairs for o in pair}:
                e=o.evaluated_get(g)
                me=e.to_mesh()
                try:
                    me.calc_loop_triangles()
                    if not me.loop_triangles:
                        raise ValueError("Empty mesh")
                    trees[o]=BVHTree.FromPolygons([e.matrix_world @ v.co for v in me.vertices],
                                                    [tuple(t.vertices) for t in me.loop_triangles],
                                                    all_triangles=True)
                finally:
                    e.to_mesh_clear()
            for a,b in pairs:
                hits=trees[a].overlap(trees[b])
                if hits:
                    rows.append(dict(frame=f,pair=[a.name,b.name],triangle_pairs=len(hits)))
    return dict(state="REVIEW",surface_hits=rows,sampled=frames,
                coverage="Only sampled surface crossings. Check containment, contacts and subframes.")


def audit(rig, bones, first, last, *, root, mode, forward, loop, speed_cm_s,
          profiles, contacts, max_deg_s, max_accel, carrier=None, chains=(), feet=(),
          body=(), cog=None, pairs=(), floor_m=0, tolerance_mm=1.):
    """Read-only checks for one active take. Call once before editing and once after baking."""
    t=sample(rig,bones,first,last)
    if root not in bones:
        raise ValueError("Include root in the measured channels")
    if mode=="in_place" and carrier is None and speed_cm_s is not None:
        v=np.array(forward,float)
        if not np.linalg.norm(v):
            raise ValueError("Missing direction")
        carrier=np.arange(len(t["frames"]))[:,None]/t["fps"]*v/np.linalg.norm(v)*speed_cm_s/100
    return dict(state="REVIEW",frames=[first,last],fps=t["fps"],limits=limits(t,profiles),
                foot=planted(t,contacts,mode=mode,carrier=carrier,floor_m=floor_m,tolerance_mm=tolerance_mm),
                root=travel(t,root,mode,forward,target_cm_s=speed_cm_s),
                channels={b:dynamics(t,b,max_deg_s=max_deg_s,max_accel=max_accel,
                          loop=loop,root=root if mode=="root" else None) for b in bones},
                geometry=collisions(pairs,t["frames"]) if pairs else dict(state="UNVERIFIED"),
                diagnostics=vendor(rig,first,last,chains=chains,feet=feet,body=body,cog=cog,
                                   loop=loop,root=root if mode=="root" else None))


def previews(folder, meshes, cameras, lights, first, last, *, size=(640,640), samples=4,
             world=None, exposure=0., slow=1):
    """Fixed camera per angle, real evaluated geometry each frame, no re-timing the action."""
    import bpy
    api=runpy.run_path(str(Path(__file__).with_name('showcase.py')))
    if not bpy.app.background or last<=first or not cameras or type(slow)!=int or slow<1:
        raise ValueError("Require a range, at least one camera and integer hold multiplier")
    folder=Path(folder)
    clips=[]
    with api["sequence"](large=True), _restore() as sc:
        folder.mkdir(parents=True,exist_ok=False)
        fps=sc.render.fps/sc.render.fps_base
        if abs(fps-round(fps))>1e-5:
            raise ValueError("Use an exact-rate sequence workflow for fractional fps")
        for i,cam in enumerate(cameras):
            d=folder/("angle-%02d"%i)
            frames=[]
            for f in range(first,last+1):
                sc.frame_set(f)
                with api['stage'](meshes,cam,lights,size=size,samples=samples,world=world,
                                  exposure=exposure) as (stage,_):
                    frames.extend([api['still'](stage,d/("f%06d.png"%f))]*slow)
            movie=api['movie'](frames,d/"video",fps=round(fps))
            clips.append(dict(camera=cam.name,clip=str(movie),exposures=len(frames)))
    return clips


def side_by_side(before,after,out, *, fps, slow=1):
    """Combine matched preview PNG sequences. No time guessing, stretching, or overwrites."""
    from types import SimpleNamespace
    def load(script):
        return SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name(script+".py"))))
    S,T=map(load,("surface","showcase"))
    a,b=[sorted(Path(d).glob("f*.png")) for d in (before,after)]
    if (not a or [p.name for p in a]!=[p.name for p in b] or type(slow)!=int or slow<1):
        raise ValueError("Need matching frame names and an integer hold multiplier")
    out=Path(out)
    out.mkdir(parents=True,exist_ok=False)
    paths=[]
    for x,y in zip(a,b):
        u,v=S.pixels(x),S.pixels(y)
        if u.shape!=v.shape:
            raise ValueError("Match framing and resolution")
        paths.extend([S.write(out/x.name,np.concatenate((u,v),axis=1))]*slow)
    return T.movie(paths,out/"video",fps=fps)
