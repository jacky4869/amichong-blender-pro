# SPDX-License-Identifier: GPL-3.0-or-later
"""Bake world-space schedules only on a motion_rig.Work copy. No automatic approval."""
import math
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from pathlib import Path
import runpy
import types
import bpy

S=types.SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name("motion_stride.py"))))
I=Matrix.Identity(4)
Z=Vector((0,0,1))


def scale():
    u=bpy.context.scene.unit_settings
    return u.scale_length if u.system!='NONE' else 1.


def metric(m):
    a=m.copy()
    a.translation*=scale()
    return a


def rigid(m):
    a=S.array(m,(4,4))
    if (not np.allclose(a[3],(0,0,0,1),atol=1e-6) or
        not np.allclose(a[:3,:3].T@a[:3,:3],np.eye(3),atol=2e-4)
        or np.linalg.det(a[:3,:3])<0):
        raise ValueError("Require rigid right-handed transforms")
    return Matrix(a.tolist())


def at(p,q):
    return Matrix.LocRotScale(Vector(p),q,None)


def rest(rig):
    if (rig.type!='ARMATURE' or rig.parent or rig.constraints or
            (rig.animation_data and rig.animation_data.drivers)):
        raise ValueError("Use an independent baked game rig")
    base=rigid(metric(rig.matrix_world))
    return {b.name:base@metric(b.matrix_local) for b in rig.data.bones}


def pose_series(rig,frames,names):
    """Read metric world transforms. Restore frame and subframe even on error."""
    sc=bpy.context.scene
    previous=sc.frame_current,sc.frame_subframe
    rows=[]
    try:
        for f in frames:
            sc.frame_set(f)
            e=rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
            rows.append({k:rigid(metric(e.matrix_world @ e.pose.bones[k].matrix)) for k in names})
        return rows
    finally:
        sc.frame_set(previous[0],subframe=previous[1])


def single_slot(rig,name):
    """Copy just the active rig slot. Other slots and the source action stay intact."""
    ad=rig.animation_data
    if (not bpy.app.background or rig.type!='ARMATURE' or rig.library or not name
        or bpy.data.objects.get(name) or not ad or not ad.action or not ad.action_slot
        or ad.nla_tracks or ad.drivers or len(ad.action.layers)!=1):
        raise ValueError("Select a baked local active slot first")
    slot=ad.action_slot.identifier
    ob=rig.copy()
    ob.data=rig.data.copy()
    ob.name=name
    ob.animation_data_clear()
    copy=ad.action.copy()
    copy.use_fake_user=False
    for s in list(copy.slots):
        if s.identifier!=slot:copy.slots.remove(s)
    if len(copy.slots)!=1 or copy.slots[0].identifier!=slot:
        raise RuntimeError("Slot mismatch")
    entry=ob.animation_data_create()
    entry.action=copy
    entry.action_slot=copy.slots[0]
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    return ob


def skin_copy(work,mesh,name,*,binding=None):
    """Detach mesh and posing from original. External modifier targets require explicit setup."""
    source=binding or work.source
    if (not bpy.app.background or mesh.type!='MESH' or mesh.find_armature()!=source
        or mesh.parent not in (source,None) or mesh.constraints or mesh.animation_data
        or mesh.data.shape_keys or not name or bpy.data.objects.get(name)
        or len(mesh.modifiers)!=1 or mesh.modifiers[0].type!='ARMATURE'):
        raise ValueError("Use a local plain armature-bound mesh")
    a,b=rest(source),rest(work.source)
    if set(a)!=set(b) or any(not np.allclose(a[k],b[k]) for k in a):
        raise ValueError("Incompatible bind frames")
    obj=mesh.copy()
    obj.data=mesh.data.copy()
    obj.name=name
    if mesh.parent:
        obj.parent=work.rig
        obj.matrix_parent_inverse=mesh.matrix_parent_inverse.copy()
    obj.modifiers[0].object=work.rig
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    return obj


def bake(work,frames,rows,*,keys=None,draft=False):
    """Write dense quaternion FK on the private action, or stepped keys on a blocking copy."""
    frames=list(frames)
    rig=work.rig
    if not bpy.app.background or work.source==rig or len(frames)!=len(rows) or len(rows)<2:
        raise ValueError("Need a background work copy and aligned samples")
    if any(type(f)!=int for f in frames) or any(a>=b for a,b in zip(frames,frames[1:])):
        raise ValueError("Ordered integer frames required")
    if work.purpose=='blocking':
        if not draft:
            raise PermissionError("Blocking accepts only review poses")
    else:
        work._polish()
    keys=list(rows[0] if keys is None else keys)
    if not keys or len(set(keys))!=len(keys):
        raise ValueError("Select distinct controls")
    restmap=rest(rig)
    bones={k:work._control(k) for k in keys}
    base=metric(rig.matrix_world)
    channels={}
    for k,b in bones.items():
        bone=b.bone
        if (b.constraints or not bone.use_inherit_rotation or not bone.use_local_location
                or bone.inherit_scale!='FULL'):
            raise ValueError("Unsupported inheritance or constrained control")
        parent=b.parent.name if b.parent else None
        ref=(restmap[parent] if parent else base).inverted()@restmap[k]
        qprev=None
        vals=[]
        for row in rows:
            m=ref.inverted()@(row[parent] if parent else base).inverted()@row[k]
            m=rigid(m)
            if bone.use_connect and m.translation.length>.00005:
                raise ValueError("Connected joint cannot translate")
            q=m.to_quaternion().normalized()
            if qprev and q.dot(qprev)<0:q.negate()
            vals.append([*q,*(m.translation/scale())])
            qprev=q
        channels[k]=S.array(vals)
    ad=rig.animation_data_create()
    if ad.action is None:
        ad.action=bpy.data.actions.new(rig.name+' Take')
        ad.action_slot=ad.action.slots.new('OBJECT',rig.name)
    if len(ad.action.slots)!=1 or not ad.action_slot or len(ad.action.layers)>1:
        raise ValueError("One editable slot and one layer required")
    act=ad.action
    if not act.layers:act.layers.new("Pose")
    layer=act.layers[0]
    if not layer.strips:layer.strips.new(type='KEYFRAME')
    if len(layer.strips)!=1:raise ValueError("Bake strips first")
    bag=layer.strips[0].channelbag(ad.action_slot,ensure=True)
    prepared=[]
    for k,b in bones.items():
        for prop,start,end in [('rotation_quaternion',0,4),('location',4,7)]:
            path=b.path_from_id(prop)
            for i in range(start,end):
                curve=bag.fcurves.find(path,index=i-start)
                if curve and (curve.modifiers or curve.lock or curve.mute or curve.sampled_points):
                    raise ValueError("Use unlocked, unmodified keyframe channels")
                prepared.append((curve,path,k,i,start))
    old_frame=bpy.context.scene.frame_current,bpy.context.scene.frame_subframe
    for curve,path,k,i,start in prepared:
        if not curve:curve=bag.fcurves.new(path,index=i-start)
        points=curve.keyframe_points
        for j in range(len(points)-1,-1,-1):
            if frames[0]<=points[j].co.x<=frames[-1]:
                points.remove(points[j],fast=True)
        offset=len(points)
        points.add(len(frames))
        for j,f in enumerate(frames):
            pt=points[offset+j]
            pt.co=f,float(channels[k][j,i])
            pt.interpolation='CONSTANT' if draft else 'LINEAR'
        curve.update()
    act.update_tag()
    rig.update_tag()
    bpy.context.scene.frame_set(old_frame[0],subframe=old_frame[1])
    return dict(controls=len(keys),samples=len(frames),state="WAIT_FOR_USER" if draft else "REVIEW")


def chain(rig,mapping):
    if len(mapping)!=3 or len(set(mapping))!=3:
        raise ValueError("Map proximal, middle and end bones")
    a,b,c=[rig.data.bones[k] for k in mapping]
    if b.parent!=a or c.parent!=b or any((p.tail_local-q.head_local).length*scale()>.0001
                                         for p,q in ((a,b),(b,c))):
        raise ValueError("Use two contiguous direct links")
    return a.length*scale(),b.length*scale()


def solve(row,names,goal,pole,lengths):
    """Pose a two-bone arm or leg. Goal includes the end orientation."""
    a,b,c=names
    origin=row[a].translation
    end=rigid(goal)
    joint=Vector(S.bend(origin,row[b].translation,end.translation,pole,*lengths))
    for k,x,y in ((a,origin,joint),(b,joint,end.translation)):
        q=row[k].to_quaternion()
        row[k]=at(x,(q@Vector((0,1,0))).rotation_difference(y-x)@q)
    row[c]=end


def locomotion(work,bones,plan,*,floor=0.,reserve=14.,budget=.16,cycle=False,
               sway=.018,bob=.022,draft_frames=None):
    """Plan aligned biped locomotion. World directions, meters. No scale changes."""
    rig=work.rig
    r=rest(rig)
    scene=bpy.context.scene
    if not math.isclose(scene.render.fps/scene.render.fps_base,plan['fps'],rel_tol=1e-6):
        raise ValueError("Match the scene frame rate")
    root,hip=bones['root'],bones['pelvis']
    if rig.data.bones[root].parent or rig.data.bones[hip].parent!=rig.data.bones[root]:
        raise ValueError("Use a root and its pelvis child")
    legs=[tuple(bones[s]) for s in ('L','R')]
    lengths=[chain(rig,n) for n in legs]
    controls=[root,hip]+list(legs[0])+list(legs[1])
    torso=list(bones.get('torso',()))
    arms=[bones.get('arm_'+s) for s in ('L','R')]
    if len(set(controls+torso+[k for k in arms if k]))!=len(controls+torso+[k for k in arms if k]):
        raise ValueError("Ambiguous body mapping")
    if any(rig.data.bones[n[0]].parent!=rig.data.bones[hip] for n in legs):
        raise ValueError("Thighs must descend directly from the pelvis")
    front=Vector(plan['forward'])
    left=Z.cross(front)
    axis=front.cross(Z)
    frames=plan['frames']
    hip_points=[]
    targets=[]
    rows=[]
    for i,f in enumerate(frames):
        phase=math.tau*plan['phase'][i]
        travel=Vector(plan['root'][i])
        mag=min(1.,plan['speed'][i]/.65)
        pelvis_pos=r[hip].translation+travel+left*(mag*sway*math.sin(phase))
        pelvis_pos.z+=floor-mag*bob*(.5+.5*math.cos(2*phase-1.1))
        yaw=math.radians(5*plan['yaw'][i])
        turn=Quaternion(Z,yaw)
        row={root:at(r[root].translation+travel,r[root].to_quaternion()),
             hip:at(pelvis_pos,turn@r[hip].to_quaternion())}
        goals=[]
        for s,n in zip(('L','R'),legs):
            row[n[0]]=row[hip]@r[hip].inverted()@r[n[0]]
            row[n[1]]=row[hip]@r[hip].inverted()@r[n[1]]
            x,z,angle=plan['legs'][s]['ankle'][i]
            foot=r[n[2]]
            p=left*left.dot(foot.translation)+front*(front.dot(r[root].translation)+x)+Z*(floor+z)
            goals.append(at(p,Quaternion(axis,angle)@foot.to_quaternion()))
        rows.append(row)
        targets.append(goals)
        hip_points.append([row[n[0]].translation[:] for n in legs])
    correction,knees=S.fit_height(hip_points,[[x.translation[:] for x in g] for g in targets],
                        lengths,bend_deg=reserve,budget=budget,cycle=cycle)
    for i,row in enumerate(rows):
        for k in (hip,legs[0][0],legs[1][0],legs[0][1],legs[1][1]):
            row[k].translation+=Z*correction[i]
        for j,n in enumerate(legs):
            solve(row,n,targets[i][j],front,lengths[j])
        # Propagate rest links through the torso and clavicles in parent order.
        for k in torso+list(bones.get('bridges',()))+[a for a in arms if a]:
            parent=rig.data.bones[k].parent.name
            m=row[parent]@r[parent].inverted()@r[k]
            if k in torso:
                u=(torso.index(k)+1)/len(torso)
                tilt=math.radians(-plan['lean'][i]*u)
                rot=Quaternion(Z,math.radians((5.-10.*u)*plan['yaw'][i]))@Quaternion(axis,tilt)
                m=at(m.translation,rot@r[k].to_quaternion())
            elif k in arms:
                sign=1 if k==arms[0] else -1
                m=at(m.translation,Quaternion(axis,-sign*math.radians(18*plan['swing'][i]))@m.to_quaternion())
            row[k]=m
    # Explicit auxiliary deform chains, in parent order. Keep their rest offsets.
    for dst,driver in bones.get('followers',()):
        parent=rig.data.bones[dst].parent
        if not parent or parent.name not in rows[0] or dst in rows[0] or driver not in rows[0]:
            raise ValueError("Check the deform follower order")
        for row in rows:
            pos=(row[parent.name]@r[parent.name].inverted()@r[dst]).translation
            q=row[driver].to_quaternion()@r[driver].to_quaternion().inverted()@r[dst].to_quaternion()
            row[dst]=at(pos,q)
    # Optional arm parents are specified in bridges in parent order.
    if draft_frames is not None:
        rows=[rows[frames.index(f)] for f in draft_frames]
        frames=draft_frames
    out=bake(work,frames,rows,draft=draft_frames is not None)
    out.update(pelvis_delta_m=correction.tolist(),knee_deg=knees.tolist())
    return out


def pin(work,frames,chains,goals,poles,*,offsets=None):
    """Synchronize two wrists, or one or more planted feet. Goals are independent metric
    4x4 socket tracks, offsets are end-bone-to-contact transforms. Preflight all limbs."""
    work._polish()
    rig=work.rig
    if not chains or set(chains)!=set(goals) or set(chains)!=set(poles):
        raise ValueError("Missing contact mapping")
    keys=[k for n in chains.values() for k in n]
    parents={rig.data.bones[n[0]].parent.name for n in chains.values()}
    if parents.intersection(keys) or len(set(keys))!=len(keys):
        raise ValueError("Dependent IK chains")
    rows=pose_series(rig,frames,parents.union(keys))
    for side,n in chains.items():
        lengths=chain(rig,n)
        world=S.array(goals[side],(len(rows),4,4))
        inv=rigid((offsets or {}).get(side,I)).inverted()
        for i,row in enumerate(rows):
            solve(row,n,rigid(world[i])@inv,poles[side],lengths)
    return bake(work,frames,rows,keys=keys)


def soften(work,frames,hip,legs,poles,*,reserve=15.,budget=.08,passes=16):
    """Re-solve a span with both ankles held, limiting extension by lowering the pelvis."""
    work._polish()
    rig=work.rig
    if len(legs)!=2 or len(poles)!=2 or any(rig.data.bones[n[0]].parent.name!=hip for n in legs):
        raise ValueError("Map both legs and hip")
    lengths=[chain(rig,n) for n in legs]
    keys=[hip]+[k for n in legs for k in n]
    rows=pose_series(rig,frames,keys+[rig.data.bones[hip].parent.name])
    points=lambda j: [[row[n[j]].translation[:] for n in legs] for row in rows]
    dz,knees=S.fit_height(points(0),points(2),lengths,bend_deg=reserve,budget=budget,passes=passes)
    for i,row in enumerate(rows):
        row[hip].translation+=Z*dz[i]
        for n,pole,pair in zip(legs,poles,lengths):
            row[n[0]].translation+=Z*dz[i]
            solve(row,n,row[n[2]],pole,pair)
    return dict(bake(work,frames,rows,keys=keys),delta_m=dz.tolist(),knees=knees.tolist())


def match_speed(work,frames,root,forward,speed,mode='root'):
    work._polish()
    if work.rig.data.bones[root].parent:raise ValueError("Use the root")
    rows=pose_series(work.rig,frames,[root])
    sc=bpy.context.scene
    p,errors=S.root_track([r[root].translation[:] for r in rows],forward,speed,
                           sc.render.fps/sc.render.fps_base,mode=mode)
    for pos,row in zip(p,rows):row[root].translation=Vector(pos)
    return dict(bake(work,frames,rows),original_error_m_s=errors.tolist())


def retarget(work,source,frames,mapping,root,legs,*,yaw=0.,draft_frames=None):
    """Transfer global rest deltas on corresponding parent chains with measured leg ratio.
    mapping is target -> source. Bake mapped translation at root and pelvis only."""
    rig=work.rig
    if root not in mapping or len(set(mapping.values()))!=len(mapping) or len(legs)!=2:
        raise ValueError("Non-bijective map or missing root")
    src,dst=rest(source),rest(rig)
    ratios=[]
    for leg in legs:
        ratios.append(sum(chain(rig,leg))/sum(chain(source,[mapping[k] for k in leg])))
    ratio=sum(ratios)/2
    order=[]
    for k in mapping:
        p=rig.data.bones[k].parent
        q=source.data.bones[mapping[k]].parent
        if (not p and (q or k!=root)) or (p and (not q or p.name not in mapping or mapping[p.name]!=q.name)):
            raise ValueError("Map complete corresponding parent chains")
        order.append((len(rig.data.bones[k].parent_recursive),k))
    order.sort()
    orient=Quaternion(Z,math.radians(yaw))
    if draft_frames is not None:
        if not set(draft_frames).issubset(frames): raise ValueError("Outside range")
        frames=draft_frames
    result=[]
    for sample in pose_series(source,frames,mapping.values()):
        row={}
        for depth,k in order:
            s=mapping[k]
            delta=orient@sample[s].to_quaternion()@src[s].to_quaternion().inverted()@orient.inverted()
            if depth==0:
                pos=dst[k].translation+(orient@(sample[s].translation-src[s].translation))*ratio
            else:
                parent=rig.data.bones[k].parent.name
                pos=(row[parent]@dst[parent].inverted()@dst[k]).translation
                if depth==1:
                    sp=mapping[parent]
                    base=(sample[sp]@src[sp].inverted()@src[s]).translation
                    pos+=(orient@(sample[s].translation-base))*ratio
            row[k]=at(pos,delta@dst[k].to_quaternion())
        result.append(row)
    return dict(bake(work,frames,result,draft=draft_frames is not None),leg_ratio=ratio)

