import shutil
import unittest

import numpy as np

import dreamer
from dreamer import document, native, tracer

DEMO = "samples/orrery/orrery.dreamer"


def page(*blocks):
    return dict(format=1, seconds=2, bpm=120, seed=1, palette="ice", blocks=list(blocks))


def block(kind, x, y, width=1, **params):
    return dict(type=kind, x=x, y=y, width=width, params=params)


class SceneTests(unittest.TestCase):
    def test_demo(self):
        project = document.compile_document(document.load(DEMO))
        world = project["scenes"][0]["world"]
        self.assertEqual(sum(len(tracer.placements(o, 0)) for o in world["objects"]), 12)
        with self.assertRaises(ValueError):
            native.header(project)

    def test_keys(self):
        value = {"keys": [[1, [0, 0, 0]], [3, [2, 4, 6]]]}
        self.assertEqual(tracer.value_at(value, 0), [0, 0, 0])
        self.assertEqual(tracer.value_at(value, 2), [1, 2, 3])
        self.assertEqual(tracer.value_at(value, 9), [2, 4, 6])

    def test_errors(self):
        for blocks in [
                [block("sphere", 0, 0), block("timeline", 0, 1)],
                [block("camera", 0, 0), block("render", 0, 1), block("timeline", 0, 2)],
                [block("sphere", 0, 0, size=[0, 1, 1]), block("render", 0, 1), block("timeline", 0, 2)],
                [block("tunnel", 0, 0), block("material", 0, 1), block("timeline", 0, 2)],
                [block("sphere", 0, 0), block("repeat", 0, 1, count=500), block("repeat", 0, 2, count=500),
                 block("render", 0, 3), block("timeline", 0, 4)]]:
            with self.subTest(blocks), self.assertRaises(ValueError):
                document.compile_document(page(*blocks))


@unittest.skipUnless(shutil.which("g++"), "needs g++")
class TracerTests(unittest.TestCase):
    def test_every_shape(self):
        for shape in (s for s in tracer.SHAPES if s not in ("mesh", "light")):
            with self.subTest(shape):
                project = document.compile_document(page(
                    block(shape, 0, 0), block("material", 0, 1, color=[1, 0, 0]),
                    block("render", 0, 2, samples=8), block("timeline", 0, 3)))
                picture = np.frombuffer(dreamer.frame(project, 64, 64, 1), "uint8").reshape(64, 64, 3)
                red = (picture[..., 0].astype(int) - picture[..., 2]) > 30
                self.assertGreater(red.sum(), 20)
