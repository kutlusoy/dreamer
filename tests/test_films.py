import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np

import dreamer
from dreamer import films, native
from dreamer.produce import produce


class FilmProjectTests(unittest.TestCase):
    def test_prompt(self):
        self.assertEqual(dreamer.plan("chase then duel")["scenes"], ["chase", "duel"])
        self.assertEqual(dreamer.plan("neon")["scenes"], ["tunnel", "aurora", "orbit"])

    def test_no_native_player(self):
        d = dreamer.plan("1 s duel")
        with self.assertRaises(ValueError):
            native.header(d)
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                produce(d, Path(tmp), "duel", ["linux"])
            self.assertFalse(list(Path(tmp).iterdir()))
            self.assertEqual(set(produce(d, Path(tmp), "plan", ["json"])["files"]), {"project.json"})

    def test_fit(self):
        image = np.full((45, 80, 3), 7, "uint8")
        self.assertTrue((films.fit(image, 64, 64) == 7).all())


@unittest.skipUnless(shutil.which("g++"), "needs g++")
class FilmRenderTests(unittest.TestCase):
    def test_frames(self):
        for name in films.FILMS:
            with self.subTest(name):
                d = dreamer.plan("4 s " + name)
                picture = np.frombuffer(dreamer.frame(d, 160, 90, 2), "uint8")
                self.assertEqual(picture.size, 160*90*3)
                self.assertGreater(picture.std(), 5)
