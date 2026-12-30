"""Procedural bitmaps after the texture operators of Werkkzeug3. All results tile."""
import functools
import json
import math

import numpy as np

SIZES = [32, 64, 128, 256, 512, 1024]
MAX_NODES = 256


def _number(default, low, high, text):
    return dict(type="number", min=low, max=high, default=default, description=text)


def _whole(default, low, high, text):
    return dict(type="int", min=low, max=high, default=default, description=text)


def _color(default, text):
    return dict(type="vector", min=0, max=1, default=default, description=text)


def _choice(default, choices, text):
    return dict(type="choice", choices=choices, default=default, description=text)


_SIZE = dict(size=_choice("256", [str(n) for n in SIZES], "Width and height in pixels."))
_PAIR = dict(color0=_color([0, 0, 0], "Color of low values."), color1=_color([1, 1, 1], "Color of high values."))
_SEED = dict(seed=_whole(0, 0, 255, "Another number gives another pattern."))

# name: inputs, description, params
OPERATORS = {
    "flat": ((0, 0), "One color.", dict(_SIZE, color=_color([.5, .5, .5], "Fill color."))),
    "gradient": ((0, 0), "Blend between two colors along an angle.", dict(
        _SIZE, **_PAIR, angle=_number(0, -360, 360, "Direction in degrees."),
        repeat=_whole(1, 1, 64, "Number of waves, the gradient runs there and back."))),
    "perlin": ((0, 0), "Fractal noise.", dict(
        _SIZE, **_PAIR, **_SEED, frequency=_whole(2, 0, 8, "Start frequency as a power of two."),
        octaves=_whole(4, 1, 8, "Layers of detail."), fadeoff=_number(1, -4, 4, "How fast the detail fades."),
        mode=_choice("norm", ["norm", "abs", "sin", "abs+sin"], "Shape of the noise."),
        amplify=_number(1, 0, 16, "Contrast."), gamma=_number(1, .01, 16, "Midtone curve."))),
    "cell": ((0, 0), "Cells around random points.", dict(
        _SIZE, **_PAIR, **_SEED, count=_whole(64, 2, 255, "Number of points."),
        amplify=_number(1, 0, 16, "Contrast."), gamma=_number(.5, .01, 16, "Midtone curve."),
        mode=_choice("inner", ["inner", "outer", "cells"], "Distance, borders or one shade per cell."),
        invert=_whole(0, 0, 1, "1 swaps light and dark."))),
    "bricks": ((0, 0), "A wall with joints.", dict(
        _SIZE, color0=_color([.5, .18, .1], "First brick color."), color1=_color([.66, .3, .16], "Second brick color."),
        joint=_color([.7, .68, .62], "Color of the joints."), **_SEED,
        columns=_whole(4, 1, 64, "Bricks per row."), rows=_whole(8, 1, 128, "Rows."),
        joint_size=_number(.08, 0, .9, "Width of the joints relative to the row height."))),
    "blur": ((1, 1), "Soften.", dict(
        amount=_number(.02, 0, .5, "Radius relative to the width."), passes=_whole(2, 1, 3, "3 is close to Gauss."))),
    "color": ((1, 1), "Multiply, add or invert.", dict(
        mode=_choice("multiply", ["multiply", "add", "invert", "gray"], "What to do."),
        color=_color([1, 1, 1], "Factor or summand."))),
    "hscb": ((1, 1), "Hue, saturation, contrast and brightness.", dict(
        hue=_number(0, -360, 360, "Turn of the color wheel in degrees."),
        saturation=_number(1, 0, 8, "0 is gray."), contrast=_number(1, 0, 8, "Around middle gray."),
        brightness=_number(1, 0, 8, "Factor."))),
    "rotozoom": ((1, 1), "Turn, scale and scroll.", dict(
        angle=_number(0, -360, 360, "Degrees."), zoom_x=_number(1, .05, 64, "Repeats across."),
        zoom_y=_number(1, .05, 64, "Repeats down."), scroll_x=_number(0, -1, 1, "Shift across."),
        scroll_y=_number(0, -1, 1, "Shift down."))),
    "twirl": ((1, 1), "Swirl around the middle.", dict(
        strength=_number(1, -16, 16, "Turns at the middle."), radius=_number(.5, .01, 1, "Reach."))),
    "distort": ((2, 2), "The second input shifts the pixels of the first by its red and green.", dict(
        strength=_number(.05, -4, 4, "Shift relative to the width."))),
    "normals": ((1, 1), "Normal map of the brightness.", dict(strength=_number(1, 0, 16, "Steepness."))),
    "merge": ((2, 16), "Combine the inputs from left to right.", dict(
        mode=_choice("add", ["add", "sub", "mul", "diff", "min", "max", "screen", "alpha"],
                     "alpha blends by the amount."),
        amount=_number(.5, 0, 1, "Weight of each further input in alpha mode."))),
    "mask": ((3, 3), "Blend the first two inputs by the brightness of the third.", {}),
}


def validate(node, count=None):
    """Check a node as produced by the page compiler."""
    from dreamer import tracer
    count = count if count is not None else [0]
    count[0] += 1
    if (count[0] > MAX_NODES or not isinstance(node, dict) or set(node) != {"type", "params", "inputs"}
            or node["type"] not in OPERATORS or not isinstance(node["inputs"], list)):
        raise ValueError("Invalid or too large texture")
    (low, high), _, specs = OPERATORS[node["type"]]
    if not low <= len(node["inputs"]) <= high:
        raise ValueError(f"{node['type']} takes {low} to {high} textures")
    tracer.check_params(node["params"], specs, node["type"])
    for child in node["inputs"]:
        validate(child, count)


def _smooth(t):
    return t*t*(3 - 2*t)


def _grid(size):
    u = (np.arange(size, dtype="f") + .5)/size
    return u[None, :], u[:, None]


def _noise(size, cells, rng):
    """Gradient noise that wraps after cells steps."""
    angle = rng.random((cells, cells))*2*math.pi
    gx, gy = np.cos(angle).astype("f"), np.sin(angle).astype("f")
    u = np.arange(size, dtype="f")*cells/size
    i, f = u.astype(int), u - u.astype(int)
    j = (i + 1) % cells

    def corner(row, column, dy, dx):
        return gx[row[:, None], column[None, :]]*dx[None, :] + gy[row[:, None], column[None, :]]*dy[:, None]

    s = _smooth(f)
    top = corner(i, i, f, f)*(1 - s[None, :]) + corner(i, j, f, f - 1)*s[None, :]
    bottom = corner(j, i, f - 1, f)*(1 - s[None, :]) + corner(j, j, f - 1, f - 1)*s[None, :]
    return (top*(1 - s[:, None]) + bottom*s[:, None])*1.4


def _sample(image, u, v):
    """Bilinear lookup with wrapping, u and v in tiles."""
    size = image.shape[0]
    x, y = u*size - .5, v*size - .5
    ix, iy = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x - ix)[..., None], (y - iy)[..., None]
    ix, iy, jx, jy = ix % size, iy % size, (ix + 1) % size, (iy + 1) % size
    return (image[iy, ix]*(1 - fx)*(1 - fy) + image[iy, jx]*fx*(1 - fy)
            + image[jy, ix]*(1 - fx)*fy + image[jy, jx]*fx*fy)


def _blur(image, radius):
    if radius < 1:
        return image
    for axis in (0, 1):
        width = 2*radius + 1
        wrapped = np.concatenate([image.take(range(-radius - 1, 0), axis, mode="wrap"), image,
                                  image.take(range(radius), axis, mode="wrap")], axis)
        total = np.cumsum(wrapped, axis, dtype="d")
        size = image.shape[axis]
        upper = total.take(range(width, width + size), axis)
        image = ((upper - total.take(range(size), axis))/width).astype("f")
    return image


def _luma(image):
    return image @ np.array([.299, .587, .114], "f")


def _ramp(value, p):
    a, b = np.array(p["color0"], "f"), np.array(p["color1"], "f")
    return a + (b - a)*np.clip(value, 0, 1)[..., None]


def _build(kind, p, inputs):
    size = int(p["size"]) if "size" in p else inputs[0].shape[0]
    inputs = [image if image.shape[0] == size else _sample(image, *np.broadcast_arrays(*_grid(size)))
              for image in inputs]
    u, v = _grid(size)
    if kind == "flat":
        return np.broadcast_to(np.array(p["color"], "f"), (size, size, 3)).copy()
    if kind == "gradient":
        a = math.radians(p["angle"])
        t = ((u - .5)*math.cos(a) + (v - .5)*math.sin(a) + .5)*p["repeat"]
        if p["repeat"] > 1:
            t = 1 - np.abs(t % 1*2 - 1)
        return _ramp(t, p)
    if kind == "perlin":
        rng = np.random.default_rng(p["seed"])
        total, weight, norm = 0, 1.0, 0.0
        for octave in range(p["octaves"]):
            cells = 1 << min(8, p["frequency"] + octave)
            layer = _noise(size, max(1, cells), rng)
            if "abs" in p["mode"]:
                layer = np.abs(layer)
            if "sin" in p["mode"]:
                layer = np.sin(layer*math.pi)
            total, norm = total + layer*weight, norm + weight
            weight *= 2.0**-p["fadeoff"]
        total = total/norm*p["amplify"]
        total = total if p["mode"].startswith("abs") else total*.5 + .5
        return _ramp(np.clip(total, 0, 1)**p["gamma"], p)
    if kind == "cell":
        rng = np.random.default_rng(p["seed"])
        near = np.full((size, size), 9, "f")
        second, owner = near.copy(), np.zeros((size, size), "f")
        for x, y, shade in rng.random((p["count"], 3)):
            dx, dy = np.abs(u - x), np.abs(v - y)
            d = np.hypot(np.minimum(dx, 1 - dx), np.minimum(dy, 1 - dy)).astype("f")
            closer = d < near
            second = np.where(closer, near, np.minimum(second, d))
            owner = np.where(closer, shade, owner)
            near = np.where(closer, d, near)
        scale = math.sqrt(p["count"])
        value = owner if p["mode"] == "cells" else (second - near if p["mode"] == "outer" else near)*scale
        value = np.clip(value*p["amplify"], 0, 1)**p["gamma"]
        return _ramp(1 - value if p["invert"] else value, p)
    if kind == "bricks":
        rows, columns = p["rows"], p["columns"]
        row = np.floor(v*rows).astype(int)
        shift = u*columns + (row % 2)*.5
        column = np.floor(shift).astype(int) % columns
        shade = np.random.default_rng(p["seed"]).random((rows, columns)).astype("f")
        out = _ramp(shade[np.broadcast_to(row, column.shape), column], p)
        half = p["joint_size"]/2
        inside_y = np.minimum(v*rows % 1, 1 - v*rows % 1) > half
        inside_x = np.minimum(shift % 1, 1 - shift % 1)*rows/columns > half
        return np.where((inside_x & inside_y)[..., None], out, np.array(p["joint"], "f"))
    if kind == "blur":
        image = inputs[0]
        for _ in range(p["passes"]):
            image = _blur(image, int(p["amount"]*size))
        return image
    if kind == "color":
        image, color = inputs[0], np.array(p["color"], "f")
        if p["mode"] == "invert":
            return 1 - image
        if p["mode"] == "gray":
            return np.repeat(_luma(image)[..., None], 3, 2)*color
        return image*color if p["mode"] == "multiply" else image + color
    if kind == "hscb":
        image = inputs[0]
        if p["hue"] % 360:
            a = math.radians(p["hue"])
            axis = np.full(3, 1/math.sqrt(3))
            cross = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
            turn = math.cos(a)*np.eye(3) + math.sin(a)*cross + (1 - math.cos(a))*np.outer(axis, axis)
            image = image @ turn.T.astype("f")
        gray = _luma(image)[..., None]
        image = gray + (image - gray)*p["saturation"]
        return ((image - .5)*p["contrast"] + .5)*p["brightness"]
    if kind == "rotozoom":
        a = math.radians(p["angle"])
        x, y = u - .5, v - .5
        return _sample(inputs[0], (x*math.cos(a) - y*math.sin(a))*p["zoom_x"] + .5 + p["scroll_x"],
                       (x*math.sin(a) + y*math.cos(a))*p["zoom_y"] + .5 + p["scroll_y"])
    if kind == "twirl":
        x, y = np.broadcast_arrays(u - .5, v - .5)
        a = np.clip(1 - np.hypot(x, y)/p["radius"], 0, 1)**2*p["strength"]*2*math.pi
        return _sample(inputs[0], x*np.cos(a) - y*np.sin(a) + .5, x*np.sin(a) + y*np.cos(a) + .5)
    if kind == "distort":
        image, shift = inputs
        return _sample(image, u + (shift[..., 0] - .5)*p["strength"], v + (shift[..., 1] - .5)*p["strength"])
    if kind == "normals":
        height = _luma(inputs[0])
        k = p["strength"]*size/64
        dx = (np.roll(height, 1, 1) - np.roll(height, -1, 1))*k
        dy = (np.roll(height, 1, 0) - np.roll(height, -1, 0))*k
        n = np.stack([dx, dy, np.ones_like(dx)], -1)
        return n/np.linalg.norm(n, axis=-1, keepdims=True)*.5 + .5
    if kind == "merge":
        result = inputs[0]
        for other in inputs[1:]:
            result = {"add": lambda a, b: a + b, "sub": lambda a, b: a - b, "mul": lambda a, b: a*b,
                      "diff": lambda a, b: np.abs(a - b), "min": np.minimum, "max": np.maximum,
                      "screen": lambda a, b: 1 - (1 - a)*(1 - b),
                      "alpha": lambda a, b: a + (b - a)*p["amount"]}[p["mode"]](result, other)
            result = np.clip(result, 0, 1)
        return result
    a, b, weight = inputs
    return a + (b - a)*_luma(weight)[..., None]


@functools.lru_cache(maxsize=64)
def _cached(text):
    node = json.loads(text)
    specs = OPERATORS[node["type"]][2]
    params = {name: node["params"].get(name, spec["default"]) for name, spec in specs.items()}
    inputs = [_cached(json.dumps(child, sort_keys=True)) for child in node["inputs"]]
    result = np.clip(_build(node["type"], params, inputs), 0, 1).astype("f")
    result.setflags(write=False)
    return result


def evaluate(node):
    """The bitmap of a node as size x size x 3 floats from 0 to 1."""
    return _cached(json.dumps(node, sort_keys=True))


def pixels(node):
    return (evaluate(node)*255 + .5).astype("uint8")
