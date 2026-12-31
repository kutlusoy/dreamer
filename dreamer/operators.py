"""Catalogue of the blocks a .dreamer page can use."""
import dreamer
from dreamer import effects, meshes, textures, tracer

MAX_INPUTS = 64

_SOURCES = {
    "tunnel": "Flight through a pulsing tunnel in the project palette.",
    "aurora": "Layered waves of light in the project palette.",
    "orbit": "Planet with corona and ring in the project palette.",
}
_EFFECTS = {
    "mirror": "Reflect the left half onto the right half.",
    "echo": "Blend in a horizontally shifted copy.",
    "invert": "Invert the colors.",
    "scanlines": "Darken every second line.",
}


_SHAPES = {
    "sphere": "Ball or ellipsoid.",
    "box": "Cube or cuboid.",
    "cylinder": "Closed cylinder along y.",
    "torus": "Ring lying in the xz plane.",
    "plane": "Endless floor. Only position and rotation matter.",
    "limb": "Tapered bone between two joints. Limbs of one body melt into a continuous skin.",
    "particles": "A spray of small balls: sparks, snow, fountains.",
}


def _operator(category, description, inputs=(0, 0), params=None, output="picture"):
    return dict(category=category, description=description,
                inputs=list(inputs), params=params or {}, output=output)


def catalogue():
    result = {name: _operator("source", text) for name, text in _SOURCES.items()}
    for name, text in _EFFECTS.items():
        amount = dict(type="int", min=0, max=100, default=dreamer.OPERATORS[name],
                      description="Strength in percent.")
        result[name] = _operator("effect", text, (1, 1), dict(amount=amount))
    for name, (inputs, text, params) in effects.EFFECTS.items():
        result[name] = _operator("effect", text, inputs, params)
    result["light"] = _operator("scene", "A glowing lamp that lights the shapes around it.",
                                params=tracer.PARAMS["shape"]["light"], output="object")
    for name, (inputs, text, params) in textures.OPERATORS.items():
        result[name] = _operator("texture", text, inputs, params, "bitmap")
    for name, text in _SHAPES.items():
        result[name] = _operator("shape", text, params=tracer.PARAMS["shape"][name], output="object")
    for name, (text, params) in meshes.OPERATORS.items():
        result[name] = _operator("mesh", text, (1, MAX_INPUTS), params, "object")
    for name, inputs, text, output in (
            ("material", (1, MAX_INPUTS), "Surface of all shapes coming in. A first texture gives the color, a second one the bumps.", "object"),
            ("move", (1, MAX_INPUTS), "Move, turn or scale the shapes coming in.", "object"),
            ("repeat", (1, MAX_INPUTS), "Copy the shapes coming in along a line, circle or spiral.", "object"),
            ("camera", (0, 0), "Viewpoint of a render block.", "camera"),
            ("sky", (0, 0), "Sun and sky of a render block.", "sky")):
        category = "scene" if output in ("camera", "sky") else "modify"
        result[name] = _operator(category, text, inputs, tracer.PARAMS[name], output)
    result["render"] = _operator(
        "render", "Path trace the shapes with at most one camera and one sky.",
        (1, MAX_INPUTS), tracer.PARAMS["render"])
    result["store"] = _operator("link", "Hand on the input. Give it a name to load it elsewhere.", (1, 1),
                                output="same")
    result["load"] = _operator("link", "The output of the named block, from any page.", params={
        "from": dict(type="text", default="", description="Name of a block.")}, output="same")
    result["timeline"] = _operator(
        "timeline", "Play the inputs from left to right with equal duration. One per page.",
        (1, MAX_INPUTS), output="timeline")
    return result
