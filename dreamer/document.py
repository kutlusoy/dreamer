"""Read, check and render .dreamer files.

The wiring rules follow WerkPage::Connect1 of Werkkzeug3 (BSD-2-Clause,
see LICENSE).
"""
import argparse
import io
import json
import re
import struct
import sys
import zipfile
import zlib
from pathlib import Path

import dreamer
from dreamer import operators
from dreamer import timeline, tracer

FORMAT = 1
ENTRY = "project.json"
LIMIT = 4 * 1024 * 1024
SETTINGS = ("seconds", "bpm", "seed", "palette")
GEOMETRY = ("x", "y", "width")
# The page of blocks that name none.
MAIN = "main"


def page_of(block):
    return block.get("page", MAIN)


def connect(blocks):
    """Inputs of each block: blocks one row above on its page that overlap it, left to right."""
    rows = {}
    for i, b in enumerate(blocks):
        if not b.get("hidden"):
            rows.setdefault((page_of(b), b["y"]), []).append(i)
    inputs = [[] for _ in blocks]
    for page, y in sorted(rows):
        for i in rows[page, y]:
            dst = blocks[i]
            for n in reversed(rows.get((page, y - 1), [])):
                src = blocks[n]
                if src["x"] + src["width"] <= dst["x"] or src["x"] >= dst["x"] + dst["width"]:
                    continue
                if src.get("bypass"):
                    if not inputs[n]:
                        continue
                    n = inputs[n][0]
                inputs[i].append(n)
            pins = inputs[i]
            # Exchange sort as in Connect1, the order of equal x positions matters.
            for a in range(len(pins)):
                for b in range(a + 1, len(pins)):
                    if blocks[pins[a]]["x"] > blocks[pins[b]]["x"]:
                        pins[a], pins[b] = pins[b], pins[a]
    return inputs


def named(blocks):
    return {b["name"]: i for i, b in enumerate(blocks) if "name" in b}


def dependencies(blocks):
    """What each block reads: the blocks above it and, for a load block, the named one."""
    result, names = connect(blocks), named(blocks)
    for i, b in enumerate(blocks):
        if b["type"] == "load" and b.get("params", {}).get("from") in names:
            result[i] = result[i] + [names[b["params"]["from"]]]
    return result


def follow(blocks, i):
    """The block that really makes what block i hands on."""
    inputs, seen = dependencies(blocks), set()
    while i not in seen and blocks[i]["type"] in ("load", "store") and inputs[i]:
        seen.add(i)
        i = inputs[i][0]
    return i


def _label(text):
    return type(text) is str and 1 <= len(text) <= 32 and text.isprintable()


def _check_block(i, block, catalogue):
    def fail(message):
        raise ValueError(f"Block {i}: {message}")

    if not isinstance(block, dict) or set(block) - {*GEOMETRY, "type", "params", "hidden", "bypass", "name", "page", "clip"}:
        fail("expected type, x, y, width and optional params, hidden, bypass, name, page, clip")
    if block.get("type") not in list(catalogue):
        fail(f"unknown type {block.get('type')!r}")
    if not all(type(block.get(k)) is int and 0 <= block[k] <= 65535 for k in GEOMETRY) \
            or not block["width"]:
        fail("x, y and width must be integers in 0..65535, width at least 1")
    if not all(type(block.get(k, False)) is bool for k in ("hidden", "bypass")):
        fail("hidden and bypass must be true or false")
    if not all(_label(block[k]) for k in ("name", "page") if k in block):
        fail("name and page are 1 to 32 printable characters")
    tracer.check_params(block.get("params", {}), catalogue[block["type"]]["params"], f"Block {i}")
    if "clip" in block:
        try:
            timeline.validate(block["clip"])
        except ValueError as exc:
            fail(str(exc))


def _world(i, params, inputs):
    """Sort the inputs of a render block into shapes, camera and sky."""
    world = dict(render=params, camera=None, sky=None, objects=[])
    for kind, value in inputs:
        if kind == "object":
            world["objects"] += value
        elif kind in ("camera", "sky") and world[kind] is None:
            world[kind] = value
        else:
            raise ValueError(f"Block {i}: render takes shapes, one camera and one sky")
    world["camera"] = world["camera"] or {}
    world["sky"] = world["sky"] or {}
    return world


def _evaluate(i, block, spec, inputs):
    """Output of one block as a (kind, value) pair."""
    kind, params = block["type"], block.get("params", {})
    if spec["category"] == "shape" or kind == "light":
        return "object", [dict(shape=kind, params=params, material={}, steps=[])]
    if kind in ("camera", "sky"):
        return kind, params
    if spec["category"] == "texture":
        if any(k != "bitmap" for k, _ in inputs):
            raise ValueError(f"Block {i}: {kind} reads texture blocks only")
        return "bitmap", dict(type=kind, params=params, inputs=[value for _, value in inputs])
    if spec["category"] == "mesh":
        bitmaps = [value for k, value in inputs if k == "bitmap"]
        rest = [(k, value) for k, value in inputs if k != "bitmap"]
        if len(bitmaps) > (kind == "displace") or not rest or any(k != "object" for k, _ in rest):
            extra = " and one texture" if kind == "displace" else ""
            raise ValueError(f"Block {i}: {kind} reads shapes{extra}")
        return "object", [_meshed(i, shape, kind, params, bitmaps) for _, value in rest for shape in value]
    if kind == "material":
        bitmaps = [value for k, value in inputs if k == "bitmap"]
        rest = [(k, value) for k, value in inputs if k != "bitmap"]
        if len(bitmaps) > 2 or not rest or any(k != "object" for k, _ in rest):
            raise ValueError(f"Block {i}: material reads shapes and up to two textures")
        extra = dict(zip(("texture", "height"), bitmaps))
        return "object", [dict({k: v for k, v in shape.items() if k not in ("texture", "height")},
                               material=params, **extra) if shape["shape"] != "light" else shape
                          for _, value in rest for shape in value]
    if kind == "render":
        return "picture", dict(source="trace", world=_world(i, params, inputs), ops=[])
    expected = "object" if spec["category"] == "modify" else "picture"
    if any(k != expected for k, _ in inputs):
        raise ValueError(f"Block {i}: {kind} reads {expected} blocks only")
    if spec["category"] == "modify":
        shapes = [shape for _, value in inputs for shape in value]
        step = dict(type=kind, params=params)
        return "object", [dict(shape, steps=shape["steps"] + [step]) for shape in shapes]
    if spec["category"] == "source":
        return "picture", dict(source=kind, ops=[])
    if spec["category"] == "effect":
        parent = inputs[0][1]
        amount = params.get("amount", spec["params"]["amount"]["default"])
        op = dict(type=kind, amount=amount)
        if kind not in dreamer.OPERATORS:
            op["params"] = {k: v for k, v in params.items() if k != "amount"}
        if kind == "layer":
            op["other"] = inputs[1][1]
        return "picture", dict(parent, ops=parent["ops"] + [op])
    return "timeline", [value for _, value in inputs]


def _meshed(i, shape, kind, params, bitmaps):
    """The shape as a mesh with one more operator. Its placement stays."""
    if shape["shape"] in ("limb", "particles", "light"):
        names = dict(limb="limbs have", particles="particles have", light="lights have")
        raise ValueError(f"Block {i}: {names[shape['shape']]} no mesh")
    place = dict(shape["params"])
    if "mesh" in shape:
        source = shape["mesh"]
    else:
        tube = {"tube": place.pop("tube")} if "tube" in place else {}
        source = dict(type=shape["shape"], params=tube, inputs=[])
    recipe = dict(type=kind, params=params, inputs=[source])
    if bitmaps:
        recipe["map"] = bitmaps[0]
    return dict(shape, shape="mesh", params=place, mesh=recipe)


def check_page(document):
    """Fields and blocks are well formed. The wiring may still be incomplete."""
    if not isinstance(document, dict) or set(document) - {"score", "pages"} != {"format", "blocks", *SETTINGS}:
        raise ValueError("Expected format, seconds, bpm, seed, palette, blocks and optional score and pages")
    listed = document.get("pages", [])
    if not isinstance(listed, list) or len(listed) > 256 or not all(map(_label, listed)) \
            or len(set(listed)) != len(listed):
        raise ValueError("pages is a list of different page names")
    if type(document["format"]) is not int or document["format"] != FORMAT:
        raise ValueError(f"Unsupported format, expected {FORMAT}")
    blocks = document["blocks"]
    if not isinstance(blocks, list) or not 1 <= len(blocks) <= 4096:
        raise ValueError("A page requires 1 to 4096 blocks")
    catalogue = operators.catalogue()
    for i, block in enumerate(blocks):
        _check_block(i, block, catalogue)
    names = [b["name"] for b in blocks if "name" in b]
    if len(set(names)) != len(names):
        twice = next(i for i, b in enumerate(blocks) if names.count(b.get("name")) > 1)
        raise ValueError(f"Block {twice}: the name {blocks[twice]['name']!r} is used twice")


def _order(blocks, needs):
    """All blocks, each after the ones it reads."""
    order, state = [], {}
    for start in range(len(blocks)):
        stack = [start]
        while stack:
            i = stack[-1]
            if state.get(i) == "done":
                stack.pop()
            elif state.get(i) == "open":
                state[i] = "done"
                order.append(stack.pop())
            else:
                state[i] = "open"
                for n in needs[i]:
                    if state.get(n) == "open":
                        raise ValueError(f"Block {i}: the named blocks form a loop")
                    stack.append(n)
    return order


def evaluate(blocks, only=None):
    """Outputs of all active blocks, or of those in only, and the scenes of the timeline."""
    catalogue = operators.catalogue()
    inputs = connect(blocks)
    names = named(blocks)
    values = {}
    scenes = None
    total = 0
    for i in _order(blocks, dependencies(blocks)):
        block = blocks[i]
        if block.get("hidden") or block.get("bypass") or only is not None and i not in only:
            continue
        spec = catalogue[block["type"]]
        low, high = spec["inputs"]
        if not low <= len(inputs[i]) <= high:
            raise ValueError(f"Block {i}: {block['type']} takes {low} to {high} inputs, got {len(inputs[i])}")
        if any(n not in values for n in inputs[i]):
            raise ValueError(f"Block {i}: a timeline cannot feed another block")
        if block["type"] == "load":
            target = block.get("params", {}).get("from", "")
            source = names.get(target)
            # A bypassed block hands on its first input.
            while source is not None and blocks[source].get("bypass") and inputs[source]:
                source = inputs[source][0]
            if source not in values:
                raise ValueError(f"Block {i}: no usable block named {target!r}")
            kind, value = values[source]
        elif block["type"] == "store":
            kind, value = values[inputs[i][0]]
        else:
            kind, value = _evaluate(i, block, spec, [values[n] for n in inputs[i]])
        if kind == "object":
            # Fan-out and fan-in can double the list on every row.
            total += len(value)
            if total > 4 * tracer.MAX_OBJECTS:
                raise ValueError(f"Block {i}: the page builds too many shapes")
        if kind != "timeline":
            values[i] = kind, value
        elif scenes is None:
            # The clip of a block says how the timeline plays it.
            scenes = [dict(v, clip=blocks[n]["clip"]) if blocks[n].get("clip") else v
                      for v, n in zip(value, inputs[i])]
        else:
            raise ValueError("A page allows only one timeline")
    return values, scenes


def compile_document(document):
    """Turn a page of blocks into a project for the renderer."""
    check_page(document)
    _, scenes = evaluate(document["blocks"])
    if scenes is None:
        raise ValueError("A page needs one visible timeline")
    project = {k: document[k] for k in (*SETTINGS, "score") if k in document}
    project["scenes"] = scenes
    dreamer.validate(project)
    return project


def load(path, draft=False):
    """Read a .dreamer file. A draft may have incomplete wiring."""
    try:
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            if names != [ENTRY] or archive.getinfo(ENTRY).file_size > LIMIT:
                raise ValueError(f"A .dreamer file holds one {ENTRY} of at most {LIMIT} bytes")
            document = json.loads(archive.read(ENTRY))
    except zipfile.BadZipFile as exc:
        raise ValueError(f"Not a .dreamer file: {path}") from exc
    (check_page if draft else compile_document)(document)
    return document


def to_bytes(document, draft=False):
    (check_page if draft else compile_document)(document)
    text = json.dumps(document, indent=2) + "\n"
    if len(text.encode()) > LIMIT:
        raise ValueError("Project is too large")
    # Fixed timestamp and system keep files identical for identical content.
    info = zipfile.ZipInfo(ENTRY, (1980, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.create_system = 3
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(info, text)
    return buffer.getvalue()


def save(document, path, overwrite=False):
    data = to_bytes(document)
    with open(path, "wb" if overwrite else "xb") as out:
        out.write(data)


def write_png(path, rgb, width, height):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    lines = b"".join(b"\0" + rgb[y*width*3:(y+1)*width*3] for y in range(height))
    with open(path, "xb") as out:
        out.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
                  + chunk(b"IDAT", zlib.compress(lines)) + chunk(b"IEND", b""))


def from_project(project):
    """A page for a plain scene project: one column per scene, joined by the timeline."""
    dreamer.validate(project)
    scenes = [dreamer.stack(s) for s in project["scenes"]]
    if any(s["source"] == "trace" for s in scenes):
        raise ValueError("3D scenes cannot be turned back into blocks")
    depth = max(len(s["ops"]) for s in scenes)
    blocks = []
    for i, scene in enumerate(scenes):
        row = depth - len(scene["ops"])
        clip = {"clip": scene["clip"]} if scene.get("clip") else {}
        blocks.append(dict(type=scene["source"], x=4*i, y=row, width=4))
        if any("other" in op for op in scene["ops"]):
            raise ValueError("Layered scenes cannot be turned back into blocks")
        blocks += [dict(type=op["type"], x=4*i, y=row+n, width=4,
                        params=dict(op.get("params", {}), amount=op["amount"]))
                   for n, op in enumerate(scene["ops"], 1)]
        blocks[-1].update(clip)
    blocks.append(dict(type="timeline", x=0, y=depth+1, width=4*len(scenes)))
    settings = {k: project[k] for k in (*SETTINGS, "score") if k in project}
    return dict(format=FORMAT, **settings, blocks=blocks)


def read_project(path):
    """The renderable project of a .dreamer or JSON file."""
    path = Path(path)
    if path.suffix == ".dreamer":
        return compile_document(load(path))
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and "blocks" in data:
        return compile_document(data)
    dreamer.validate(data)
    return data


def main(argv=None):
    parser = argparse.ArgumentParser(description="Work with .dreamer files.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("ops", help="Print all block types and their parameters as JSON.")
    commands.add_parser("check", help="Validate a file.").add_argument("file", type=Path)
    for name, text in (("pack", "Build a .dreamer file from JSON."),
                       ("unpack", "Extract the JSON for editing.")):
        sub = commands.add_parser(name, help=text)
        sub.add_argument("source", type=Path)
        sub.add_argument("target", type=Path)
        sub.add_argument("--force", action="store_true", help="Replace the target.")
    frame = commands.add_parser("frame", help="Render one picture as PNG.")
    render = commands.add_parser("render", help="Render a new .mp4 or .wav.")
    for sub in (frame, render):
        sub.add_argument("file", type=Path)
        sub.add_argument("output", type=Path)
        sub.add_argument("--width", type=int, default=1280)
        sub.add_argument("--height", type=int, default=720)
    for sub in (frame, render):
        sub.add_argument("--quality", choices=list(tracer.QUALITY), help="Render level of all 3D scenes.")
        sub.add_argument("--samples", type=int, help="Paths per pixel, overrides the level.")
    frame.add_argument("--time", type=float, default=0, help="Seconds from the start.")
    render.add_argument("--fps", type=int, default=30)
    args = parser.parse_args(argv)
    try:
        if args.command == "ops":
            print(json.dumps(operators.catalogue(), indent=2))
        elif args.command == "check":
            project = compile_document(load(args.file))
            print(f"OK: {len(project['scenes'])} scenes, {project['seconds']} seconds")
        elif args.command == "pack":
            data = json.loads(args.source.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "blocks" not in data:
                data = from_project(data)
            save(data, args.target, args.force)
        elif args.command == "unpack":
            with args.target.open("w" if args.force else "x", encoding="utf-8") as out:
                out.write(json.dumps(load(args.source), indent=2) + "\n")
        else:
            project = compile_document(load(args.file))
            if args.command in ("frame", "render"):
                override = dict(tracer.QUALITY.get(args.quality, {}))
                if args.samples is not None:
                    override["samples"] = args.samples
                for scene in project["scenes"]:
                    if scene["source"] == "trace":
                        scene["world"]["render"] = dict(scene["world"]["render"], **override)
                dreamer.validate(project)
            if args.command == "frame":
                if not 0 <= args.time < project["seconds"]:
                    raise ValueError(f"--time must be at least 0 and below {project['seconds']}")
                if not all(2 <= n <= 8192 for n in (args.width, args.height)):
                    raise ValueError("Use dimensions from 2 to 8192")
                rgb = dreamer.frame(project, args.width, args.height, args.time)
                write_png(args.output, rgb, args.width, args.height)
            elif args.output.suffix == ".wav":
                if args.output.exists():
                    raise FileExistsError(f"{args.output} exists")
                dreamer.soundtrack(project, args.output)
            else:
                dreamer.render(project, args.output, args.width, args.height, args.fps)
    except (ValueError, RuntimeError, OSError) as exc:
        sys.exit(f"Error: {exc}")


if __name__ == "__main__":
    main()
