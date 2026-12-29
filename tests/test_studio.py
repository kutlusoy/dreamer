import importlib.util
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


@unittest.skipUnless(importlib.util.find_spec("PySide6"), "Install desktop-requirements.txt")
class DesktopTests(unittest.TestCase):
    def test_edit_save_reopen(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from dreamer import studio
        app = studio.QApplication.instance() or studio.QApplication([])
        with tempfile.TemporaryDirectory() as tmp, patch("socket.socket", side_effect=AssertionError):
            s = studio.Studio()
            s.show()
            app.processEvents()
            self.assertEqual(s.seek.value(), 2000)
            s.prompt.setText('2 seconds tunnel orbit sing "Dream"')
            s.compose()
            s.add_op()
            s.amount.setValue(32)
            self.assertEqual(s.ops[0]["amount"], 32)
            s.scene_action("Duplicate")
            s.undo()
            self.assertEqual(len(s.project["scenes"]), 2)
            s.events.item(0, 4).setText("63")
            self.assertEqual(s.project["score"]["events"][0]["note"], 63)
            s.events.setCurrentCell(0, 1)
            s.cast.setCurrentText("choir")
            s.revoice()
            self.assertEqual(s.events.rowCount(), 4)
            self.assertEqual(s.events.cellWidget(0, 6).currentText(), "bass")
            s.events.item(0, 5).setText("42")
            self.assertEqual(s.project["score"]["events"][0]["level"], 42)
            s.undo()
            self.assertEqual(s.project["score"]["events"][0]["level"], 50)
            s.style_preset.setCurrentText("baroque")
            s.apply_style()
            self.assertEqual(s.project["score"]["style"], "baroque")
            s.change_nuance(0, "piano")
            self.assertEqual(s.events.cellWidget(0, 7).currentText(), "piano")
            s.cast.setCurrentText("custom")
            for key, action in s.sections.items():
                action.setChecked(key in ("baritone", "alto"))
            s.add_event()
            self.assertEqual([e["voice"] for e in s.project["score"]["events"][-2:]], ["baritone", "alto"])
            editor = s.instrument_editor
            editor.family.setCurrentText("Strings")
            editor.instrument.setCurrentText("violin")
            editor.add()
            editor.insert()
            editor.notes.item(0, 2).setText("69")
            editor.fields["pan"].setValue(-25)
            track = s.project["score"]["tracks"][0]
            self.assertEqual((track["instrument"], track["notes"][0][2], track["pan"]), ("violin",69,-25))
            name = str(Path(tmp)/"edit.dreamer")
            with patch.object(studio.QFileDialog, "getSaveFileName", return_value=(name, "")):
                s.save()
            s.scene_action("Delete")
            with patch.object(studio.QFileDialog, "getOpenFileName", return_value=(name, "")):
                s.open_file()
            from dreamer import document
            self.assertEqual(s.project, document.read_project(name))
            self.assertTrue(s.close())
