import tempfile
import unittest
from pathlib import Path

import dreamer
from dreamer import document
from dreamer.produce import produce


class ProductionTests(unittest.TestCase):
    def test_delivery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            d = dreamer.plan("1 second orbit 120 BPM")
            report = produce(d, root, "orbit", ["mp4", "wav"], 160, 90, 12, 1)
            self.assertEqual(set(report["files"]), {"demo.mp4", "project.dreamer", "soundtrack.wav"})
            self.assertEqual(document.read_project(root/"orbit"/"project.dreamer")["scenes"], [dict(source="orbit", ops=[])])
            with self.assertRaises(FileExistsError):
                produce(d, root, "orbit", ["json"])

    def test_bad_jobs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("../escape", "/app", ".", ""):
                with self.assertRaises(ValueError):
                    produce(dreamer.plan("orbit"), root, name, ["json"])
            with self.assertRaises(ValueError):
                produce({}, root, "broken", ["json"])
            self.assertFalse(list(root.iterdir()))
