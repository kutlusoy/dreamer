import json
import os
import unittest
from pathlib import Path

import numpy as np

from dreamer import score


class VocalEngineTests(unittest.TestCase):
    def test_engine_selection(self):
        music = score.default()
        score.validate(dict(music, vocal_engine="piper-world"))
        with self.assertRaises(ValueError):
            score.validate(dict(music, vocal_engine="invalid"))

    @unittest.skipUnless(all(os.getenv("DREAMER_PIPER_" + name)
                             for name in ("MALE", "FEMALE")), "Requires Piper models")
    def test_cpu_choir(self):
        project = json.loads((Path(__file__).resolve().parents[1] /
                              "examples/choir.json").read_text())
        music = dict(project["score"], vocal_engine="piper-world")
        samples = score.vocals(project, music)
        self.assertEqual(len(samples), score.RATE * project["seconds"])
        self.assertTrue(np.isfinite(samples).all())
        self.assertGreater(samples.std(), .001)
