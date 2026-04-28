import bpy
from bpy.props import (
    BoolProperty, FloatProperty, IntProperty, EnumProperty, PointerProperty,
)

from . import operators


RES_ITEMS = [
    ("1920x1080", "1920 × 1080  (16:9 HD)", ""),
    ("3840x2160", "3840 × 2160  (16:9 4K)", ""),
    ("1920x1200", "1920 × 1200  (16:10 WUXGA)", ""),
    ("CUSTOM", "Custom", ""),
]


def _resolve_res(p):
    if p.resolution_preset == "CUSTOM":
        return p.res_x, p.res_y
    w, h = p.resolution_preset.split("x")
    return int(w), int(h)


def _ensure_image(w, h):
    name = f"ProjectorTexture_{w}x{h}"
    img = bpy.data.images.get(name)
    if img is None:
        img = bpy.data.images.new(name=name, width=w, height=h, alpha=False)
        img.generated_type = "COLOR_GRID"
    return img


def _apply(self, context):
    obj = self.id_data
    if obj.type != "LIGHT" or not obj.data.use_nodes:
        return
    nt = obj.data.node_tree
    w, h = _resolve_res(self)
    if w <= 0 or h <= 0:
        return
    aspect = w / h
    throw = self.throw_ratio

    img_node = nt.nodes.get("PROJ_Image")
    if img_node:
        if self.content_image:
            img_node.image = self.content_image
            iu = img_node.image_user
            if self.content_image.source in {"MOVIE", "SEQUENCE"}:
                iu.use_auto_refresh = True
                iu.frame_start = 1
                iu.frame_offset = 0
                fd = getattr(self.content_image, "frame_duration", 0)
                if fd:
                    iu.frame_duration = fd
        else:
            img_node.image = _ensure_image(w, h)

    tx = nt.nodes.get("PROJ_ThrowX")
    ty = nt.nodes.get("PROJ_ThrowY")
    if tx:
        tx.inputs[1].default_value = throw
    if ty:
        ty.inputs[1].default_value = throw * aspect

    sx = nt.nodes.get("PROJ_ShiftX")
    sy = nt.nodes.get("PROJ_ShiftY")
    if sx:
        sx.inputs[1].default_value = 0.5 + self.lens_shift_h
    if sy:
        sy.inputs[1].default_value = 0.0 + self.lens_shift_v

    obj.data.spot_size = operators.spot_size_for(
        throw, aspect,
        self.lens_shift_h, self.lens_shift_v,
    )
    obj.data.energy = float(self.lumens)


class ProjectorProperties(bpy.types.PropertyGroup):
    is_projector: BoolProperty(default=False)

    lumens: IntProperty(
        name="Brightness (ANSI lm)", default=3000, min=0, max=50000,
        description="ANSI lumens. Typical projectors: 2 000 – 50 000 lm. "
                    "Mapped 1:1 to light.energy.",
        update=_apply,
    )

    throw_ratio: FloatProperty(
        name="Throw Ratio", default=1.8, min=0.4, max=4.0,
        description="Distance / projection width. Short-throw ≈ 0.8, "
                    "standard ≈ 1.8, long-throw ≈ 3.0.",
        update=_apply,
    )

    resolution_preset: EnumProperty(
        name="Resolution", items=RES_ITEMS, default="1920x1080",
        update=_apply,
    )
    res_x: IntProperty(name="Width",  default=1920, min=1, update=_apply)
    res_y: IntProperty(name="Height", default=1080, min=1, update=_apply)

    content_image: PointerProperty(
        name="Content", type=bpy.types.Image,
        description="Image, movie or image sequence to project. "
                    "Empty falls back to the resolution preset's test pattern.",
        update=_apply,
    )

    lens_shift_h: FloatProperty(
        name="Lens Shift H", default=0.0, min=-1.0, max=1.0,
        description="Horizontal lens shift. 0 = centered on optical axis.",
        update=_apply,
    )
    lens_shift_v: FloatProperty(
        name="Lens Shift V", default=0.0, min=-1.0, max=1.0,
        description="Vertical lens shift. 0 = bottom of image at optical axis "
                    "(real-world default for a unit on a table).",
        update=_apply,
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
        bpy.utils.unregister_class(c)
