import math


def throw_to_half_angle(throw_ratio: float, aspect: float = 1.0,
                         shift_h: float = 0.0, shift_v: float = 0.0) -> float:
    """Half-angle of the spot cone needed to encompass the furthest corner
    of the projected rectangle, including any lens shift.

    Geometry (matches the node graph):
      u = (x/-z)*throw + 0.5 + shift_h     visible: u in [0,1]
      v = (y/-z)*throw*aspect + 0.5 + shift_v
    => max angular extent (tan of half-angle) on each axis:
      hx = (0.5 + |shift_h|) / throw
      hy = (0.5 + |shift_v|) / (throw * aspect)
    half_angle = atan(sqrt(hx^2 + hy^2)).
    """
    throw_ratio = max(0.01, throw_ratio)
    aspect = max(0.01, aspect)
    hx = (0.5 + abs(shift_h)) / throw_ratio
    hy = (0.5 + abs(shift_v)) / (throw_ratio * aspect)
    return math.atan(math.sqrt(hx * hx + hy * hy))


def projection_width(throw_ratio: float, distance: float) -> float:
    return distance / max(0.01, throw_ratio)


def kelvin_to_rgb(kelvin: float):
    # Tanner Helland approximation, normalized 0-1
    t = max(1000.0, min(40000.0, kelvin)) / 100.0
    if t <= 66:
        r = 255.0
        g = 99.4708025861 * math.log(t) - 161.1195681661 if t > 0 else 0
        b = 0.0 if t <= 19 else 138.5177312231 * math.log(t - 10) - 305.0447927307
    else:
        r = 329.698727446 * ((t - 60) ** -0.1332047592)
        g = 288.1221695283 * ((t - 60) ** -0.0755148492)
        b = 255.0
    return tuple(max(0.0, min(255.0, c)) / 255.0 for c in (r, g, b))


def aspect_from_preset(preset: str, custom_x: int = 1920, custom_y: int = 1080):
    presets = {
        "16:9": (16, 9),
        "16:10": (16, 10),
        "4:3": (4, 3),
        "2.39": (239, 100),
    }
    if preset == "CUSTOM":
        return float(custom_x), float(custom_y)
    x, y = presets.get(preset, (16, 9))
    return float(x), float(y)


def aspect_ratio_value(preset: str, custom_x: int = 1920, custom_y: int = 1080) -> float:
    x, y = aspect_from_preset(preset, custom_x, custom_y)
    return x / y if y else 1.0


def unique_projector_name():
    import bpy
    i = 1
    while True:
        name = f"Projector_{i:03d}"
        if name not in bpy.data.objects:
            return name
        i += 1
