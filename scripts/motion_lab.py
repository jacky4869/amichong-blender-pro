# SPDX-License-Identifier: GPL-3.0-or-later
"""Entrypoint for the local biped tools. No network, credential store or installers."""
from pathlib import Path
from types import SimpleNamespace
import runpy


def open_lab(*, features=()):
    """Return the local modules. Only allowlisted operations are available."""
    known={'gait','repair','contact','transfer','inspection','review'}
    if isinstance(features,str) or set(features)-known:
        raise PermissionError("Only local motion features are supported")
    import bpy
    if not bpy.app.background or bpy.app.online_access or bpy.context.mode!='OBJECT':
        raise RuntimeError("Use offline background Blender in Object mode")
    def load(stem):
        scope=runpy.run_path(str(Path(__file__).with_name(stem+'.py')))
        return SimpleNamespace(**{k:v for k,v in scope.items() if not k.startswith('_')})
    source=load('integration').verify()
    return SimpleNamespace(stride=load('motion_stride'),apply=load('motion_apply'),
                           surface=load('motion_surface'),review=load('motion_review'),
                           rig=load('motion_rig'),qa=load('motion_qa'),fbx=load('motion_fbx'),
                           sources=source)

