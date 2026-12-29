# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate six flat grey orthographic previews in an isolated Blender background job."""
from pathlib import Path
import runpy
from mathutils import Vector, Matrix
import bpy

_queue = runpy.run_path(str(Path(__file__).with_name("render_resources.py")))["sequence"]


@_queue()
def preview(names, output, front=(0,-1,0), size=768):
    """Output must be a new directory. Z is up. Use explicit static Mesh names."""
    if not bpy.app.background:
        raise RuntimeError("Use a separate background Blender, or MCP look in the live session")
    if not names or isinstance(names,str) or len(names)!=len(set(names)):
        raise ValueError("Supply a list of distinct object names")
    f = Vector(front)
    if len(f)!=3 or not f.length > 0 or f.z != 0 or not 128<=size<=4096:
        raise ValueError("Horizontal front and 128-4096px required")
    f.normalize()
    z = Vector((0,0,1))
    right = z.cross(f)
    views = [('01_front', f,z), ('02_back', -f,z), ('03_left', -right,z),
             ('04_right', right,z), ('05_top',z,-f), ('06_three_quarter',f+right+.65*z,z)]
    graph = bpy.context.evaluated_depsgraph_get()
    scene = bpy.data.scenes.new('AMI_review')
    camera = bpy.data.cameras.new('AMI_ortho')
    items, meshes, corners, files = [],[],[],[]
    try:
        for name in names:
            src = bpy.context.view_layer.objects.get(name)
            if not src or src.type!='MESH':
                raise ValueError(f"Expected visible static mesh: {name}")
            ev = src.evaluated_get(graph)
            mesh = bpy.data.meshes.new_from_object(ev, depsgraph=graph)
            meshes.append(mesh)
            if not mesh.polygons:
                raise ValueError(f"Empty mesh: {name}")
            ob = bpy.data.objects.new('AMI_review_piece',mesh)
            items.append(ob)
            scene.collection.objects.link(ob)
            ob.matrix_world = ev.matrix_world.copy()
            corners.extend(ev.matrix_world @ Vector(pt) for pt in ev.bound_box)
        low = Vector([min(p[i] for p in corners) for i in range(3)])
        high = Vector([max(p[i] for p in corners) for i in range(3)])
        radius = (high-low).length
        if not radius>0:
            raise ValueError("Empty bounds")
        center = (low+high)*.5
        eye = bpy.data.objects.new('AMI_camera',camera)
        items.append(eye)
        scene.collection.objects.link(eye)
        scene.camera = eye
        camera.type = 'ORTHO'
        camera.clip_start = max(.0001, radius*.001)
        camera.clip_end = max(10,radius*6)
        render = scene.render
        render.engine = 'BLENDER_WORKBENCH'
        render.resolution_x = render.resolution_y = size
        render.resolution_percentage = 100
        render.image_settings.file_format = 'PNG'
        render.film_transparent = False
        scene.display.render_aa = '8'
        sh = scene.display.shading
        sh.light = 'STUDIO'
        sh.color_type = 'SINGLE'
        sh.single_color = (.62,.62,.62)
        sh.show_cavity = True
        sh.cavity_type = 'WORLD'
        sh.show_object_outline = True
        out = Path(output).resolve()
        out.mkdir(parents=True,exist_ok=False)
        for label, direction, up in views:
            normal = direction.normalized()
            x = up.cross(normal).normalized()
            y = normal.cross(x)
            pose = Matrix((x,y,normal)).transposed().to_4x4()
            pose.translation = center + normal*(2*radius)
            eye.matrix_world = pose
            camera.ortho_scale = 2.25*max(abs((p-center).dot(axis)) for p in corners for axis in (x,y))
            target = out/(label+'.png')
            render.filepath = str(target)
            bpy.ops.render.render(write_still=True,scene=scene.name)
            if not target.is_file() or not target.stat().st_size:
                raise RuntimeError(f"Render failed: {label}")
            files.append(str(target))
        return files
    finally:
        for ob in items:
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.data.scenes.remove(scene)
        bpy.data.cameras.remove(camera)
        for mesh in meshes:
            bpy.data.meshes.remove(mesh)
