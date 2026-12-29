# SPDX-License-Identifier: GPL-3.0-or-later
"""Read-only shape measurements, review history and sampled assembly tests."""
from pathlib import Path
import hashlib
import json
import math
import numpy as np


def _mask(value):
    a = np.asarray(value)
    if a.ndim != 2 or not np.isfinite(a).all():
        raise ValueError("Expected a finite 2D foreground mask")
    return a > 0.5


def compare(reference, render, *, visible=None, camera_id, view, held_out=False):
    """Rows go top to bottom. Keep the original crop, including negative space."""
    r, m = map(_mask, (reference, render))
    known = np.ones_like(r) if visible is None else _mask(visible)
    if not camera_id or not view or r.shape != m.shape or r.shape != known.shape:
        raise ValueError("Use registered views, same canvas and visibility mask")
    if not (r & known).any():
        raise ValueError("No observed foreground")
    union = (r | m) & known
    both = r & m & known
    missing, extra = (r & ~m & known), (m & ~r & known)
    overlay = np.zeros((*r.shape, 4), dtype=np.float32)
    overlay[:, :, 3] = 1
    overlay[both, :3] = .55
    overlay[missing, :3] = (1, .07, .03)
    overlay[extra, :3] = (.04, .65, 1)
    overlay[~known, :3] = (.4, .17, .55)
    diff = overlay.copy()
    diff[both, :3] = 0
    key = hashlib.sha256(np.packbits([r, known]).tobytes() + str(r.shape).encode()).hexdigest()
    report = dict(reference=key, view=view, camera_id=camera_id, held_out=bool(held_out),
                  resolution=list(r.shape[::-1]), iou=float(both.sum()/union.sum()),
                  missing_px=int(missing.sum()), extra_px=int(extra.sum()),
                  unknown_px=int((~known).sum()), state="REVIEW")
    return report, overlay, diff


def views(rows):
    if not rows or len({r["view"] for r in rows}) != len(rows):
        raise ValueError("One result per distinct camera view")
    return {"fit": [r for r in rows if not r["held_out"]],
            "validation": [r for r in rows if r["held_out"]],
            "worst": min(rows, key=lambda r:r["iou"])["view"],
            "cross_view": "REVIEW" if len(rows) > 1 else "UNVERIFIED"}


def register(camera, xyz, pixels, resolution, *, fit_lens=False, held_out=False):
    """Fit a perspective camera numerically on landmark pairs. Never moves the input camera.
    Square pixels, centered horizontal sensor. xyz world points and top-left pixel coordinates.
    Fit from a plausible initial guess. Preserve an independently acquired validation view.
    """
    from mathutils import Matrix, Euler
    xyz, uv = np.array(xyz, float), np.array(pixels, float)
    w, h = resolution
    c = camera.data
    if (c.type != 'PERSP' or c.shift_x or c.shift_y or c.sensor_fit == 'VERTICAL'
            or (h>w and c.sensor_fit == 'AUTO') or min(w,h)<=0):
        raise ValueError("Expected a centered horizontal perspective camera")
    if (xyz.shape != (len(uv), 3) or uv.shape != (len(xyz), 2)
            or not np.isfinite(xyz).all() or not np.isfinite(uv).all() or len(uv)<4
            or (not held_out and np.linalg.matrix_rank(xyz-xyz.mean(0)) < 3)):
        raise ValueError("Use four or more non-coplanar landmarks with known correspondence")
    if held_out and fit_lens:
        raise ValueError("Cannot fit a validation camera")
    start = camera.matrix_world
    q = np.array([*start.translation, *start.to_euler(), math.log(c.lens)], float)
    def mat(x):
        return Matrix.Translation(x[:3]) @ Euler(x[3:6]).to_matrix().to_4x4()
    def residual(x):
        p = (xyz-x[:3]) @ np.array(mat(x).to_3x3())
        if (p[:, 2]>=-1e-6).any():
            raise ValueError("Landmark behind camera")
        out = p[:, :2] * [-1,1] / p[:,2,None] * (w*math.exp(x[6])/c.sensor_width)
        return (out + [w/2,h/2] - uv).ravel()
    def rms(y):
        return float(np.sqrt(np.mean(np.sum(y.reshape(-1,2)**2, axis=1))))
    err = residual(q)
    initial = rms(err)
    for _ in range(0 if held_out else 24):
        jac = np.column_stack([(residual(q+d)-err)/1e-4
                               for d in 1e-4*np.eye(7)[:6+int(fit_lens)]])
        if np.linalg.matrix_rank(jac)<jac.shape[1]:
            raise ValueError("Ill-conditioned fit, change landmarks or fix lens")
        delta = np.linalg.lstsq(jac, err, rcond=1e-7)[0]
        for factor in [1.,.5,.25,.125,.0625]:
            trial=q.copy()
            trial[:len(delta)] -= delta*factor
            if not math.log(1)<trial[6]<math.log(2000):
                continue
            try:
                e = residual(trial)
            except ValueError:
                continue
            if rms(e)<rms(err):
                q,err=trial,e
                break
        else:
            break
    return dict(matrix_world=[list(r) for r in mat(q)], lens_mm=math.exp(q[6]),
                before_px=initial, after_px=rms(err), errors_px=err.reshape(-1,2).tolist(),
                frozen=held_out, state="REVIEW")


def inventory(parts, details, *, actual=None):
    """All lengths in mm. Inferred features remain separate from visible evidence."""
    if not parts or not details:
        raise ValueError("Provide part records and reference features")
    ids={p["id"] for p in parts}
    if len(ids)!=len(parts) or not all(ids):
        raise ValueError("Duplicate or blank part")
    warnings=[]
    graph={}
    for p in parts:
        for k in ("role","mount","pivot","object"):
            if not p.get(k):
                raise ValueError("Missing "+k)
        parent=p.get("parent")
        if parent is not None and parent not in ids:
            raise ValueError("Unknown parent")
        if p.get("motion") and not (p.get("axis") and len(p.get("range",()))==2):
            raise ValueError("Specify joint axis and travel")
        graph[p["id"]]=parent
        if actual is not None and p["object"] not in actual:
            warnings.append(p["id"])
    for k in ids:
        seen=set()
        while k is not None:
            if k in seen:
                raise ValueError("Cyclic assembly")
            seen.add(k)
            k=graph[k]
    inferred=[]
    for d in details:
        if (not d.get("feature") or d.get("part") not in ids or
                d.get("method") not in ("geometry","normal","mask","material","decal","defer")
                or d.get("source") not in ("visible","measured","inferred")):
            raise ValueError("Unassigned feature or missing evidence")
        if d["source"]=="inferred":
            inferred.append(d["feature"])
        if d["method"]=="defer":
            warnings.append(d["feature"])
    return dict(parts=parts, details=details, inferred=inferred, missing=warnings,
                state="REVIEW" if warnings or inferred or actual is None else "CHECKED")


def review(history, result, *, revision, exposure, finding, cause, change, evidence,
           level, target, metric=None, smaller=False):
    """Call once for baseline, then after each real revision, persist the returned rows.
    A metric is evidence, never an approval. Use a separate log per asset/phase/problem.
    """
    if not all(str(t).strip() if t is not None else False for t in
               (revision, finding, cause, change, evidence, target)) or level not in ("defect","hypothesis","taste"):
        raise ValueError("Review evidence required")
    if history and history[-1]["stop"]:
        raise ValueError("Stop and present the best revision")
    context=[result[k] for k in ("reference","view","camera_id","resolution")]+[exposure,target,smaller]
    score=float(result["iou"] if metric is None else metric)
    if not math.isfinite(score) or any(r["revision"]==revision or r["context"]!=context for r in history):
        raise ValueError("Invalid score, repeated version or changed comparison")
    values=[r["score"] for r in history]+[score]
    best=(min if smaller else max)(range(len(values)),key=values.__getitem__)
    row=dict(context=context, revision=revision, finding=finding, cause=cause, change=change,
             evidence=evidence, level=level, score=score, improved=(best==len(history)) if history else None,
             best=revision if best==len(history) else history[best]["revision"],
             stop=len(history)>=3 or len(history)-best>=2, state="REVIEW")
    return [*history,row]


def _mesh(ob):
    import bpy
    if ob.type!='MESH':
        raise TypeError("Mesh required")
    e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me=e.to_mesh()
    try:
        me.calc_loop_triangles()
        if not me.loop_triangles:
            raise ValueError("Empty mesh")
        verts=[e.matrix_world @ v.co for v in me.vertices]
        faces=[tuple(t.vertices) for t in me.loop_triangles]
        return verts,faces
    finally:
        e.to_mesh_clear()


def _tree(v,f):
    from mathutils.bvhtree import BVHTree
    return BVHTree.FromPolygons(v,f,all_triangles=True)


def _mm():
    import bpy
    u=bpy.context.scene.unit_settings
    return 1000*(u.scale_length if u.system!='NONE' else 1.0)


def wall(ob, min_mm):
    """Sample inward rays at triangle centers. Closed mesh with outward normals only."""
    from collections import Counter
    from mathutils.geometry import normal
    v,f=_mesh(ob)
    edges=Counter((a,b) for t in f for a,b in zip(t,t[1:]+t[:1]))
    if any(n!=1 or edges[b,a]!=1 for (a,b),n in edges.items()):
        return dict(state="UNVERIFIED",reason="open or inconsistent shell")
    tree=_tree(v,f)
    lengths=[]
    unit=_mm()
    eps=.001/unit
    for t in f:
        a,b,c=[v[i] for i in t]
        n=normal(a,b,c)
        p=(a+b+c)/3
        hit,hn,idx,dist=tree.ray_cast(p-eps*n,-n)
        if hit is not None and hn.dot(n)<0:
            lengths.append((eps+dist)*unit)
    val=min(lengths,default=None)
    state="FAIL" if val is not None and val<min_mm else ("UNVERIFIED" if len(lengths)!=len(f) else "REVIEW")
    return dict(state=state,min_sample_mm=val,samples=len(lengths),triangles=len(f))


def sweep(moving, obstacle, transforms, *, clearance_mm, subdivisions=2):
    """Sampled poses and edge points, not a guarantee of continuous clearance.
    transforms are world-space deltas, including rotation about an explicit world pivot.
    """
    if clearance_mm<0 or subdivisions<1 or moving==obstacle:
        raise ValueError("Invalid clearance or objects")
    va,fa=_mesh(moving)
    vb,fb=_mesh(obstacle)
    tb=_tree(vb,fb)
    def points(v,f):
        yield from v
        es=set(tuple(sorted((a,b))) for t in f for a,b in zip(t,t[1:]+t[:1]))
        for a,b in es:
            for i in range(1,subdivisions):
                yield v[a].lerp(v[b],i/subdivisions)
    rows=[]
    for index,xf in enumerate(transforms):
        a=[xf @ p for p in va]
        ta=_tree(a,fa)
        hits=ta.overlap(tb)
        gap=0. if hits else min(min(tree.find_nearest(p)[3] for p in points(v,f))
                                for tree,v,f in [(ta,vb,fb),(tb,a,fa)])*_mm()
        rows.append(dict(index=index,intersections=len(hits),sample_gap_mm=gap,
                         flagged=bool(hits) or gap<clearance_mm))
    if not rows:
        raise ValueError("No samples")
    return dict(state="FAIL" if any(r["flagged"] for r in rows) else "REVIEW", samples=rows,
                note="Check containment and refine time steps and closest edges manually")
