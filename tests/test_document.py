import random
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

import dreamer
from dreamer import document, operators, wz3grid

DEMO = Path("demos/welcome.dreamer")


class DocumentTests(unittest.TestCase):
    def test_demo(self):
        project = document.compile_document(document.load(DEMO))
        self.assertEqual([s["source"] for s in project["scenes"]], ["orbit", "tunnel", "aurora"])
        self.assertEqual(project["scenes"][2]["ops"], [dict(type="echo", amount=35)])

    def test_roundtrip(self):
        page = document.load(DEMO)
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp, "copy.dreamer")
            document.save(page, target)
            self.assertEqual(target.read_bytes(), DEMO.read_bytes())
            with self.assertRaises(FileExistsError):
                document.save(page, target)

    def test_catalogue(self):
        catalogue = operators.catalogue()
        self.assertEqual({k for k, v in catalogue.items() if v["category"] == "source"},
                         set(dreamer.EFFECTS))
        self.assertEqual({k for k, v in catalogue.items() if v["category"] == "effect"},
                         set(dreamer.OPERATORS))

    def test_errors(self):
        page = document.load(DEMO)
        first = page["blocks"][0]
        for change in [dict(type="cube"), dict(width=0), dict(params={"amount": 1}), dict(extra=1)]:
            with self.subTest(change), self.assertRaises(ValueError):
                document.compile_document(page | {"blocks": [first | change, *page["blocks"][1:]]})
        for change in [dict(format=2), dict(blocks=[]), dict(seconds=0)]:
            with self.subTest(change), self.assertRaises(ValueError):
                document.compile_document(page | change)
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp, "bad.dreamer")
            bad.write_text("{}")
            with self.assertRaises(ValueError):
                document.load(bad)
            with zipfile.ZipFile(bad, "w") as archive:
                archive.writestr("other", "")
            with self.assertRaises(ValueError):
                document.load(bad)

    def test_frame(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp, "still.png")
            document.main(["frame", str(DEMO), str(out), "--width", "64", "--height", "36"])
            self.assertEqual(out.read_bytes()[:4], b"\x89PNG")


@unittest.skipUnless(shutil.which("g++"), "Requires a C++20 compiler")
class WiringTests(unittest.TestCase):
    def test_matches_connector(self):
        rng = random.Random(3)
        with tempfile.TemporaryDirectory() as tmp:
            binary = Path(tmp, "grid.exe")
            subprocess.run(["g++", "-std=c++20", "modernization/wz3/connect.cpp", "-o", binary], check=True)
            for _ in range(100):
                blocks = [dict(x=rng.randrange(8), y=rng.randrange(4), width=rng.randrange(1, 5),
                               hidden=rng.random() < .1, bypass=rng.random() < .2)
                          for _ in range(rng.randrange(1, 24))]
                self.assertEqual(document.connect(blocks), wz3grid.connect(blocks, binary))
