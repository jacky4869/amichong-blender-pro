# SPDX-License-Identifier: GPL-3.0-or-later
"""Disposable Blender background previews. Only selected evaluated meshes are copied."""
from pathlib import Path
from contextlib import contextmanager
import math
import runpy

_gpu = runpy.run_path(str(Path(__file__).with_name("render_resources.py")))
sequence = _gpu["sequence"]


def _guard():
    import bpy
    if not bpy.app.background:
        raise RuntimeError("Use separate background Blender on a saved copy")


@contextmanager
def stage(meshes, camera, lights=(), *, size=(640,640), samples=8, world=None, exposure=0):
    import bpy
    _guard()
    if (not meshes or any(o.type!="MESH" for o in meshes) or camera.type!="CAMERA"
            or any(o.type!="LIGHT" for o in lights) or min(size)<16 or samples<1):
        raise ValueError("Specify target meshes, lights and camera")
    graph=bpy.context.evaluated_depsgraph_get()
    s=bpy.data.scenes.new("ABP isolated")
    objects=[]
    geometry=[]
    def add(name,data,matrix):
        ob=bpy.data.objects.new(name,data)
        objects.append(ob)
        s.collection.objects.link(ob)
        ob.matrix_world=matrix.copy()
        return ob
    try:
        for o in meshes:
            e=o.evaluated_get(graph)
            me=bpy.data.meshes.new_from_object(e,depsgraph=graph)
            geometry.append(me)
            obj=add(o.name,me,e.matrix_world)
            for t,src in zip(obj.material_slots,e.material_slots):
                t.material=src.material
        s.camera=add("ABP camera",camera.data,camera.evaluated_get(graph).matrix_world)
        lamps=[add(o.name,o.data,o.evaluated_get(graph).matrix_world) for o in lights]
        s.world=world
        s.render.engine="CYCLES"
        s.cycles.device="GPU"
        s.cycles.samples=samples
        s.cycles.use_denoising=False
        s.cycles.use_animated_seed=False
        s.render.resolution_percentage=100
        s.render.resolution_x,s.render.resolution_y=size
        s.render.film_transparent=True
        s.render.image_settings.file_format='PNG'
        s.render.image_settings.color_mode='RGBA'
        s.view_settings.exposure=exposure
        yield s,lamps
    finally:
        bpy.data.scenes.remove(s)
        for ob in objects:
            bpy.data.objects.remove(ob,do_unlink=True)
        for me in geometry:
            if not me.users:
                bpy.data.meshes.remove(me)


def still(scene,path):
    import bpy
    _guard()
    p=Path(path).resolve()
    if p.exists() or p.suffix.lower()!='.png':
        raise ValueError("Use a fresh PNG")
    with _gpu["cycles"](scene, large=_gpu["needs_sample"](scene)):
        if p.exists():
            raise FileExistsError(p)
        p.parent.mkdir(parents=True,exist_ok=True)
        scene.render.filepath=str(p)
        if 'FINISHED' not in bpy.ops.render.render(scene=scene.name,write_still=True) or not p.is_file():
            raise RuntimeError("Preview failed")
    return p


@sequence()
def lighting(folder, meshes, camera, lights, *, world=None, **settings):
    """Same framing, exposure and materials. Emissive surfaces remain in the baseline."""
    d=Path(folder)
    d.mkdir(parents=True,exist_ok=False)
    with stage(meshes,camera,lights,world=world,**settings) as (s,lamps):
        result={}
        for k in ["combined","baseline",*(["world"] if world else []),*range(len(lamps))]:
            s.world=world if k in ("combined","world") else None
            for i,ob in enumerate(lamps):
                ob.hide_render=k not in ("combined",i)
            name=f"lamp-{k:02}" if isinstance(k,int) else k
            result[name]=str(still(s,d/(name+'.png')))
        return result


@sequence()
def movie(frames, folder, *, fps=24):
    """Encode ordered PNGs or repeated stage stills. Verify frame count with Blender."""
    import bpy
    _guard()
    paths=[Path(p).resolve() for p in frames]
    if (not paths or not isinstance(fps,int) or fps<=0 or
            any(not p.is_file() or p.suffix.lower()!='.png' for p in paths)):
        raise ValueError("Provide PNG frames and positive integer fps")
    dest=Path(folder).resolve()
    dest.mkdir(parents=True,exist_ok=False)
    s=bpy.data.scenes.new("ABP movie")
    try:
        r=s.render
        ed=s.sequence_editor_create()
        n=0
        for p in paths:
            strip=ed.strips.new_image("frame",str(p),1,1+n)
            strip.frame_final_duration=1
            im=strip.elements[0]
            dims=(im.orig_width,im.orig_height)
            if n==0:
                if min(dims)<16 or any(i%2 for i in dims):
                    raise ValueError("Use even dimensions")
                r.resolution_x,r.resolution_y=dims
                r.resolution_percentage=100
            elif dims!=(r.resolution_x,r.resolution_y):
                raise ValueError("Mixed frame sizes")
            n+=1
        s.view_settings.view_transform='Standard'
        s.frame_start,s.frame_end=1,n
        r.fps=fps
        r.fps_base=1.
        r.image_settings.media_type='VIDEO'
        r.image_settings.file_format='FFMPEG'
        r.ffmpeg.format='MPEG4'
        r.ffmpeg.codec='H264'
        r.ffmpeg.audio_codec='NONE'
        r.filepath=str(dest/'clip')
        if 'FINISHED' not in bpy.ops.render.render(animation=True,scene=s.name):
            raise RuntimeError("Encoding failed")
        files=list(dest.glob("*.mp4"))
        if len(files)!=1:
            raise RuntimeError("Missing unique MP4")
        video=ed.strips.new_movie("verify",str(files[0]),2,1)
        if video.frame_duration!=n:
            raise RuntimeError("Unexpected encoded frame count")
        return files[0]
    finally:
        bpy.data.scenes.remove(s)


@sequence(large=True)
def orbit(folder, meshes, camera, lights, center, *, frames=96, fps=24, **settings):
    from mathutils import Matrix,Vector
    if frames<4:
        raise ValueError("At least four positions")
    d=Path(folder)
    d.mkdir(parents=True,exist_ok=False)
    paths=[]
    t=Matrix.Translation(Vector(center))
    with stage(meshes,camera,lights,**settings) as (s,_):
        first=s.camera.matrix_world.copy()
        for i in range(frames+1):
            s.camera.matrix_world=t @ Matrix.Rotation(math.tau*i/frames,4,'Z') @ t.inverted() @ first
            paths.append(still(s,d/f"view-{i:04}.png"))
    # The endpoint is proof only. Compare it before encoding and review the loop at speed.
    import bpy
    import numpy as np
    def read(p):
        im=bpy.data.images.load(str(p),check_existing=False)
        try:
            a=np.empty(len(im.pixels),np.float32)
            im.pixels.foreach_get(a)
            return a
        finally:
            bpy.data.images.remove(im)
    err=float(np.mean(np.abs(read(paths[0])-read(paths[-1]))))
    return dict(movie=str(movie(paths[:-1],d/'video',fps=fps)),frames=frames,seam_mae=err,
                state="REVIEW",proof=str(paths[-1]))
