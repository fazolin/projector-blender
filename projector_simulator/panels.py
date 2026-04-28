import bpy


class PROJECTOR_PT_main(bpy.types.Panel):
    bl_label = "Projector Simulator"
    bl_idname = "PROJECTOR_PT_main"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Projector"

    def draw(self, context):
        layout = self.layout
        layout.operator("projector.add", icon="LIGHT_SPOT")


class PROJECTOR_PT_data(bpy.types.Panel):
    bl_label = "Projector"
    bl_idname = "PROJECTOR_PT_data"
    bl_space_type = "PROPERTIES"
    bl_region_type = "WINDOW"
    bl_context = "data"

    @classmethod
    def poll(cls, context):
        obj = context.object
        return obj and obj.type == "LIGHT" and obj.projector.is_projector

    def draw(self, context):
        layout = self.layout
        p = context.object.projector

        col = layout.column(align=True)
        col.prop(p, "lumens")
        col.prop(p, "throw_ratio")

        col = layout.column(align=True)
        col.label(text="Content")
        col.template_ID(p, "content_image", open="image.open")
        col.operator("projector.use_test_pattern", icon="TEXTURE")

        col = layout.column(align=True)
        col.prop(p, "resolution_preset")
        if p.resolution_preset == "CUSTOM":
            col.prop(p, "res_x")
            col.prop(p, "res_y")

        col = layout.column(align=True)
        col.prop(p, "lens_shift_h")
        col.prop(p, "lens_shift_v")


_classes = (PROJECTOR_PT_main, PROJECTOR_PT_data)


def register():
    for c in _classes:
        bpy.utils.register_class(c)


def unregister():
    for c in reversed(_classes):
        bpy.utils.unregister_class(c)
