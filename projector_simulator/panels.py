import bpy
from . import utils


def _active_projector(context):
    obj = context.active_object
    if obj and getattr(obj, "projector", None) and obj.projector.is_projector:
        return obj
    return None


class PROJECTOR_PT_main(bpy.types.Panel):
    bl_idname = "PROJECTOR_PT_main"
    bl_label = "Projector Simulator"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Projector"

    def draw(self, context):
        layout = self.layout
        layout.operator("projector.add", icon="OUTLINER_OB_LIGHT")

        obj = _active_projector(context)
        if not obj:
            layout.label(text="Select a projector", icon="INFO")
            return

        layout.label(text=f"Active: {obj.name}", icon="LIGHT_SPOT")
        layout.operator("projector.remove", icon="X", text="Remove").target = obj.name


class PROJECTOR_PT_optics(bpy.types.Panel):
    bl_idname = "PROJECTOR_PT_optics"
    bl_label = "Optics"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Projector"
    bl_parent_id = "PROJECTOR_PT_main"

    @classmethod
    def poll(cls, context):
        return _active_projector(context) is not None

    def draw(self, context):
        obj = _active_projector(context)
        p = obj.projector
        layout = self.layout
        col = layout.column(align=True)
        col.prop(p, "throw_ratio")
        # show width @ 1m and @ 3m as quick reference
        w1 = utils.projection_width(p.throw_ratio, 1.0)
        w3 = utils.projection_width(p.throw_ratio, 3.0)
        col.label(text=f"1 m → {w1:.2f} m  |  3 m → {w3:.2f} m wide")

        col = layout.column(align=True)
        col.prop(p, "aspect_preset")
        if p.aspect_preset == "CUSTOM":
            row = col.row(align=True)
            row.prop(p, "res_x")
            row.prop(p, "res_y")

        col = layout.column(align=True)
        col.prop(p, "lens_shift_h", slider=True)
        col.prop(p, "lens_shift_v", slider=True)


class PROJECTOR_PT_content(bpy.types.Panel):
    bl_idname = "PROJECTOR_PT_content"
    bl_label = "Content"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Projector"
    bl_parent_id = "PROJECTOR_PT_main"

    @classmethod
    def poll(cls, context):
        return _active_projector(context) is not None

    def draw(self, context):
        obj = _active_projector(context)
        p = obj.projector
        layout = self.layout
        layout.prop(p, "content_type", expand=True)
        layout.template_ID(p, "content_image", open="image.open")
        layout.operator("projector.test_pattern", icon="TEXTURE")
        if p.content_image:
            layout.template_preview(p.content_image)
        layout.separator()
        layout.label(text="Gobo")
        layout.template_ID(p, "gobo_image", open="image.open")


class PROJECTOR_PT_light(bpy.types.Panel):
    bl_idname = "PROJECTOR_PT_light"
    bl_label = "Light"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Projector"
    bl_parent_id = "PROJECTOR_PT_main"

    @classmethod
    def poll(cls, context):
        return _active_projector(context) is not None

    def draw(self, context):
        obj = _active_projector(context)
        p = obj.projector
        layout = self.layout
        col = layout.column(align=True)
        col.prop(p, "lumens")
        col.prop(p, "color_temperature")


_classes = (
    PROJECTOR_PT_main,
    PROJECTOR_PT_optics,
    PROJECTOR_PT_content,
    PROJECTOR_PT_light,
)


def register():
    for c in _classes:
        bpy.utils.register_class(c)


def unregister():
    for c in reversed(_classes):
        try:
            bpy.utils.unregister_class(c)
        except RuntimeError:
            pass
