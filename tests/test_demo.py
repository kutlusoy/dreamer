import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import dreamer as pf


class TestRender(unittest.TestCase):
    def test_prompt(self):
        english = pf.plan("Orbit then tunnel, 3 seconds, 128 BPM")
        self.assertEqual((english["seconds"], english["bpm"], english["scenes"]), (3, 128, ["orbit", "tunnel"]))
        d = pf.plan("Orbit dann Tunnel, 3 Sekunden, 128 BPM")
        self.assertEqual((d["seconds"], d["bpm"], d["scenes"]), (3,128,["orbit","tunnel"]))
        for bad in [dict(seconds=-1), dict(scenes=[]), dict(palette="unknown")]:
            with self.assertRaises(ValueError):
                pf.validate(d | bad)

    def test_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"test.mp4"
            pf.render(pf.plan("1 s"),out,320,180,24,2)
            result = subprocess.check_output(["ffprobe","-v","error","-show_streams",
                                              "-of","json",str(out)])
            video, audio = json.loads(result)["streams"]
            self.assertEqual((video["nb_frames"],audio["channels"]), ("24",2))
            self.assertEqual(float(audio["duration"]), 1.0)


class TestOperators(unittest.TestCase):
    def test_stack(self):
        project = pf.plan("1 second tunnel mirror echo")
        pf.validate(project)
        node = project["scenes"][0]
        self.assertEqual([op["type"] for op in node["ops"]], ["mirror", "echo"])
        first = pf.frame(project, 160, 90, .5)
        node["ops"].reverse()
        self.assertNotEqual(first, pf.frame(project, 160, 90, .5))
        node["ops"].clear()
        self.assertEqual(pf.frame(project, 160, 90, .5),
                         pf.frame(project | {"scenes": ["tunnel"]}, 160, 90, .5))

    def test_bad_ops(self):
        for ops in [[{"type": "invert", "amount": 101}], [None],
                    [{"type": "other", "amount": 1}],
                    [{"type": "mirror", "amount": 50}] * 13]:
            with self.assertRaises(ValueError):
                pf.validate(pf.plan("orbit") | {"scenes": [{"source": "orbit", "ops": ops}]})
