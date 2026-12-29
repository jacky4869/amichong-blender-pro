# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline Blender regression test. Only factory startup in a separate process."""
import sys, json, pathlib, tempfile, traceback, inspect, runpy
import bpy
from pathlib import Path
if not bpy.app.background or bpy.data.filepath or "--factory-startup" not in sys.argv:
    raise RuntimeError("Use a disposable factory-startup background process")
sys.dont_write_bytecode=True
scripts=Path(__file__).resolve().parent
sys.path.insert(0,str(scripts))
import integration as api

out=Path(sys.argv[-1]).resolve()
out.mkdir(parents=True,exist_ok=False)
results={}
def save(key,data):
    results[key]=data
    (out/"results.json").write_text(json.dumps(results,indent=2,default=str,ensure_ascii=False),encoding="utf8")
    print("TEST",key,str(data)[:320],flush=True)

save("blender",bpy.app.version_string)
save("sources",api.verify())
fail={}
with api._imports():
    for key,src in {**api.EL,**api.BX}.items():
        try:
            m=api._load(src)
            if key in api.EL:
                assert callable(m.run)
            else:
                assert any(inspect.isfunction(fn) and fn.__module__==key for fn in vars(m).values())
        except Exception:
            fail[key]=traceback.format_exc()
save("import_errors",fail)
assert not fail,fail
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
plan=dict(status="ok",view_analysis={"front":"-Y"},risks=[],anatomy={"frame":"1.8m","latch":"right"},
          proportions=["width/height=1.5","depth=85mm","rail=55mm"],
          steps=[dict(id="S1",title="test envelope",objective="show handedness",
                      reference_features=["right latch"],required_inspections=["front","side"],
                      pass_criteria=["latch x>0.9m"])])
api.validate("plan",plan)
try:
    api.validate("plan",dict(plan,steps=[]))
    raise AssertionError("Accepted an empty plan")
except ValueError: pass

with api.session() as b:
    b.bx("bx_blockout","guard",scene=scene.name)
    group=b.bx("bx_blockout","collection","TEST_Blockout")
    bars=[((.055,.085,1.2),(.0275,.0425,.6)),((.055,.085,1.2),(1.7725,.0425,.6)),
          ((1.69,.085,.055),(.9,.0425,.0275)),((1.69,.085,.055),(.9,.0425,1.1725)),
          ((.032,.03,.13),(1.77,-.015,.56))]
    proxies=[b.bx("bx_blockout","box","TEST_B%d"%i,dim,loc,coll=group) for i,(dim,loc) in enumerate(bars)]
    names=[ob.name for ob in proxies]
    bpy.context.view_layer.update()
    assert proxies[-1].location.x>.9
    save("blockout_stats",b.el("mesh_stats",objects=names))
    for op in [lambda:b.el("apply_stack",objects=names),lambda:b.bx("bx_hardsurface","hard_surface_stack",proxies[0]),lambda:b.el("export_asset",objects=names)]:
        try:
            op()
            raise AssertionError("Operation must wait for user")
        except PermissionError:pass
    shots=runpy.run_path(str(scripts/"preview.py"))["preview"](names,out/"views",size=480)
    assert len(shots)==6
    ticket=api.card("fixture","v01",plan,names,[1800,115,1200],"-Y","latch right",dict(zip(api.PHOTOS,shots)))
    save("blockout",ticket)
    step=dict(status="pass",step_id="S1",next_action="advance",anchors_used=["right jamb"],
              inspections_done=["latch center","six views rendered"],screenshots=shots,
              reference_comparison=dict(matches=["handedness"],mismatches=[],proportion_checks=["1.5"]),
              remaining_differences=["proxy geometry only"])
    api.validate("build",step,"S1")
    assert all(not o.modifiers for o in proxies)
# Synthetic records in test memory only. No model job is approved by these tests.
mock=dict(decision="approved",quote="TEST ONLY",token=ticket["token"])
for t,r in [(ticket,None),(ticket,dict(mock,decision="revise")),(ticket,dict(mock,quote="")),
            (dict(ticket,blockout=dict(ticket["blockout"],version="v02")),mock)]:
    try:
        with api.session("detail",t,r):raise AssertionError("Accepted stale reply")
    except PermissionError:pass
save("rejections",7)

# A separate, unrelated precision fixture. No change or refinement of the blockout.
frame=runpy.run_path(str(scripts/"precision.py"))["frame"]
vs,fs=frame(1200,900,[(0,0),(48,0),(48,22),(32,22),(32,80),(0,80)])
me=bpy.data.meshes.new("Test_Trim")
me.from_pydata(vs,[],fs)
me.update()
ob=bpy.data.objects.new("SM_Test_Trim",me)
scene.collection.objects.link(ob)
obj=[ob.name]
bpy.context.view_layer.update()
with api.session("detail",ticket,mock) as s:
    for op in (lambda:s.el("apply_stack",objects=names),lambda:s.bx("bx_hardsurface","hard_surface_stack",proxies[0])):
        try:
            op()
            raise AssertionError("Changed original blockout")
        except ValueError:pass
    save("protected_originals",True)
    save("model",s.el("apply_stack",objects=obj,preset="midpoly",width=.0015,segments=3,triangulate=True,apply=True))
    save("shade",s.bx("bx_hardsurface","shading_audit",ob))
    save("frame_seams",runpy.run_path(str(scripts/"trim_uv.py"))["mark_frame_seams"](ob))
    save("uv",s.el("uv_pack",objects=obj,method="seams",res=1024,margin_px=5,shape="CONVEX"))
    save("kit",s.el("kit_check",objects=obj,grid=.1,pivot="corner",texture=1024))
    save("pbr",s.el("build_pbr_material",objects=obj,name="M_Test",color=[.3,.5,.7]))
    save("density",s.el("texel_density",objects=obj,res=1024))
    save("uv_scenario",s.bx("bx_uvbake","uv_qa",ob,tex_res=1024,analysis_res=1024))
    save("uv_flags",s.bx("bx_uvbake","uv_verdict",results["uv_scenario"]))
    save("final_shading",s.bx("bx_hardsurface","verdict",s.bx("bx_hardsurface","shading_audit",ob)))
    save("bake",s.el("bake_maps",low=ob.name,maps=["basecolor","roughness"],res=256,samples=1,margin_px=2,device="GPU",out=str(out/"maps")))
    assert results["bake"]["device"] in {"OPTIX","CUDA","HIP","METAL","ONEAPI"}
    save("view",s.bx("bx_review","review",obj,str(out/"review"),views=("front","threequarter"),modes=("matcap","wire"),res=400))
    checks={ob.name:dict(size_mm=[1200,80,900],slots=["M_Test"])}
    q=s.report(checks,limit=5000,texture=1024,hard_surface=True)
    save("qa",q)
    assert q["amichong"]["state"]!="FAIL",q
    assert q["amichong"]["triangles"]>48
    ob.scale.x=-1
    bpy.context.view_layer.update()
    bad=s.report(checks)
    assert bad["state"]=="FAIL" and "mirrored_world" in bad["amichong"]["objects"][ob.name]["errors"]
    save("negative_scale",bad["amichong"]["objects"][ob.name]["errors"])
    ob.scale.x=1
    bpy.context.view_layer.update()
    dest=str(out/"SM_Test_Trim.fbx")
    save("export",s.el("export_asset",objects=obj,preset="unreal",out=dest,no_anim=True))
    assert Path(dest).stat().st_size>1000
    # check_export replaces the test scene. Always run it last in this process.
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"export_source.blend"))
    re=s.el("check_export",file=dest,source_objects=obj,max_tris=5000,tolerance=.001)
    save("reimport",re)
    assert re["imported"]["tris"]==re["source"]["tris"]==672
    assert re["imported"]["materials"]==1 and not re["imported"]["missing_uv"]
    assert re["pass"] and re.get("ok",True)
    assert q["state"]=="CHECKED" and results["kit"]["pass"]
    assert not results["uv_flags"] and not results["final_shading"]
    assert all(Path(path).stat().st_size>0 for path in results["bake"]["maps"].values())
api.validate("final",dict(status="complete",next_action="complete",top_differences=["test fixture only"],missing_features=[],repair_steps=[],final_checks=["FBX QA"]))
save("smoke","OK")
