# SPDX-License-Identifier: GPL-3.0-or-later
"""Run only in a new, factory-startup background Blender. Synthetic fixtures, no project assets."""
import sys
from pathlib import Path
import bpy
import copy
import hashlib
import json
import traceback

if (not bpy.app.background or bpy.data.filepath or "--factory-startup" not in sys.argv
        or "--" not in sys.argv or not __debug__):
    raise RuntimeError("Requires a factory background test process and a fresh output folder")
sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import integration as api

out = Path(sys.argv[-1]).resolve()
out.mkdir(exist_ok=False,parents=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 1.0
result = {"blender":bpy.app.version_string, "verify":api.verify(), "passed":{}, "failed":{}}


def record():
    (out/"production.json").write_text(json.dumps(result,indent=2,default=str,ensure_ascii=False),encoding="utf8")


def case(name):
    def run(test):
        try:
            result["passed"][name] = test()
            print("PASS",name,flush=True)
        except Exception:
            result["failed"][name] = traceback.format_exc()
            print("FAIL",name,result["failed"][name],flush=True)
        record()
        return test
    return run


def refuses(fn,typ=ValueError):
    try:
        fn()
    except typ:
        return
    raise AssertionError("Unsafe operation unexpectedly allowed")


def cube(label,center=(0,0,0.5),size=1,mat=None):
    bpy.ops.mesh.primitive_cube_add(size=size,location=center)
    ob = bpy.context.object
    ob.name = label
    if mat is not None:
        ob.data.materials.append(mat)
    bpy.context.view_layer.update()
    return ob


# This regression fixture uses a synthetic credential. Never save or return it.
fixture = {"objects":["TEST_PROTECTED"],"version":"TEST_ONLY"}
ticket = {"blockout":fixture,"token":api._digest(fixture),"state":"WAIT_FOR_USER"}
reply = {"decision":"approved","token":ticket["token"],"quote":"TEST ONLY"}
def detail():
    return api.session("detail",ticket,reply)


@case("01_uv0")
def test_uv0():
    ob = cube("SM_Authored")
    layer = ob.data.uv_layers[0]
    layer.name = "UV0_Trim"
    for item in layer.uv:
        item.vector.x = 3 + item.vector.x*.2
    ob.data.uv_layers.new(name="Decal")
    ob.data.uv_layers.active_index = 1
    with api.session("delivery",targets=[ob.name]) as s:
        before = s.uv0_snapshot([ob.name])
        original = [tuple(item.vector) for item in ob.data.uv_layers[1].uv]
        lm = s.el("uv_pack",objects=[ob.name],method="lightmap",res=256,margin_px=2)
        assert lm["state"]=="CHECKED" and lm["uv0"][ob.name]["identical"],lm
        assert ob.data.uv_layers.active_index==1
        assert [tuple(item.vector) for item in ob.data.uv_layers[1].uv]==original
        assert ob.data.uv_layers[2].name=="UVMap_Lightmap"
        s.verify_uv0(before)
        ob.data.uv_layers[0].uv[1].vector.x += .001
        refuses(lambda:s.verify_uv0(before))
        refuses(lambda:s.el("uv_pack",objects=[ob.name],method="smart"),PermissionError)
        refuses(lambda:s.el("apply_stack",objects=[ob.name]),PermissionError)
        refuses(lambda:s.uv0_snapshot(["Cube"]))
        return lm["uv0"]


@case("02_lightmap")
def test_lightmap():
    ob = cube("SM_Lightmap")
    with detail() as s:
        fn = lambda: s.el("uv_pack",objects=[ob.name],method="lightmap",res=256,margin_px=2)
        before = s.uv0_snapshot([ob.name])
        lm = fn()
        again = fn()
        assert len(ob.data.uv_layers)==2 and again["state"]=="CHECKED"
        s.verify_uv0(before)
        refuses(lambda:s.el("uv_pack",objects=[ob.name],lightmap=True))
        assert s.lightmap_qa(ob.name,res=256,margin_px=2,index=0)["state"]=="FAIL"
        assert s.lightmap_qa(ob.name,res=256,margin_px=60,index=1)["state"]=="FAIL"
        plan = {ob.name:dict(res=256,margin_px=2,index=1)}
        r = s.report({ob.name:{}},lightmaps=plan)
        assert r["lightmaps"][ob.name]["state"]=="CHECKED",r
        lay = ob.data.uv_layers[1]
        for i in range(4):
            lay.uv[4+i].vector = lay.uv[i].vector
        ob.data.update()
        ob.data.update_tag()
        bad = s.lightmap_qa(ob.name,res=256,margin_px=2)
        assert "overlapping_triangles" in bad["errors"],bad
        lay.uv[0].vector.x = -1
        ob.data.update()
        ob.data.update_tag()
        assert s.lightmap_qa(ob.name,res=256,margin_px=2)["state"]=="FAIL"
        bare = cube("SM_NoUV")
        bare.data.uv_layers.remove(bare.data.uv_layers[0])
        refuses(lambda:s.el("uv_pack",objects=[bare.name],method="lightmap",res=128,margin_px=2))
        assert not bare.data.uv_layers
        linked = ob.copy()
        scene.collection.objects.link(linked)
        refuses(fn)
        assert ob.data == linked.data
        s.verify_uv0(before)
        linked.data = ob.data.copy()
        old = ob.data
        refuses(lambda:s.el("uv_pack",objects=[bare.name,ob.name],method="lightmap",res=128,margin_px=2))
        assert ob.data==old and not bare.data.uv_layers
        s.verify_uv0(before)
        return [lm["lightmaps"],bad]


@case("03_modifier")
def test_stack():
    ob = cube("SM_Stack")
    ob.modifiers.new("Existing","MIRROR")
    with detail() as s:
        row = s.el("apply_stack",objects=[ob.name],apply=True)
        assert not row["ok"] and row["state"]=="REVIEW" and "Existing" in str(row["skipped"]),row
        assert ob.modifiers[0].name=="Existing" and len(ob.modifiers)>1
        r = s.report({ob.name:{}})
        assert ob.name in r["skipped_modifiers"] and r["state"]!="CHECKED"
        clean = cube("SM_Clean")
        good = s.el("apply_stack",objects=[clean.name],apply=True)
        assert good["ok"] and not good["skipped"] and not clean.modifiers
        return row["skipped"]


@case("04_mirror_normals")
def test_mirror():
    ob = cube("SM_Flip")
    ob.scale.x = -1
    with detail() as s:
        r = s.report({ob.name:{}})
        assert r["state"]=="FAIL" and r["mirror_normals"][ob.name]["mirrored_world"]
        s.el("kit_check",objects=[ob.name],fix=True)
        r = s.report({ob.name:{}})
        row = r["mirror_normals"][ob.name]
        assert not row["negative_axes"] and row["inward_shells"]==0 and not row["mirrored_world"],row
        ob.data.flip_normals()
        ob.data.update()
        bad = s.report({ob.name:{}})
        assert bad["mirror_normals"][ob.name]["inward_shells"]==1 and bad["state"]!="CHECKED"
        return dict(after_fix=row,detected=bad["mirror_normals"][ob.name])


@case("05_contacts")
def test_contacts():
    wall = cube("SM_Main",(0,0,1),2)
    bar = cube("Bracket",(1.5,0,1))
    sign = cube("Sign",(2.5,0,1))
    checks = {o.name:{} for o in (wall,bar,sign)}
    with api.session("inspect") as s:
        a = s.report(checks,main=wall.name,contact_mm=.1)
        assert a["contacts"]["state"]=="CHECKED",a
        for item in (bar,sign):
            item.location.x += .02
        b = s.report(checks,main=wall.name,contact_mm=.1)
        assert b["state"]=="FAIL" and b["contacts"]["disconnected"]==["Bracket","Sign"],b
        assert any(f.get("touching_parts")==2 for f in b["el4cteo"]["floating"]),b
        return [a["contacts"],b["contacts"]]


@case("06_disabled_counts")
def test_counts():
    ob = cube("SM_Hidden")
    ob.modifiers.new("Subd","SUBSURF").levels = 2
    ob.hide_viewport = True
    with api.session("inspect") as s:
        r = s.report({ob.name:{}})
        counts = [r["mesh_stats"]["total_tris"],r["amichong"]["triangles"],
                  r["el4cteo"]["objects"][ob.name]["tris"]]
        assert counts==[192]*3 and ob.hide_viewport and not r["count_mismatch"],r
        refuses(lambda:s.el("scene_audit",objects=[ob.name],fix=["scale"]),PermissionError)
        refuses(lambda:s.report({ob.name:{"invalid":True}}))
        assert ob.hide_viewport
        return counts


@case("08_materials")
def test_materials():
    mat = bpy.data.materials.new("M_Frame")
    a = cube("SM_MatA",mat=mat)
    b = cube("SM_MatB",(1,0,.5),mat=mat)
    other = mat.copy()
    b.data.materials.append(other)
    b.data.materials.append(mat)
    b.data.polygons[1].material_index=1
    with api.session("inspect") as s:
        r = s.report({a.name:{},b.name:{}})
        found = r["materials"]
        assert found["shared"][mat.name]==[a.name,b.name] and r["state"]!="CHECKED"
        assert other.name in found["duplicate_candidates"][mat.name]
        assert found["repeated_slots"][b.name]==[mat.name]
        assert b.material_slots[1].material==other
        return found


@case("09_bake_protection")
def test_bake():
    mat = bpy.data.materials.new("M_Bake")
    if not mat.node_tree:
        mat.use_nodes=True
    ob = cube("SM_Bake",mat=mat)
    with api.session("delivery",targets=[ob.name]) as s:
        fn = lambda:s.el("bake_maps",low=ob.name,maps=["roughness"],out=str(out/"bakes"),
                         res=32,samples=1,margin_px=2,device="GPU")
        a = fn()
        assert a["device"] in {"OPTIX","CUDA","HIP","METAL","ONEAPI"}
        p = Path(a["maps"]["roughness"])
        digest = lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
        old = digest(p)
        mat.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value=.1
        b = fn()
        q = Path(b["maps"]["roughness"])
        assert q.is_file() and b["versioned"] and q!=p and p.name==q.name and digest(p)==old
        assert digest(q)!=old
        assert b["device"] == a["device"]
        return dict(first=p.name,second=q.relative_to(out).as_posix(),first_unchanged=True,device=a["device"])


@case("10_lod")
def test_lod():
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12)
    ob = bpy.context.object
    ob.name = "SM_Family"
    with detail() as s:
        start = s.el("make_lods",objects=[ob.name],ratios=[.5,.2])
        assert start["state"]=="CHECKED",start
        for level in (1,2):
            target = bpy.data.objects[f"SM_Family_LOD{level}"]
            assert target.hide_get() and target.hide_render
            row = s.el("mesh_stats",objects=[target.name])
            assert row["total_tris"]==start["chains"][ob.name]["triangles"][f"LOD{level}"]
            assert target.hide_get() and target.hide_render
        short = s.el("make_lods",objects=[ob.name],ratios=[.5])
        audit = short["chains"][ob.name]
        assert audit["state"]=="REVIEW" and audit["stale"]==["SM_Family_LOD2"],audit
        assert bpy.data.objects.get("SM_Family_LOD2")
        lod1 = bpy.data.objects["SM_Family_LOD1"]
        lod1.data = ob.data.copy()
        bad = s.lod_audit(ob.name,3)
        assert lod1.hide_get() and lod1.hide_render
        assert bad["state"]=="FAIL" and bad["non_decreasing"]==[1] and bad["missing"]==[3],bad
        return [start["chains"],audit,bad]


# Last test only. check_export resets this disposable process's scene.
@case("07_fbx")
def test_fbx():
    ob = cube("SM_Delivery",(3,2,1))
    ob.data.materials.append(bpy.data.materials.new("M_First"))
    ob.data.materials.append(bpy.data.materials.new("M_Second"))
    ob.data.polygons[-1].material_index = 1
    ob.data.update()
    name = ob.name
    helper = bpy.data.objects.new("TEST_Helper",None)
    scene.collection.objects.link(helper)
    helper.parent = ob
    bpy.context.view_layer.update()
    blocked = out/"must_not_export.fbx"
    with api.session("delivery",targets=[name,helper.name]) as s:
        for requested in ([name],[name,helper.name]):
            refuses(lambda:s.el("export_asset",objects=requested,preset="unreal",no_anim=True,out=str(blocked)))
        assert not blocked.exists()
    # Deliberately author a contaminated FBX for the negative readback test.
    with detail() as d:
        extra = d.el("export_asset",objects=[name],preset="unreal",no_anim=True,
                     out=str(out/"with_helper.fbx"))["files"][0]
        assert helper.name in extra["objects"]
    helper.parent = None
    bpy.context.view_layer.update()
    with api.session("delivery",targets=[name]) as s:
        rec = s.el("export_asset",objects=[name],preset="unreal",no_anim=True,out=str(out/"two_slots.fbx"))
        assert rec["ok"],rec
        src = rec["files"][0]
        expected = src["expected_meshes"]
        assert expected[name]["slots"]==["M_First","M_Second"]
        row = bpy.data.objects.new("TEST_Offset",None)
        scene.collection.objects.link(row)
        row.location = (8,0,1)
        ob.parent = row
        bpy.context.view_layer.update()
        origin = tuple(ob.location)
        per_file = s.el("export_asset",objects=[name],preset="unreal",batch=True,no_anim=True,
                        out=str(out/"batch"/"any.fbx"))["files"][0]
        assert tuple(ob.location)==origin
        batch_expected = per_file["expected_meshes"]
        assert batch_expected[name]["pivot_mm"]==[0.0]*3
        contaminated = s.el("check_export",file=extra["file"],expected_meshes=extra["expected_meshes"])
        assert not contaminated["pass"] and "TEST_Helper:non_mesh" in contaminated["errors"],contaminated
        batch = s.el("check_export",file=per_file["file"],expected_meshes=batch_expected,tol_mm=.1)
        assert batch["pass"] and batch["round_trip"]["state"]=="CHECKED",batch
        r = s.el("check_export",file=src["file"],expected_meshes=expected,tol_mm=.1)
        assert r["pass"] and r["round_trip"]["state"]=="CHECKED",r
        bad = copy.deepcopy(expected)
        bad[name]["pivot_mm"][0]+=5
        bad[name]["size_mm"][2]+=2
        bad[name]["slots"].reverse()
        diffs = s._local("production").compare_fbx(bad,r["round_trip"]["imported"],.1)
        assert diffs["state"]=="FAIL" and set(diffs["errors"])=={name+":"+k for k in ("size_mm","pivot_mm","slots")}
        return dict(good=r["round_trip"],non_mesh_blocked=contaminated["errors"],
                    batch_pivot=batch["round_trip"]["imported"][name]["pivot_mm"],
                    detected=diffs["errors"])


assert not result["failed"] and len(result["passed"])==10, list(result["failed"])
result["status"]="OK"
record()
print("PRODUCTION QA 10/10",flush=True)
