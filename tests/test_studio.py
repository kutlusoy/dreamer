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

    def test_clips_and_curves(self):
        from PySide6.QtCore import QPointF, Qt
        from PySide6.QtGui import QMouseEvent
        s = self.window
        s.new()
        s.pick_clip(0)
        source = min(s.grid.chosen)
        s.inspector.fields["clip:speed"].setValue(2)
        self.assertEqual(s.page["blocks"][source]["clip"], {"speed": 2.0})
        s.seek.setValue(1000)
        self.assertEqual(s.local_time(), 2)
        from dreamer import page as pages
        s.set_page(pages.add(s.page, "camera", 20, 0)[0])
        camera = len(s.page["blocks"]) - 1
        s.grid.select({camera})
        s.param_edit(pages.set_param(s.page, camera, "fov", {"keys": [[0, 40], [4, 60]]}), None)
        s.inspector.curve_wanted.emit("fov")
        self.assertIs(s.tabs.currentWidget(), s.curves)
        plot = s.curves.plot
        plot.resize(600, 300)
        plot.frame_all()

        def mouse(kind, point, button=Qt.LeftButton):
            return QMouseEvent(kind, point, point, button, button, Qt.NoModifier)

        start = plot.to_screen(0, 40)
        plot.mousePressEvent(mouse(QMouseEvent.MouseButtonPress, start))
        plot.mouseMoveEvent(mouse(QMouseEvent.MouseMove, plot.to_screen(0, 50)))
        plot.mouseReleaseEvent(None)
        self.assertAlmostEqual(s.page["blocks"][camera]["params"]["fov"]["keys"][0][1], 50, delta=.2)
        plot.mouseDoubleClickEvent(mouse(QMouseEvent.MouseButtonDblClick, plot.to_screen(2, 45)))
        self.assertEqual(len(s.page["blocks"][camera]["params"]["fov"]["keys"]), 3)
        s.curves.curve.textActivated.emit("smooth")
        self.assertEqual(s.page["blocks"][camera]["params"]["fov"]["curve"], "smooth")

    def test_text_block_parameters(self):
        from dreamer import page as pages
        s = self.window
        s.new()
        s.set_page(pages.add(s.page, "text", 20, 3)[0])
        block = len(s.page["blocks"]) - 1
        s.grid.select({block})
        fields = s.inspector.fields
        self.assertEqual((fields["@x"].value(), fields["x"][0].value()), (20, .5))
        fields["x"][0].setValue(.25)
        fields["string"][0].setText("HELLO")
        fields["string"][0].setModified(True)
        fields["string"][0].editingFinished.emit()
        changed = s.page["blocks"][block]
        self.assertEqual((changed["x"], changed["params"]), (20, {"x": .25, "string": "HELLO"}))

    def test_assistant_edits_the_page(self):
        import json
        import time
        s = self.window
        s.new()
        panel = s.assistant
        before = s.page
        panel.request.setPlainText("faster")
        panel.send()
        self.assertIn("Choose a model", panel.log.toPlainText())
        panel.model.setEditText("tiny:1")
        answer = json.dumps({"reply": "Now at 150 BPM.", "settings": {"bpm": 150}})
        with patch("dreamer.assistant.chat", return_value=answer):
            panel.send()
            deadline = time.monotonic() + 30
            while panel.running and time.monotonic() < deadline:
                self.app.processEvents()
                time.sleep(.02)
        self.assertEqual(s.page["bpm"], 150)
        self.assertIn("Now at 150 BPM.", panel.log.toPlainText())
        s.undo()
        self.assertEqual(s.page["bpm"], before["bpm"])

    def test_sound_edits_stay_on_the_page(self):
        import dreamer
        s = self.window
        s.replace(dreamer.plan('2 seconds tunnel orbit sing "Dream"'))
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
