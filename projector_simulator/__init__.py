bl_info = {
    "name": "Projector Simulator",
    "author": "ADA",
    "version": (0, 1, 0),
    "blender": (4, 0, 0),
    "location": "View3D > Sidebar (N) > Projector",
    "description": "Physically-based video projector simulator for Cycles",
    "category": "Lighting",
}

import importlib
from . import properties, operators, node_setup, panels, utils

_modules = (utils, node_setup, properties, operators, panels)


def register():
    for m in _modules:
        importlib.reload(m)
    for m in _modules:
        if hasattr(m, "register"):
            m.register()


def unregister():
    for m in reversed(_modules):
        if hasattr(m, "unregister"):
            try:
                m.unregister()
            except Exception as e:
                print(f"[projector_simulator] unregister {m.__name__}: {e}")
