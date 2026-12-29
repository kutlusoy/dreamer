"""Catalogue of the blocks a .dreamer page can use."""
import dreamer

MAX_INPUTS = 64

_SOURCES = {
    "tunnel": "Flight through a pulsing tunnel in the project palette.",
    "aurora": "Layered waves of light in the project palette.",
    "orbit": "Planet with corona and ring in the project palette.",
    "duel": "Prebuilt film of a hangar fight. Loops after 24 seconds.",
    "chase": "Prebuilt film of a night run through a city. Loops after 120 seconds.",
    "flyby": "Prebuilt film of a spacecraft passing a planet. Loops after 12 seconds.",
}
_EFFECTS = {
    "mirror": "Reflect the left half onto the right half.",
    "echo": "Blend in a horizontally shifted copy.",
    "invert": "Invert the colors.",
    "scanlines": "Darken every second line.",
}


def _operator(category, description, inputs=(0, 0), params=None):
    return dict(category=category, description=description,
                inputs=list(inputs), params=params or {})


def catalogue():
    result = {name: _operator("source", text) for name, text in _SOURCES.items()}
    for name, text in _EFFECTS.items():
        amount = dict(type="int", min=0, max=100, default=dreamer.OPERATORS[name],
                      description="Strength in percent.")
        result[name] = _operator("effect", text, (1, 1), dict(amount=amount))
    result["timeline"] = _operator(
        "timeline", "Play the inputs from left to right with equal duration. One per page.",
        (1, MAX_INPUTS))
    return result
