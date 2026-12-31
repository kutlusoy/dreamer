import tempfile
import unittest
import zipfile
from pathlib import Path

import dreamer
from dreamer import effects
from dreamer import document, operators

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

    def test_from_project(self):
        project = dreamer.plan("3 seconds orbit tunnel 120 BPM")
        project["scenes"] = [dict(source="orbit", ops=[dict(type="mirror", amount=40)]),
                             dict(source="tunnel", ops=[]),
                             dict(source="aurora", ops=[dict(type="echo", amount=1), dict(type="invert", amount=2)])]
        self.assertEqual(document.compile_document(document.from_project(project)), project)

    def test_examples(self):
        for path in Path("examples").glob("*.dreamer"):
            with self.subTest(path.name):
                dreamer.validate(document.read_project(path))

    def test_catalogue(self):
        catalogue = operators.catalogue()
        self.assertEqual({k for k, v in catalogue.items() if v["category"] == "source"},
                         set(dreamer.EFFECTS))
        self.assertEqual({k for k, v in catalogue.items() if v["category"] == "effect"},
                         set(dreamer.OPERATORS) | set(effects.EFFECTS))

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

class WiringTests(unittest.TestCase):
    def test_overlap_and_bypass(self):
        def block(x, y, width=1, **flags):
            return dict(x=x, y=y, width=width, **flags)
        blocks = [block(0, 0), block(1, 0), block(0, 1, 2, bypass=True),
                  block(1, 2, bypass=True), block(1, 3), block(3, 1, bypass=True), block(3, 2)]
        self.assertEqual(document.connect(blocks), [[], [], [0, 1], [0], [0], [], []])

