# SPDX-License-Identifier: GPL-3.0-or-later
"""Explicitly scoped animation copies. For plain FK quaternion controls, never force a Rigify mode."""
import math
import hashlib
import json
from contextlib import contextmanager
from pathlib import Path


def blocking(brief, rig, revision, previews):
    """Bind the review request to a specific saved revision and preview bytes."""
    import bpy
    if not bpy.data.filepath or bpy.data.is_dirty or not revision or not previews:
        raise ValueError("Save the exact blocking revision and provide previews")
    def digest(p):
        p=Path(p)
        if not p.is_file() or not p.stat().st_size:
            raise ValueError("Missing evidence")
        return hashlib.sha256(p.read_bytes()).hexdigest()
    card=dict(rig=rig.name,revision=revision,brief=brief,blend=digest(bpy.data.filepath),
              previews=[digest(p) for p in previews])
    key=hashlib.sha256(json.dumps(card,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    return dict(state="WAIT_FOR_USER",card=card,token=key)


class Work:
    """Only changes its own new armature and action. Discard the copy on a failed build."""
    def __init__(self,source,name,*,purpose,ticket=None,reply=None,scope=None):
        import bpy
        if not bpy.app.background or bpy.context.mode!="OBJECT":
            raise RuntimeError("Use background Blender in Object mode")
        if source.type!="ARMATURE" or not name or bpy.data.objects.get(name) or source.library:
            raise ValueError("Use a local source rig and a unique new name")
        if purpose=="approved":
            if not (ticket and reply and reply.get("decision")=="approved"
                    and reply.get("token")==ticket["token"] and str(reply.get("quote","")).strip()):
                raise PermissionError("Require the actual user decision on this blocking")
            card=ticket["card"]
            key=hashlib.sha256(json.dumps(card,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
            if (source.name!=card["rig"] or key!=ticket["token"] or not bpy.data.filepath
                    or bpy.data.is_dirty
                    or hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()!=card["blend"]):
                raise PermissionError("Blocking changed")
        elif purpose=="existing":
            if not scope or not all(k in source.pose.bones for k in scope):
                raise PermissionError("Specify existing target controls")
        elif purpose!="blocking":
            raise ValueError("Unknown phase")
        self.scope=set(scope) if purpose=="existing" else set(source.pose.bones.keys())
        self.purpose=purpose
        ad=source.animation_data
        if ad and (ad.nla_tracks or ad.drivers or (ad.action and len(ad.action.slots)!=1)):
            raise ValueError("Use a prepared single-action FK copy without drivers or NLA")
        ob=source.copy()
        ob.data=source.data.copy()
        ob.name=name
        bpy.context.scene.collection.objects.link(ob)
        if ad and ad.action:
            ob.animation_data.action=ad.action.copy()
            ob.animation_data.action_slot=ob.animation_data.action.slots[0]
        self.rig=ob
        self.source=source
        bpy.context.view_layer.update()

    def _control(self,k):
        if k not in self.scope or self.rig==self.source or self.rig.data==self.source.data:
            raise PermissionError("Out of scope")
        ad=self.rig.animation_data
        src=self.source.animation_data
        if ad and ad.action and ((src and ad.action==src.action) or ad.action.users-int(ad.action.use_fake_user)>1):
            raise PermissionError("Shared action")
        b=self.rig.pose.bones[k]
        if b.rotation_mode!="QUATERNION":
            raise ValueError("Map quaternion controls on the working rig")
        return b

    def _polish(self):
        if self.purpose=="blocking":
            raise PermissionError("Stop at blocking and request review")

    @contextmanager
    def _at(self,f):
        import bpy
        sc=bpy.context.scene
        pos=sc.frame_current,sc.frame_subframe
        try:
            sc.frame_set(f)
            yield
        finally:
            sc.frame_set(pos[0],subframe=pos[1])

    def key(self,bone,f,*,axis="X",degrees=None,loc=None,quat=None):
        """Local channels. Use explicit keys at anticipation, passing, impact and recovery."""
        from mathutils import Quaternion
        b=self._control(bone)
        if (degrees is not None and quat is not None) or (degrees is None and quat is None and loc is None):
            raise ValueError("Supply one rotation form or a location")
        with self._at(f):
            if loc is not None:
                b.location=loc
                b.keyframe_insert("location",frame=f)
            if degrees is not None or quat is not None:
                q=Quaternion(axis_vector(axis),math.radians(degrees)) if quat is None else Quaternion(quat)
                q.normalize()
                if q.dot(b.rotation_quaternion)<0:
                    q.negate()
                b.rotation_quaternion=q
                b.keyframe_insert("rotation_quaternion",frame=f)
            if self.purpose=="blocking":
                from bpy_extras.anim_utils import action_get_channelbag_for_slot
                ad=self.rig.animation_data
                bag=action_get_channelbag_for_slot(ad.action,ad.action_slot)
                for curve in bag.fcurves:
                    if curve.data_path in (b.path_from_id("location"),b.path_from_id("rotation_quaternion")):
                        for k in curve.keyframe_points:
                            if abs(k.co.x-f)<1e-5:
                                k.interpolation="CONSTANT"
                        curve.update()

    def spline(self, controls, *, interpolation="BEZIER"):
        """Change only the requested blocking transform channels on the independent action."""
        self._polish()
        from bpy_extras.anim_utils import action_get_channelbag_for_slot
        ad=self.rig.animation_data
        if not ad or not ad.action_slot or interpolation not in ("BEZIER","LINEAR"):
            raise ValueError("Need keyed controls and a spline policy")
        paths={self._control(k).path_from_id(d) for k in controls for d in ("location","rotation_quaternion")}
        bag=action_get_channelbag_for_slot(ad.action,ad.action_slot)
        count=0
        for fc in bag.fcurves:
            if fc.data_path in paths:
                for key in fc.keyframe_points:
                    key.interpolation=interpolation
                    if interpolation=="BEZIER":
                        key.handle_left_type=key.handle_right_type="AUTO_CLAMPED"
                    count+=1
                fc.update()
        if count==0:
            raise ValueError("No matching transform keys")
        return count

    def follow(self,controls,keys):
        """Author FK offsets. controls are (bone, local axis, frame delay, gain)."""
        self._polish()
        if not controls or not keys:
            raise ValueError("Missing chain")
        for b,axis,delay,gain in controls:
            self._control(b)
            if not isinstance(delay,int):
                raise ValueError("Integer offsets in frames")
            axis_vector(axis)
        for b,axis,delay,gain in controls:
            for f,deg in keys:
                self.key(b,f+delay,axis=axis,degrees=deg*gain)

    def coordinate(self,pelvis,chest,head,poses,*,axis="Y",stability=.65):
        """Explicit relative pelvic/chest angles. Preserve a fraction of pre-edit head orientation."""
        import bpy
        self._polish()
        if not 0<=stability<=1 or len({pelvis,chest,head})!=3:
            raise ValueError("Specify different links and a stability blend")
        for k in (pelvis,chest,head):
            self._control(k)
        controls={}
        for f,_,_ in poses:
            with self._at(f):
                controls[f]={k:self.rig.pose.bones[k].matrix_basis.to_quaternion() for k in (pelvis,chest,head)}
                controls[f]["desired_world"]=(self.rig.matrix_world @ self.rig.pose.bones[head].matrix).to_quaternion()
        from mathutils import Quaternion
        for f,p,c in poses:
            for k,deg in ((pelvis,p),(chest,c)):
                q=controls[f][k] @ Quaternion(axis_vector(axis),math.radians(deg))
                self.key(k,f,quat=q)
            with self._at(f):
                h=self.rig.pose.bones[head]
                h.rotation_quaternion=controls[f][head]
                bpy.context.view_layer.update()
                m=self.rig.matrix_world @ h.matrix
                target=m.to_quaternion().slerp(controls[f]["desired_world"],stability)
                from mathutils import Matrix
                h.matrix=self.rig.matrix_world.inverted() @ Matrix.LocRotScale(m.translation,target,m.to_scale())
                q=h.rotation_quaternion.copy()
            self.key(head,f,quat=q)

    def plant(self,thigh,shin,start,end,world_point,*,pole=None,pole_deg=0):
        """Pin the ankle via a two-link leg. Match the solved FK pose on both boundary keys."""
        import bpy
        from mathutils import Vector
        self._polish()
        upper,lower=self._control(thigh),self._control(shin)
        if lower.parent!=upper or start>=end or not lower.bone.use_connect:
            raise ValueError("Connected two-link chain and ordered contact frames required")
        if any(c.type=='IK' and not c.mute for c in lower.constraints):
            raise ValueError("Map existing IK controls separately")
        target=bpy.data.objects.new(self.rig.name+" ankle pin",None)
        bpy.context.scene.collection.objects.link(target)
        target.location=Vector(world_point)
        c=lower.constraints.new("IK")
        c.target=target
        c.chain_count=2
        c.use_stretch=False
        if pole is not None:
            c.pole_target=pole
            c.pole_angle=math.radians(pole_deg)
        for f,w in ((start-1,0.),(start,1.),(end,1.),(end+1,0.)):
            c.influence=w
            c.keyframe_insert("influence",frame=f)
        for f in (start,end):
            with self._at(f):
                bpy.context.view_layer.update()
                solved=[p.matrix.copy() for p in (upper,lower)]
                c.mute=True
                try:
                    for b,m in zip((upper,lower),solved):
                        old=b.rotation_quaternion.copy()
                        b.matrix=m
                        if b.rotation_quaternion.dot(old)<0:
                            b.rotation_quaternion.negate()
                        b.keyframe_insert("rotation_quaternion",frame=f)
                        bpy.context.view_layer.update()
                finally:
                    c.mute=False
        return target,c

    def lock(self,hand,socket,first,last):
        """Pin an independent hand IK control to an aligned world-space prop marker."""
        self._polish()
        b=self._control(hand)
        if first>=last or socket==self.rig or socket.parent==self.rig or b.bone.use_connect:
            raise ValueError("Use a free IK control and independent socket")
        con=b.constraints.new("COPY_TRANSFORMS")
        con.target=socket
        con.owner_space=con.target_space="WORLD"
        for f,w in ((first-1,0.),(first,1.),(last,1.),(last+1,0.)):
            con.influence=w
            con.keyframe_insert("influence",frame=f)
        return con


def axis_vector(axis):
    return {"X":(1,0,0),"Y":(0,1,0),"Z":(0,0,1)}[axis]
