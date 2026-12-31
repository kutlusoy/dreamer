"""Path traced 3D scenes: parameters, animation and the call into native/tracer.cpp."""
import bisect
import json
import math
import subprocess

import numpy as np

from dreamer import cpp, meshes, textures

SHAPES = ["sphere", "box", "cylinder", "torus", "plane", "limb", "mesh", "particles", "light"]
PATTERNS = ["none", "checker", "noise", "stripes", "windows"]
QUALITY = dict(draft=dict(samples=8, denoise=1), standard=dict(samples=32, denoise=.6),
               photo=dict(samples=256, denoise=0))
MAX_OBJECTS = 5000
MAX_TRIANGLES = 500000
MAX_KEYS = 4096
CURVES = ("ease", "linear", "smooth", "step")


def _number(default, low, high, text):
    return dict(type="number", min=low, max=high, default=default, animatable=True, description=text)


def _vector(default, low, high, text):
    return dict(type="vector", min=low, max=high, default=default, animatable=True, description=text)


def _whole(default, low, high, text):
    return dict(type="int", min=low, max=high, default=default, description=text)


_PLACEMENT = dict(
    position=_vector([0, 0, 0], -1000, 1000, "Center in units, y points up."),
    rotation=_vector([0, 0, 0], -36000, 36000, "Degrees around x, y and z."),
    size=_vector([1, 1, 1], .001, 1000, "Half extents. A radius of 1 is size 1."))

PARAMS = {
    "shape": {
        "sphere": _PLACEMENT, "box": _PLACEMENT, "cylinder": _PLACEMENT, "plane": _PLACEMENT, "mesh": _PLACEMENT,
        "limb": dict(
            start=_vector([0, 0, 0], -1000, 1000, "First joint."),
            end=_vector([0, 1, 0], -1000, 1000, "Second joint."),
            radius=_number(.3, .002, 100, "Thickness at the first joint."),
            radius_end=_number(.2, .002, 100, "Thickness at the second joint."),
            blend=_number(.05, 0, 10, "How softly it melts into the other limbs of its body."),
            body=_whole(0, 0, 999, "Limbs with the same number form one skin.")),
        "torus": dict(_PLACEMENT, tube=_number(.25, .002, 1, "Tube radius relative to the ring.")),
        "particles": dict(
            _PLACEMENT,
            count=_whole(200, 1, 2000, "Number of particles."),
            velocity=_vector([0, 2, 0], -100, 100, "Start speed in units per second."),
            spread=_number(.8, 0, 100, "Random part of the start speed."),
            gravity=_number(1.5, -100, 100, "Pull downwards."),
            life=_number(2, .05, 600, "Seconds until a particle starts over."),
            radius=_number(.05, .002, 100, "Size at birth."),
            radius_end=_number(.02, .002, 100, "Size at death."),
            seed=_whole(1, 0, 9999, "Another spray for every number.")),
        "light": dict(
            position=_vector([0, 4, 0], -1000, 1000, "Center of the lamp."),
            color=_vector([1, .9, .75], 0, 1, "Color of the light."),
            strength=_number(20, 0, 100, "Brightness, animate it for flashes."),
            radius=_number(.3, .002, 100, "Size of the glowing ball, larger gives softer shadows.")),
    },
    "material": dict(
        color=_vector([.8, .8, .8], 0, 1, "Base color as red, green, blue."),
        color2=_vector([.1, .1, .1], 0, 1, "Second color of the pattern."),
        pattern=dict(type="choice", choices=PATTERNS, default="none", description="Procedural texture."),
        pattern_scale=_number(1, .01, 100, "Size of the pattern in units."),
        roughness=_number(.5, 0, 1, "0 is a mirror, 1 is matte."),
        metallic=_number(0, 0, 1, "1 for metals."),
        glass=_number(0, 0, 1, "1 for clear material."),
        ior=_number(1.45, 1, 2.5, "Index of refraction."),
        bump=_number(1, 0, 10, "Strength of the bumps from a second texture."),
        emission=_number(0, 0, 100, "Light given off. Emissive spheres light the scene best. "
                                    "With pattern windows it lights the panes in color2."),
        wet=_number(0, 0, 1, "Puddles and a darker surface, for streets."),
        steady=_whole(0, 0, 1, "1 keeps the shape sharp under motion blur and gives it four times the samples.")),
    "move": dict(
        offset=_vector([0, 0, 0], -1000, 1000, "Translation."),
        rotation=_vector([0, 0, 0], -36000, 36000, "Degrees around the world origin."),
        scale=_number(1, .001, 1000, "Uniform scale around the world origin.")),
    "repeat": dict(
        count=_whole(3, 1, 500, "Number of copies."),
        offset=_vector([2, 0, 0], -1000, 1000, "Added per copy."),
        rotation=_vector([0, 0, 0], -36000, 36000, "Degrees around the origin, added per copy."),
        scale=_number(1, .1, 10, "Factor per copy.")),
    "camera": dict(
        position=_vector([0, 2, 8], -1000, 1000, "Eye position."),
        target=_vector([0, .5, 0], -1000, 1000, "Point to look at."),
        fov=_number(45, 5, 120, "Vertical field of view in degrees."),
        aperture=_number(0, 0, 2, "Lens radius for depth of field."),
        focus=_number(0, 0, 1000, "Focus distance, 0 focuses the target.")),
    "sky": dict(
        sun_elevation=_number(35, -10, 90, "Degrees above the horizon."),
        sun_azimuth=_number(40, -36000, 36000, "Degrees around the y axis, 0 is towards +z."),
        sun_color=_vector([1, .93, .82], 0, 1, "Color of sunlight."),
        sun_strength=_number(3, 0, 100, "Brightness of the sun."),
        sun_size=_number(2, .1, 30, "Angular diameter in degrees, larger gives softer shadows."),
        zenith=_vector([.18, .32, .65], 0, 1, "Sky color overhead."),
        horizon=_vector([.75, .8, .88], 0, 1, "Sky color at the horizon."),
        brightness=_number(1, 0, 20, "Brightness of the sky.")),
    "render": dict(
        samples=_whole(64, 1, 4096, "Paths per pixel. More is cleaner and slower."),
        bounces=_whole(5, 1, 16, "Maximum light bounces."),
        exposure=_number(1, .01, 20, "Overall brightness."),
        denoise=_number(0, 0, 1, "Smooth the noise of low sample counts."),
        bloom=_number(0, 0, 2, "Glow around bright areas."),
        motion_blur=_number(0, 0, 4, "Smear from camera movement, 1 is one frame at 24 fps."),
        speed_lines=_number(0, 0, 1, "Lines flying out from the direction of travel.")),
}


def _check_value(spec, value, where):
    def number(x):
        return type(x) in (int, float) and spec["min"] <= x <= spec["max"]

    def plain(x):
        if spec["type"] == "vector":
            return isinstance(x, list) and len(x) == 3 and all(map(number, x))
        return number(x)

    if spec["type"] in ("text", "string"):
        valid = type(value) is str and len(value) <= spec.get("length", 32) and value.isprintable()
    elif spec["type"] == "choice":
        valid = value in spec["choices"]
    elif spec["type"] == "int":
        valid = type(value) is int and number(value)
    elif isinstance(value, dict):
        keys, loop = value.get("keys"), value.get("loop", 1)
        valid = (set(value) - {"loop", "linear", "curve"} == {"keys"} and type(value.get("linear", False)) is bool
                 and value.get("curve", "ease") in CURVES
                 and type(loop) in (int, float) and loop > 0
                 and isinstance(keys, list) and 1 <= len(keys) <= MAX_KEYS
                 and all(isinstance(k, list) and len(k) == 2 and type(k[0]) in (int, float)
                         and plain(k[1]) for k in keys)
                 and all(a[0] < b[0] for a, b in zip(keys, keys[1:])))
    else:
        valid = plain(value)
    if not valid:
        hint = spec.get("choices") or ("a short text" if spec["type"] in ("text", "string")
                                       else f"{spec['type']} in {spec['min']}..{spec['max']}")
        raise ValueError(f"{where} needs {hint}")


def check_params(params, specs, where):
    if not isinstance(params, dict) or set(params) - set(specs):
        raise ValueError(f"{where}: allowed params are {sorted(specs)}")
    for name, value in params.items():
        _check_value(specs[name], value, f"{where}: {name}")


def check_mesh(recipe, depth=0):
    keys = {"type", "params", "inputs"}
    if depth > 32 or not isinstance(recipe, dict) or set(recipe) - {"map"} != keys:
        raise ValueError("Invalid mesh")
    kind, inputs = recipe["type"], recipe["inputs"]
    if kind in meshes.PRIMITIVES:
        specs = {"tube": PARAMS["shape"]["torus"]["tube"]} if kind == "torus" else {}
        if inputs != [] or "map" in recipe:
            raise ValueError("Invalid mesh")
    elif kind in meshes.OPERATORS:
        specs = meshes.OPERATORS[kind][1]
        if not isinstance(inputs, list) or len(inputs) != 1 or "map" in recipe and kind != "displace":
            raise ValueError("Invalid mesh")
        check_mesh(inputs[0], depth + 1)
    else:
        raise ValueError(f"Unknown mesh operator {kind!r}")
    check_params(recipe["params"], specs, kind)
    if "map" in recipe:
        textures.validate(recipe["map"])


def resolve_mesh(recipe, time):
    """The recipe with all animated values taken at one time."""
    kind = recipe["type"]
    specs = meshes.OPERATORS[kind][1] if kind in meshes.OPERATORS else (
        {"tube": PARAMS["shape"]["torus"]["tube"]} if kind == "torus" else {})
    result = dict(type=kind, params=_resolve(recipe["params"], specs, time),
                  inputs=[resolve_mesh(node, time) for node in recipe["inputs"]])
    if "map" in recipe:
        result["map"] = recipe["map"]
    return result


def validate(world):
    """Check a world as produced by the page compiler."""
    if not isinstance(world, dict) or set(world) != {"render", "camera", "sky", "objects"}:
        raise ValueError("A 3D scene needs render, camera, sky and objects")
    for key in ("render", "camera", "sky"):
        check_params(world[key], PARAMS[key], key)
    objects = world["objects"]
    if not isinstance(objects, list) or not 1 <= len(objects) <= MAX_OBJECTS:
        raise ValueError(f"A 3D scene needs 1 to {MAX_OBJECTS} shapes")
    total = 0
    for item in objects:
        if (not isinstance(item, dict) or set(item) - {"texture", "height", "mesh"} != {"shape", "params", "material", "steps"}
                or ("mesh" in item) != (item["shape"] == "mesh")
                or item["shape"] not in SHAPES or not isinstance(item["steps"], list)
                or len(item["steps"]) > 32):
            raise ValueError("Invalid shape")
        check_params(item["params"], PARAMS["shape"][item["shape"]], item["shape"])
        check_params(item["material"], PARAMS["material"], "material")
        if "mesh" in item:
            check_mesh(item["mesh"])
        for key in ("texture", "height"):
            if key in item:
                textures.validate(item[key])
        copies = item["params"].get("count", PARAMS["shape"]["particles"]["count"]["default"]) \
            if item["shape"] == "particles" else 1
        for step in item["steps"]:
            if not isinstance(step, dict) or set(step) != {"type", "params"} \
                    or step["type"] not in ("move", "repeat"):
                raise ValueError("Invalid transform")
            check_params(step["params"], PARAMS[step["type"]], step["type"])
            if step["type"] == "repeat":
                copies *= step["params"].get("count", PARAMS["repeat"]["count"]["default"])
        total += copies
    if total > MAX_OBJECTS:
        raise ValueError(f"Repeats create {total} shapes, the limit is {MAX_OBJECTS}")


def curve_of(value):
    return value.get("curve") or ("linear" if value.get("linear") else "ease")


def _smooth_point(keys, n, u):
    """Catmull-Rom between key n-1 and n, for keys at uneven times."""
    def slope(i, part):
        a, b = keys[max(0, i-1)], keys[min(len(keys)-1, i+1)]
        return (part(b[1]) - part(a[1]))/(b[0] - a[0])

    (t0, a), (t1, b) = keys[n-1], keys[n]
    span, u2, u3 = t1 - t0, u*u, u*u*u

    def blend(part):
        return ((2*u3 - 3*u2 + 1)*part(a) + (u3 - 2*u2 + u)*span*slope(n-1, part)
                + (3*u2 - 2*u3)*part(b) + (u3 - u2)*span*slope(n, part))

    if isinstance(a, list):
        return [blend(lambda v, c=c: v[c]) for c in range(len(a))]
    return blend(lambda v: v)


def value_at(value, time):
    """Keys are held outside their range and repeated every loop seconds. The curve sets the way between."""
    if not isinstance(value, dict):
        return value
    keys = value["keys"]
    if "loop" in value:
        time %= value["loop"]
    if time <= keys[0][0]:
        return keys[0][1]
    if time >= keys[-1][0]:
        return keys[-1][1]
    n = bisect.bisect_right(keys, time, key=lambda k: k[0])
    (t0, a), (t1, b) = keys[n-1], keys[n]
    u = (time - t0) / (t1 - t0)
    curve = curve_of(value)
    if curve == "step":
        return a
    if curve == "smooth":
        return _smooth_point(keys, n, u)
    if curve == "ease":
        u = u*u*(3 - 2*u)
    if isinstance(a, list):
        return [x + (y - x)*u for x, y in zip(a, b)]
    return a + (b - a)*u


def _resolve(params, specs, time):
    return {name: value_at(params.get(name, spec["default"]), time) for name, spec in specs.items()}


def _rotation(degrees):
    x, y, z = (math.radians(d) for d in degrees)
    rx = np.array([[1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)]])
    ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    rz = np.array([[math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1]])
    return rz @ ry @ rx


def placements(item, time):
    """All copies of one shape as (matrix, position) pairs."""
    p = _resolve(item["params"], PARAMS["shape"][item["shape"]], time)
    if item["shape"] == "limb":
        result = [(np.eye(3), np.zeros(3))]
    elif item["shape"] == "light":
        result = [(np.eye(3)*p["radius"], np.array(p["position"], float))]
    elif item["shape"] == "particles":
        result = _spray(p, time)
    else:
        result = [(_rotation(p["rotation"]) @ np.diag(p["size"]), np.array(p["position"], float))]
    for step in item["steps"]:
        s = _resolve(step["params"], PARAMS[step["type"]], time)
        offset = np.array(s["offset"], float)
        if step["type"] == "move":
            turn = _rotation(s["rotation"]) * s["scale"]
            result = [(turn @ m, turn @ c + offset) for m, c in result]
        else:
            copies = []
            for i in range(s["count"]):
                turn = _rotation([d*i for d in s["rotation"]]) * s["scale"]**i
                copies += [(turn @ m, turn @ (c + offset*i)) for m, c in result]
            result = copies
    return result


def _spray(p, time):
    """Particles born one after another in a box, flying until their life ends."""
    random = np.random.default_rng(p["seed"]).random((p["count"], 7))
    age = (time + random[:, 0]*p["life"]) % p["life"]
    start = (random[:, 1:4]*2 - 1)*np.array(p["size"]) @ _rotation(p["rotation"]).T
    speed = np.array(p["velocity"]) + (random[:, 4:7]*2 - 1)*p["spread"]
    where = np.array(p["position"]) + start + speed*age[:, None]
    where[:, 1] -= .5*p["gravity"]*age**2
    radius = p["radius"] + (p["radius_end"] - p["radius"])*age/p["life"]
    return [(np.eye(3)*r, c) for r, c in zip(radius, where)]


def scene_text(world, time, width, height, seed):
    render = _resolve(world["render"], PARAMS["render"], time)
    camera = _resolve(world["camera"], PARAMS["camera"], time)
    sky = _resolve(world["sky"], PARAMS["sky"], time)
    elevation, azimuth = math.radians(sky["sun_elevation"]), math.radians(sky["sun_azimuth"])
    sun = [math.cos(elevation)*math.sin(azimuth), math.sin(elevation),
           math.cos(elevation)*math.cos(azimuth)]
    values = [width, height, render["samples"], render["bounces"], seed, render["exposure"], render["denoise"], render["bloom"],
              render["motion_blur"], render["speed_lines"], time,
              *(before := _resolve(world["camera"], PARAMS["camera"], time - 1/24))["position"],
              *before["target"],
              *camera["position"], *camera["target"], camera["fov"], camera["aperture"], camera["focus"],
              *sun, *(c*sky["sun_strength"] for c in sky["sun_color"]), sky["sun_size"],
              *(c*sky["brightness"] for c in sky["zenith"]),
              *(c*sky["brightness"] for c in sky["horizon"])]
    rows, images, numbers = [], [], {}

    def image(item, key):
        if key not in item:
            return -1
        name = json.dumps(item[key], sort_keys=True)
        if name not in numbers:
            numbers[name] = len(images)
            images.append(textures.pixels(item[key]))
        return numbers[name]

    shapes, forms = [], {}

    def form(item):
        recipe = resolve_mesh(item["mesh"], time)
        name = json.dumps(recipe, sort_keys=True)
        if name not in forms:
            forms[name] = len(shapes)
            shapes.append(meshes.triangles(recipe))
            if sum(map(len, shapes)) > MAX_TRIANGLES:
                raise ValueError(f"A 3D scene holds at most {MAX_TRIANGLES} mesh triangles")
        return forms[name]

    for item in world["objects"]:
        m = _resolve(item["material"], PARAMS["material"], time)
        if item["shape"] == "light":
            lamp = _resolve(item["params"], PARAMS["shape"]["light"], time)
            m.update(color=lamp["color"], emission=lamp["strength"], pattern="none")
        # A mesh row carries the number of its mesh in place of the tube radius.
        tube = form(item) if item["shape"] == "mesh" else value_at(item["params"].get("tube", .25), time)
        limb = item["shape"] == "limb"
        if limb:
            bone = _resolve(item["params"], PARAMS["shape"]["limb"], time)
        maps = [image(item, "texture"), image(item, "height"), m["bump"]]
        for matrix, position in placements(item, time):
            if limb:
                grow = abs(np.linalg.det(matrix))**(1/3)
                frame_values = [*(matrix @ bone["start"] + position), *(matrix @ bone["end"] + position),
                                bone["radius"]*grow, bone["radius_end"]*grow, bone["blend"]*grow,
                                bone["body"], 0, 0]
            else:
                frame_values = [*matrix.T.flat, *position]
            kind = "sphere" if item["shape"] in ("particles", "light") else item["shape"]
            rows.append([SHAPES.index(kind), tube, *frame_values,
                         *m["color"], *m["color2"], m["roughness"], m["metallic"], m["glass"],
                         m["ior"], m["emission"], PATTERNS.index(m["pattern"]), m["pattern_scale"], m["wet"], m["steady"],
                         *maps])
    lines = [" ".join(map(str, values)), str(len(rows))]
    lines += [" ".join(f"{v:.9g}" for v in row) for row in rows]
    lines.append(str(len(images)))
    data = ["\n".join(lines).encode() + b"\n"]
    for picture in images:
        data += [f"{len(picture)}\n".encode(), picture.tobytes()]
    data.append(f"{len(shapes)}\n".encode())
    for rows in shapes:
        data += [f"{len(rows)}\n".encode(), rows.tobytes()]
    return b"".join(data)


def frame(world, time, width, height, seed):
    exe = cpp.tracer()
    text = scene_text(world, time, width, height, seed % 2**32)
    result = subprocess.run([str(exe)], input=text, capture_output=True)
    if result.returncode or len(result.stdout) != width*height*3:
        raise RuntimeError("The path tracer failed")
    return np.frombuffer(result.stdout, "uint8").reshape(height, width, 3).copy()
