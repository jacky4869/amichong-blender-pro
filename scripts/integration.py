# SPDX-License-Identifier: GPL-3.0-or-later
"""Self-contained, offline adapter for Blender 5.3 and Codex. No automatic worker or installer."""
import hashlib
import importlib
import inspect
import json
import runpy
import sys
from pathlib import Path
from contextlib import contextmanager
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent / "assets" / "BlenderSources"
LOCK = json.loads((ROOT/"sources.lock.json").read_text(encoding="utf8"))
FILES = {f["local"]:f for f in LOCK["files"]}
GUIDES = {Path(k).parent.name:ROOT/k for k in FILES if k.endswith("/SKILL.md")}
EL = {Path(k).stem:ROOT/k for k in FILES if k.startswith("el4cteo/skills/") and
      "/scripts/" in k and k.endswith(".py") and Path(k).stem not in ("_bpyx","run_in_blender","track_camera")}
BX = {Path(k).stem:ROOT/k for k in FILES if k.startswith("scenario/") and "/scripts/" in k
      and Path(k).name.startswith("bx_") and k.endswith(".py")}
SUPER = GUIDES["blender-superskill"].parent/"scripts"/"blender_orchestrator.py"
PHOTOS = ("front","back","left","right","top","three_quarter")


def verify():
    """核對固定版本的全部來源，避免檔案遺失後誤回報已執行。"""
    for k,f in FILES.items():
        raw=(ROOT/k).read_bytes()
        if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=f["sha"]:
            raise ValueError("Source mismatch: "+k)
    return dict(files=len(FILES), guides=len(GUIDES), el=len(EL), scenario=len(BX),
                commits={r["name"]:r["ref"] for r in LOCK["repos"]})


@contextmanager
def _imports():
    # 避免不同插件的同名模組互相污染。只在 Blender 主執行緒短期載入。
    old=sys.path[:]
    cache={k:sys.modules.pop(k) for k in set(BX)|set(EL)|{"_bpyx","blender_orchestrator"} if k in sys.modules}
    bytecode=sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode=True
        paths=[SUPER.parent]+sorted({p.parent for p in [*EL.values(),*BX.values()]})
        sys.path[:0]=[str(p) for p in paths]
        yield
    finally:
        sys.path[:]=old
        for k in set(BX)|set(EL)|{"_bpyx","blender_orchestrator"}:
            sys.modules.pop(k,None)
        sys.modules.update(cache)
        sys.dont_write_bytecode=bytecode


def _load(p):
    m=importlib.import_module(p.stem)
    if Path(m.__file__).resolve()!=p.resolve():
        raise RuntimeError("Unexpected module path: "+p.stem)
    return m


def _digest(data):
    return hashlib.sha256(json.dumps(data,ensure_ascii=False,sort_keys=True,
                                     allow_nan=False).encode()).hexdigest()


def validate(kind, data, step_id=None):
    """Run SuperSkill's original validators, not its external Codex launcher."""
    verify()
    with _imports():
        m=_load(SUPER)
        if kind=="plan":
            errors=m.validate_plan(data)
            ok=data.get("status")=="ok"
        elif kind=="build":
            errors=m.validate_build(data,step_id)
            ok=bool(step_id) and data.get("status")=="pass" and data.get("next_action")=="advance"
        elif kind=="final":
            errors=m.validate_final_review(data)
            ok=data.get("status")=="complete" and data.get("next_action")=="complete"
        else:
            raise ValueError(kind)
        if errors or not ok:
            raise ValueError(errors or ["Blocked or requires repair"])
    return True


def card(asset, version, plan, names, size_mm, front, landmark, views):
    """由操作者確認實際看過六視圖後建立確認單，無自動核准。"""
    validate("plan",plan)
    if not all(isinstance(t,str) and t.strip() for t in (asset, version, front, landmark)):
        raise ValueError("Identify asset, version, orientation and landmark")
    if isinstance(names,str) or not names or len(set(names))!=len(names):
        raise ValueError("Supply distinct blockout objects")
    if len(size_mm)!=3 or min(size_mm)<=0 or set(views)!=set(PHOTOS) or not all(views.values()):
        raise ValueError("Supply XYZ dimensions and six identified views")
    data=dict(asset=asset,version=version,objects=list(names),size_mm=list(size_mm),
              front=front,landmark=landmark,views=dict(views),plan_hash=_digest(plan))
    return dict(blockout=data,token=_digest(data),state="WAIT_FOR_USER")


def _approved(ticket, reply):
    if not ticket or not reply:
        return False
    token=_digest(ticket["blockout"])
    return (ticket.get("state")=="WAIT_FOR_USER" and ticket.get("token")==token
            and reply.get("token")==token and reply.get("decision")=="approved"
            and isinstance(reply.get("quote"),str) and bool(reply["quote"].strip()))


class _Session:
    def __init__(self,stage,ticket,reply,targets=None):
        if stage not in ("blockout","detail","inspect","delivery"):
            raise ValueError(stage)
        if stage=="delivery" and (not isinstance(targets,(list,tuple)) or not targets or
                                  any(not isinstance(n,str) or not n for n in targets)):
            raise ValueError("Existing delivery meshes must be named explicitly")
        self.targets=set(targets or ())
        if stage=="detail" and not _approved(ticket,reply):
            raise PermissionError("Wait for explicit user approval of this blockout version")
        self.stage=stage
        self.protected=set(ticket["blockout"]["objects"]) if ticket else set()
        self.mods={}
        self.modifier_results={}

    def _local(self,script):
        path=HERE/(script+".py")
        if path not in self.mods:
            self.mods[path]=SimpleNamespace(**{k:v for k,v in runpy.run_path(str(path)).items()
                                              if not k.startswith("__")})
        return self.mods[path]

    def _scope(self,names):
        if self.stage=="delivery" and not set(names)<=self.targets:
            raise ValueError("Outside the specified delivery meshes")

    def _module(self,path):
        if path not in self.mods:
            self.mods[path]=_load(path)
        return self.mods[path]

    def _permit(self,tool,fn=""):
        if self.stage=="detail":
            return
        if self.stage=="delivery" and tool in {"uv_pack","bake_maps","export_asset","check_export"}:
            return
        if self.stage in {"inspect","delivery"} and (
            (tool=="bx_uvbake" and fn in {"uv_qa","uv_verdict","texel_density"})
            or (tool=="bx_hardsurface" and fn in {"shading_audit","verdict","tri_count"})
        ):
            return
        if tool in {"mesh_stats","env_report","qa_check","scene_audit","bx_audit","bx_review"}:
            if tool=="bx_audit" and fn not in {"deliverable","audit","verdict","fidelity"}:
                raise PermissionError(fn)
            if tool=="bx_review" and fn!="review":
                raise PermissionError(fn)
            return
        if self.stage=="blockout" and tool=="bx_blockout" and fn in {"guard","collection","box"}:
            return
        raise PermissionError("This operation needs an approved detail session: "+tool)

    def el(self,tool,**kw):
        self._permit(tool)
        import bpy
        if tool in {"batch_process","check_export","check_addon"} and not bpy.app.background:
            raise RuntimeError("Run this tool in a disposable background Blender")
        if tool=="scene_audit" and kw.get("fix") and self.stage!="detail":
            raise PermissionError("Read-only scene audit")
        mod=self._module(EL[tool])
        fn=mod.run
        params=inspect.signature(fn).parameters
        if "objects" in params and not kw.get("objects") and not (tool=="export_asset" and kw.get("collection")):
            raise ValueError("Explicit object names required")
        for key in ("objects","cutters","low","high","cage","source_objects"):
            ns=kw.get(key) or []
            ns=[ns] if isinstance(ns,str) else ns
            self._scope(ns)
            if self.protected.intersection(ns):
                raise ValueError("Use a working copy of the approved blockout")
        if self.stage=="delivery":
            if tool=="uv_pack" and kw.get("method")!="lightmap":
                raise PermissionError("This session can only add a separate lightmap")
            if tool=="export_asset":
                if kw.get("collection") or kw.get("preset")!="unreal":
                    raise ValueError("Name the static meshes explicitly and use preset=unreal")
                bpy.context.view_layer.update()
                group=mod._gather(kw["objects"],None)
                if {o.name for o in group}!=set(kw["objects"]) or any(o.type!="MESH" for o in group):
                    raise ValueError("Static delivery includes a helper or an unlisted child. Isolate the named meshes")
            if tool=="check_export":
                self._scope((kw.get("expected_meshes") or {}).keys())
        if tool=="check_export":
            expected=kw.pop("expected_meshes",None)
            tol_mm=kw.pop("tol_mm",0.1)
        if not any(v.kind==v.VAR_KEYWORD and v.name!="_" for v in params.values()):
            extra=set(kw)-set(params)
            if extra:
                raise ValueError("Unknown arguments: "+str(extra))
        if tool in {"mesh_stats","qa_check"}:
            with self._local("production").evaluated(kw["objects"]):
                return fn(**kw)
        if tool=="uv_pack":
            if kw.get("method")=="lightmap":
                if set(kw)-{"objects","method","res","margin_px"} or not {"res","margin_px"}<=kw.keys():
                    raise ValueError("For lightmap use only objects, method, res and margin_px")
                with self._local("production").evaluated(kw["objects"]):
                    return self._local("lightmap").generate(self,mod,kw["objects"],kw["res"],kw["margin_px"])
            if kw.get("lightmap"):
                raise ValueError("Unwrap surface UVs and request method='lightmap' separately")
            if kw.get("method","smart") not in {"smart","seams","min_stretch"}:
                raise ValueError("Unknown UV unwrap method")
        if tool=="apply_stack":
            result=self._local("production").stack_result(fn(**kw),kw.get("apply",False))
            for n in result["objects"]:
                self.modifier_results[n]=result["skipped"].get(n,[])
            return result
        if tool in {"bake_maps","render_batch","review_shots","vse_edit"} or (tool=="groom" and kw.get("cards")):
            resources=self._local("render_resources")
            if kw.get("device","GPU")!="GPU":
                raise resources.RenderBlocked("GPU_ONLY: no CPU fallback or mixed rendering")
            if tool=="render_batch" and not kw.get("engine"):
                kw["engine"]="CYCLES"
            large = (tool=="bake_maps" and kw.get("res",2048)>=4096) or (
                tool=="render_batch" and (kw.get("frames") is not None or bool(kw.get("cameras"))))
            with resources.vendor(mod,large=large):
                if tool=="bake_maps":
                    return self._local("production").bake_to_new_folder(fn,kw)
                return fn(**kw)
        if tool=="export_asset" and kw.get("preset")=="unreal":
            return self._local("production").export_fbx(mod,kw,self.protected)
        if tool=="check_export" and str(kw.get("file","")).lower().endswith(".fbx"):
            return self._local("production").check_fbx(fn,kw,expected,tol_mm,mesh_only=self.stage=="delivery")
        if tool=="make_lods":
            result=fn(**kw)
            chains={n:self.lod_audit(n,sum(k.startswith("LOD") for k in row)-1)
                    for n,row in result["lods"].items()}
            result["chains"]=chains
            result["state"]=("FAIL" if any(c["state"]=="FAIL" for c in chains.values()) else
                             "REVIEW" if result["warnings"] or any(c["state"]=="REVIEW" for c in chains.values())
                             else "CHECKED")
            result["ok"]=result["ok"] and result["state"]!="FAIL"
            return result
        return fn(**kw)

    def export_with_images(self,objects,out):
        """Explicit Scenario Unreal FBX with current image pixels, never the default export."""
        self._permit("export_asset")
        if (not isinstance(objects,(list,tuple)) or not objects or
                any(not isinstance(n,str) or not n for n in objects) or len(set(objects))!=len(objects)):
            raise ValueError("Provide distinct static mesh names")
        self._scope(objects)
        if self.protected.intersection(objects):
            raise ValueError("Exclude approved blockouts")
        import bpy
        view=bpy.context.view_layer
        view.update()
        if bpy.context.mode!="OBJECT" or (str(out).startswith("//") and not bpy.data.filepath):
            raise ValueError("Use Object Mode and an absolute path for an unsaved scene")
        path=Path(bpy.path.abspath(str(out)))
        if not path.is_absolute() or path.suffix.lower()!=".fbx":
            raise ValueError("Provide an absolute FBX destination")
        if path.exists() or path.is_symlink():
            raise FileExistsError(path)
        for name in objects:
            ob=view.objects.get(name)
            if (ob is None or ob.type!="MESH" or not ob.visible_get() or ob.hide_select or
                    bpy.data.objects.get(name)!=ob or ob.find_armature()):
                raise ValueError("Provide visible, selectable, unrigged mesh copies: "+name)
        expected=self._local("production").mesh_snapshot(objects)
        mod=self._module(BX["bx_export"])
        # Check selection locks on collections too, before any file is written.
        keep=[o for o in view.objects if o.select_get()]
        active=view.objects.active
        try:
            for ob in view.objects:
                if ob.select_get()!=(ob.name in objects):
                    ob.select_set(ob.name in objects)
            if {ob.name for ob in view.objects if ob.select_get()}!=set(objects):
                raise ValueError("Selection does not match the requested static meshes")
            result=mod.export(str(path),"unreal",objects=list(objects))
        finally:
            for ob in view.objects:
                if ob.select_get()!=(ob in keep):
                    ob.select_set(ob in keep)
            view.objects.active=active
        if not result["bytes"] or not result["settings"]["embed_textures"]:
            raise RuntimeError("Scenario FBX export incomplete")
        return dict(result,file=result["path"],expected_meshes=expected,
                    round_trip="PENDING",image_pixels="PENDING")

    def uv0_snapshot(self,objects):
        self._scope(objects)
        return self._local("lightmap").uv0_snapshot(objects)

    def verify_uv0(self,before):
        self._scope(before)
        return self._local("lightmap").verify_uv0(before)

    def lightmap_qa(self,name,*,res,margin_px,index=None):
        self._scope([name])
        with self._local("production").evaluated([name]):
            return self._local("lightmap").inspect_layer(self,name,res=res,margin_px=margin_px,index=index)

    def lod_audit(self,source,levels):
        if self.stage not in ("inspect","detail"):
            raise PermissionError("Inspect LODs in an inspect or approved detail session")
        return self._local("production").lod_audit(source,levels,self._module(EL["mesh_stats"]).run)

    def bx(self,tool,fn,*args,**kw):
        if fn.startswith("_"):
            raise ValueError("Public entry points only")
        self._permit(tool,fn)
        if tool=="bx_blockout" and fn=="box":
            import bpy
            name=args[0] if args else kw["name"]
            if bpy.data.objects.get(name) or kw.get("rgb") is not None or len(args)>3:
                raise ValueError("Use a fresh named neutral proxy for this revision")
        if tool=="bx_export" and fn=="batch":
            import bpy
            if not bpy.app.background:
                raise RuntimeError("Use background Blender for batch operations")
        if self.protected and self.stage=="detail":
            def touches(x):
                if isinstance(x,(list,tuple,set)):
                    return any(touches(y) for y in x)
                return (x if isinstance(x,str) else getattr(x,"name",None)) in self.protected
            if any(touches(x) for x in (*args,*kw.values())):
                raise ValueError("Do not edit the blockout")
        f=getattr(self._module(BX[tool]),fn)
        if not inspect.isfunction(f) or f.__module__!=tool:
            raise ValueError("Not a toolkit function")
        resources=self._local("render_resources")
        if fn in resources.BATCHES.get(tool,()):
            if tool=="bx_light" and fn=="preset_cycles":
                if not inspect.signature(f).bind(*args,**kw).arguments.get("gpu",True):
                    raise resources.RenderBlocked("GPU_ONLY: no CPU preset")
            bake=tool=="bx_uvbake" and fn in {"bake_high_to_low","bake_multires","bake_id"}
            large=bake and inspect.signature(f).bind(*args,**kw).arguments.get("res",2048)>=4096
            with resources.vendor(self._module(BX[tool]),large=large):
                return f(*args,**kw)
        return f(*args,**kw)

    def report(self,checks,*,seams=(),tol_mm=.1,limit=None,uv=True,texture=None,hard_surface=False,
               main=None,contact_mm=None,lightmaps=None):
        """One asset per call. LOD families are inspected separately via lod_audit."""
        qa=self._local("production")
        self._scope(checks)
        if not set(lightmaps or {})<=set(checks):
            raise ValueError("Lightmap checks must name meshes in this asset")
        with qa.evaluated(checks) as obs:
            result=self._report(checks,seams=seams,tol_mm=tol_mm,limit=limit,uv=uv,texture=texture,
                                hard_surface=hard_surface,contact_mm=contact_mm)
            a=result["amichong"]
            stats=self.el("mesh_stats",objects=list(checks),include_extras=True)
            mismatch=[n for n in checks if a["objects"][n]["triangles"]!=stats["objects"][n]["tris"]]
            materials=qa.materials(obs)
            skipped={n:self.modifier_results[n] for n in checks if self.modifier_results.get(n)}
            result.update(mesh_stats=stats,count_mismatch=mismatch,materials=materials,
                          skipped_modifiers=skipped,
                          mirror_normals={n:row["mirror_normals"] for n,row in a["objects"].items()})
            statuses=[result["state"]]
            if main is not None:
                contact=qa.contacts(obs,main,contact_mm if contact_mm is not None else tol_mm,a["mm_per_bu"])
                result["contacts"]=contact
                statuses.append(contact["state"])
            result["lightmaps"]={n:self.lightmap_qa(n,**opts) for n,opts in (lightmaps or {}).items()}
            statuses.extend(r["state"] for r in result["lightmaps"].values())
            if mismatch:
                statuses.append("FAIL")
            if skipped or materials["duplicate_candidates"] or materials["repeated_slots"]:
                statuses.append("REVIEW")
            result["state"]=max(statuses,key=("CHECKED","REVIEW","FAIL").index)
            return result

    def _report(self,checks,*,seams,tol_mm,limit,uv,texture,hard_surface,contact_mm):
        """Single asset. Keep all results; never hide one tool's warnings behind another."""
        names=list(checks)
        if not names:
            raise ValueError("Explicit targets required")
        local=self._local("production").local["_audit"]
        a=local(checks,seams=seams,tol_mm=tol_mm,max_tris=limit,near_mm=.001,mm_per_bu=None,near_limit=150000)
        opts={} if contact_mm is None else {"tol":contact_mm/a["mm_per_bu"]}
        e=self.el("qa_check",objects=names,uv=uv,**opts,**({"max_tris":limit} if limit is not None else {}))
        b=self.bx("bx_audit","deliverable",names,profile="game")
        state="CHECKED"
        if a["state"]=="FAIL" or any(x.get("pass") is not True for x in (e,b)):
            state="FAIL"
        elif a["state"]!="CHECKED" or any(x.get("warnings") or x.get("skipped") for x in (e,b)):
            state="REVIEW"
        flags={}
        if texture or hard_surface:
            import bpy
            for name in names:
                obj=bpy.context.view_layer.objects[name]
                if hard_surface:
                    shade=self.bx("bx_hardsurface","shading_audit",obj)
                    flags[name+"/shade"]=self.bx("bx_hardsurface","verdict",shade)
                if texture and uv:
                    idx=checks[name].get("uv_index",0)
                    if idx>=len(obj.data.uv_layers):
                        flags[name+"/UV"]=["No corresponding UV layer on source mesh"]
                    else:
                        result=self.bx("bx_uvbake","uv_qa",obj,tex_res=texture,
                                       uv_map=obj.data.uv_layers[idx].name,evaluated=True)
                        flags[name+"/UV"]=self.bx("bx_uvbake","uv_verdict",result)
            if any(flags.values()) and state=="CHECKED":
                state="REVIEW"
        return dict(state=state,amichong=a,el4cteo=e,scenario=b,specialist_flags=flags)


@contextmanager
def session(stage="blockout", ticket=None, reply=None, *, targets=None):
    verify()
    with _imports():
        yield _Session(stage,ticket,reply,targets)


if __name__=="__main__":
    print(json.dumps(verify(),indent=2))
