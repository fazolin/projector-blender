bl_info = {
    "name": "Projector Simulator",
    "author": "ADA",
    "version": (0, 0, 1),
    "blender": (4, 0, 0),
    "location": "View3D > Sidebar (N) > Projector",
    "description": "Simulate physically plausible video projectors in Cycles",
    "category": "Lighting",
}

from . import panels, operators, properties


def register():
    operators.register()
    properties.register()
    panels.register()


def unregister():
    panels.unregister()
    properties.unregister()
    operators.unregister()
