"""Let a language model on this computer or network edit a .dreamer page.

The model describes blocks and what they read, the positions on the page are chosen here.
"""
import json
import re
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener

from dreamer import document, operators, page as pages, score

SERVERS = {"Ollama": "http://127.0.0.1:11434", "OpenAI compatible": "http://127.0.0.1:1234"}
SETTINGS = ("seconds", "bpm", "seed", "palette")
# Beyond this a page no longer fits into the context of a local model.
MAX_DESCRIBED = 200
CONTEXT = 16384
ATTEMPTS = 3

GUIDE = """You edit a Dreamer demo, a video made of blocks with music.
Answer with one JSON object and nothing else:
{"reply": "what you did, in the language of the user",
 "settings": {"seconds": 1..600, "bpm": 40..220, "seed": integer, "palette": "neon"|"ice"|"fire"},
 "change": [{"block": "b3", "params": {"name": value}, "clip": {...}}],
 "remove": ["b4"],
 "graph": [{"id": "n1", "type": "...", "inputs": ["..."], "params": {...}, "name": "...", "clip": {...}}],
 "score": {...}}
Include only what you need besides "reply". Use "change" and "remove" for small edits of the current blocks.
Use "graph" to build or restructure: it replaces ALL blocks, so send every block that should stay.

Rules of the graph:
- "inputs" lists ids from left to right. Leave out params to keep defaults.
- Exactly one "timeline" block, it reads one picture per scene and plays them one after the other.
- Pictures come from tunnel, aurora, orbit or render. Effect blocks read a picture.
- 3D: shapes -> material -> render. Mesh and modify blocks read shapes. A material reads shapes and
  optionally one or two texture blocks. render reads shapes, at most one camera and one sky.
- A plane is the floor. A sky with low brightness and light blocks give a night look.
- A value of type number or vector marked ~ can be animated: {"keys": [[seconds, value], ...]}.
- "clip" on a block read by the timeline: {"seconds": length, "fade": seconds, "speed": factor}.

The score, all of it optional, levels 0..100, notes are MIDI:
{"levels": {"drums": 70, "bass": 80, "lead": 35, "voice": 95}, "chords": [0,-4,-2,-5],
 "melody": [0,7,12,15], "events": [{"mode": "say"|"sing", "text": "English", "beat": 0, "beats": 4,
 "note": 60, "voice": "female"|"male"|"alto"|"tenor"|"bass"|"soprano"}]}

Example for "a golden twisted tower":
{"reply": "A golden tower that twists over time.", "settings": {"seconds": 8}, "graph": [
 {"id": "box", "type": "box", "params": {"position": [0,2,0], "size": [0.5,2,0.5]}},
 {"id": "fine", "type": "subdivide", "inputs": ["box"], "params": {"levels": 3, "smooth": 0}},
 {"id": "turn", "type": "twist", "inputs": ["fine"], "params": {"degrees": {"keys": [[0,0],[8,270]]}}},
 {"id": "gold", "type": "material", "inputs": ["turn"], "params": {"color": [1,0.7,0.3], "metallic": 1, "roughness": 0.25}},
 {"id": "floor", "type": "plane"},
 {"id": "cam", "type": "camera", "params": {"position": [5,3,7], "target": [0,2,0]}},
 {"id": "shot", "type": "render", "inputs": ["gold", "floor", "cam"], "params": {"samples": 32, "denoise": 0.6}},
 {"id": "end", "type": "timeline", "inputs": ["shot"]}]}

The blocks, with (inputs) and params as name=default:
"""


def catalogue_text():
    lines = []
    for name, op in operators.catalogue().items():
        params = []
        for key, spec in op["params"].items():
            value = json.dumps(spec["default"], separators=(",", ":"))
            if spec["type"] == "choice":
                value += "{" + "/".join(spec["choices"]) + "}"
            elif "min" in spec:
                value += f"[{spec['min']:g}..{spec['max']:g}]"
            params.append(f"{key}={value}{'~' if spec.get('animatable') else ''}")
        low, high = op["inputs"]
        reads = f"{low}" if low == high else f"{low}-{high}"
        lines.append(f"{name} ({op['category']}, {reads}): {op['description']} {' '.join(params)}".rstrip())
    return "\n".join(lines)


def describe(page):
    """The page as the model sees it."""
    state = {k: page[k] for k in SETTINGS}
    state["score"] = page.get("score")
    blocks = page["blocks"]
    if len(blocks) > MAX_DESCRIBED:
        state["note"] = f"The page has {len(blocks)} blocks, too many to show. Change settings or score only."
    else:
        inputs = document.connect(blocks)
        state["blocks"] = []
        for i, block in enumerate(blocks):
            node = {"id": f"b{i}", "type": block["type"], "inputs": [f"b{n}" for n in inputs[i]]}
            node.update({k: block[k] for k in ("params", "name", "clip", "hidden", "bypass") if block.get(k)})
            state["blocks"].append(node)
    return json.dumps(state, separators=(",", ":"))


def layout(nodes):
    """Blocks for a graph. Every block sits directly below its inputs, and the ids of the blocks."""
    if not isinstance(nodes, list) or not 1 <= len(nodes) <= 1000 \
            or not all(isinstance(n, dict) and isinstance(n.get("id"), str) for n in nodes):
        raise ValueError("graph is a list of blocks with id, type and inputs")
    by_id = {n["id"]: n for n in nodes}
    if len(by_id) != len(nodes):
        raise ValueError("Every id in graph must be different")
    used = set()
    for node in nodes:
        for name in node.get("inputs", []):
            if name not in by_id:
                raise ValueError(f"node {node['id']!r} reads the unknown id {name!r}")
            used.add(name)
    roots = [n["id"] for n in nodes if n["id"] not in used]
    if not roots:
        raise ValueError("The graph has a loop")

    # A block read twice is built once and loaded by name everywhere else.
    placed, shared = set(), {}

    def tree(name, above):
        if name in above:
            raise ValueError("The graph has a loop")
        if name in placed:
            label = by_id[name].get("name") or name[:32]
            shared[name] = label
            return dict(id=None, type="load", params={"from": label}), []
        placed.add(name)
        node = by_id[name]
        return node, [tree(child, above | {name}) for child in node.get("inputs", [])]

    forest = [tree(name, frozenset()) for name in roots]
    if len(placed) != len(nodes):
        raise ValueError("The graph has a loop")

    def width(item):
        return max(2, sum(map(width, item[1])))

    def depth(item):
        return 1 + max(map(depth, item[1]), default=0)

    height = max(map(depth, forest))
    blocks, ids = [], []

    def place(item, x, level):
        node, children = item
        block = dict(type=node.get("type"), x=x, y=height - 1 - level, width=width(item))
        block.update({k: node[k] for k in ("params", "name", "clip", "hidden", "bypass") if node.get(k)})
        if node["id"] in shared:
            block["name"] = shared[node["id"]]
        blocks.append(block)
        ids.append(node["id"])
        for child in children:
            place(child, x, level + 1)
            x += width(child)

    x = 0
    for item in forest:
        place(item, x, 0)
        x += width(item) + 1
    return blocks, ids


def parse(text):
    """The JSON object in an answer, which may be wrapped in prose or preceded by thinking."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    start = text.find("{")
    if start < 0:
        raise ValueError("The answer holds no JSON object")
    try:
        return json.JSONDecoder().raw_decode(text, start)[0]
    except json.JSONDecodeError as exc:
        raise ValueError(f"The JSON is broken: {exc}") from exc


def _index(page, name):
    match = re.fullmatch(r"b(\d+)", str(name))
    if not match or int(match[1]) >= len(page["blocks"]):
        raise ValueError(f"There is no block {name!r}")
    return int(match[1])


def apply(page, answer):
    """The page after an answer. Raises ValueError with a message the model can act on."""
    unknown = set(answer) - {"reply", "settings", "change", "remove", "graph", "score"}
    if unknown:
        raise ValueError(f"Unknown keys {sorted(unknown)}")
    settings = answer.get("settings") or {}
    if not isinstance(settings, dict) or set(settings) - set(SETTINGS):
        raise ValueError(f"settings takes {list(SETTINGS)}")
    new = {**page, **settings}
    if answer.get("score"):
        if not isinstance(answer["score"], dict):
            raise ValueError("score is an object")
        new["score"] = {**page.get("score", score.default()), **answer["score"]}
    ids = None
    if answer.get("graph"):
        if answer.get("change") or answer.get("remove"):
            raise ValueError("Send either graph or change and remove")
        if len(page["blocks"]) > MAX_DESCRIBED:
            raise ValueError("This page is too large to rebuild, only settings and score can change")
        new["blocks"], ids = layout(answer["graph"])
        new.pop("pages", None)
    else:
        for change in answer.get("change") or []:
            if not isinstance(change, dict):
                raise ValueError("change is a list of objects with block and params")
            i = _index(page, change.get("block"))
            for name, value in (change.get("params") or {}).items():
                if name not in operators.catalogue()[new["blocks"][i]["type"]]["params"]:
                    raise ValueError(f"Block b{i} has no param {name!r}")
                new = pages.set_param(new, i, name, value)
            if "clip" in change:
                new = pages.set_clip(new, i, **change["clip"])
        # From the end, so the numbers stay valid. A block with inputs is bypassed to keep the wiring.
        inputs = document.connect(new["blocks"])
        for i in sorted({_index(page, n) for n in answer.get("remove") or []}, reverse=True):
            if inputs[i]:
                new = pages.update(new, i, bypass=True)
            else:
                new = pages.delete(new, {i})
    try:
        document.compile_document(new)
    except ValueError as exc:
        def name(match):
            i = int(match[1])
            return f"node {ids[i]!r}" if ids and i < len(ids) else f"block b{i}"

        raise ValueError(re.sub(r"Block (\d+)", name, str(exc))) from exc
    return new


def _call(url, payload=None, timeout=900):
    if not re.match(r"https?://", url):
        raise ValueError("The address starts with http://")
    request = Request(url, json.dumps(payload).encode() if payload else None,
                      {"Content-Type": "application/json"})
    try:
        # The server is local, no proxy in between.
        with build_opener(ProxyHandler({})).open(request, timeout=timeout) as response:
            return json.load(response)
    except HTTPError as exc:
        raise OSError(f"The server answered {exc.code}: {exc.read()[:300].decode(errors='replace')}") from exc
    except OSError as exc:
        raise OSError(f"No model server at {url.split('/api/')[0].split('/v1/')[0]} ({exc})") from exc


def models(kind, address):
    """Names of the models the server offers."""
    address = address.rstrip("/")
    try:
        if kind == "Ollama":
            return [m["name"] for m in _call(address + "/api/tags", timeout=10)["models"]]
        return [m["id"] for m in _call(address + "/v1/models", timeout=10)["data"]]
    except (KeyError, TypeError) as exc:
        raise OSError("This is not the chosen kind of model server") from exc


def chat(kind, address, model, messages):
    address = address.rstrip("/")
    payload = dict(model=model, messages=messages, stream=False)
    try:
        if kind == "Ollama":
            payload.update(format="json", options=dict(num_ctx=CONTEXT, temperature=.4))
            return _call(address + "/api/chat", payload)["message"]["content"]
        payload["temperature"] = .4
        return _call(address + "/v1/chat/completions", payload)["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise OSError("The server sent an answer of an unknown form") from exc


def ask(page, request, send, history=(), progress=lambda text: None):
    """Ask until the answer builds. send takes the messages and returns the model's text.

    Returns the new page and the reply of the model.
    """
    messages = [dict(role="system", content=GUIDE + catalogue_text()), *history,
                dict(role="user", content=f"Current demo:\n{describe(page)}\n\nRequest: {request}")]
    for attempt in range(1, ATTEMPTS + 1):
        text = send(messages)
        try:
            answer = parse(text)
            return apply(page, answer), str(answer.get("reply", "Done."))
        except (ValueError, TypeError, AttributeError, KeyError) as exc:
            error = str(exc)
            progress(f"Attempt {attempt} did not build: {error}")
            messages += [dict(role="assistant", content=text),
                         dict(role="user", content=f"That does not work: {error}\nSend the corrected JSON object.")]
    raise ValueError(f"The model gave no usable answer in {ATTEMPTS} attempts. Last problem: {error}")
