# SPDX-License-Identifier: GPL-3.0-or-later
"""Editable metric box projection on approved static copies, or original UV toolkit for game assets.
Caller supplies the named editable material and explicit node sockets. No scene resets.
"""
import math
from pathlib import Path
def clear_browser_history(*,isolated_copy=False,reset_output=False):
    """Use only when preparing an independent saved copy. Does not scan the serialized file."""
    import bpy
    if isolated_copy is not True or not bpy.app.background or bpy.app.online_access:
        raise RuntimeError("Offline background copy required")
    count=0
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type!='FILE_BROWSER' or not space.params:continue
                cfg=space.params
                if cfg.directory:
                    cfg.directory=b'_'*len(cfg.directory)
                    cfg.directory=b'//'
                if cfg.filename:
                    cfg.filename='_'*len(cfg.filename.encode('utf8'))
                    cfg.filename=''
                count+=1
    if reset_output:
        # Render paths in previously saved files may contain multiple older suffixes.
        for scene in bpy.data.scenes:
            scene.render.filepath='//'+'_'*1021
            scene.render.filepath='//renders/'
    return count

def project(mat,folder,anchor,*,tile_m,relief_m,base_socket,rough_socket,metal_socket,
            height_socket, bump,unit_m=1.,grain_tint=False):
    import bpy
    if not bpy.app.background or bpy.app.online_access:raise RuntimeError("Isolated offline process only")
    if not all(math.isfinite(t) and t>0 for t in (tile_m,relief_m,unit_m)):raise ValueError("Use metres")
    if mat.library or mat.users or mat.node_tree is None:raise ValueError("Supply a new independent material copy")
    tree=mat.node_tree
    if any(k.id_data!=tree for k in [base_socket,rough_socket,metal_socket,height_socket,bump]):raise ValueError("Wrong graph")
    if anchor.type!='EMPTY' or any(abs(x-1)>1.e-5 for x in anchor.matrix_world.to_scale()):raise ValueError('Unit mapping anchor required')
    if any(abs(anchor.matrix_world[i][j]-float(i==j))>1.e-5 for i in range(4) for j in range(4)):
        raise ValueError("World origin for aligned seams")
    def node(kind,name,x,y):
        n=tree.nodes.new('ShaderNode'+kind)
        n.name=n.label='PBR '+name
        n.location=(x,y)
        return n
    link=tree.links.new
    tc=node('TexCoord','Anchor',-2280,-820)
    tc.object=anchor
    mapping=node('Mapping','Tile metres',-2030,-820)
    mapping.inputs['Scale'].default_value=(unit_m/tile_m,)*3
    link(tc.outputs['Object'],mapping.inputs['Vector'])
    textures={}
    for i,(key,role) in enumerate((('BaseColor','sRGB'),('Height','Non-Color'),('ORM','Non-Color'))):
        n=node('TexImage',key,-1790,-770-i*320)
        img=bpy.data.images.load(str((Path(folder)/(key+'.png')).resolve()),check_existing=False)
        img.colorspace_settings.name=role
        img.pack()
        # A shorter string may leave part of the previous UTF-8 source in the serialized field.
        # Overwrite that range in both fields before assigning the final path.
        clean='//textures/'+key+'.png'
        def padding(path):
            return '//'+'_'*max(1,len(path.encode('utf8'))-2)
        img.filepath_raw=padding(img.filepath_raw)
        img.filepath=clean
        # The packed item has a separate persisted source path, even after Image.filepath changes.
        for item in img.packed_files:
            item.filepath=padding(item.filepath)
            item.filepath=clean
            if item.filepath.replace('\\','/')!='//textures/'+key+'.png':
                raise RuntimeError('Packed texture must have a relative path')
        n.image=img
        n.projection='BOX';n.projection_blend=.26;n.extension='REPEAT'
        link(mapping.outputs['Vector'],n.inputs['Vector'])
        textures[key]=n.outputs['Color']
    split=node('SeparateColor','ORM',-1410,-1390)
    link(textures['ORM'],split.inputs['Color'])
    rgb=textures['BaseColor']
    if grain_tint:
        broad=node('TexNoise','Slow stone variation',-1510,-1990)
        link(tc.outputs['Object'],broad.inputs['Vector']);broad.inputs['Scale'].default_value=3.4*unit_m
        broad.inputs['Detail'].default_value=3.2
        amount=node('MapRange','Weather tint',-1210,-1960)
        amount.inputs['To Min'].default_value=.68;amount.inputs['To Max'].default_value=1.24
        link(broad.outputs['Fac'],amount.inputs['Value'])
        stain=node('MixRGB','Weather veil',-940,-1770)
        stain.blend_type='MULTIPLY';stain.inputs[0].default_value=.74
        link(rgb,stain.inputs[1]);link(amount.outputs['Result'],stain.inputs[2]);rgb=stain.outputs[0]
    link(rgb,base_socket)
    link(split.outputs[1],rough_socket);link(split.outputs[2],metal_socket)
    link(textures['Height'],height_socket)
    bump.inputs['Strength'].default_value=1.
    bump.inputs['Distance'].default_value=relief_m/unit_m
    # AO is kept in ORM for export. Tangent normals are not a valid replacement for world BOX projection.
    return dict(metres=unit_m/float(mapping.inputs['Scale'].default_value[0]),
                packed=all(tree.nodes['PBR '+k].image.packed_file is not None for k in textures),
                roles={k:tree.nodes['PBR '+k].image.colorspace_settings.name for k in textures})
def audit_maps(folder):
    import bpy
    r={}
    for k in ('BaseColor','Normal_GL','Normal_DX','ORM','Height'):
        i=bpy.data.images.load(str(Path(folder)/(k+'.png')),check_existing=False)
        try:
            if k!='BaseColor':i.colorspace_settings.name='Non-Color'
            if not all(i.size):raise ValueError('Decode')
            r[k]=i.colorspace_settings.name
        finally:bpy.data.images.remove(i)
    return r

