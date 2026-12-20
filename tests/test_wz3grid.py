import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from dreamer import produce
from dreamer import wz3grid


def block(x, y, width=1, **kwargs):
    return dict(x=x, y=y, width=width, **kwargs)


@unittest.skipUnless(shutil.which("g++"), "Requires a C++20 compiler")
class GridTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.binary = Path(cls.temp.name)/"grid.exe"
        subprocess.run(["g++", "-std=c++20", "modernization/wz3/connect.cpp",
                        "-o", cls.binary], check=True)

    def test_geometry(self):
        blocks = [block(1, 1, 3), block(4, 0), block(0, 0), block(2, 0, hidden=True),
                  block(3, 0), block(1, 0), block(1, 3)]
        edges = wz3grid.connect(blocks, self.binary)
        self.assertEqual(edges, [[5, 4], [], [], [], [], [], []])

    def test_bypass(self):
        blocks = [block(0, 0), block(1, 0), block(0, 1, 2, bypass=True),
                  block(1, 2, bypass=True), block(1, 3), block(3, 1, bypass=True), block(3, 2)]
        self.assertEqual(wz3grid.connect(blocks, self.binary), [[], [], [0, 1], [0], [0], [], []])

    def test_equal_x_after_bypass(self):
        blocks = [block(0, 1), block(2, 1), block(2, 0, 2),
                  block(3, 1, bypass=True), block(0, 2, 4)]
        self.assertEqual(wz3grid.connect(blocks, self.binary)[4], [0, 1, 2])

    def test_limit(self):
        with self.assertRaisesRegex(ValueError, "Input limit"):
            wz3grid.connect([block(i, 0) for i in range(257)]+[block(0, 1, 257)], self.binary)

    def test_delivery(self):
        page = json.loads(Path("examples/grid.json").read_text())
        result = wz3grid.compile_page(page, self.binary)
        self.assertEqual(result["scenes"], [
            dict(source="tunnel", ops=[dict(type="mirror", amount=100)]),
            dict(source="tunnel", ops=[dict(type="echo", amount=35)]),
            dict(source="orbit", ops=[])])
        with tempfile.TemporaryDirectory() as tmp, patch.object(
                wz3grid, "compile_page", return_value=result):
            produce.produce(page, Path(tmp), "demo", ["json"])
            self.assertEqual(json.loads(Path(tmp, "demo/grid.json").read_text()), page)
            self.assertEqual(json.loads(Path(tmp, "demo/project.json").read_text()), result)
        page["blocks"][0]["hidden"] = True
        page["blocks"][1]["hidden"] = True
        with self.assertRaises(ValueError):
            wz3grid.compile_page(page, self.binary)
