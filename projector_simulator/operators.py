import math
import bpy
import bmesh


BODY_W = 0.60   # local X
BODY_H = 0.27   # local Y
BODY_D = 0.72   # local Z (depth, behind the lens face)
LENS_RADIUS = 0.08
LENS_LENGTH = 0.05


def _build_body_mesh():
    bm = bmesh.new()
    # Box: extends from z=0 (lens face) to z=+BODY_D (back), centered on x and y.
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= BODY_W
        v.co.y *= BODY_H
        v.co.z = v.co.z * BODY_D + BODY_D / 2.0

    # Lens cylinder sticking forward through the front face.
    cyl = bmesh.ops.create_cone(
        bm, segments=32, radius1=LENS_RADIUS, radius2=LENS_RADIUS,
        depth=LENS_LENGTH, cap_ends=True,
    )
    # cone is created along Z up, centered at origin → shift so half pokes out (-Z) past lens face
    for v in cyl["verts"]:
        v.co.z -= LENS_LENGTH / 2.0

    mesh = bpy.data.meshes.new("ProjectorBody")
    bm.to_mesh(mesh)
    bm.free()
    return mesh


THROW_RATIO = 1.8
ASPECT = 16.0 / 9.0


def _build_node_tree(light):
    light.use_nodes = True
    nt = light.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)

    out = nt.nodes.new("ShaderNodeOutputLight")
    out.location = (1300, 0)
    emission = nt.nodes.new("ShaderNodeEmission")
    emission.location = (1100, 0)
    img = nt.nodes.new("ShaderNodeTexImage")
    img.location = (820, 0)
    img.name = "PROJ_Image"
    img.extension = "CLIP"

    combine = nt.nodes.new("ShaderNodeCombineXYZ")
    combine.location = (640, 0)

    shift_x = nt.nodes.new("ShaderNodeMath")
    shift_x.operation = "ADD"; shift_x.location = (460, 120)
    shift_x.name = "PROJ_ShiftX"
    shift_x.inputs[1].default_value = 0.5
    throw_x = nt.nodes.new("ShaderNodeMath")
    throw_x.operation = "MULTIPLY"; throw_x.location = (280, 120)
    throw_x.name = "PROJ_ThrowX"
    throw_x.inputs[1].default_value = THROW_RATIO
    div_x = nt.nodes.new("ShaderNodeMath")
    div_x.operation = "DIVIDE"; div_x.location = (100, 120)

    shift_y = nt.nodes.new("ShaderNodeMath")
    shift_y.operation = "ADD"; shift_y.location = (460, -120)
    shift_y.name = "PROJ_ShiftY"
    # Bottom of image sits at optical axis (real projector default —
    # image projects in the upper half of the cone, like a unit on the floor
    # aimed at a wall).
    shift_y.inputs[1].default_value = 0.0
    throw_y = nt.nodes.new("ShaderNodeMath")
    throw_y.operation = "MULTIPLY"; throw_y.location = (280, -120)
    throw_y.name = "PROJ_ThrowY"
    throw_y.inputs[1].default_value = THROW_RATIO * ASPECT
    div_y = nt.nodes.new("ShaderNodeMath")
    div_y.operation = "DIVIDE"; div_y.location = (100, -120)

    neg_z = nt.nodes.new("ShaderNodeMath")
    neg_z.operation = "MULTIPLY"; neg_z.location = (-100, -360)
    neg_z.inputs[1].default_value = -1.0

    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-280, 0)
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-480, 0)

    L = nt.links
    L.new(tc.outputs["Normal"], sep.inputs["Vector"])
    L.new(sep.outputs["Z"], neg_z.inputs[0])
    L.new(sep.outputs["X"], div_x.inputs[0])
    L.new(neg_z.outputs[0], div_x.inputs[1])
    L.new(sep.outputs["Y"], div_y.inputs[0])
    L.new(neg_z.outputs[0], div_y.inputs[1])
    L.new(div_x.outputs[0], throw_x.inputs[0])
    L.new(div_y.outputs[0], throw_y.inputs[0])
    L.new(throw_x.outputs[0], shift_x.inputs[0])
    L.new(throw_y.outputs[0], shift_y.inputs[0])
    L.new(shift_x.outputs[0], combine.inputs["X"])
    L.new(shift_y.outputs[0], combine.inputs["Y"])
    L.new(combine.outputs["Vector"], img.inputs["Vector"])
    L.new(img.outputs["Color"], emission.inputs["Color"])
    L.new(emission.outputs["Emission"], out.inputs["Surface"])

    return img


def spot_size_for(throw, aspect, lens_shift_h=0.0, lens_shift_v=0.0):
    # In tangent space the image rect spans:
    #   x ∈ [(-0.5 - lens_shift_h)/throw, (0.5 - lens_shift_h)/throw]
    #   y ∈ [-lens_shift_v/(throw*aspect), (1 - lens_shift_v)/(throw*aspect)]
    # Spot half-angle must reach the farthest corner from the origin.
    hx = (0.5 + abs(lens_shift_h)) / throw
    hy = max(abs(lens_shift_v), abs(1.0 - lens_shift_v)) / (throw * aspect)
    return 2.0 * math.atan(math.sqrt(hx * hx + hy * hy))


class PROJECTOR_OT_add(bpy.types.Operator):
    bl_idname = "projector.add"
    bl_label = "Add Projector"
    bl_description = "Add a spot light projector with a default 1920x1080 texture"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        light_data = bpy.data.lights.new(name="Projector", type="SPOT")
        light_data.spot_blend = 0.0
        _build_node_tree(light_data)

        obj = bpy.data.objects.new("Projector", light_data)
        context.scene.collection.objects.link(obj)
        obj.rotation_euler = (math.radians(90.0), 0.0, 0.0)

        body_mesh = _build_body_mesh()
        body = bpy.data.objects.new("ProjectorBody", body_mesh)
        context.scene.collection.objects.link(body)
        body.parent = obj
        # don't let the chassis block the spot light cone
        body.visible_shadow = False

        obj.projector.is_projector = True
        # Touch a property to fire the update — assigns the generated image,
        # sets throw_y aspect, and sizes the spot cone for the current shifts.
        obj.projector.resolution_preset = obj.projector.resolution_preset

        for o in context.selected_objects:
            o.select_set(False)
        obj.select_set(True)
        context.view_layer.objects.active = obj
        return {"FINISHED"}


class PROJECTOR_OT_use_test_pattern(bpy.types.Operator):
    bl_idname = "projector.use_test_pattern"
    bl_label = "Use Test Pattern"
    bl_description = "Clear the content image and fall back to the generated COLOR_GRID for this resolution"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        obj = context.object
        return obj and obj.type == "LIGHT" and obj.projector.is_projector

    def execute(self, context):
        context.object.projector.content_image = None
        return {"FINISHED"}


_classes = (PROJECTOR_OT_add, PROJECTOR_OT_use_test_pattern)


def register():
    for c in _classes:
        bpy.utils.register_class(c)


def unregister():
    for c in reversed(_classes):
        bpy.utils.unregister_class(c)
