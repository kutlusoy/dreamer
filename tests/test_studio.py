import importlib.util
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch


@unittest.skipUnless(importlib.util.find_spec("PySide6"), "Install desktop-requirements.txt")
class DesktopTests(unittest.TestCase):
    def setUp(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from dreamer import studio
        self.studio = studio
        self.app = studio.QApplication.instance() or studio.QApplication([])
        self.window = studio.Studio()
        self.window.show()
        self.app.processEvents()

    def tearDown(self):
        self.settle()
        self.window.saved = self.window.page
        self.assertTrue(self.window.close())

    def settle(self):
        # The first 3D picture compiles the tracer.
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            self.app.processEvents()
            self.window.tick()
            if self.window.drawing is None and not self.window.wanted:
                return
            time.sleep(.02)

    def click(self, x, y, **options):
        from PySide6.QtCore import QPoint, Qt
        from PySide6.QtTest import QTest
        w, h = self.window.grid.cell
        QTest.mouseClick(self.window.grid, options.pop("button", Qt.LeftButton),
                         pos=QPoint(x*w + w//2, y*h + h//2), **options)

    def key(self, key):
        from PySide6.QtTest import QTest
        QTest.keyClick(self.window.grid, key)

    def test_build_blocks_and_reopen(self):
        from PySide6.QtCore import Qt
        s = self.window
        s.new()
        self.assertEqual([b["type"] for b in s.page["blocks"]], ["tunnel", "timeline"])
        self.click(2, 2)
        self.assertEqual(s.grid.chosen, {1})
        self.key(Qt.Key_Down)
        self.assertEqual(s.page["blocks"][1]["y"], 3)
        self.click(2, 2)
        self.assertEqual(s.grid.cursor, (2, 2))
        s.grid.add("mirror")
        self.assertEqual(s.error, "")
        mirror = s.grid.chosen.copy()
        s.inspector.fields["amount"][0].setValue(30)
        self.assertEqual(s.page["blocks"][min(mirror)]["params"], dict(amount=30))
        self.key(Qt.Key_B)
        self.assertTrue(s.page["blocks"][min(mirror)]["bypass"])
        s.undo()
        self.assertNotIn("bypass", s.page["blocks"][min(mirror)])
        s.redo()
        self.assertTrue(s.page["blocks"][min(mirror)]["bypass"])
        self.key(Qt.Key_Delete)
        self.assertIn("inputs", s.error)
        s.undo()
        with tempfile.TemporaryDirectory() as tmp, patch("socket.socket", side_effect=AssertionError):
            name = str(Path(tmp)/"edit.dreamer")
            with patch.object(self.studio.QFileDialog, "getSaveFileName", return_value=(name, "")):
                s.save()
            saved = s.page
            s.new()
            s.load(name)
            self.assertEqual(s.page, saved)

    def test_3d_keys_and_camera(self):
        s = self.window
        s.load("samples/orrery/orrery.dreamer")
        kinds = {b["type"]: i for i, b in enumerate(s.page["blocks"])}
        s.grid.select({kinds["camera"]})
        table = s.inspector.fields["position:keys"]
        self.assertEqual(table.rowCount(), 2)
        s.seek.setValue(8000)
        s.inspector.add_key("position")
        self.assertEqual(len(s.page["blocks"][kinds["camera"]]["params"]["position"]["keys"]), 3)
        s.show_block(kinds["sphere"])
        self.settle()
        self.assertIsNotNone(s.image.camera)
        s.grid.cursor = (30, 0)
        s.grid.add("perlin")
        s.show_block(len(s.page["blocks"]) - 1)
        self.settle()
        self.assertIsNotNone(s.image.picture)
        s.show_block(None)
        self.settle()
        s.image.turn(yaw=.5)
        view = s.image.view
        s.apply_view()
        stored = s.page["blocks"][kinds["camera"]]["params"]
        self.assertEqual(stored["target"], view["target"])
        self.assertEqual(len(stored["position"]["keys"]), 3)

    def test_pages_store_and_load(self):
        from PySide6.QtCore import Qt
        s = self.window
        s.new()
        with patch.object(self.studio.QInputDialog, "getText", return_value=("art", True)):
            s.add_page()
        self.assertEqual((s.grid.current, s.page_list.count()), ("art", 2))
        s.grid.cursor = (2, 0)
        s.grid.add("aurora")
        source = min(s.grid.chosen)
        field = s.inspector.fields["name*"]
        field.setText("north")
        s.inspector.rename()
        s.page_list.setCurrentRow(0)
        s.grid.select({0})
        self.key(Qt.Key_Delete)
        s.grid.cursor = (2, 1)
        s.grid.add("load")
        s.inspector.fields["from"][0].textActivated.emit("north")
        self.assertEqual(s.error, "")
        self.key(Qt.Key_G)
        self.assertEqual((s.grid.current, s.grid.chosen), ("art", {source - 1}))
        self.key(Qt.Key_Backspace)
        self.assertEqual(s.grid.current, "main")

    def test_sound_edits_stay_on_the_page(self):
        s = self.window
        s.prompt.setText('2 seconds tunnel orbit sing "Dream"')
        s.compose()
        blocks = s.page["blocks"]
        s.events.item(0, 4).setText("63")
        self.assertEqual(s.page["score"]["events"][0]["note"], 63)
        s.events.setCurrentCell(0, 1)
        s.cast.setCurrentText("choir")
        s.revoice()
        self.assertEqual(s.events.rowCount(), 4)
        s.style_preset.setCurrentText("baroque")
        s.apply_style()
        self.assertEqual(s.page["score"]["style"], "baroque")
        editor = s.instrument_editor
        editor.family.setCurrentText("Strings")
        editor.instrument.setCurrentText("violin")
        editor.add()
        editor.insert()
        editor.notes.item(0, 2).setText("69")
        self.assertEqual(s.page["score"]["tracks"][0]["notes"][0][2], 69)
        self.assertEqual(s.page["blocks"], blocks)


if __name__ == "__main__":
    unittest.main()
