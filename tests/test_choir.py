import unittest
from unittest.mock import patch

import numpy as np

import dreamer
from dreamer import choir, score


class ChoirTests(unittest.TestCase):
    def test_ranges(self):
        for name, members in choir.GROUPS.items():
            for n in range(36, 85):
                parts = score.parts(dict(note=n, mode="sing"), name)
                self.assertEqual(tuple(p["voice"] for p in parts), members)
                for part in parts:
                    r = choir.REGISTERS[part["voice"]]
                    self.assertTrue(r.low <= part["note"] <= r.high)

    def test_keywords(self):
        for style, preset in choir.STYLES.items():
            d = dreamer.plan(f'{style} crescendo full choir "Fly"')
            dreamer.validate(d)
            self.assertEqual(d["bpm"], preset.bpm)
            self.assertEqual(len(d["score"]["events"]), 8)
            self.assertEqual(d["score"]["events"][0]["nuance"], "crescendo")
        d = dreamer.plan('Klassik 98 BPM Sopran+Alt+Bariton "Dream"')
        self.assertEqual(d["bpm"], 98)
        self.assertEqual(d["score"]["style"], "classical")
        self.assertEqual([e["voice"] for e in d["score"]["events"]], ["soprano","alto","baritone"])

    def test_expression(self):
        d = dreamer.plan('1 second baroque alto "Dream"')
        music = d["score"]
        event = music["events"][0]
        wave = np.sin(np.arange(12000)*.05)
        with patch("dreamer.score.speech", return_value=wave):
            def render(nuance):
                event["nuance"] = nuance
                return score.vocals(d, music)
            self.assertGreater(np.linalg.norm(render("forte")), np.linalg.norm(render("piano")))
            self.assertFalse(render("staccato")[14000:].any())
            self.assertTrue(render("legato")[14000:].any())
            self.assertFalse(np.allclose(render("straight"), render("natural")))
        event["nuance"] = "invalid"
        with self.assertRaises(ValueError):
            dreamer.validate(d)
