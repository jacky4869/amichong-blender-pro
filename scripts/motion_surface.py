# SPDX-License-Identifier: GPL-3.0-or-later
"""Action-wide evaluated mesh checks. All distances in m except reported mm.
Reports flag evidence, never certify artistic quality. Topology must stay constant.
"""
import bpy
import math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from contextlib import contextmanager


@contextmanager
def saved():
    scene=bpy.context.scene
    original=scene.frame_current,scene.frame_subframe
    try:
        yield scene
    finally:
        scene.frame_set(original[0],subframe=original[1])


def scale():
    u=bpy.context.scene.unit_settings
    return u.scale_length if u.system!='NONE' else 1.


def coords(obj):
    a=np.empty(len(obj.data.vertices)*3,np.float32)
    obj.data.vertices.foreach_get("co",a)
    world=np.asarray(obj.matrix_world)
    x=(a.reshape(-1,3)@world[:3,:3].T+world[:3,3])*scale()
    if not len(x) or not np.isfinite(x).all():raise ValueError("Invalid surface")
    return x


def edges(obj):
    a=np.empty(len(obj.data.edges)*2,np.int32)
    obj.data.edges.foreach_get("vertices",a)
    return a.reshape(-1,2)


def binding(rig,mesh,*,tolerance=.001):
    mods=[m for m in mesh.modifiers if m.type=='ARMATURE' and m.object==rig and m.show_viewport]
    if mesh.type!='MESH' or len(mods)!=1 or not mods[0].use_vertex_groups or mods[0].vertex_group:
        raise ValueError("One active unmasked skin is required")
    groups={g.index for g in mesh.vertex_groups if g.name in rig.data.bones and rig.data.bones[g.name].use_deform}
    totals=[sum(g.weight for g in v.groups if g.group in groups) for v in mesh.data.vertices]
    if not totals or not np.isfinite(totals).all():raise ValueError("Invalid weights")
    bad=sum(abs(x-1)>tolerance for x in totals)
    return dict(vertices=len(totals),groups=len(groups),unbound=sum(t<1e-7 for t in totals),
                normalized_errors=bad,state="CHECKED" if not bad else "REVIEW")


def bands(mesh,rig,bone,*,fractions=(.22,.48,.74),half=.12,weight=.28):
    """Select fixed material points by rest-axis position and bone weights. Inspect selection."""
    b=rig.data.bones[bone]
    inv=np.asarray((rig.matrix_world@b.matrix_local).inverted())
    p=coords(mesh)/scale()
    y=(p@inv[1,:3]+inv[1,3])/b.length
    if bone not in mesh.vertex_groups:raise ValueError("Select the actual weighted deform group")
    group=mesh.vertex_groups[bone].index
    valid=np.array([any(g.group==group and g.weight>=weight for g in v.groups) for v in mesh.data.vertices])
    return [np.flatnonzero(valid&(abs(y-f)<half)).tolist() for f in fractions]


def section(p,rings):
    # Elliptic thickness proxies from two transverse principal spreads. Integrate
    # successive sections by centroid spacing. Not a watertight volume measurement.
    centers=np.array([p[ix].mean(axis=0) for ix in rings])
    ds=np.linalg.norm(np.diff(centers,axis=0),axis=1)
    if np.any(ds<1e-8):raise ValueError("Coincident section centers")
    widths=[]
    for i,ix in enumerate(rings):
        axis=centers[min(len(rings)-1,i+1)]-centers[max(0,i-1)]
        norm=np.linalg.norm(axis)
        if norm<1e-8:raise ValueError("Folded section axis")
        v=axis/norm
        q=p[ix]-centers[i]
        flat=q-(q@v)[:,None]*v
        values=np.linalg.eigvalsh(flat.T@flat/len(q))
        widths.append(2*np.sqrt(2*np.maximum(0.,values[1:])))
    widths=np.array(widths)
    area=widths.prod(axis=1)*math.pi/4
    return widths,float(ds@((area[:-1]+area[1:])/2))


def timeline(frames):
    f=list(frames)
    if not f or any(type(a)!=int for a in f) or any(y<=x for x,y in zip(f,f[1:])):
        raise ValueError("Supply ordered integer frames")
    return f


def point(track,frame,bone,metric,value,limit,*,below=False):
    v=float(value)
    if not np.isfinite([v,limit]).all():raise ValueError("Invalid measurement")
    item=dict(frame=int(frame),bone=bone,metric=metric,value=v,limit=float(limit))
    if (v<limit if below else v>limit):track.append(item)
    return v


def scan(rig,mesh,frames,*,regions=None,seams=(),twists=None,
         stretch=1.65,compress=.55,thickness=.70,volume=.76,seam_mm=2.,
         rate_deg_s=720.,reference=None):
    """regions = {bone: [vertex_band,...]}, seams = [(label,index,mesh,index),...].
    twists = {bone: (minimum, maximum)} about each rest bone's local +Y.
    Use a separate scan for every active mesh. The reference can be a calibrated Nx3 rest sample.
    """
    f=timeline(frames)
    bind=binding(rig,mesh)
    if bind['unbound']:raise ValueError("Unweighted skin points")
    if rig.data.pose_position!='POSE':raise ValueError("Need evaluated pose position")
    if not 0<compress<1<stretch or min(thickness,volume,seam_mm,rate_deg_s)<=0:
        raise ValueError("Invalid scan profile")
    regions=regions or {}
    twists=twists or {}
    rest=np.asarray(reference,float) if reference is not None else coords(mesh)
    if rest.shape!=(len(mesh.data.vertices),3) or not np.isfinite(rest).all():
        raise ValueError("Check rest correspondence")
    edge=edges(mesh)
    u,v=edge.T
    lengths=np.linalg.norm(rest[u]-rest[v],axis=1)
    use=lengths>1e-7
    if not use.any():raise ValueError("No measurable edges")
    start={}
    for k,rings in regions.items():
        if (k not in rig.data.bones or len(rings)<2 or any(set(a)&set(b) for a,b in zip(rings,rings[1:]))
                or any(len(set(r))!=len(r) or len(r)<4 or min(r)<0
                or max(r)>=len(rest) for r in rings)):
            raise ValueError("Use at least two populated cross sections per region")
        widths,vol=section(rest,rings)
        if widths.min()<1e-7 or vol<1e-12:raise ValueError("Calibrate a non-degenerate reference")
        start[k]=(widths,vol)
    materials={m:coords(m) for _,_,m,_ in seams}
    topology={m:edges(m) for m in materials}
    basegap={}
    for label,i,m,j in seams:
        if i<0 or j<0 or label in basegap:raise ValueError("Distinct positive seam indices and labels required")
        basegap[label]=np.linalg.norm(rest[i]-materials[m][j])
    ids=np.flatnonzero(use)
    groups={g.index:g.name for g in mesh.vertex_groups if g.name in rig.data.bones}
    def strongest(edge_id):
        totals={}
        for i in edge[edge_id]:
            for g in mesh.data.vertices[int(i)].groups:
                if g.group in groups:
                    name=groups[g.group]
                    totals[name]=totals.get(name,0.)+g.weight
        return max(totals,key=totals.get) if totals else 'mesh'
    issues,series=[],[]
    prev={}
    with saved() as scene:
        fps=scene.render.fps/scene.render.fps_base
        for index,t in enumerate(f):
            scene.frame_set(t)
            dg=bpy.context.evaluated_depsgraph_get()
            target=mesh.evaluated_get(dg)
            xyz=coords(target)
            if xyz.shape!=rest.shape or not np.array_equal(edge,edges(target)):
                raise ValueError("Topology changed")
            ratio=np.linalg.norm(xyz[u[use]]-xyz[v[use]],axis=1)/lengths[use]
            row=dict(frame=t,min_edge=float(ratio.min()),max_edge=float(ratio.max()),
                     stretched=int(np.sum(ratio>stretch)),compressed=int(np.sum(ratio<compress)),
                     regions={},twist_deg={},seam_mm={})
            for label,idx,limit,under in [('stretch',ratio.argmax(),stretch,False),
                                          ('compression',ratio.argmin(),compress,True)]:
                edge_id=int(ids[idx])
                name=strongest(edge_id)
                row[label+'_edge']=dict(vertices=edge[edge_id].tolist(),bone=name,rest_mm=float(lengths[edge_id]*1000))
                point(issues,t,name,label,ratio[idx],limit,below=under)
            for k,rings in regions.items():
                size,vol=section(xyz,rings)
                w,h=start[k]
                row['regions'][k]=dict(
                   thickness=point(issues,t,k,'thickness',np.min(size/w),thickness,below=True),
                   volume=point(issues,t,k,'volume_proxy',vol/h,volume,below=True))
            geom={}
            for name,i,m,j in seams:
                if m not in geom:
                    partner=m.evaluated_get(dg)
                    geom[m]=coords(partner)
                    if geom[m].shape!=materials[m].shape or not np.array_equal(edges(partner),topology[m]):
                        raise ValueError("Seam topology changed")
                delta=(np.linalg.norm(xyz[i]-geom[m][j])-basegap[name])*1000
                row['seam_mm'][name]=point(issues,t,name,'opening_mm',max(delta,0.),seam_mm)
            obj=rig.evaluated_get(dg)
            for k,(lo,hi) in twists.items():
                if not math.isfinite(lo) or not math.isfinite(hi) or hi<=lo:raise ValueError("Invalid twist profile")
                b=obj.pose.bones[k]
                q=obj.convert_space(pose_bone=b,matrix=b.matrix,from_space='POSE',to_space='LOCAL').to_quaternion()
                if math.hypot(q.w,q.y)<1e-7:raise ValueError("Undefined twist at 180 degree swing")
                angle=math.degrees(2*math.atan2(q.y,q.w))
                ref=prev.get(k,0.)
                angle=ref+(angle-ref+180)%360-180
                if k in prev:
                    point(issues,t,k,'twist_deg_s',abs(angle-ref)*fps/(t-f[index-1]),rate_deg_s)
                if angle<lo or angle>hi:
                    point(issues,t,k,'twist_deg',angle,lo if angle<lo else hi,below=angle<lo)
                row['twist_deg'][k]=prev[k]=angle
            series.append(row)
    return dict(state="REVIEW" if issues or bind['state']!='CHECKED' else "CHECKED",
                binding=bind,frames=f,samples=series,issues=issues,
                measured=dict(regions=list(regions),twists=list(twists),seams=list(basegap)),
                flagged_frames=sorted({x['frame'] for x in issues}),summary=rank(issues,len(f)))


def rank(issues,count):
    """Separate recurring alarms from peaks. Preserve every raw observation."""
    grouped={}
    for item in issues:
        grouped.setdefault((item['bone'],item['metric']),[]).append(item)
    result=[]
    for (bone,metric),items in grouped.items():
        worst=max(items,key=lambda x:abs(x['value']-x['limit']))
        n=len({x['frame'] for x in items})
        result.append(dict(worst,occurrences=n,persistent=n==count))
    return sorted(result,key=lambda x:(x['persistent'],x['frame'],x['metric']))


def clearance(actor,obstacle,frames,*,vertices=None,minimum_mm=0.,maximum_mm=None):
    """Nearest sampled vertex to evaluated surface plus mesh overlap, not continuous collision.
    When using selected vertices, full-mesh intersections are still reported separately.
    """
    if actor==obstacle or actor.type!='MESH' or obstacle.type!='MESH' or minimum_mm<0:
        raise ValueError("Select two separate meshes and a minimum clearance")
    if maximum_mm is not None and maximum_mm<minimum_mm:raise ValueError("Invalid contact range")
    indices=None if vertices is None else list(vertices)
    if indices is not None and (not indices or min(indices)<0):raise ValueError("Empty contact patch")
    samples,issues=[],[]
    with saved() as sc:
        for t in timeline(frames):
            sc.frame_set(t)
            dg=bpy.context.evaluated_depsgraph_get()
            surfaces=[]
            for ob in (actor,obstacle):
                ev=ob.evaluated_get(dg)
                p=coords(ev)
                if not len(ev.data.polygons):raise ValueError("Need surface faces")
                surfaces.append((p,BVHTree.FromPolygons(p.tolist(),[list(f.vertices) for f in ev.data.polygons])))
            (x,a),(y,b)=surfaces
            if indices is not None and not np.array_equal(edges(actor),edges(actor.evaluated_get(dg))):
                raise ValueError("Patch topology changed")
            distance=min(b.find_nearest(Vector(v))[3] for v in (x if indices is None else x[indices]))
            if indices is None:distance=min(distance,min(a.find_nearest(Vector(v))[3] for v in y))
            pairs=len(a.overlap(b))
            point(issues,t,'surface','overlap_pairs',pairs,0)
            mm=point(issues,t,'patch','clearance_mm',distance*1000,minimum_mm,below=True)
            if maximum_mm is not None:point(issues,t,'patch','contact_mm',mm,maximum_mm)
            samples.append(dict(frame=t,distance_mm=mm,intersections=pairs))
    return dict(state="REVIEW" if issues else "CHECKED",samples=samples,issues=issues)

