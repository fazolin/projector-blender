import bpy
import math
from bpy.props import (
    BoolProperty, FloatProperty, IntProperty, EnumProperty,
    StringProperty, PointerProperty, FloatVectorProperty,
)
from . import utils, node_setup


ASPECT_ITEMS = [
    ("16:9", "16:9", "Widescreen"),
    ("16:10", "16:10", "Widescreen 16:10"),
    ("4:3", "4:3", "Standard 4:3"),
    ("2.39", "2.39:1 Cinemascope", "Cinemascope"),
    ("CUSTOM", "Custom", "Custom resolution"),
]

CONTENT_ITEMS = [
    ("IMAGE", "Image", ""),
    ("VIDEO", "Video", ""),
    ("TEST", "Test Pattern", ""),
]


def _light_of(obj):
    if obj and obj.type == "LIGHT":
        return obj.data
    for c in (obj.children if obj else []):
        if c.type == "LIGHT":
            return c.data
    return None


def _apply_cone(p, light):
    ratio = utils.aspect_ratio_value(p.aspect_preset, p.res_x, p.res_y)
    half = utils.throw_to_half_angle(
        p.throw_ratio, ratio, p.lens_shift_h, p.lens_shift_v
    )
    light.spot_size = half * 2.0
    light.spot_blend = 0.0
    # cone size affects how much flux is wasted outside the rectangle:
    _apply_lumens(p, light)


def _apply_throw_and_aspect(p, light):
    ratio = utils.aspect_ratio_value(p.aspect_preset, p.res_x, p.res_y)
    tx = node_setup.get_node(light, "PROJ_ThrowX")
    ty = node_setup.get_node(light, "PROJ_ThrowY")
    if tx:
        tx.inputs[1].default_value = p.throw_ratio
    if ty:
        ty.inputs[1].default_value = p.throw_ratio * ratio
    _apply_cone(p, light)


def _apply_shift(p, light):
    sx = node_setup.get_node(light, "PROJ_ShiftX")
    sy = node_setup.get_node(light, "PROJ_ShiftY")
    if sx:
        sx.inputs[1].default_value = 0.5 + p.lens_shift_h
    if sy:
        sy.inputs[1].default_value = 0.5 + p.lens_shift_v
    _apply_cone(p, light)


def _update_throw(self, context):
    obj = self.id_data
    light = _light_of(obj)
    if not light:
        return
    _apply_throw_and_aspect(self, light)


def _update_lens_shift(self, context):
    obj = self.id_data
    light = _light_of(obj)
    if not light:
        return
    _apply_shift(self, light)


def _update_aspect(self, context):
    obj = self.id_data
    light = _light_of(obj)
    if not light:
        return
    _apply_throw_and_aspect(self, light)


# Empirically calibrated against real-world projector brightness as perceived
# in the Cycles viewport. Pure photometric efficacy of D65 is ~178 lm/W of
# radiant flux, but Cycles' textured Spot light treats `light.energy` more
# like per-steradian radiance than total flux, so the effective conversion
# in the viewport is much lower. This constant is the value of W per
# delivered ANSI lumen at the screen rectangle that matches a real
# projector's perceived brightness.
LUMENS_PER_WATT = 8.0


def _cone_to_rect_loss(p, aspect):
    """Cycles Spot emits radiant flux uniformly over its cone solid angle;
    the image texture's CLIP extension blanks everything outside the
    rectangle. So only (rect_solid_angle / cone_solid_angle) of the flux
    reaches the screen. We compensate energy by 1/that ratio so that
    the configured ANSI lumens equals lumens delivered onto the rect.
    """
    throw = max(0.01, p.throw_ratio)
    hx = (0.5 + abs(p.lens_shift_h)) / throw                # tan(half) X axis
    hy = (0.5 + abs(p.lens_shift_v)) / (throw * aspect)     # tan(half) Y axis
    # Spot cone is circular with half-angle = sqrt(hx²+hy²) (the diagonal):
    cone_sa = math.pi * (hx * hx + hy * hy)
    rect_sa = (1.0 / throw) * (1.0 / (throw * aspect))
    if rect_sa <= 0:
        return 1.0
    return cone_sa / rect_sa  # >= 1; growing with shift


def _apply_lumens(p, light):
    aspect = utils.aspect_ratio_value(p.aspect_preset, p.res_x, p.res_y)
    factor = _cone_to_rect_loss(p, aspect)
    light.energy = (p.lumens / LUMENS_PER_WATT) * factor


def _update_lumens(self, context):
    obj = self.id_data
    light = _light_of(obj)
    if not light:
        return
    _apply_lumens(self, light)


def _update_color_temp(self, context):
    obj = self.id_data
    light = _light_of(obj)
    if not light:
        return
    light.color = utils.kelvin_to_rgb(self.color_temperature)


def _update_image(self, context):
    obj = self.id_data
    light = _light_of(obj)
    if not light:
        return
    n = node_setup.get_node(light, "PROJ_Image")
    if n:
        n.image = self.content_image


def _update_gobo(self, context):
    obj = self.id_data
    light = _light_of(obj)
    if not light:
        return
    n = node_setup.get_node(light, "PROJ_Gobo")
    if n:
        n.image = self.gobo_image


class ProjectorProperties(bpy.types.PropertyGroup):
    is_projector: BoolProperty(default=False)

    throw_ratio: FloatProperty(
        name="Throw Ratio", default=1.8, min=0.4, max=4.0,
        description="distance / projection width",
        update=_update_throw,
    )

    aspect_preset: EnumProperty(
        name="Aspect", items=ASPECT_ITEMS, default="16:9",
        update=_update_aspect,
    )
    res_x: IntProperty(name="Width", default=1920, min=1, update=_update_aspect)
    res_y: IntProperty(name="Height", default=1080, min=1, update=_update_aspect)

    lens_shift_h: FloatProperty(
        name="Lens Shift H", default=0.0, min=-1.0, max=1.0,
        update=_update_lens_shift,
    )
    lens_shift_v: FloatProperty(
        name="Lens Shift V", default=-0.5, min=-1.5, max=1.0,
        description="Vertical lens shift. -0.5 = image bottom at optical axis "
                    "(real projector default). 0 = centered on axis.",
        update=_update_lens_shift,
    )

    content_type: EnumProperty(name="Content", items=CONTENT_ITEMS, default="TEST")
    content_image: PointerProperty(
        name="Image", type=bpy.types.Image, update=_update_image,
    )

    gobo_image: PointerProperty(
        name="Gobo", type=bpy.types.Image, update=_update_gobo,
    )

    lumens: IntProperty(
        name="Brightness (ANSI lm)", default=3000, min=0, max=50000,
        description="ANSI lumens output. Typical projectors: 2000–5000 lm.",
        update=_update_lumens,
    )
    color_temperature: IntProperty(
        name="Color Temp (K)", default=6500, min=2700, max=9000,
        update=_update_color_temp,
    )


_classes = (ProjectorProperties,)


def register():
    for c in _classes:
        bpy.utils.register_class(c)
    bpy.types.Object.projector = PointerProperty(type=ProjectorProperties)


def unregister():
    if hasattr(bpy.types.Object, "projector"):
        del bpy.types.Object.projector
    for c in reversed(_classes):
        try:
            bpy.utils.unregister_class(c)
        except RuntimeError:
            pass
