"""Editing operations on a page of blocks. Every change returns a new page."""
import copy
import math
import re

import numpy as np

import dreamer
from dreamer import document, meshes, operators, score, textures, timeline, tracer
from dreamer.engine import apply_ops

LIMIT = 65535


def new_page():
    return dict(format=document.FORMAT, seconds=8, bpm=120, seed=1, palette="neon", blocks=[
        dict(type="tunnel", x=2, y=1, width=4), dict(type="timeline", x=2, y=2, width=4)])


def with_blocks(page, blocks):
    return {**page, "blocks": blocks}


def page_names(page):
    """Pages in their listed order, then any that only blocks mention."""
    used = [document.page_of(b) for b in page["blocks"]]
    return list(dict.fromkeys(page.get("pages", [document.MAIN]) + used))


def add_page(page, name):
    if name in page_names(page) or not document._label(name):
        raise ValueError("Use a new name of up to 32 characters")
    return {**page, "pages": page_names(page) + [name]}


def rename_page(page, old, new):
    names = page_names(add_page(page, new))[:-1]
    blocks = [{**b, "page": new} if document.page_of(b) == old else b for b in page["blocks"]]
    return {**page, "pages": [new if n == old else n for n in names], "blocks": blocks}


def delete_page(page, name):
    names = [n for n in page_names(page) if n != name]
    blocks = [b for b in page["blocks"] if document.page_of(b) != name]
    if not names or not blocks:
        raise ValueError("The last page with blocks stays")
    return {**page, "pages": names, "blocks": blocks}


def on_page(block, name):
    return {k: v for k, v in {**block, "page": name}.items() if k != "page" or v != document.MAIN}


def rename(page, i, name):
    """Name a block and let every load block that read the old name follow."""
    old = page["blocks"][i].get("name")
    if name and any(b.get("name") == name for n, b in enumerate(page["blocks"]) if n != i):
        raise ValueError(f"Another block is already named {name}")
    if name and not document._label(name):
        raise ValueError("Use up to 32 printable characters")
    blocks = [dict(b) for b in page["blocks"]]
    blocks[i].pop("name", None)
    if name:
        blocks[i]["name"] = name
    for block in blocks:
        if old and block["type"] == "load" and block.get("params", {}).get("from") == old:
            block["params"] = {**block["params"], "from": name}
    return with_blocks(page, blocks)


def timeline_inputs(page):
    """The blocks the timeline plays, from left to right."""
    blocks = page["blocks"]
    for i, block in enumerate(blocks):
        if block["type"] == "timeline" and not block.get("hidden") and not block.get("bypass"):
            return document.connect(blocks)[i]
    return []


def set_clip(page, i, **changes):
    """Change how the timeline plays block i. None removes a value."""
    clip = {**page["blocks"][i].get("clip", {}), **changes}
    clip = {k: v for k, v in clip.items() if v is not None}
    timeline.validate(clip)
    blocks = list(page["blocks"])
    blocks[i] = {k: v for k, v in blocks[i].items() if k != "clip"}
    if clip:
        blocks[i]["clip"] = clip
    return with_blocks(page, blocks)


def move_boundary(page, index, seconds):
    """Move the cut after scene index to the given time. The other cuts stay."""
    inputs = timeline_inputs(page)
    if not 0 <= index < len(inputs) - 1:
        return page
    scenes = [dict(clip=page["blocks"][i].get("clip", {})) for i in inputs]
    lengths = timeline.durations(scenes, page["seconds"])
    start = sum(lengths[:index])
    pair = lengths[index] + lengths[index + 1]
    left = min(pair - .1, max(.1, seconds - start))
    lengths[index], lengths[index + 1] = left, pair - left
    for i, length in zip(inputs, lengths):
        page = set_clip(page, i, seconds=round(length, 3))
    return page


def references(page, name):
    return [i for i, b in enumerate(page["blocks"])
            if b["type"] == "load" and b.get("params", {}).get("from") == name]


def _collide(a, b):
    return document.page_of(a) == document.page_of(b) and a["y"] == b["y"] and a["x"] < b["x"] + b["width"] and b["x"] < a["x"] + a["width"]


def _placed(page, fresh, others):
    """Append or replace blocks if they stay on the grid and cover nothing."""
    for i, block in enumerate(fresh):
        if not (0 <= block["x"] <= LIMIT and 0 <= block["y"] <= LIMIT and 1 <= block["width"] <= LIMIT):
            raise ValueError("Blocks must stay on the page")
        if any(_collide(block, other) for other in others + fresh[:i]):
            raise ValueError("There is no room for the block here")


def at(page, x, y, name=document.MAIN):
    for i, b in enumerate(page["blocks"]):
        if document.page_of(b) == name and b["y"] == y and b["x"] <= x < b["x"] + b["width"]:
            return i
    return None


def add(page, kind, x, y, width=3, name=document.MAIN):
    blocks = list(page["blocks"])
    block = on_page(dict(type=kind, x=x, y=y, width=width), name)
    _placed(page, [block], blocks)
    return with_blocks(page, blocks + [block]), len(blocks)


def move(page, chosen, dx, dy):
    moved = {i: {**page["blocks"][i], "x": page["blocks"][i]["x"] + dx, "y": page["blocks"][i]["y"] + dy}
             for i in chosen}
    _placed(page, list(moved.values()), [b for i, b in enumerate(page["blocks"]) if i not in moved])
    return with_blocks(page, [moved.get(i, b) for i, b in enumerate(page["blocks"])])


def update(page, i, **changes):
    block = {**page["blocks"][i], **changes}
    if set(changes) & {"x", "y", "width"}:
        _placed(page, [block], [b for n, b in enumerate(page["blocks"]) if n != i])
    blocks = list(page["blocks"])
    blocks[i] = {k: v for k, v in block.items() if k not in ("hidden", "bypass") or v}
    return with_blocks(page, blocks)


def delete(page, chosen):
    return with_blocks(page, [b for i, b in enumerate(page["blocks"]) if i not in chosen])


def paste(page, clip, x, y, name=document.MAIN):
    """Insert copied blocks with their top left corner at x, y. Block names stay unique."""
    left, top = min(b["x"] for b in clip), min(b["y"] for b in clip)
    blocks = list(page["blocks"])
    taken = {b.get("name") for b in blocks}
    fresh = [on_page({**copy.deepcopy(b), "x": b["x"] - left + x, "y": b["y"] - top + y}, name) for b in clip]
    for block in fresh:
        if "name" in block and block["name"] in taken:
            del block["name"]
    _placed(page, fresh, blocks)
    return with_blocks(page, blocks + fresh), set(range(len(blocks), len(blocks) + len(fresh)))


def set_param(page, i, name, value):
    params = dict(page["blocks"][i].get("params", {}))
    if value is None:
        params.pop(name, None)
    else:
        params[name] = value
    spec = operators.catalogue()[page["blocks"][i]["type"]]["params"]
    tracer.check_params(params, spec, f"Block {i}")
    blocks = list(page["blocks"])
    blocks[i] = {**blocks[i], "params": params}
    if not params:
        del blocks[i]["params"]
    return with_blocks(page, blocks)


def set_key(value, time, new):
    """An animated value with the key at time set to new."""
    keys = [list(k) for k in value["keys"]]
    time = round(time % value["loop"] if "loop" in value else time, 3)
    for k in keys:
        if abs(k[0] - time) < .02:
            k[1] = new
            break
    else:
        keys = sorted(keys + [[time, new]], key=lambda k: k[0])
    return {**value, "keys": keys}


def analyze(page):
    """The project of the page, or the reason why it cannot be built and the block at fault."""
    try:
        return document.compile_document(page), "", None
    except ValueError as exc:
        found = re.match(r"Block (\d+)", str(exc))
        return None, str(exc), int(found[1]) if found else None


def fallback(page):
    """A stand-in project so that settings and sound stay editable on a broken page."""
    result = {k: page[k] for k in document.SETTINGS}
    result["scenes"] = [dict(source="orbit", ops=[])]
    result["score"] = copy.deepcopy(page.get("score") or score.default())
    return result


def ancestors(page, i):
    inputs = document.dependencies(page["blocks"])
    found, open_ = set(), [i]
    while open_:
        n = open_.pop()
        if n not in found:
            found.add(n)
            open_ += inputs[n]
    return found


def output(page, i):
    """What block i produces as a (kind, value) pair."""
    block = page["blocks"][i]
    if block["type"] in ("load", "store"):
        i = document.follow(page["blocks"], i)
        block = page["blocks"][i]
    if block["type"] in ("camera", "sky"):
        # Show the picture that looks through this camera or under this sky.
        i = next((n for n, b in enumerate(page["blocks"]) if b["type"] == "render" and i in ancestors(page, n)), i)
        block = page["blocks"][i]
    if block.get("hidden") or block.get("bypass"):
        raise ValueError("The block is hidden or bypassed")
    if block["type"] == "timeline":
        raise ValueError("The timeline is shown as the final picture")
    values, _ = document.evaluate(page["blocks"], only=ancestors(page, i))
    if i not in values:
        raise ValueError("The block has no output")
    return values[i]


def framing(objects, time):
    """A camera that sees all shapes except floors."""
    points = []
    for item in objects:
        if item["shape"] in ("plane", "light"):
            continue
        if item["shape"] == "mesh":
            vertices = meshes.build(tracer.resolve_mesh(item["mesh"], time))[0]
            low, high = vertices.min(axis=0), vertices.max(axis=0)
        for matrix, position in tracer.placements(item, time):
            if item["shape"] == "mesh":
                center, reach = matrix @ ((low + high)/2), np.abs(matrix) @ ((high - low)/2)
                points += [position + center - reach, position + center + reach]
            elif item["shape"] == "limb":
                p = item["params"]
                for end, default in (("start", [0, 0, 0]), ("end", [0, 1, 0])):
                    points.append(matrix @ tracer.value_at(p.get(end, default), time) + position)
            else:
                reach = np.abs(matrix).sum(axis=1)
                points += [position - reach, position + reach]
    if not points:
        return dict(position=[4, 3, 6], target=[0, 0, 0], fov=45)
    low, high = np.min(points, axis=0), np.max(points, axis=0)
    center = (low + high)/2
    radius = max(.5, float(np.linalg.norm(high - low))/2)
    distance = radius/math.sin(math.radians(22))
    eye = center + np.array([.45, .35, .82])*distance
    return dict(position=_round(eye), target=_round(center), fov=40)


def _round(vector):
    return [round(float(min(1000, max(-1000, x))), 3) for x in vector]


def orbit(camera, yaw=0, pitch=0, zoom=1, pan_x=0, pan_y=0):
    """Turn, zoom or shift a camera around its target."""
    eye, target = np.array(camera["position"], float), np.array(camera["target"], float)
    offset = eye - target
    radius = max(1e-3, float(np.linalg.norm(offset)))
    turn = math.atan2(offset[0], offset[2]) + yaw
    lift = min(1.5, max(-1.5, math.asin(max(-1, min(1, offset[1]/radius))) + pitch))
    radius = min(900, max(.05, radius*zoom))
    offset = radius*np.array([math.cos(lift)*math.sin(turn), math.sin(lift), math.cos(lift)*math.cos(turn)])
    forward = -offset/radius
    right = np.cross(forward, [0, 1, 0])
    right /= max(1e-6, np.linalg.norm(right))
    target = target + (right*pan_x + np.cross(right, forward)*pan_y)*radius
    return {**camera, "position": _round(target + offset), "target": _round(target)}


def _flat_view(image, width, height):
    """The texture as a square in the middle of the preview."""
    side = min(width, height)
    pick = np.arange(side)*image.shape[0]//side
    canvas = np.full((height, width, 3), 24, "uint8")
    top, left = (height - side)//2, (width - side)//2
    canvas[top:top + side, left:left + side] = image[pick][:, pick]
    return canvas.tobytes()


def render(page, project, shown, time, width, height, samples, view=None):
    """One preview picture as RGB bytes and the camera that took it, if it is 3D."""
    scenes = project["scenes"] if project else [{}]
    index, begin, length = timeline.locate(scenes, page["seconds"], time)
    local = timeline.local_time(scenes[index], time - begin)
    if shown is None:
        if project is None:
            raise ValueError("The page is not complete yet")
        node = dreamer.stack(scenes[index])
        if node["source"] != "trace":
            return dreamer.frame(project, width, height, time), None
        world, ops = node["world"], node["ops"]
    else:
        kind, value = output(page, shown)
        ops = []
        if kind == "bitmap":
            return _flat_view(textures.pixels(value), width, height), None
        if kind == "picture" and value["source"] != "trace":
            single = {**fallback(page), "scenes": [value]}
            moment = min(max(local, .5), page["seconds"] - .5)
            return dreamer.frame(single, width, height, moment), None
        if kind == "picture":
            world, ops = value["world"], value["ops"]
        elif kind == "object":
            world = dict(render=dict(bounces=3), camera=framing(value, local), sky={}, objects=value)
        else:
            raise ValueError("Connect the block to a render block to see it")
    camera = {k: tracer.value_at(v, local) for k, v in world["camera"].items()}
    camera = {**{k: s["default"] for k, s in tracer.PARAMS["camera"].items()}, **camera}
    if view:
        camera = {**camera, **view}
    still = {**world["render"], "samples": samples, "denoise": 1 if samples < 32 else .6}
    world = {**world, "render": still, "camera": camera}
    tracer.validate(world)
    image = tracer.frame(world, local, width, height, page["seed"] + round(time*1000))

    def draw(other):
        single = {**fallback(page), "scenes": [other]}
        return np.frombuffer(dreamer.frame(single, width, height, time), "uint8").reshape(height, width, 3)

    image = apply_ops(image, ops, time, local, page["bpm"], page["seed"], 1, draw)
    return image.tobytes(), camera
