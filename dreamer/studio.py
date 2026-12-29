"""Dreamer Studio desktop editor. No web server or embedded browser."""
import copy
import json
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QSaveFile, QIODevice
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QApplication, QComboBox, QMenu, QFileDialog, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QMainWindow, QMessageBox, QPushButton, QSlider, QTabWidget,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

import dreamer
from dreamer import document
from dreamer import native
from dreamer import score, choir
from dreamer.instrument_editor import InstrumentEditor


def row(layout):
    box = QHBoxLayout()
    layout.addLayout(box)
    return box


def button(layout, text, action):
    widget = QPushButton(text)
    widget.clicked.connect(lambda: action())
    layout.addWidget(widget)
    return widget


def choice(layout, items):
    widget = QComboBox()
    widget.addItems(list(items))
    layout.addWidget(widget)
    return widget


def normalized(project):
    dreamer.validate(project)
    result = copy.deepcopy(project)
    result.setdefault("score", score.default())
    result["scenes"] = [dreamer.stack(s) for s in result["scenes"]]
    return result


class Studio(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Dreamer Studio")
        self.resize(1120, 780)
        self.pool = ThreadPoolExecutor(1)
        self.temp = tempfile.TemporaryDirectory()
        self.job = self.audio = None
        self.history = []
        self.ready = False
        self.index = self.op_index = 0
        self.project = normalized(dreamer.plan("12 seconds neon tunnel aurora orbit echo 120 BPM"))
        self.saved = self.project
        self.path = None
        central = QWidget()
        self.setCentralWidget(central)
        page = QVBoxLayout(central)
        page.setContentsMargins(18, 14, 18, 14)
        top = row(page)
        brand = QLabel("◩  Dreamer")
        brand.setObjectName("brand")
        top.addWidget(brand)
        top.addStretch()
        for name, action in [("Undo", self.undo), ("Open", self.open_file),
                             ("Save", self.save), ("WAV", lambda: self.export("wav")),
                             ("MP4", lambda: self.export("mp4"))]:
            button(top, name, action)
        self.target = choice(top, ["This OS", "Windows x64"])
        button(top, "Build executable", lambda: self.export("native"))
        bar = row(page)
        self.prompt = QLineEdit("12 seconds neon tunnel aurora orbit echo 120 BPM")
        bar.addWidget(self.prompt, 1)
        self.engine = choice(bar, ["Keywords", "Ollama"])
        self.model = QLineEdit()
        self.model.setPlaceholderText("Local model name")
        self.model.hide()
        self.engine.currentIndexChanged.connect(lambda i: self.model.setVisible(bool(i)))
        bar.addWidget(self.model)
        button(bar, "Compose", self.compose).setObjectName("accent")
        self.prompt.returnPressed.connect(self.compose)
        workspace = row(page)
        monitor = QVBoxLayout()
        workspace.addLayout(monitor, 3)
        self.image = QLabel()
        self.image.setAlignment(Qt.AlignCenter)
        self.image.setMinimumSize(480, 270)
        self.image.setStyleSheet("background:#060611")
        monitor.addWidget(self.image, 1)
        transport = row(monitor)
        self.play_button = button(transport, "Play", self.play)
        self.seek = QSlider(Qt.Horizontal)
        self.seek.valueChanged.connect(self.scrub)
        transport.addWidget(self.seek, 1)
        self.clock = QLabel()
        transport.addWidget(self.clock)
        panel = QVBoxLayout()
        workspace.addLayout(panel, 2)
        source = row(panel)
        source.addWidget(QLabel("Source"))
        self.source = choice(source, dreamer.EFFECTS)
        self.source.activated.connect(lambda _: self.update_source())
        self.effect = choice(source, dreamer.OPERATORS)
        button(source, "+ Operator", self.add_op)
        self.stack = QListWidget()
        self.stack.currentRowChanged.connect(self.pick_op)
        panel.addWidget(self.stack)
        tools = row(panel)
        button(tools, "↑", lambda: self.move_op(-1))
        button(tools, "↓", lambda: self.move_op(1))
        button(tools, "Remove", lambda: self.move_op(0))
        self.amount = QSlider(Qt.Horizontal)
        self.amount.setRange(0, 100)
        self.amount.valueChanged.connect(self.adjust)
        tools.addWidget(self.amount)
        settings = row(page)
        self.fields = {}
        for key in ("seconds", "bpm", "seed"):
            settings.addWidget(QLabel(key.upper()))
            entry = QLineEdit()
            self.fields[key] = entry
            settings.addWidget(entry)
            entry.editingFinished.connect(self.settings_changed)
        settings.addWidget(QLabel("PALETTE"))
        self.palette = choice(settings, dreamer.COLORS)
        self.palette.activated.connect(lambda _: self.settings_changed())
        self.timeline = QHBoxLayout()
        page.addLayout(self.timeline)
        controls = row(page)
        controls.addWidget(QLabel("TIMELINE"))
        for label in ["+ Scene", "Duplicate", "← Move", "Move →", "Delete"]:
            button(controls, label, lambda name=label: self.scene_action(name))
        controls.addStretch()
        self.tabs = QTabWidget()
        page.addWidget(self.tabs)
        mix = QWidget()
        mixer = QVBoxLayout(mix)
        arrangement = row(mixer)
        arrangement.addWidget(QLabel("Musical style"))
        self.style_preset = choice(arrangement, choir.STYLES)
        button(arrangement, "Apply arrangement", self.apply_style)
        arrangement.addWidget(QLabel("Replaces backing patterns and mix • keeps tempo and vocals"))
        arrangement.addStretch()
        levels = row(mixer)
        self.music = {}
        for key in [*score.LEVELS, "chords", "melody"]:
            line = levels if key in score.LEVELS else row(mixer)
            line.addWidget(QLabel(key.title() + (" %" if key in score.LEVELS else " offsets")))
            entry = QLineEdit()
            self.music[key] = entry
            line.addWidget(entry)
            entry.editingFinished.connect(self.music_changed)
        self.tabs.addTab(mix, "Mixer & notes")
        self.instrument_editor = InstrumentEditor(self)
        self.tabs.addTab(self.instrument_editor, "Instruments")
        voice = QWidget()
        vocals = QVBoxLayout(voice)
        engine = row(vocals)
        engine.addWidget(QLabel("Vocal engine"))
        self.vocal_engine = choice(engine, ("classic", "piper-world"))
        self.vocal_engine.textActivated.connect(self.change_engine)
        engine.addStretch()
        self.events = QTableWidget(0, 8)
        self.events.setHorizontalHeaderLabels(["Mode (say/sing)", "English text", "Beat", "Length", "MIDI", "Level %", "Voice", "Nuance"])
        self.events.setColumnWidth(0, 120)
        self.events.setColumnWidth(6, 148)
        self.events.setColumnWidth(7, 142)
        self.events.setColumnWidth(1, 180)
        self.events.itemChanged.connect(lambda item: self.event_changed(item.row(), item.column()))
        vocals.addWidget(self.events)
        actions = row(vocals)
        self.cast = choice(actions, [*score.VOICES, *score.ENSEMBLES, "choir", *choir.GROUPS, "custom"])
        sections = QPushButton("Sections")
        actions.addWidget(sections)
        menu = QMenu(sections)
        self.sections = {}
        for name, profile in choir.REGISTERS.items():
            action = menu.addAction(f"{name.title()}  ·  MIDI {profile.low}–{profile.high}")
            action.setCheckable(True)
            action.setChecked(name in choir.GROUPS["satb"])
            action.triggered.connect(lambda _: self.cast.setCurrentText("custom"))
            self.sections[name] = action
        sections.setMenu(menu)
        button(actions, "+ Voice at playhead", self.add_event)
        button(actions, "Revoice selected", self.revoice)
        button(actions, "Seek to event", self.seek_event)
        button(actions, "Remove event", self.delete_event)
        actions.addStretch()
        self.tabs.addTab(voice, "Vocal sequencer")
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(33)
        self.ready = True
        self.refresh()
        self.select(0)
        self.statusBar().showMessage("Local project • Ready")

    def refresh(self):
        self.ready = False
        d = self.project
        self.setWindowTitle(f"Dreamer Studio   /   {self.path.name if self.path else 'Untitled'}"
                            + (" *" if d != self.saved else ""))
        self.seek.setMaximum(d["seconds"]*1000-1)
        for key, entry in self.fields.items():
            entry.setText(str(d[key]))
        self.palette.setCurrentText(d["palette"])
        while self.timeline.count():
            old = self.timeline.takeAt(0).widget()
            old.hide()
            old.deleteLater()
        # Keep a bounded strip even for 64-scene projects.
        start = max(0, min(self.index-3, len(d["scenes"])-7))
        for i, scene in enumerate(d["scenes"][start:start+7], start):
            btn = button(self.timeline, f'{i+1}   {scene["source"]}', lambda n=i: self.select(n))
            if i == self.index:
                btn.setObjectName("accent")
        self.source.setCurrentText(d["scenes"][self.index]["source"])
        selected = self.op_index
        self.stack.clear()
        for op in self.ops:
            self.stack.addItem(f'{op["type"].title()}     {op["amount"]}%')
        self.stack.setCurrentRow(min(selected, len(self.ops)-1) if selected >= 0 else 0)
        self.pick_op(self.stack.currentRow())
        music = d["score"]
        for key, entry in self.music.items():
            entry.setText(str(music["levels"][key]) if key in score.LEVELS else
                          ", ".join(map(str, music[key])))
        self.instrument_editor.refresh()
        self.vocal_engine.setCurrentText(music.get("vocal_engine", "classic"))
        self.style_preset.setCurrentText(music.get("style", "original"))
        self.events.setRowCount(len(music["events"]))
        for i, event in enumerate(music["events"]):
            for j, key in enumerate(("mode", "text", "beat", "beats", "note")):
                self.events.setItem(i, j, QTableWidgetItem(str(event[key])))
            self.events.setItem(i, 5, QTableWidgetItem(str(event.get("level", 100))))
            voice = QComboBox()
            voice.addItems(list(score.VOICES))
            voice.setCurrentText(event.get("voice", "female"))
            voice.activated.connect(lambda _, n=i, box=voice: self.change_voice(n, box.currentText()))
            self.events.setCellWidget(i, 6, voice)
            nuance = QComboBox()
            nuance.addItems(list(choir.NUANCES))
            nuance.setCurrentText(event.get("nuance", "natural"))
            nuance.activated.connect(lambda _, n=i, box=nuance: self.change_nuance(n, box.currentText()))
            self.events.setCellWidget(i, 7, nuance)
        self.ready = True
        self.preview()

    def commit(self, project, index=None):
        try:
            new = normalized(project)
        except ValueError as exc:
            self.refresh()
            self.statusBar().showMessage(str(exc))
            return False
        if new == self.project and index is None:
            return True
        self.stop()
        self.history.append((self.project, self.index))
        self.history = self.history[-60:]
        self.project = new
        if index is not None:
            self.index = index
        self.refresh()
        if index is not None:
            self.select(index)
        return True

    def undo(self):
        if self.history:
            self.stop()
            self.project, self.index = self.history.pop()
            self.refresh()
            self.select(self.index)

    def settings_changed(self):
        if not self.ready:
            return
        try:
            self.commit(self.project | {k: int(v.text()) for k, v in self.fields.items()}
                        | {"palette": self.palette.currentText()})
        except ValueError:
            self.refresh()
            self.statusBar().showMessage("Enter whole numbers")

    def music_changed(self):
        if not self.ready:
            return
        d = copy.deepcopy(self.project)
        try:
            for k, field in self.music.items():
                if k in score.LEVELS:
                    d["score"]["levels"][k] = int(field.text())
                else:
                    d["score"][k] = [int(x) for x in field.text().split(",")]
            self.commit(d)
        except ValueError:
            self.refresh()
            self.statusBar().showMessage("Use comma-separated whole numbers for offsets")

    def event_changed(self, i, j):
        if not self.ready:
            return
        d = copy.deepcopy(self.project)
        key = ("mode", "text", "beat", "beats", "note", "level")[j]
        try:
            value = (str, str, float, float, int, int)[j](self.events.item(i, j).text())
            d["score"]["events"][i][key] = value
            self.commit(d)
        except ValueError:
            self.refresh()
            self.statusBar().showMessage("Invalid vocal value")

    def change_engine(self, name):
        d = copy.deepcopy(self.project)
        d["score"]["vocal_engine"] = name
        self.commit(d)

    def apply_style(self):
        d = copy.deepcopy(self.project)
        choir.arrange(d["score"], self.style_preset.currentText())
        self.commit(d)

    def change_nuance(self, i, name):
        d = copy.deepcopy(self.project)
        d["score"]["events"][i]["nuance"] = name
        self.commit(d)

    def selected_parts(self, event):
        group = self.cast.currentText()
        if group == "custom":
            group = [k for k, action in self.sections.items() if action.isChecked()]
            if not group:
                self.statusBar().showMessage("Select at least one section")
                return []
        return score.parts(event, group)

    def change_voice(self, i, name):
        d = copy.deepcopy(self.project)
        event = d["score"]["events"][i]
        event["voice"] = name
        if name in choir.REGISTERS:
            event["note"] = choir.fit(event["note"], name)
        self.commit(d)

    def revoice(self):
        i = self.events.currentRow()
        if i >= 0:
            d = copy.deepcopy(self.project)
            events = d["score"]["events"]
            replacement = self.selected_parts(events[i])
            if not replacement:
                return
            events[i:i+1] = replacement
            self.commit(d)

    def add_event(self):
        d = copy.deepcopy(self.project)
        event = dict(mode="sing", text="Dream", note=60,
                     beat=self.seek.value()*d["bpm"]//60000, beats=1)
        d["score"]["events"].extend(self.selected_parts(event))
        self.commit(d)
        self.events.scrollToBottom()

    def delete_event(self):
        if self.events.currentRow() >= 0:
            d = copy.deepcopy(self.project)
            d["score"]["events"].pop(self.events.currentRow())
            self.commit(d)

    def seek_event(self):
        if self.events.currentRow() >= 0:
            e = self.project["score"]["events"][self.events.currentRow()]
            self.seek.setValue(round(e["beat"]*60000/self.project["bpm"]))

    def select(self, i):
        self.stop()
        self.index = i
        self.seek.setValue(int((i+.5)*self.project["seconds"]*1000/len(self.project["scenes"])))
        self.refresh()

    def scene_action(self, action):
        d = copy.deepcopy(self.project)
        scenes, i = d["scenes"], self.index
        if action == "Delete":
            if len(scenes) == 1:
                return
            scenes.pop(i)
            i = min(i, len(scenes)-1)
        elif action in ("Duplicate", "+ Scene"):
            scenes.insert(i+1, copy.deepcopy(scenes[i]) if action == "Duplicate"
                          else dict(source="orbit", ops=[]))
            i += 1
        else:
            dest = i + (1 if action == "Move →" else -1)
            if not 0 <= dest < len(scenes):
                return
            scenes.insert(dest, scenes.pop(i))
            i = dest
        self.commit(d, i)

    @property
    def ops(self):
        return self.project["scenes"][self.index]["ops"]

    def update_source(self):
        d = copy.deepcopy(self.project)
        d["scenes"][self.index]["source"] = self.source.currentText()
        d["scenes"][self.index].pop("world", None)
        self.commit(d)

    def pick_op(self, i):
        self.op_index = i
        self.amount.setEnabled(i >= 0)
        if i >= 0:
            self.amount.blockSignals(True)
            self.amount.setValue(self.ops[i]["amount"])
            self.amount.blockSignals(False)

    def add_op(self):
        kind = self.effect.currentText()
        d = copy.deepcopy(self.project)
        self.op_index = len(self.ops)
        d["scenes"][self.index]["ops"].append(dict(type=kind, amount=dreamer.OPERATORS[kind]))
        self.commit(d)

    def move_op(self, step):
        i = self.op_index
        if i < 0 or not 0 <= i+step < len(self.ops):
            return
        d = copy.deepcopy(self.project)
        ops = d["scenes"][self.index]["ops"]
        item = ops.pop(i)
        if step:
            ops.insert(i+step, item)
        self.op_index = i+step
        self.commit(d)

    def adjust(self, value):
        if self.ready and self.op_index >= 0:
            d = copy.deepcopy(self.project)
            d["scenes"][self.index]["ops"][self.op_index]["amount"] = value
            self.commit(d)

    def preview(self):
        t = self.seek.value()/1000
        rgb = dreamer.frame(self.project, 480, 270, t)
        image = QImage(rgb, 480, 270, 1440, QImage.Format_RGB888)
        self.image.setPixmap(QPixmap.fromImage(image))
        self.clock.setText(f'{t:.2f} / {self.project["seconds"]} s')

    def scrub(self, ms):
        if self.ready:
            self.stop()
            self.position(ms)

    def position(self, ms):
        index = ms*len(self.project["scenes"])//(1000*self.project["seconds"])
        if self.index != index:
            self.index = index
            self.refresh()
        else:
            self.preview()

    def stop(self):
        if self.audio:
            if self.audio.poll() is None:
                self.audio.terminate()
                self.audio.wait()
            self.audio = None
            self.play_button.setText("Play")

    def play(self):
        if self.audio:
            self.stop()
            return
        path = Path(self.temp.name)/"preview.wav"
        project = self.project
        def start(_):
            if self.project is not project:
                return
            self.offset = self.seek.value()
            self.audio = subprocess.Popen(["ffplay", "-v", "error", "-nodisp", "-autoexit",
                                           "-ss", str(self.offset/1000), str(path)])
            self.begin = time.monotonic()
            self.play_button.setText("Pause")
        self.work("Synthesizing", lambda: dreamer.soundtrack(project, path), start)

    def work(self, label, task, done):
        if self.job:
            self.statusBar().showMessage("Wait for the current task to finish")
            return
        self.statusBar().showMessage(label + "…")
        self.job = self.pool.submit(task), done

    def tick(self):
        if self.job and self.job[0].done():
            future, done = self.job
            self.job = None
            try:
                result = future.result()
                self.statusBar().showMessage("Ready")
                done(result)
            except Exception as exc:
                QMessageBox.warning(self, "Dreamer", str(exc))
        if self.audio:
            ms = self.offset + int((time.monotonic()-self.begin)*1000)
            if ms > self.seek.maximum() or self.audio.poll() is not None:
                self.stop()
                self.seek.setValue(0)
                return
            self.seek.blockSignals(True)
            self.seek.setValue(ms)
            self.seek.blockSignals(False)
            self.position(ms)

    def compose(self):
        prompt, model = self.prompt.text(), self.model.text()
        if self.engine.currentIndex():
            self.work("Composing", lambda: score.generate(prompt, model), self.replace)
        else:
            self.replace(dreamer.plan(prompt))

    def replace(self, d):
        if self.commit(d, 0):
            self.path = None
            self.refresh()

    def open_file(self):
        name, _ = QFileDialog.getOpenFileName(self, "Open project", "", "Projects (*.dreamer *.json)")
        if name:
            try:
                project = document.read_project(name)
                if any(dreamer.stack(x)["source"] == "trace" for x in project["scenes"]):
                    raise ValueError("Studio cannot edit 3D blocks yet. Use python -m dreamer.document unpack.")
                if self.commit(project, 0):
                    self.path, self.saved = Path(name), self.project
                    self.prompt.clear()
                    self.refresh()
            except (OSError, ValueError) as exc:
                QMessageBox.warning(self, "Open project", str(exc))

    def save(self):
        name, _ = QFileDialog.getSaveFileName(self, "Save project", str(self.path or "project.dreamer"),
                                              "Dreamer (*.dreamer);;JSON (*.json)")
        if not name:
            return
        file = QSaveFile(name)
        if name.endswith(".json"):
            data = json.dumps(self.project, indent=2).encode()
        else:
            data = document.to_bytes(document.from_project(self.project))
        if not file.open(QIODevice.WriteOnly) or file.write(data) != len(data) or not file.commit():
            QMessageBox.warning(self, "Save failed", file.errorString())
            return
        self.path, self.saved = Path(name), self.project
        self.refresh()

    def export(self, kind):
        target = "windows" if self.target.currentIndex() else "host"
        ext = (".exe" if target == "windows" or sys.platform == "win32" else "") if kind == "native" else "."+kind
        name, _ = QFileDialog.getSaveFileName(self, "Export to a new file", "dreamer"+ext)
        if not name:
            return
        path = Path(name)
        if path.exists():
            QMessageBox.warning(self, "Export", "Choose a new file name")
            return
        d = self.project
        def run():
            if kind == "native":
                native.build(d, path, target)
            elif kind == "wav":
                dreamer.soundtrack(d, path)
            else:
                dreamer.render(d, path)
        self.work("Exporting", run, lambda _: self.statusBar().showMessage(f"Saved {path}"))

    def closeEvent(self, event):
        if self.job:
            event.ignore()
            self.statusBar().showMessage("Wait for the current task to finish before closing")
            return
        if self.project != self.saved and QMessageBox.question(
                self, "Unsaved edits", "Close and discard unsaved changes?",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            event.ignore()
            return
        self.stop()
        self.pool.shutdown()
        self.temp.cleanup()
        event.accept()


STYLE = """
QWidget {background:#15171e;color:#e3e5ef;font-size:13px}
QLabel#brand {color:#bffc81;font-size:24px;font-weight:bold}
QPushButton, QComboBox, QTabBar::tab {background:#292c38;border:1px solid #404452;
 padding:7px 10px;border-radius:4px}
QPushButton:hover, QTabBar::tab:selected {border-color:#bffc81}
QPushButton#accent {background:#c2f887;color:#13200a;font-weight:bold}
QLineEdit, QListWidget, QTableWidget {background:#101219;border:1px solid #343946;
 padding:6px;selection-background-color:#514681}
QListWidget::item {padding:8px;background:#282840;margin:2px}
QListWidget::item:selected {background:#514681}
QHeaderView::section {background:#292c38;padding:5px}
QSlider::groove:horizontal {height:4px;background:#434858}
QSlider::handle:horizontal {background:#c2f887;width:14px;margin:-5px 0;border-radius:7px}
QStatusBar {color:#a7acc1}
"""


def main():
    if getattr(sys, "frozen", False) and sys.platform.startswith("linux"):
        # External compilers and FFmpeg must use their own system libraries.
        os.environ["LD_LIBRARY_PATH"] = os.environ.get("LD_LIBRARY_PATH_ORIG", "")
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    editor = Studio()
    editor.show()
    if "--smoke-test" in sys.argv:
        QTimer.singleShot(300, editor.close)
    sys.exit(app.exec())
