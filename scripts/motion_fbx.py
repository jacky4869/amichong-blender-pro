# SPDX-License-Identifier: GPL-3.0-or-later
"""One active FBX take. Export a designated game rig copy, then re-import in a fresh factory job."""
import hashlib
import json
import math
import sys
from pathlib import Path


def _digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _capture(rig, meshes, start, end):
    import bpy
    sc=bpy.context.scene
    unit=sc.unit_settings
    if unit.system!='NONE' and not math.isclose(unit.scale_length,1.):
        raise ValueError("Use a meter-based transfer copy")
    keys=sorted(rig.pose.bones.keys())
    fps=sc.render.fps/sc.render.fps_base
    rest={b.name:(rig.matrix_world @ b.matrix_local).to_quaternion() for b in rig.data.bones}
    setup={b.name:b.parent.name if b.parent else None for b in rig.data.bones}
    pos=sc.frame_current,sc.frame_subframe
    frames=[]
    try:
        for f in range(start,end+1):
            sc.frame_set(f)
            e=rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
            row={}
            for k in keys:
                mat=e.matrix_world @ e.pose.bones[k].matrix
                row[k]=[list(mat.translation),list(mat.to_quaternion() @ rest[k].inverted()),list(mat.to_scale())]
            frames.append(row)
    finally:
        sc.frame_set(pos[0],subframe=pos[1])
    return dict(fps=fps,parents=setup,frames=frames,bound_meshes=len(meshes),
                bound_to_rig=sum(m.find_armature()==rig for m in meshes))


def export_take(rig,folder,*,first,last,meshes=()):
    import bpy
    sc=bpy.context.scene
    if not bpy.app.background or bpy.context.mode!='OBJECT' or rig.type!='ARMATURE' or first>=last:
        raise RuntimeError("Separate background file and game armature required")
    ad=rig.animation_data
    if not ad or not ad.action or not ad.action_slot or any(not t.mute for t in ad.nla_tracks):
        raise ValueError("Activate one action slot on an isolated baked rig")
    objects=[rig,*meshes]
    if (len(set(objects))!=len(objects) or any(o.type!="MESH" or o.find_armature()!=rig for o in meshes)
            or any(o.parent and o.parent not in objects for o in objects)):
        raise ValueError("Only rig and its explicitly selected meshes")
    if any(not o.visible_get() or o.hide_select for o in objects) or rig.parent:
        raise ValueError("Use selectable targets and an unparented armature")
    d=Path(folder).resolve()
    d.mkdir(parents=True,exist_ok=False)
    fbx=d/"take.fbx"
    env=dict(action=ad.action.name,slot=ad.action_slot.identifier,range=[first,last],
             data=_capture(rig,meshes,first,last))
    vl=bpy.context.view_layer
    active=vl.objects.active
    selection=[o for o in vl.objects if o.select_get()]
    original=sc.frame_start,sc.frame_end,sc.frame_current,sc.frame_subframe
    def select(objs):
        for ob in vl.objects:
            if ob.select_get():
                ob.select_set(False)
        for ob in objs:
            ob.select_set(True)
    try:
        select(objects)
        vl.objects.active=rig
        if set(bpy.context.selected_objects)!=set(objects):
            raise ValueError("Selection mismatch")
        sc.frame_start,sc.frame_end=first,last
        sc.frame_set(first)
        ok=bpy.ops.export_scene.fbx(filepath=str(fbx),use_selection=True,
                object_types={'ARMATURE','MESH'},apply_scale_options='FBX_SCALE_UNITS',
                axis_forward='-Z',axis_up='Y',add_leaf_bones=False,
                bake_anim=True,bake_anim_use_all_bones=True,bake_anim_use_nla_strips=False,
                bake_anim_use_all_actions=False,bake_anim_step=1.,bake_anim_simplify_factor=0.,
                use_custom_props=False,embed_textures=False,path_mode="STRIP")
        if 'FINISHED' not in ok or not fbx.is_file():
            raise RuntimeError("Animation export failed")
    finally:
        sc.frame_start,sc.frame_end=original[:2]
        sc.frame_set(original[2],subframe=original[3])
        select(selection)
        vl.objects.active=active
    env["sha256"]=_digest(fbx)
    (d/"proof.json").write_text(json.dumps(env,allow_nan=False),encoding='utf8')
    return env


def compare(before,after,*,mm=.5,deg=.25,scale=.001):
    from mathutils import Vector, Quaternion
    errors=[]
    for key in ("parents","bound_meshes","bound_to_rig"):
        if before[key]!=after[key]:
            errors.append(key)
    if abs(before["fps"]-after["fps"])>.001:
        errors.append("fps")
    if len(before["frames"])!=len(after["frames"]):
        errors.append("frame_count")
    peaks=[0.,0.,0.]
    for i,(u,v) in enumerate(zip(before["frames"],after["frames"])):
        if set(u)!=set(v):
            errors.append("bones")
            continue
        for k,(pos,q,s) in u.items():
            p,r,t=v[k]
            a=Quaternion(q).rotation_difference(Quaternion(r)).angle
            diffs=[(Vector(pos)-Vector(p)).length*1000,math.degrees(min(a,math.tau-a)),
                   max(abs(x-y) for x,y in zip(s,t))]
            if not all(map(math.isfinite,diffs)):
                raise ValueError("Non-finite motion")
            peaks=list(map(max,peaks,diffs))
            if any(x>bound for x,bound in zip(diffs,[mm,deg,scale])) and len(errors)<24:
                errors.append(dict(sample=i,bone=k,errors=diffs))
    return dict(state="FAIL" if errors else "CHECKED",errors=errors,peak_mm_deg_scale=peaks,
                frames=len(after["frames"]),bones=len(after["parents"]),fps=after["fps"],
                meshes=after["bound_to_rig"],ue5="UNVERIFIED")


def readback(folder):
    import bpy
    if not bpy.app.background or bpy.data.filepath or '--factory-startup' not in sys.argv:
        raise RuntimeError("Import only into a new disposable factory job")
    d=Path(folder).resolve()
    env=json.loads((d/"proof.json").read_text(encoding='utf8'))
    path=d/"take.fbx"
    if env["sha256"]!=_digest(path):
        raise ValueError("FBX changed")
    sc=bpy.context.scene
    targets=set(bpy.data.objects)
    initial_actions=set(bpy.data.actions)
    fps=env["data"]["fps"]
    sc.render.fps=round(fps)
    sc.render.fps_base=round(fps)/fps
    result=bpy.ops.import_scene.fbx(filepath=str(path),use_anim=True,anim_offset=0.,
            use_custom_props=False, use_image_search=False)
    imported=set(bpy.data.objects)-targets
    rigs=[o for o in imported if o.type=="ARMATURE"]
    if 'FINISHED' not in result or len(rigs)!=1:
        raise RuntimeError("Expected one skeleton")
    rig=rigs[0]
    ad=rig.animation_data
    if not ad or not ad.action or not ad.action_slot:
        raise ValueError("Missing imported animation")
    start,end=map(round,ad.action.frame_range)
    if len([a for a in bpy.data.actions if a not in initial_actions and not a.is_empty])!=1:
        raise ValueError("Expected one imported action")
    data=_capture(rig,[o for o in imported if o.type=='MESH'],start,end)
    report=compare(env["data"],data)
    if max(abs(a-b) for a,b in zip(ad.action.frame_range,env["range"]))>.001:
        report["errors"].append("timeline_shift")
        report["state"]="FAIL"
    report.update(sha256=env["sha256"],action=ad.action.name,import_range=[start,end],
                  source_range=env["range"],basis_fps=fps)
    return report


if __name__=="__main__":
    if '--' not in sys.argv:
        raise ValueError("Provide the isolated export directory")
    folder=Path(sys.argv[-1])
    result=readback(folder)
    with (folder/"readback.json").open("x",encoding="utf8") as fh:
        json.dump(result,fh,indent=2)
    if result['state']!="CHECKED":
        raise RuntimeError("FBX mismatch, see readback.json")
