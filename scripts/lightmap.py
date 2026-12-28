# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate only UVMap_Lightmap on an independent delivery mesh, with exact UV0 comparison."""
from array import array
import hashlib
import math

import bpy

LIGHTMAP = "UVMap_Lightmap"


def coords(layer):
    values = array("f",[0.0]) * (2*len(layer.uv))
    layer.uv.foreach_get("vector",values)
    return values


def uv0_snapshot(objects):
    if isinstance(objects,str) or not objects:
        raise ValueError("Explicit mesh list required")
    snap = {}
    for name in objects:
        ob = bpy.context.view_layer.objects[name]
        if ob.type != "MESH" or not ob.data.uv_layers or ob.mode != "OBJECT":
            raise ValueError(f"{name}: supply surface UVs in Object Mode")
        layer = ob.data.uv_layers[0]
        if layer.name == LIGHTMAP:
            raise ValueError(f"{name}: UV0 cannot also be the lightmap")
        snap[name] = (layer.name,coords(layer))
    return snap


def verify_uv0(before):
    after = uv0_snapshot(list(before))
    checks = {}
    for n,(name,values) in before.items():
        new_name,actual = after[n]
        if name != new_name or values.tobytes() != actual.tobytes():
            raise ValueError(f"{n}: UV0 changed")
        checks[n] = dict(layer=name,loops=len(values)//2,identical=True,
                         sha256=hashlib.sha256(actual).hexdigest())
    return checks


def geometry_checks(me, layer):
    """Strict positive-area triangle intersections, including overlaps smaller than one pixel."""
    xy = coords(layer)
    if not xy or any(not math.isfinite(v) or v < -1e-7 or v > 1+1e-7 for v in xy):
        return ["non_finite_or_outside_01"]
    me.calc_loop_triangles()
    tris = []
    for face in me.loop_triangles:
        pts = [(xy[2*i],xy[2*i+1]) for i in face.loops]
        (x,y),(u,v),(s,t) = pts
        if abs((u-x)*(t-y)-(v-y)*(s-x)) <= 1e-14:
            return ["collapsed_triangle"]
        xx,yy = zip(*pts)
        tris.append((min(xx),max(xx),min(yy),max(yy),pts))
    if not tris:
        return ["no_triangles"]
    active = []
    attempts = 0
    for left,right,bottom,top,p in sorted(tris):
        attempts += len(active)
        if attempts > 4000000:
            return ["intersection_check_incomplete"]
        active = [r for r in active if r[0] > left]
        for _,low,high,q in active:
            if high <= bottom or top <= low:
                continue
            # Separating axes of both triangles. Shared edges do not count as overlap.
            for tri in (p,q):
                for i,(x,y) in enumerate(tri):
                    u,v = tri[i-1]
                    a,b = y-v,u-x
                    p0 = [a*xx+b*yy for xx,yy in p]
                    q0 = [a*xx+b*yy for xx,yy in q]
                    if min(max(p0),max(q0))-max(min(p0),min(q0)) <= 1e-14:
                        break
                else:
                    continue
                break
            else:
                return ["overlapping_triangles"]
        active.append((right,bottom,top,p))
    return []


def validate_settings(res, margin_px):
    if not isinstance(res,int) or res < 1 or not math.isfinite(margin_px) or not 0 <= margin_px < res/2:
        raise ValueError("Specify the Lightmap resolution and a feasible margin in pixels")


def inspect_layer(session, name, *, res, margin_px, index=None):
    """The margin is a project input. Measure it on the named layer, never on the active UV."""
    validate_settings(res,margin_px)
    ob = bpy.context.view_layer.objects[name]
    layers = ob.data.uv_layers
    idx = layers.find(LIGHTMAP)
    info = dict(name=name, layer=LIGHTMAP, index=idx, res=res, margin_px=margin_px)
    if idx < 1 or (index is not None and index!=idx):
        return dict(info,state="FAIL",errors=["missing_or_wrong_lightmap_channel"])
    graph = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(graph)
    me = ev.to_mesh(preserve_all_data_layers=True,depsgraph=graph)
    try:
        if me.uv_layers.find(LIGHTMAP)!=idx:
            return dict(info,state="FAIL",errors=["evaluated_channel_changed"])
        errors = geometry_checks(me,me.uv_layers[idx])
    finally:
        ev.to_mesh_clear()
    if errors and errors != ["intersection_check_incomplete"]:
        return dict(info,state="FAIL",errors=errors)
    qa = session.bx("bx_uvbake","uv_qa",ob,uv_map=LIGHTMAP,tex_res=res,gap_px=margin_px,
                    analysis_res=min(res,2048),evaluated=True)
    tile = qa["per_tile"].get(1001,{})
    border = tile.get("border_px")
    gap = qa["min_gap_px"]
    review = []
    if errors:
        review,errors = errors,[]
    if qa["tiles"]!=[1001] or qa["faces_crossing_tiles"] or qa["zero_area_faces"]:
        errors.append("out_of_bounds_or_collapsed")
    if qa["overlap_px_pct"] or qa["overlapping_island_pairs"] or qa["self_overlapping_islands"]:
        errors.append("overlap")
    if border is None or border < margin_px:
        errors.append("border_padding")
    if gap is not None and gap < margin_px:
        errors.append("island_padding")
    if qa["tiny_islands"]:
        review.append("tiny_islands")
    state = "FAIL" if errors else "REVIEW" if review else "CHECKED"
    return dict(info,state=state,errors=errors,review=review,analysis_res=min(res,2048),
                min_gap_px=tile.get("min_gap_px"),border_px=border,overlap_pct=qa["overlap_px_pct"],
                islands=qa["islands"],tiny_islands=qa["tiny_islands"])


def _pad(ob, bx, res, margin):
    """Repack only the temporary lightmap with a pixel-based border."""
    layers = ob.data.uv_layers
    layers.active = layers[LIGHTMAP]
    with bx.editable_faces([ob]):
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.select_all(action="SELECT")
        done = bpy.ops.uv.pack_islands(rotate=False,scale=True,shape_method="AABB",
                                       margin_method="FRACTION",margin=(margin+0.5)/res)
        if done != {"FINISHED"}:
            raise RuntimeError("Lightmap padding failed")


def _write(ob, values, active, render):
    me = ob.data
    layers = me.uv_layers
    if values is None:
        if LIGHTMAP in layers:
            layers.remove(layers[LIGHTMAP])
    else:
        layer = layers.get(LIGHTMAP) or layers.new(name=LIGHTMAP,do_init=False)
        if layer.name != LIGHTMAP:
            raise ValueError("Lightmap attribute name collision")
        layer.uv.foreach_set("vector",values)
    layers.active_index = active
    if render is not None:
        layers[render].active_render = True
    me.update()
    me.update_tag()


def generate(session, mod, names, res, margin_px):
    """Prepare and validate every temporary mesh before changing a single original layer."""
    validate_settings(res,margin_px)
    before = uv0_snapshot(names)
    if len(names)!=len(before):
        raise ValueError("Pass distinct mesh names")
    prepared,previous,checks = {},{},{}
    for name in names:
        ob = bpy.context.view_layer.objects[name]
        original = ob.data
        if ob.library or original.library or original.users > 1 or ob.override_library:
            raise ValueError(f"{name}: use a local single-user delivery copy")
        if LIGHTMAP in original.attributes and LIGHTMAP not in original.uv_layers:
            raise ValueError("Lightmap attribute name collision")
        layers = original.uv_layers
        active = layers.active_index
        render = next((uv.name for uv in layers if uv.active_render),None)
        previous[name] = (coords(layers[LIGHTMAP]) if LIGHTMAP in layers else None,active,render)
        tmp = original.copy()
        try:
            ob.data = tmp
            bpy.context.view_layer.update()
            report = mod.run(objects=[name],method="lightmap",res=res,margin_px=margin_px)
            if not report.get("ok") or LIGHTMAP not in tmp.uv_layers:
                raise RuntimeError("Lightmap creation failed")
            if margin_px:
                _pad(ob,mod.bx,res,margin_px)
            tmp.uv_layers.active_index = active
            tmp.update()
            tmp.update_tag()
            bpy.context.view_layer.update()
            verify_uv0({name:before[name]})
            checks[name] = inspect_layer(session,name,res=res,margin_px=margin_px)
            if checks[name]["state"]=="FAIL":
                raise ValueError(f"Lightmap QA failed on copy: {checks[name]}")
            prepared[name] = coords(tmp.uv_layers[LIGHTMAP])
        finally:
            ob.data = original
            if tmp.users == 0:
                bpy.data.meshes.remove(tmp)
            bpy.context.view_layer.update()
    changed = []
    try:
        for name in names:
            changed.append(name)
            ob = bpy.context.view_layer.objects[name]
            _write(ob,prepared[name],*previous[name][1:])
            if coords(ob.data.uv_layers[LIGHTMAP]).tobytes() != prepared[name].tobytes():
                raise RuntimeError("Lightmap transfer mismatch")
        bpy.context.view_layer.update()
        verified = verify_uv0(before)
    except Exception:
        for name in reversed(changed):
            _write(bpy.context.view_layer.objects[name],*previous[name])
        bpy.context.view_layer.update()
        raise
    warnings = [name for name in names if checks[name]["state"]!="CHECKED"]
    return dict(ok=True,method="lightmap",state="REVIEW" if warnings else "CHECKED",
                objects={n:dict(uv_maps=list(bpy.context.view_layer.objects[n].data.uv_layers.keys()))
                         for n in names},uv0=verified,lightmaps=checks,warnings=warnings)
