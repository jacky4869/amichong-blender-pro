# SPDX-License-Identifier: GPL-3.0-or-later
"""Seam preparation for a disposable, bevelled precision.frame() export copy."""
def mark_frame_seams(ob, max_smooth_deg=46):
    """Use a four-corner cut and a rear longitudinal cut. Requires XZ trim with max Y back."""
    import bmesh, math
    import bpy
    if ob.type!='MESH' or ob.mode!='OBJECT' or ob.data.users!=1 or ob.modifiers:
        raise ValueError("Need a single-user static mesh copy after modifier evaluation")
    bm=bmesh.new()
    try:
        bm.from_mesh(ob.data)
        if not bm.faces or any(not e.is_manifold for e in bm.edges):
            raise ValueError("Expected a closed trim")
        lo=[min(v.co[k] for v in bm.verts) for k in range(3)]
        hi=[max(v.co[k] for v in bm.verts) for k in range(3)]
        size=min(hi[0]-lo[0],hi[2]-lo[2])
        def offsets(p):
            return (p.x-lo[0],hi[0]-p.x,p.z-lo[2],hi[2]-p.z)
        def side(face):
            dist=offsets(face.calc_center_median())
            return min(range(4),key=dist.__getitem__)
        back={}
        for e in bm.edges:
            a,b=e.link_faces
            e.seam=side(a)!=side(b)
            if e.calc_length()>size*.4 and all(abs(v.co.y-hi[1])<size*1e-5 for v in e.verts):
                back.setdefault(side(a),[]).append(e)
        if len(back)!=4:
            raise ValueError("Expected one continuous rear ledge on each rail")
        for edges in back.values():
            min(edges,key=lambda e:min(offsets(e.verts[0].co))).seam=True
        for e in bm.edges:
            if not e.seam and e.calc_face_angle(0)<math.radians(max_smooth_deg):
                e.smooth=True
        bm.to_mesh(ob.data)
    finally:
        bm.free()
    ob.data.update()
    mod=ob.modifiers.new("AMI_TrimNormals","WEIGHTED_NORMAL")
    mod.keep_sharp=True
    mod.weight=75
    with bpy.context.temp_override(object=ob,active_object=ob,selected_objects=[ob],selected_editable_objects=[ob]):
        if bpy.ops.object.modifier_apply(modifier=mod.name)!={"FINISHED"}:
            raise RuntimeError("Could not apply normals")
    bpy.context.view_layer.update()
    return sum(e.use_seam for e in ob.data.edges)
