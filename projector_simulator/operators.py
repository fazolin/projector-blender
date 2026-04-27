import bpy
import math
from bpy.props import StringProperty
from . import utils, node_setup


class PROJECTOR_OT_add(bpy.types.Operator):
    bl_idname = "projector.add"
    bl_label = "Add Projector"
    bl_description = "Add a new projector (SpotLight + Empty handle)"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        name = utils.unique_projector_name()

        # Dedicated top-level collection so projectors don't land inside other groups
        scene_coll = context.scene.collection
        coll = bpy.data.collections.get("Projectors")
        if coll is None:
            coll = bpy.data.collections.new("Projectors")
            scene_coll.children.link(coll)
        elif coll.name not in [c.name for c in scene_coll.children]:
            try:
                scene_coll.children.link(coll)
            except RuntimeError:
                pass

        # Single object: the SpotLight itself IS the projector
        light_data = bpy.data.lights.new(name=name, type="SPOT")
        light_data.energy = 1000.0
        light_data.spot_size = math.radians(45.0)
        light_data.spot_blend = 0.0
        light_data.shadow_soft_size = 0.0
        light_obj = bpy.data.objects.new(name, light_data)
        # SpotLight's default emission direction is -Z (already correct for "forward")
        coll.objects.link(light_obj)

        node_setup.build_projector_node_tree(light_data)

        light_obj.projector.is_projector = True
        p = light_obj.projector
        # Force-touch updates so node tree picks up defaults
        p.throw_ratio = p.throw_ratio
        p.aspect_preset = p.aspect_preset
        p.lens_shift_h = p.lens_shift_h
        p.lens_shift_v = p.lens_shift_v
        p.lumens = p.lumens
        p.color_temperature = p.color_temperature

        for o in context.selected_objects:
            o.select_set(False)
        light_obj.select_set(True)
        context.view_layer.objects.active = light_obj

        self.report({"INFO"}, f"Created {name}")
        return {"FINISHED"}


class PROJECTOR_OT_remove(bpy.types.Operator):
    bl_idname = "projector.remove"
    bl_label = "Remove Projector"
    bl_options = {"REGISTER", "UNDO"}

    target: StringProperty()

    def execute(self, context):
        obj = bpy.data.objects.get(self.target) or context.active_object
        if not obj:
            return {"CANCELLED"}
        ld = obj.data if obj.type == "LIGHT" else None
        # also clean up any legacy parented light children
        for c in list(obj.children):
            if c.type == "LIGHT":
                cld = c.data
                bpy.data.objects.remove(c, do_unlink=True)
                if cld.users == 0:
                    bpy.data.lights.remove(cld)
        bpy.data.objects.remove(obj, do_unlink=True)
        if ld and ld.users == 0:
            bpy.data.lights.remove(ld)
        return {"FINISHED"}


class PROJECTOR_OT_test_pattern(bpy.types.Operator):
    bl_idname = "projector.test_pattern"
    bl_label = "Use Test Pattern"
    bl_description = "Generate a colored grid test pattern"

    def execute(self, context):
        obj = context.active_object
        if not obj or not obj.projector.is_projector:
            self.report({"ERROR"}, "Select a projector")
            return {"CANCELLED"}

        name = "ProjectorTestPattern"
        img = bpy.data.images.get(name)
        if img is None:
            img = bpy.data.images.new(name, width=512, height=512, alpha=False)

        size = 512
        cells = 8
        cell = size // cells
        palette = [
            (1, 0, 0), (1, 0.5, 0), (1, 1, 0), (0, 1, 0),
            (0, 1, 1), (0, 0, 1), (0.6, 0, 1), (1, 0, 1),
        ]
        pixels = [0.0] * (size * size * 4)
        for y in range(size):
            for x in range(size):
                cx = x // cell
                cy = y // cell
                # frame border
                on_border = (x % cell < 2) or (y % cell < 2) or x < 2 or y < 2 or x >= size - 2 or y >= size - 2
                if on_border:
                    r, g, b = 1.0, 1.0, 1.0
                else:
                    r, g, b = palette[(cx + cy) % len(palette)]
                idx = (y * size + x) * 4
                pixels[idx] = r
                pixels[idx + 1] = g
                pixels[idx + 2] = b
                pixels[idx + 3] = 1.0
        img.pixels = pixels
        img.update()

        obj.projector.content_image = img
        obj.projector.content_type = "TEST"
        return {"FINISHED"}


_classes = (PROJECTOR_OT_add, PROJECTOR_OT_remove, PROJECTOR_OT_test_pattern)


def register():
    for c in _classes:
        bpy.utils.register_class(c)


def unregister():
    for c in reversed(_classes):
        try:
            bpy.utils.unregister_class(c)
        except RuntimeError:
            pass
