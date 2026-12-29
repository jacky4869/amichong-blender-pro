# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline texture I/O, repeatable materials and UE channel round trips. Blender 5.3."""
from pathlib import Path
import numpy as np


def pixels(path, *, data=True):
    """Float RGBA, top left first. Use data=True for untransformed data maps."""
    import bpy
    im=bpy.data.images.load(str(Path(path).resolve()),check_existing=False)
    try:
        if data:
            im.colorspace_settings.name='Non-Color'
            im.alpha_mode='CHANNEL_PACKED'
        w,h=im.size
        if not w*h:
            raise ValueError("Cannot decode")
        a=np.empty(w*h*4,np.float32)
        im.pixels.foreach_get(a)
        return a.reshape(h,w,4)[::-1].copy()
    finally:
        bpy.data.images.remove(im)


def _unit(v):
    a=np.asarray(v,np.float32)
    if not np.isfinite(a).all() or a.min()<0 or a.max()>1:
        raise ValueError("Expected normalized data")
    return a


def write(path, rgba, *, color=False):
    import bpy
    p=Path(path).resolve()
    if p.exists() or p.suffix.lower()!='.png':
        raise ValueError("New PNG required")
    a=_unit(rgba)
    if a.ndim==2:
        a=np.repeat(a[:,:,None],3,axis=2)
    if a.ndim!=3 or a.shape[-1] not in (3,4):
        raise ValueError("Expected RGB, RGBA or channel")
    if a.shape[-1]==3:
        a=np.dstack([a,np.ones(a.shape[:2],np.float32)])
    p.parent.mkdir(parents=True,exist_ok=True)
    im=bpy.data.images.new("ABP export",a.shape[1],a.shape[0],alpha=True,float_buffer=True)
    try:
        im.colorspace_settings.name="Linear Rec.709" if color else 'Non-Color'
        if not color:
            im.alpha_mode='CHANNEL_PACKED'
        im.pixels.foreach_set(np.ascontiguousarray(a[::-1]).ravel())
        im.update()
        im.file_format='PNG'
        im.filepath_raw=str(p)
        im.save()
    finally:
        bpy.data.images.remove(im)
    return p


def wear(kind, *, up, wet, sheltered, edge, contact, noise):
    """Normalized masks, all in the same layout. Inputs must describe the asset."""
    u,w,s,e,c,n=np.broadcast_arrays(*map(_unit,(up,wet,sheltered,edge,contact,noise)))
    patterns={"moss":u*w*(1-c),"dust":u*(1-w)*(1-c),"rust":w*(s+e-s*e),
              "rub":c*(.3+.7*e),"streak":(1-u)*w*(1-s)}
    return patterns[kind]*(.35+.65*n)


def tile(size=512, *, family="stone", seed=1, repeats=5):
    """Periodic noise sampled at texel centers. Linear colors and OpenGL tangent normals."""
    if not isinstance(repeats,int) or repeats<1 or size<16:
        raise ValueError("Use positive integer frequency and size >= 16")
    palette={"stone":([.23,.21,.19],.73,0.),"paint":([.12,.31,.39],.47,0.),
             "metal":([.54,.54,.52],.34,1.)}
    color,r,m=palette[family]
    y,x=np.mgrid[:size,:size]*2*np.pi/size
    rng=np.random.default_rng(seed)
    noise=np.zeros_like(x)
    for i in range(16):
        a,b=rng.integers(1,repeats+1,size=2)*(2**(i//5))
        noise+=np.cos(a*x+rng.uniform(0,6.28))*np.sin(b*y+rng.uniform(0,6.28))/(1+i*.2)
    n=(noise-noise.min())/np.ptp(noise)
    dx=np.roll(n,-1,1)-np.roll(n,1,1)
    dy=np.roll(n,-1,0)-np.roll(n,1,0)
    normal=np.stack([-dx,dy,np.ones_like(n)],axis=-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    return dict(base=(.65+.7*n[...,None])*color,normal=(normal+1)/2,
                roughness=r+.16*(n-.5),metallic=np.full_like(n,m),ao=np.ones_like(n))


def import_maps(base, normal, roughness, metallic, ao, *, normal_y):
    """Explicit Material Maker / other external maps. No script, installer or file discovery."""
    if normal_y not in ("+Y","-Y"):
        raise ValueError("Declare the source tangent convention")
    n=pixels(normal)[:,:,:3]
    if normal_y=="-Y":
        n[:,:,1]=1-n[:,:,1]
    return dict(base=pixels(base,data=False)[:,:,:3],normal=n,roughness=pixels(roughness)[:,:,0],
                metallic=pixels(metallic)[:,:,0],ao=pixels(ao)[:,:,0])


def _channels(maps):
    a,r,m=(_unit(maps[k]) for k in ('ao','roughness','metallic'))
    if a.ndim!=2 or a.shape!=r.shape or a.shape!=m.shape:
        raise ValueError("Use equally sized scalar AO, roughness, metallic maps")
    return np.stack([a,r,m],axis=2)


def verify_orm(path,maps,tolerance=1.5/255):
    expected=_channels(maps)
    actual=pixels(path)[:,:,:3]
    if expected.shape!=actual.shape:
        raise ValueError("Wrong ORM resolution")
    error=np.max(abs(actual-expected),axis=(0,1))
    return dict(state="FAIL" if max(error)>tolerance else "CHECKED",
                max_error=dict(zip(("AO","Roughness","Metallic"),map(float,error))))


def export_set(folder,maps):
    """Emit Blender +Y and Unreal -Y normals separately. No private path manifests."""
    orm=_channels(maps)
    base,n=(_unit(maps[k]) for k in ('base','normal'))
    if base.shape!=orm.shape or n.shape!=orm.shape:
        raise ValueError("Inconsistent map layouts")
    d=Path(folder)
    d.mkdir(parents=True,exist_ok=False)
    write(d/'BaseColor.png',base,color=True)
    write(d/'Normal_GL.png',n)
    dx=n.copy()
    dx[:,:,1]=1-dx[:,:,1]
    write(d/'Normal_DX.png',dx)
    write(d/'ORM.png',orm)
    out=verify_orm(d/'ORM.png',maps)
    out["normal_max_error"]=max(float(np.max(abs(pixels(d/('Normal_'+k+'.png'))[:,:,:3]-arr)))
                                 for k,arr in (("GL",n),("DX",dx)))
    if out["normal_max_error"]>1.5/255:
        out["state"]="FAIL"
    return out


def material(folder, name, *, scale=1.):
    """New editable material only. Caller assigns to an approved independent copy."""
    import bpy
    if scale<=0:
        raise ValueError("UV repeat must be positive")
    d=Path(folder)
    files=['BaseColor.png','Normal_GL.png','ORM.png']
    if not all((d/f).is_file() for f in files):
        raise FileNotFoundError("Incomplete map set")
    mat=bpy.data.materials.new(name)
    images=[]
    try:
        mat.use_nodes=True
        nodes=mat.node_tree.nodes
        link=mat.node_tree.links.new
        def node(kind,x,y):
            t=nodes.new("ShaderNode"+kind)
            t.location=(x,y)
            return t
        bs=next(t for t in nodes if t.type=='BSDF_PRINCIPLED')
        uv=node("TexCoord",-1300,0)
        mapping=node("Mapping",-1100,0)
        link(uv.outputs["UV"],mapping.inputs["Vector"])
        mapping.inputs["Scale"].default_value=(scale,scale,1)
        tex=[]
        for i,f in enumerate(files):
            t=node("TexImage",-820,420-i*360)
            im=bpy.data.images.load(str((d/f).resolve()),check_existing=False)
            images.append(im)
            im.colorspace_settings.name="Non-Color" if i else "sRGB"
            t.image=im
            t.label=f
            link(mapping.outputs["Vector"],t.inputs["Vector"])
            tex.append(t.outputs["Color"])
        link(tex[0],bs.inputs["Base Color"])
        norm=node("NormalMap",-460,40)
        link(tex[1],norm.inputs["Color"])
        link(norm.outputs[0],bs.inputs["Normal"])
        split=node("SeparateColor",-460,-310)
        split.label="AO (R) / Roughness (G) / Metallic (B)"
        link(tex[2],split.inputs["Color"])
        link(split.outputs[1],bs.inputs["Roughness"])
        link(split.outputs[2],bs.inputs["Metallic"])
        return mat
    except Exception:
        bpy.data.materials.remove(mat)
        for im in images:
            if not im.users:
                bpy.data.images.remove(im)
        raise
