# SPDX-License-Identifier: GPL-3.0-or-later
"""amichong production checks on explicit static assets. No scene resets or automatic fixes."""
import math
import re
import runpy
from collections import Counter, defaultdict
from pathlib import Path

import bpy
from mathutils.bvhtree import BVHTree

local = runpy.run_path(str(Path(__file__).with_name("asset_qa.py")))
evaluated = local["evaluated_targets"]


def materials(obs):
    """Report sharing separately from suspected duplicates. Never merge by name."""
    usage, families, repeated = defaultdict(list), defaultdict(set), {}
    for ob in obs:
        slots = [s.material for s in ob.material_slots if s.material]
        for mat, count in Counter(slots).items():
            usage[mat].append(ob.name)
            stem = re.sub(r"\.\d{3,}$", "", mat.name)
            families[stem].add(mat.name_full)
            if count > 1:
                repeated.setdefault(ob.name, []).append(mat.name_full)
    return {
        "shared": {m.name_full: sorted(names) for m,names in usage.items() if len(names) > 1},
        "users": {m.name_full: m.users for m in usage},
        "duplicate_candidates": {n: sorted(ms) for n,ms in families.items() if len(ms) > 1},
        "repeated_slots": repeated,
    }


def contacts(obs, main, tol_mm, unit):
    """Object-level reachability supplements upstream per-island QA, including attached clusters."""
    if main not in {o.name for o in obs} or not math.isfinite(tol_mm) or tol_mm < 0:
        raise ValueError("Specify a main mesh in this asset and a non-negative contact tolerance")
    eps = tol_mm / unit
    dg = bpy.context.evaluated_depsgraph_get()
    models = []
    for ob in obs:
        ev = ob.evaluated_get(dg)
        mesh = ev.to_mesh()
        try:
            pts = [ev.matrix_world @ v.co for v in mesh.vertices]
            mesh.calc_loop_triangles()
            tris = [tuple(t.vertices) for t in mesh.loop_triangles]
            if not tris:
                raise ValueError("Empty contact target: " + ob.name)
            bounds = [(min(x),max(x)) for x in zip(*pts)]
            models.append((ob.name, bounds, pts, BVHTree.FromPolygons(pts,tris,all_triangles=True)))
        finally:
            ev.to_mesh_clear()
    links, edges = defaultdict(set), []
    for i,(a,ba,va,ta) in enumerate(models):
        for b,bb,vb,tb in models[:i]:
            if any(max(x[0],y[0]) > min(x[1],y[1]) + eps for x,y in zip(ba,bb)):
                continue
            kind = None
            if ta.overlap(tb):
                kind = "surface_intersection"
            elif any(tree.find_nearest(pt,eps + 1e-9)[0] is not None
                     for points,tree in ((va,tb),(vb,ta)) for pt in points):
                kind = "vertex_to_surface"
            if kind:
                links[a].add(b)
                links[b].add(a)
                edges.append([a,b,kind])
    seen, queue = {main}, [main]
    while queue:
        for neighbour in links[queue.pop()] - seen:
            seen.add(neighbour)
            queue.append(neighbour)
    missing = sorted({o.name for o in obs} - seen)
    return dict(main=main, tolerance_mm=tol_mm, links=edges, disconnected=missing,
                state="FAIL" if missing else "CHECKED")


def lod_audit(source, levels, measure):
    """levels = expected count AFTER LOD0. Only inspect the requested naming family."""
    if isinstance(levels, bool) or not isinstance(levels,int) or levels < 0:
        raise ValueError("Expected number of lower LODs must be a non-negative integer")
    src = bpy.context.scene.objects.get(source)
    if src is None or src.type != "MESH" or re.search(r"_LOD[1-9]\d*$",source,re.I):
        raise ValueError("Use a source mesh or LOD0")
    base = re.sub(r"_LOD0$", "", source, flags=re.I)
    pat = re.compile(re.escape(base) + r"_LOD(\d+)(?:\.\d{3,})?$",re.I)
    chain, stale, duplicates = {0:source}, [], []
    for ob in bpy.context.scene.objects:
        match = pat.fullmatch(ob.name)
        if not match or ob == src:
            continue
        i = int(match[1])
        if i > levels:
            stale.append(ob.name)
        elif i in chain or ob.name != f"{base}_LOD{i}":
            duplicates.append(ob.name)
        else:
            chain[i] = ob.name
    missing = sorted(set(range(levels+1))-chain.keys())
    with evaluated(list(chain.values())):
        stats = measure(objects=list(chain.values()),include_extras=True)["objects"]
    tris = {f"LOD{i}": stats[chain[i]]["tris"] for i in sorted(chain)}
    bad = [i for i in range(1,levels+1) if i in chain and i-1 in chain and
           tris[f"LOD{i}"] >= tris[f"LOD{i-1}"]]
    empty = [n for n,t in tris.items() if t<=0]
    state = "FAIL" if missing or bad or empty else "REVIEW" if stale or duplicates else "CHECKED"
    return dict(state=state, triangles=tris, missing=missing, non_decreasing=bad, empty=empty,
                stale=sorted(stale), duplicates=sorted(duplicates))


def stack_result(result, apply):
    issues = {}
    for name,row in result["objects"].items():
        entries = row.get("applied",[])
        reasons = [s for s in entries if s.startswith("SKIPPED")]
        if apply and not entries:
            reasons.append("No modifier application confirmed")
        if apply and not reasons and any(s in row["stack"] for s in entries):
            reasons.append("Applied modifiers still present")
        if reasons:
            issues[name] = reasons
    result.update(skipped=issues, state="REVIEW" if issues else "CHECKED")
    if issues:
        result["ok"] = False
    return result


def bake_to_new_folder(fn, kw):
    """Reserve a fresh directory atomically. Never write into a previous bake or reuse partial files."""
    if not kw.get("out") or ("//" == str(kw["out"])[:2] and not bpy.data.filepath):
        raise ValueError("Specify an output folder. Save the file before using // paths")
    root = Path(bpy.path.abspath(str(kw["out"])))
    if not root.is_absolute():
        raise ValueError("Supply an absolute path or a saved project's // path")
    if kw.get("maps") and len(kw["maps"]) != len(set(kw["maps"])):
        raise ValueError("Repeated bake channel")
    try:
        root.mkdir(parents=True,exist_ok=False)
        dest = root
    except FileExistsError:
        if not root.is_dir():
            raise
        for i in range(1,10001):
            dest = root / f"v{i:03d}"
            try:
                dest.mkdir(exist_ok=False)
                break
            except FileExistsError:
                continue
        else:
            raise FileExistsError("Choose a different bake directory")
    result = fn(**{**kw,"out":str(dest)})
    result.update(output_dir=str(dest),versioned=(dest != root))
    for path in result["maps"].values():
        written = Path(bpy.path.abspath(path)).resolve(strict=True)
        if written.parent != dest.resolve() or not written.stat().st_size:
            raise RuntimeError("Unexpected bake output: "+path)
    return result


def mesh_snapshot(names):
    """Use plain values across an isolated FBX scene reset. No saved Blender handles."""
    if not names:
        return {}
    with evaluated(names) as obs:
        dg = bpy.context.evaluated_depsgraph_get()
        mm = bpy.context.scene.unit_settings.scale_length * 1000
        out = {}
        for ob in obs:
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            try:
                me.calc_loop_triangles()
                if not me.loop_triangles:
                    raise ValueError("Missing geometry: " + ob.name)
                world = ev.matrix_world
                axes = zip(*(world @ p.co for p in me.vertices))
                out[ob.name] = dict(
                    size_mm=[(max(v)-min(v))*mm for v in axes],
                    pivot_mm=[v*mm for v in world.translation],
                    slots=[s.material.name if s.material else None for s in ev.material_slots],
                    triangles=len(me.loop_triangles),
                    slot_triangles=dict(sorted(Counter(str(t.material_index) for t in me.loop_triangles).items())),
                )
            finally:
                ev.to_mesh_clear()
        return out


def export_fbx(mod, kw, protected):
    bpy.context.view_layer.update()
    group = mod._gather(kw.get("objects"),kw.get("collection"))
    if protected.intersection(o.name for o in group):
        raise ValueError("Exclude approved blockout objects and their children from the export")
    if any(bpy.context.view_layer.objects.get(o.name) != o for o in group):
        raise ValueError("Excluded export member. Check the active view layer")
    before = mesh_snapshot([o.name for o in group if o.type == "MESH"])
    # Keep the requested membership, including a root's translation in batch mode.
    batches = {}
    if kw.get("batch"):
        scale = bpy.context.scene.unit_settings.scale_length * 1000
        for root in group:
            if root.parent not in group:
                for member in (root,*root.children_recursive):
                    if member in group:
                        batches[member.name] = [x*scale for x in root.matrix_world.translation]
    result = mod.run(**kw)
    lost = set(o.name for o in group) - {n for f in result["files"] for n in f["objects"]}
    if lost:
        result.update(ok=False,missing_export_members=sorted(lost))
    for rec in result["files"]:
        expected = {}
        for name in rec["objects"]:
            if name in before:
                row = dict(before[name])
                if name in batches:
                    row["pivot_mm"] = [a-b for a,b in zip(row["pivot_mm"],batches[name])]
                expected[name] = row
        rec["expected_meshes"] = expected
        rec["round_trip"] = "PENDING"
    return result


def compare_fbx(expected, actual, tol_mm):
    if not expected or not math.isfinite(tol_mm) or tol_mm < 0:
        raise ValueError("Expected an FBX source manifest and a non-negative tolerance")
    errors = []
    for name in sorted(expected.keys() | actual.keys()):
        if name not in actual or name not in expected:
            errors.append(name+(":missing" if name not in actual else ":unexpected"))
            continue
        a,b = expected[name],actual[name]
        for key in ("size_mm","pivot_mm"):
            if len(a[key])!=3 or len(b[key])!=3 or any(not math.isfinite(x-y) or abs(x-y)>tol_mm
                                                        for x,y in zip(a[key],b[key])):
                errors.append(name+":"+key)
        for key in ("slots","triangles","slot_triangles"):
            if a[key]!=b[key]:
                errors.append(name+":"+key)
    return dict(state="FAIL" if errors else "CHECKED", errors=errors, tolerance_mm=tol_mm,
                expected=expected, imported=actual)


def check_fbx(fn, kw, expected, tol_mm, *, mesh_only):
    if not bpy.app.background:
        raise RuntimeError("Isolated background Blender only")
    if expected is None and kw.get("source_objects"):
        expected = mesh_snapshot(kw["source_objects"])
    if not expected or not math.isfinite(tol_mm) or tol_mm < 0:
        raise ValueError("Provide expected_meshes or source_objects and a valid tolerance")
    # Upstream resets the entire scene. Never keep RNA references across this call.
    result = fn(**kw)
    actual = mesh_snapshot([o.name for o in bpy.context.scene.objects if o.type=="MESH"])
    report = compare_fbx(expected,actual,tol_mm)
    report["non_mesh"] = {o.name:o.type for o in bpy.context.scene.objects if o.type!="MESH"}
    if report["non_mesh"]:
        if mesh_only:
            report["errors"].extend(name+":non_mesh" for name in report["non_mesh"])
            report["state"] = "FAIL"
        elif not report["errors"]:
            report["state"] = "REVIEW"
            result.setdefault("warnings",[]).append("Check non-mesh members separately")
    result["round_trip"] = report
    result["errors"].extend(report["errors"])
    result["pass"] = bool(result["pass"] and not report["errors"])
    return result
