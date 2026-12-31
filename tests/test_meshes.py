import unittest

import numpy as np

import dreamer
from dreamer import document, meshes, page as pages, tracer


def recipe(shape, *operators):
    node = dict(type=shape, params={}, inputs=[])
    for kind, params in operators:
        specs = meshes.OPERATORS[kind][1]
        values = {name: spec["default"] for name, spec in specs.items()}
        node = dict(type=kind, params={**values, **params}, inputs=[node])
    return node


def volume(node):
    rows = meshes.triangles(node).astype(float)
    a, b, c = rows[:, 0:3], rows[:, 3:6], rows[:, 6:9]
    return (a*np.cross(b, c)).sum()/6


def open_edges(node):
    edges = set()
    for face in meshes.build(node)[1]:
        corners = [int(i) for i in face if i >= 0]
        edges |= set(zip(corners, corners[1:] + corners[:1]))
    return sum((b, a) not in edges for a, b in edges)


class MeshTests(unittest.TestCase):
    def test_shapes_are_closed_and_face_outwards(self):
        for shape in ("box", "sphere", "cylinder", "torus"):
            self.assertEqual(open_edges(recipe(shape)), 0, shape)
            self.assertGreater(volume(recipe(shape)), 0, shape)
        self.assertEqual(len(meshes.build(recipe("box"))[1]), 6)
        self.assertGreater(open_edges(recipe("plane")), 0)

    def test_operators(self):
        for kind in meshes.OPERATORS:
            node = recipe("box", ("subdivide", {}), (kind, {}))
            self.assertEqual(open_edges(node), 0, kind)
            self.assertGreater(volume(node), 0, kind)
        self.assertEqual(len(meshes.build(recipe("box", ("subdivide", dict(levels=2))))[1]), 96)
        towers = recipe("box", ("extrude", dict(distance=1, scale=1)))
        self.assertAlmostEqual(volume(towers), 8 + 6*4, places=4)
        one = recipe("box", ("extrude", dict(side="+y", distance=1, scale=1, together=1)))
        self.assertAlmostEqual(volume(one), 12, places=4)
        points = meshes.build(recipe("box", ("taper", dict(factor=0))))[0]
        self.assertEqual(np.abs(points[points[:, 1] > .9][:, [0, 2]]).max(), 0)

    def test_blocks_keep_placement_and_render(self):
        page = pages.delete(pages.new_page(), {0, 1})
        page, box = pages.add(page, "box", 0, 0)
        page = pages.set_param(page, box, "position", [0, 1, 0])
        for kind, y in (("subdivide", 1), ("twist", 2), ("render", 3), ("timeline", 4)):
            page, i = pages.add(page, kind, 0, y)
            if kind == "twist":
                page = pages.set_param(page, i, "degrees", {"keys": [[0, 0], [2, 180]]})
        project = document.compile_document(page)
        shape = project["scenes"][0]["world"]["objects"][0]
        self.assertEqual((shape["shape"], shape["params"]), ("mesh", {"position": [0, 1, 0]}))
        self.assertNotEqual(tracer.resolve_mesh(shape["mesh"], 0), tracer.resolve_mesh(shape["mesh"], 1))
        picture = np.frombuffer(dreamer.frame(project, 32, 18, 1.0), "uint8")
        self.assertGreater(picture.std(), 1)
        page, extra = pages.add(page, "limb", 8, 0)
        page, _ = pages.add(page, "bend", 8, 1)
        with self.assertRaisesRegex(ValueError, "limbs have no mesh"):
            document.evaluate(page["blocks"])


if __name__ == "__main__":
    unittest.main()
