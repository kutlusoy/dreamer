"""Picture effects applied after a scene is drawn, after the post processing of Werkkzeug3."""
import math

import numpy as np

from dreamer import font, tracer

MODES = ["add", "screen", "multiply", "max", "mix"]


def _number(default, low, high, text):
    return dict(type="number", min=low, max=high, default=default, animatable=True, description=text)


def _vector(default, low, high, text):
    return dict(type="vector", min=low, max=high, default=default, animatable=True, description=text)


def _effect(text, amount, inputs=1, **params):
    result = dict(amount=_number(amount, 0, 100, "Strength in percent."),
                  beat=_number(0, 0, 1, "1 lets the strength flash with every beat."), **params)
    return (inputs, inputs), text, result


# name: (inputs, description, parameters)
EFFECTS = {
    "soften": _effect("Soften the picture.", 30),
    "glow": _effect("Bright areas shine into their surroundings.", 50,
                    threshold=_number(.6, 0, 1, "Brightness where the glow starts."),
                    size=_number(.4, 0, 1, "Reach of the glow.")),
    "grade": _effect("Brightness, contrast, saturation and tint.", 100,
                     brightness=_number(0, -1, 1, "Added light."),
                     contrast=_number(1, 0, 3, "1 leaves the contrast."),
                     saturation=_number(1, 0, 3, "0 is grey."),
                     tint=_vector([1, 1, 1], 0, 2, "Factor for red, green and blue.")),
    "rays": _effect("Zoom blur away from a point.", 40,
                    x=_number(.5, 0, 1, "Center from left to right."),
                    y=_number(.5, 0, 1, "Center from top to bottom.")),
    "shift": _effect("Move red and blue apart.", 30),
    "vignette": _effect("Darken the corners.", 60),
    "pixelate": _effect("Large square pixels.", 30),
    "grain": _effect("Film grain.", 25),
    "text": _effect("Write on the picture. A | starts a new line.", 100,
                    string=dict(type="string", default="DREAMER", length=200, description="Text to show."),
                    size=_number(.14, .01, 1, "Letter height as part of the picture height."),
                    x=_number(.5, -1, 2, "Center from left to right."),
                    y=_number(.5, -1, 2, "Center from top to bottom."),
                    color=_vector([1, 1, 1], 0, 1, "Color of the letters."),
                    weight=_number(1, .2, 3, "Thickness of the strokes."),
                    reveal=_number(1, 0, 1, "Share of the letters shown, animate it to type.")),
    "layer": _effect("Put the right picture on the left one.", 100, inputs=2,
                     mode=dict(type="choice", choices=MODES, default="add", description="Way of mixing.")),
}


def validate(op):
    """An operator with its own parameters, as the page compiler writes it."""
    extra = {"other"} if op.get("type") == "layer" else set()
    if op.get("type") not in EFFECTS or set(op) != {"type", "amount", "params"} | extra:
        raise ValueError("Invalid operator")
    specs = dict(EFFECTS[op["type"]][2])
    tracer.check_params({"amount": op["amount"]}, {"amount": specs.pop("amount")}, op["type"])
    tracer.check_params(op["params"], specs, op["type"])


def _box(image, radius, axis):
    if radius < 1:
        return image
    pad = [(0, 0)]*image.ndim
    pad[axis] = (radius + 1, radius)
    total = np.cumsum(np.pad(image, pad, mode="edge"), axis=axis, dtype=np.float64)
    size = image.shape[axis]
    width = 2*radius + 1
    high = np.take(total, np.arange(width, width + size), axis=axis)
    low = np.take(total, np.arange(size), axis=axis)
    return ((high - low)/width).astype(np.float32)


def blurred(image, radius):
    """Two box passes each way, close to a Gaussian."""
    for axis in (0, 1, 0, 1):
        image = _box(image, int(round(radius)), axis)
    return image


def _zoom(image, amount, center):
    height, width = image.shape[:2]
    y, x = np.mgrid[0:height, 0:width].astype(np.float32)
    cx, cy = center[0]*width, center[1]*height
    total = np.zeros_like(image)
    for step in range(16):
        scale = 1 - amount*.25*step/15
        columns = np.clip((cx + (x - cx)*scale).astype(int), 0, width - 1)
        rows = np.clip((cy + (y - cy)*scale).astype(int), 0, height - 1)
        total += image[rows, columns]
    return total/16


def apply(image, op, time, local, bpm, seed, fade, other=None):
    """image and the result are floats in 0..255. local runs the animations, time the beat."""
    kind = op["type"]
    specs = EFFECTS[kind][2]
    p = {name: tracer.value_at(op["params"].get(name, spec["default"]), local)
         for name, spec in specs.items() if name != "amount"}
    pulse = math.exp(-6*(time*bpm/60 % 1))
    amount = tracer.value_at(op["amount"], local)/100*(1 - p["beat"] + p["beat"]*pulse)
    height, width = image.shape[:2]
    if kind == "soften":
        return blurred(image, amount*height*.03)
    if kind == "glow":
        bright = np.maximum(image - p["threshold"]*255, 0)
        return image + blurred(bright, p["size"]*height*.08 + 1)*(amount*4)
    if kind == "grade":
        graded = (image - 127.5)*p["contrast"] + 127.5 + p["brightness"]*255
        grey = graded @ np.array([.3, .6, .1], np.float32)
        graded = grey[..., None] + (graded - grey[..., None])*p["saturation"]
        graded *= np.array(p["tint"], np.float32)
        return image + (graded - image)*amount
    if kind == "rays":
        return _zoom(image, amount, (p["x"], p["y"]))
    if kind == "shift":
        offset = int(round(amount*width*.02))
        result = image.copy()
        columns = np.arange(width)
        result[..., 0] = image[:, np.clip(columns - offset, 0, width - 1), 0]
        result[..., 2] = image[:, np.clip(columns + offset, 0, width - 1), 2]
        return result
    if kind == "vignette":
        y, x = np.mgrid[0:height, 0:width].astype(np.float32)
        far = ((x/width - .5)**2 + (y/height - .5)**2)*2
        return image*(1 - amount*np.clip(far*1.5 - .1, 0, 1))[..., None].astype(np.float32)
    if kind == "pixelate":
        block = max(1, int(round(amount*height*.08)))
        rows = np.minimum(np.arange(height)//block*block + block//2, height - 1)
        columns = np.minimum(np.arange(width)//block*block + block//2, width - 1)
        return image[rows][:, columns]
    if kind == "grain":
        noise = np.random.default_rng((seed, round(time*1000))).random((height, width), np.float32)
        return image + ((noise - .5)*amount*120)[..., None]
    if kind == "text":
        cover = font.coverage(p["string"], width, height, p["size"]*height, p["x"]*width, p["y"]*height,
                              p["weight"], p["reveal"])
        cover = (cover*(amount*fade))[..., None]
        return image*(1 - cover) + np.array(p["color"], np.float32)*255*cover
    top = other.astype(np.float32)
    mixed = dict(add=lambda: image + top,
                 screen=lambda: 255 - (255 - image)*(255 - top)/255,
                 multiply=lambda: image*top/255,
                 max=lambda: np.maximum(image, top),
                 mix=lambda: top)[p["mode"]]()
    return image + (mixed - image)*amount
