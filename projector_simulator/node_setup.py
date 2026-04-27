"""Node tree builder for the projector spotlight.

Pipeline (proper perspective projection):

    TexCoord.Normal --> SeparateXYZ --> (x, y, z)
        u_raw = x / -z
        v_raw = y / -z
        u = u_raw * throw_ratio + 0.5 + lens_shift_h
        v = v_raw * throw_ratio * aspect + 0.5 + lens_shift_v
    CombineXYZ(u, v, 0) --> Image (CLIP) --> GoboMix (Multiply) --> Emission --> Output

Named nodes (so properties can drive them by name):
    PROJ_ThrowX, PROJ_ThrowY  -- Math MULTIPLY (input[1] = throw_ratio | throw*aspect)
    PROJ_ShiftX, PROJ_ShiftY  -- Math ADD     (input[1] = 0.5 + lens_shift_h | _v)
    PROJ_Image, PROJ_Gobo, PROJ_GoboMix, PROJ_Emission
"""
import bpy

NODE_TAG = "projector_sim"


def _clear(nt):
    for n in list(nt.nodes):
        nt.nodes.remove(n)


def _new_math(nt, op, name, x, y, val=0.0):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    n.name = name
    n.location = (x, y)
    n.inputs[1].default_value = val
    return n


def build_projector_node_tree(light):
    light.use_nodes = True
    nt = light.node_tree
    _clear(nt)

    # Output / Emission / GoboMix
    out = nt.nodes.new("ShaderNodeOutputLight"); out.location = (1500, 0)
    emission = nt.nodes.new("ShaderNodeEmission"); emission.location = (1280, 0); emission.name = "PROJ_Emission"
    gobo_mix = nt.nodes.new("ShaderNodeMixRGB"); gobo_mix.location = (1060, 0); gobo_mix.name = "PROJ_GoboMix"
    gobo_mix.blend_type = "MULTIPLY"; gobo_mix.inputs["Fac"].default_value = 1.0
    gobo_mix.inputs["Color2"].default_value = (1.0, 1.0, 1.0, 1.0)

    img = nt.nodes.new("ShaderNodeTexImage"); img.location = (820, 80); img.name = "PROJ_Image"; img.extension = "CLIP"
    gobo = nt.nodes.new("ShaderNodeTexImage"); gobo.location = (820, -240); gobo.name = "PROJ_Gobo"; gobo.extension = "CLIP"

    combine = nt.nodes.new("ShaderNodeCombineXYZ"); combine.location = (640, 0); combine.name = "PROJ_Combine"

    # X path
    shift_x = _new_math(nt, "ADD", "PROJ_ShiftX", 460, 120, 0.5)
    throw_x = _new_math(nt, "MULTIPLY", "PROJ_ThrowX", 280, 120, 1.8)
    div_x = _new_math(nt, "DIVIDE", "PROJ_DivX", 100, 120)
    # Y path
    shift_y = _new_math(nt, "ADD", "PROJ_ShiftY", 460, -120, 0.5)
    throw_y = _new_math(nt, "MULTIPLY", "PROJ_ThrowY", 280, -120, 1.8 * 16.0 / 9.0)
    div_y = _new_math(nt, "DIVIDE", "PROJ_DivY", 100, -120)
    # -z (we want positive forward)
    neg_z = _new_math(nt, "MULTIPLY", "PROJ_NegZ", -100, -360, -1.0)

    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-280, 0); sep.name = "PROJ_Sep"
    texcoord = nt.nodes.new("ShaderNodeTexCoord"); texcoord.location = (-480, 0); texcoord.name = "PROJ_TexCoord"

    L = nt.links
    L.new(texcoord.outputs["Normal"], sep.inputs["Vector"])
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
    L.new(combine.outputs["Vector"], gobo.inputs["Vector"])
    L.new(img.outputs["Color"], gobo_mix.inputs["Color1"])
    L.new(gobo.outputs["Color"], gobo_mix.inputs["Color2"])
    L.new(gobo_mix.outputs["Color"], emission.inputs["Color"])
    L.new(emission.outputs["Emission"], out.inputs["Surface"])

    nt[NODE_TAG] = True
    return nt


def get_node(light, name):
    if not light or not light.use_nodes:
        return None
    return light.node_tree.nodes.get(name)
