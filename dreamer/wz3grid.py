"""Compile a Dreamer grid page into portable Studio scenes."""
import argparse
import json
import subprocess
from pathlib import Path

import dreamer

BINARY = Path(__file__).resolve().parents[1] / "wz3-connect"


def connect(blocks, binary=BINARY):
    if not isinstance(blocks, list) or not 1 <= len(blocks) <= 4096:
        raise ValueError("A page requires 1–4096 blocks")
    lines = [str(len(blocks))]
    for b in blocks:
        if not isinstance(b, dict) or set(b) - {"x","y","width","type","amount","hidden","bypass"}:
            raise ValueError("Unexpected block fields")
        coords = [b.get(k) for k in ("x", "y", "width")]
        flags = [b.get(k, False) for k in ("hidden", "bypass")]
        if (not all(type(n) is int and 0 <= n <= 65535 for n in coords)
                or not all(type(f) is bool for f in flags) or not coords[2]
                or coords[0]+coords[2] > 65536):
            raise ValueError("Invalid grid geometry or flags")
        lines.append(" ".join(map(str, coords + list(map(int, flags)))))
    result = subprocess.run([str(binary)], input="\n".join(lines)+"\n",
                            capture_output=True, text=True, timeout=10)
    if result.returncode:
        raise ValueError(result.stderr or "Grid connection failed")
    return [list(map(int, line.split())) for line in result.stdout.splitlines()]


def compile_page(page, binary=BINARY):
    if not isinstance(page, dict) or "blocks" not in page or "scenes" in page:
        raise ValueError("Expected a grid project with blocks")
    project = page.copy()
    blocks = project.pop("blocks")
    edges = connect(blocks, binary)
    values = {}
    scenes = None
    for i in sorted(range(len(blocks)), key=lambda n: blocks[n]["y"]):
        b = blocks[i]
        kind, inputs = b.get("type"), edges[i]
        if b.get("hidden") or b.get("bypass"):
            continue
        if any(n not in values for n in inputs):
            raise ValueError("Timeline blocks cannot feed another block")
        if kind in list(dreamer.EFFECTS) and not inputs:
            values[i] = dict(source=kind, ops=[])
        elif kind in list(dreamer.OPERATORS) and len(inputs) == 1:
            parent = values[inputs[0]]
            op = dict(type=kind, amount=b.get("amount", dreamer.OPERATORS[kind]))
            values[i] = dict(source=parent["source"], ops=parent["ops"]+[op])
        elif kind == "timeline" and inputs and scenes is None:
            scenes = [values[n] for n in inputs]
        else:
            raise ValueError(f"Block {i}: invalid type or input count for {kind}")
    if scenes is None:
        raise ValueError("A page needs one visible timeline")
    project["scenes"] = scenes
    dreamer.validate(project)
    return project


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("page", type=Path)
    parser.add_argument("project", type=Path)
    args = parser.parse_args()
    result = compile_page(json.loads(args.page.read_text(encoding="utf-8")))
    with args.project.open("x", encoding="utf-8") as file:
        json.dump(result, file, indent=2)
