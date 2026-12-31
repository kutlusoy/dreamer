"""Polygon meshes for the path tracer, with operators after Werkkzeug3.

A mesh is a pair of vertices (n, 3) and faces (m, 4). Triangles repeat no index, they end in -1.
A recipe is {"type", "params", "inputs"} and builds in the unit space of the shape it came from.
Shapes start coarse, subdivide adds the detail that bending and displacing need.
"""
import json
import math
from functools import lru_cache

import numpy as np

from dreamer import textures

MAX_FACES = 120000
CREASE = math.cos(math.radians(40))
AXES = ["x", "y", "z"]
SIDES = ["all", "+x", "-x", "+y", "-y", "+z", "-z"]
PRIMITIVES = ("sphere", "box", "cylinder", "torus", "plane")


def _number(default, low, high, text):
    return dict(type="number", min=low, max=high, default=default, animatable=True, description=text)


def _whole(default, low, high, text):
    return dict(type="int", min=low, max=high, default=default, description=text)


def _choice(choices, default, text):
    return dict(type="choice", choices=choices, default=default, description=text)


OPERATORS = {
    "subdivide": ("Split every face into four and round the shape (Catmull-Clark).", dict(
        levels=_whole(1, 1, 4, "Each level makes four times as many faces."),
        smooth=_number(1, 0, 1, "0 keeps the shape, 1 rounds it."))),
    "extrude": ("Push faces out, again and again for towers and spikes.", dict(
        side=_choice(SIDES, "all", "Which way the chosen faces look."),
        angle=_number(45, 1, 180, "How far a face may turn away from that side."),
        every=_whole(1, 1, 1000, "Take every n-th of the chosen faces."),
        distance=_number(.25, -10, 10, "Length of one step."),
        scale=_number(.8, 0, 4, "Size of the new face."),
        steps=_whole(1, 1, 16, "How often to repeat on the new faces."),
        together=_whole(0, 0, 1, "1 moves neighbouring faces as one piece."))),
    "twist": ("Turn the shape around an axis, more the further along it.", dict(
        axis=_choice(AXES, "y", "Axis of the turn."),
        degrees=_number(90, -3600, 3600, "Turn from one end to the other."))),
    "bend": ("Curve the shape along an axis.", dict(
        axis=_choice(AXES, "y", "Axis that gets curved."),
        degrees=_number(90, -360, 360, "Angle of the arc."))),
    "taper": ("Widen or narrow one end.", dict(
        axis=_choice(AXES, "y", "Axis from the fixed end to the changed end."),
        factor=_number(.4, 0, 10, "Size of the far end."))),
    "displace": ("Move the surface in and out by noise, or by a texture coming in.", dict(
        amount=_number(.2, -10, 10, "Height of the bumps."),
        scale=_number(2, .01, 100, "Size of noise or texture, larger values repeat it more often."),
        seed=_whole(1, 0, 9999, "Another noise for every number."))),
}


def _grid(points, faces, at, across, down):
    """Add a parametric surface. It faces the side of d/du x d/dv."""
    first = len(points)
    for j in range(down + 1):
        points += [at(i/across, j/down) for i in range(across + 1)]
    for j in range(down):
        for i in range(across):
            a = first + j*(across + 1) + i
            faces.append([a, a + 1, a + across + 2, a + across + 1])


def _weld(points, faces):
    """Join equal points and drop the corners that collapse."""
    points = np.array(points, float)
    _, first, index = np.unique(np.round(points, 5), axis=0, return_index=True, return_inverse=True)
    result = []
    for face in faces:
        corners = list(dict.fromkeys(int(index.reshape(-1)[i]) for i in face))
        if len(corners) >= 3:
            result.append(corners + [-1]*(4 - len(corners)))
    return points[first], np.array(result, int)


def primitive(kind, params):
    points, faces = [], []
    turn = 2*math.pi

    def ring(radius, angle, height):
        return [radius*math.sin(angle), height, radius*math.cos(angle)]

    if kind == "box":
        for axis in range(3):
            for sign in (1, -1):
                u, v = (axis + 1) % 3, (axis + 2) % 3
                if sign < 0:
                    u, v = v, u

                def side(s, t, axis=axis, sign=sign, u=u, v=v):
                    p = [0.0]*3
                    p[axis], p[u], p[v] = sign, 2*s - 1, 2*t - 1
                    return p

                _grid(points, faces, side, 1, 1)
    elif kind == "sphere":
        _grid(points, faces, lambda u, v: ring(math.cos((v - .5)*math.pi), u*turn, math.sin((v - .5)*math.pi)), 16, 8)
    elif kind == "cylinder":
        _grid(points, faces, lambda u, v: ring(1, u*turn, 2*v - 1), 16, 1)
        _grid(points, faces, lambda u, v: ring(1 - v, u*turn, 1), 16, 1)
        _grid(points, faces, lambda u, v: ring(v, u*turn, -1), 16, 1)
    elif kind == "torus":
        tube = params.get("tube", .25)
        _grid(points, faces, lambda u, v: ring(1 + tube*math.cos(v*turn), u*turn, tube*math.sin(v*turn)), 24, 8)
    else:
        _grid(points, faces, lambda u, v: [2*u - 1, 0, 1 - 2*v], 4, 4)
    return _weld(points, faces)


def _count(faces):
    return np.where(faces[:, 3] < 0, 3, 4)


def _normals(points, faces):
    """Unit normals of all faces, by Newell's method."""
    corners = points[np.where(faces < 0, faces[:, :1], faces)]
    after = np.roll(corners, -1, axis=1)
    normal = np.cross(corners, after).sum(axis=1)
    return normal/np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-12)


def _vertex_normals(points, faces, normals):
    total = np.zeros_like(points)
    for k in range(4):
        used = faces[:, k] >= 0
        np.add.at(total, faces[used, k], normals[used])
    return total/np.maximum(np.linalg.norm(total, axis=1, keepdims=True), 1e-12)


def subdivide(points, faces, smooth):
    """One level of Catmull-Clark, blended with plain splitting."""
    count, n = _count(faces), len(points)
    face = np.repeat(np.arange(len(faces)), count)
    corner = np.concatenate([np.arange(c) for c in count])
    a = faces[face, corner]
    b = faces[face, (corner + 1) % count[face]]
    edges, edge = np.unique(np.sort(np.stack([a, b], 1), axis=1), axis=0, return_inverse=True)
    edge = edge.reshape(-1)
    centers = np.zeros((len(faces), 3))
    np.add.at(centers, face, points[a])
    centers /= count[:, None]
    middles = points[edges].mean(axis=1)
    used = np.bincount(edge, minlength=len(edges))
    beside = np.zeros_like(middles)
    np.add.at(beside, edge, centers[face])
    inner = used == 2
    rounded = middles.copy()
    rounded[inner] = (middles[inner] + beside[inner]/2)/2
    valence = np.bincount(edges.reshape(-1), minlength=n).astype(float)
    mids, around = np.zeros((n, 3)), np.zeros((n, 3))
    np.add.at(mids, edges.reshape(-1), np.repeat(middles, 2, axis=0))
    np.add.at(around, a, centers[face])
    faces_at = np.maximum(np.bincount(a, minlength=n), 1)
    k = np.maximum(valence, 3)[:, None]
    moved = (around/faces_at[:, None] + 2*mids/np.maximum(valence, 1)[:, None] + (k - 3)*points)/k
    # Open edges, as on a plane, follow their border.
    border = edges[used == 1]
    if len(border):
        total, degree = np.zeros((n, 3)), np.zeros(n)
        for own, other in ((0, 1), (1, 0)):
            np.add.at(total, border[:, own], points[border[:, other]])
            np.add.at(degree, border[:, own], 1)
        line = degree == 2
        moved[line] = (total[line] + 6*points[line])/8
        moved[(degree > 0) & ~line] = points[(degree > 0) & ~line]
    result = np.concatenate([points + (moved - points)*smooth, middles + (rounded - middles)*smooth,
                             centers])
    start = np.concatenate([[0], np.cumsum(count)[:-1]])
    previous = start[face] + (corner - 1) % count[face]
    quads = np.stack([a, n + edge, n + len(edges) + face, n + edge[previous]], 1)
    return result, quads


def extrude(points, faces, p):
    normals = _normals(points, faces)
    if p["side"] == "all":
        chosen = np.arange(len(faces))
    else:
        direction = np.zeros(3)
        direction[AXES.index(p["side"][1])] = 1 if p["side"][0] == "+" else -1
        chosen = np.nonzero(normals @ direction >= math.cos(math.radians(p["angle"])) - 1e-6)[0]
    chosen = chosen[::p["every"]]
    if len(chosen) == 0:
        return points, faces
    if len(faces) + 4*len(chosen)*p["steps"] > MAX_FACES:
        raise ValueError(f"extrude would make more than {MAX_FACES} faces")
    points = [list(v) for v in points]
    faces = [[int(i) for i in f if i >= 0] for f in faces]
    for _ in range(p["steps"]):
        array = np.array(points)
        padded = np.array([f + [-1]*(4 - len(f)) for f in faces])
        normals = _normals(array, padded)
        pieces = [chosen] if p["together"] else [[i] for i in chosen]
        for piece in pieces:
            corners = list(dict.fromkeys(v for i in piece for v in faces[i]))
            lean = {v: np.zeros(3) for v in corners}
            for i in piece:
                for v in faces[i]:
                    lean[v] += normals[i]
            center = array[corners].mean(axis=0)
            new = {}
            for v in corners:
                out = lean[v]/max(1e-12, np.linalg.norm(lean[v]))
                new[v] = len(points)
                points.append(list(center + (array[v] - center)*p["scale"] + out*p["distance"]))
            edges = {(f[k], f[(k + 1) % len(f)]) for f in (faces[i] for i in piece) for k in range(len(f))}
            for a, b in sorted(edges):
                if (b, a) not in edges:
                    faces.append([a, b, new[b], new[a]])
            for i in piece:
                faces[i] = [new[v] for v in faces[i]]
    return np.array(points), np.array([f + [-1]*(4 - len(f)) for f in faces])


def _along(points, axis):
    """Position of every point from 0 to 1 along the axis, and the length."""
    values = points[:, axis]
    length = max(1e-9, values.max() - values.min())
    return (values - values.min())/length, length


def deform(kind, points, p):
    axis = AXES.index(p["axis"])
    side, other = (axis + 1) % 3, (axis + 2) % 3
    share, length = _along(points, axis)
    result = points.copy()
    if kind == "twist":
        angle = np.radians(p["degrees"])*share
        c, s = np.cos(angle), np.sin(angle)
        result[:, other] = points[:, other]*c - points[:, side]*s
        result[:, side] = points[:, other]*s + points[:, side]*c
    elif kind == "taper":
        grow = 1 + (p["factor"] - 1)*share
        result[:, side] *= grow
        result[:, other] *= grow
    elif abs(p["degrees"]) > .01:
        radius = length/math.radians(p["degrees"])
        angle = share*length/radius
        reach = radius - points[:, other]
        result[:, other] = radius - reach*np.cos(angle)
        result[:, axis] = points[:, axis].min() + reach*np.sin(angle)
    return result


def _noise(points, seed):
    base = np.floor(points).astype(np.int64)
    part = points - base
    part = part*part*(3 - 2*part)
    total = np.zeros(len(points))
    for corner in range(8):
        step = np.array([corner & 1, corner >> 1 & 1, corner >> 2 & 1])
        x, y, z = (base + step).T.astype(np.uint64)
        n = x*np.uint64(374761393) + y*np.uint64(668265263) + z*np.uint64(1274126177) + np.uint64(seed*2654435761)
        n &= np.uint64(0xffffffff)
        n = ((n ^ (n >> np.uint64(13)))*np.uint64(1103515245)) & np.uint64(0xffffffff)
        value = (n ^ (n >> np.uint64(16))).astype(float)/2**32
        total += value*np.prod(np.where(step, part, 1 - part), axis=1)
    return total


def displace(points, faces, p, image):
    normals = _vertex_normals(points, faces, _normals(points, faces))
    where = points*p["scale"]
    if image is None:
        height = _noise(where, p["seed"])*2 - 1
    else:
        # Projected from the three axes and blended by the direction of the surface.
        grey = image.mean(axis=2)
        size = len(grey)
        weight = normals**4
        weight /= np.maximum(weight.sum(axis=1, keepdims=True), 1e-12)
        height = np.zeros(len(points))
        for axis, (u, v) in enumerate(((2, 1), (0, 2), (0, 1))):
            i = (np.floor((where[:, u]/2 + .5)*size).astype(int)) % size
            j = (np.floor((.5 - where[:, v]/2)*size).astype(int)) % size
            height += weight[:, axis]*grey[j, i]
    return points + normals*(height*p["amount"])[:, None]


def _apply(kind, mesh, params, image):
    points, faces = mesh
    if kind == "subdivide":
        for _ in range(params["levels"]):
            if _count(faces).sum() > MAX_FACES:
                raise ValueError(f"subdivide would make more than {MAX_FACES} faces")
            points, faces = subdivide(points, faces, params["smooth"])
    elif kind == "extrude":
        points, faces = extrude(points, faces, params)
    elif kind == "displace":
        points = displace(points, faces, params, image)
    else:
        points = deform(kind, points, params)
    return points, faces


@lru_cache(maxsize=64)
def _built(text):
    node = json.loads(text)
    if node["type"] in PRIMITIVES:
        return primitive(node["type"], node["params"])
    image = textures.evaluate(node["map"]) if "map" in node else None
    source = _built(json.dumps(node["inputs"][0], sort_keys=True))
    return _apply(node["type"], source, node["params"], image)


def build(recipe):
    """Vertices and faces of a recipe whose parameters are plain values."""
    return _built(json.dumps(recipe, sort_keys=True))


@lru_cache(maxsize=32)
def _triangles(text):
    points, faces = _built(text)
    normals = _normals(points, faces)
    smooth = _vertex_normals(points, faces, normals)
    quad = faces[:, 3] >= 0
    corners = np.concatenate([faces[:, [0, 1, 2]], faces[quad][:, [0, 2, 3]]])
    flat = np.concatenate([normals, normals[quad]])[:, None, :].repeat(3, axis=1)
    soft = smooth[corners]
    # Sharp edges keep their own face normal.
    shading = np.where((soft*flat).sum(axis=2, keepdims=True) > CREASE, soft, flat)
    return np.concatenate([points[corners].reshape(-1, 9), shading.reshape(-1, 9)], 1).astype("<f4")


def triangles(recipe):
    """One row per triangle: three corners and their three normals."""
    return _triangles(json.dumps(recipe, sort_keys=True))
