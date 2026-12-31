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
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication, QComboBox, QMenu, QFileDialog, QHBoxLayout, QLabel, QLineEdit,
    QInputDialog, QListWidget, QMainWindow, QMessageBox, QPushButton, QScrollArea, QSlider, QSplitter, QTabWidget,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

import dreamer
from dreamer import cpp, document, native, tracer
from dreamer import page as pages
from dreamer import score, choir, timeline
from dreamer.blockgrid import CATEGORIES, COLORS, BlockGrid
from dreamer.curves import CurveEditor
from dreamer.inspector import Inspector
from dreamer.instrument_editor import InstrumentEditor
from dreamer.viewport import SceneStrip, Viewport

PREVIEW = {"Fast": (480, 270, 2), "Draft": (640, 360, 8), "Standard": (960, 540, 32)}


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


class Studio(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Dreamer Studio")
        self.resize(1280, 900)
        self.pool = ThreadPoolExecutor(1)
        self.painter = ThreadPoolExecutor(1)
        self.temp = tempfile.TemporaryDirectory()
        self.job = self.audio = self.drawing = None
        self.wanted = False
        self.history, self.future = [], []
        self.last_edit = (None, 0)
        self.ready = False
        self.shown = None
        self.page = document.from_project(dreamer.plan("12 seconds neon tunnel aurora orbit echo 120 BPM")
                                          | {"score": score.default()})
        self.saved = self.page
        self.path = None
        self.analyze()
        self.build_menus()
        central = QWidget()
        self.setCentralWidget(central)
        page = QVBoxLayout(central)
        page.setContentsMargins(8, 6, 8, 4)
        page.setSpacing(6)

        bar = row(page)
        brand = QLabel("Dreamer")
        brand.setObjectName("brand")
        bar.addWidget(brand)
        self.prompt = QLineEdit()
        self.prompt.setPlaceholderText("Describe a demo, for example: 12 seconds neon tunnel aurora orbit echo 120 BPM")
        bar.addWidget(self.prompt, 1)
        self.engine = choice(bar, ["Keywords", "Ollama"])
        self.model = QLineEdit()
        self.model.setPlaceholderText("Local model name")
        self.model.hide()
        self.engine.currentIndexChanged.connect(lambda i: self.model.setVisible(bool(i)))
        bar.addWidget(self.model)
        button(bar, "Compose", self.compose).setObjectName("accent")
        self.prompt.returnPressed.connect(self.compose)
        bar.addSpacing(18)
        self.fields = {}
        for key, width in (("seconds", 52), ("bpm", 52), ("seed", 92)):
            bar.addWidget(QLabel(key))
            entry = QLineEdit()
            entry.setFixedWidth(width)
            self.fields[key] = entry
            bar.addWidget(entry)
            entry.editingFinished.connect(self.settings_changed)
        self.palette = choice(bar, dreamer.COLORS)
        self.palette.activated.connect(lambda _: self.settings_changed())

        split = QSplitter(Qt.Horizontal)
        page.addWidget(split, 1)
        left = QSplitter(Qt.Vertical)
        left.setMinimumWidth(470)
        split.addWidget(left)
        monitor_panel = QWidget()
        monitor = QVBoxLayout(monitor_panel)
        monitor.setContentsMargins(0, 0, 0, 0)
        monitor.setSpacing(4)
        self.image = Viewport()
        self.image.moved.connect(self.preview)
        monitor.addWidget(self.image, 1)
        views = row(monitor)
        self.quality = choice(views, PREVIEW)
        self.quality.setToolTip("Preview quality")
        self.quality.activated.connect(lambda _: self.preview())
        button(views, "Final", lambda: self.show_block(None)).setToolTip("Show the finished picture (T)")
        button(views, "Reset view", self.image.reset).setToolTip("Back to the authored camera")
        button(views, "Set camera", self.apply_view).setToolTip("Write the current view into the camera block")
        views.addStretch()
        left.addWidget(monitor_panel)
        self.inspector = Inspector()
        self.inspector.edit.connect(self.param_edit)
        self.inspector.message.connect(self.say)
        left.addWidget(self.inspector)
        left.setSizes([360, 440])
        self.tabs = QTabWidget()
        split.addWidget(self.tabs)
        split.setSizes([500, 940])
        split.setStretchFactor(1, 1)
        self.left = left

        blocks = QWidget()
        workbench = QVBoxLayout(blocks)
        workbench.setContentsMargins(0, 4, 0, 0)
        workbench.setSpacing(4)
        self.grid = BlockGrid()
        self.grid.edit.connect(self.grid_edit)
        self.grid.selected.connect(self.selection_changed)
        self.grid.show_block.connect(self.show_block)
        self.grid.message.connect(self.say)
        self.grid.maximize.connect(self.maximize)
        adders = row(workbench)
        for number, category in enumerate(CATEGORIES, 1):
            add = QPushButton(category.title())
            add.setStyleSheet(f"border-bottom:3px solid {COLORS[category]}")
            add.setToolTip(f"Add a {category} block at the cursor" + (f" ({number})" if number <= 9 else ""))
            add.setMenu(self.grid.fill(QMenu(add), category))
            adders.addWidget(add)
        adders.addStretch()
        self.problem = QLabel()
        self.problem.setObjectName("problem")
        workbench.addWidget(self.problem)
        self.grid.open_page.connect(lambda _: self.fill_pages())
        self.grid.names_wanted.connect(self.goto_name)
        desk = row(workbench)
        side = QVBoxLayout()
        desk.addLayout(side)
        self.page_list = QListWidget()
        self.page_list.setFixedWidth(118)
        self.page_list.currentTextChanged.connect(self.pick_page)
        side.addWidget(self.page_list, 1)
        button(side, "+ Page", self.add_page)
        button(side, "Rename", self.rename_page)
        button(side, "Delete", self.delete_page)
        area = QScrollArea()
        area.setWidget(self.grid)
        desk.addWidget(area, 1)
        self.tabs.addTab(blocks, "Blocks")
        self.curves = CurveEditor()
        self.curves.edit.connect(self.param_edit)
        self.curves.message.connect(self.say)
        self.curves.seek.connect(self.seek_local)
        self.tabs.addTab(self.curves, "Curves")
        self.inspector.curve_wanted.connect(self.open_curve)

        transport = row(page)
        self.play_button = button(transport, "Play", self.play)
        self.play_button.setFixedWidth(72)
        lanes = QVBoxLayout()
        lanes.setSpacing(2)
        transport.addLayout(lanes, 1)
        self.seek = QSlider(Qt.Horizontal)
        self.seek.valueChanged.connect(self.scrub)
        lanes.addWidget(self.seek)
        self.strip = SceneStrip()
        self.strip.seek.connect(lambda share: self.seek.setValue(share*self.seek.maximum()//1000))
        self.strip.cut.connect(self.move_cut)
        self.strip.picked.connect(self.pick_clip)
        lanes.addWidget(self.strip)
        self.clock = QLabel()
        self.clock.setFixedWidth(110)
        self.clock.setAlignment(Qt.AlignCenter)
        transport.addWidget(self.clock)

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
        self.tabs.addTab(mix, "Mixer")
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
        self.seek.setValue(2000)
        self.say("Local project • Ready")

    def build_menus(self):
        def menu(title, *entries):
            target = self.menuBar().addMenu(title)
            for entry in entries:
                if entry is None:
                    target.addSeparator()
                    continue
                label, run, *keys = entry
                action = target.addAction(label)
                if keys:
                    action.setShortcut(keys[0])
                action.triggered.connect(lambda _=False, run=run: run())

        menu("File", ("New", self.new, QKeySequence.New), ("Open…", self.open_file, QKeySequence.Open),
             ("Save…", self.save, QKeySequence.Save), None,
             ("Export MP4…", lambda: self.export("mp4")), ("Export WAV…", lambda: self.export("wav")),
             ("Build executable for this system…", lambda: self.export("native")),
             ("Build Windows x64 executable…", lambda: self.export("native", "windows")), None,
             ("Quit", self.close, QKeySequence.Quit))
        menu("Edit", ("Undo", self.undo, QKeySequence.Undo), ("Redo", self.redo, QKeySequence.Redo))
        menu("View", ("Final picture\tT", lambda: self.show_block(None)),
             ("Show selected block\tS", lambda: self.grid.show_chosen()),
             ("Reset camera view", lambda: self.image.reset()),
             ("Set camera from view", self.apply_view), None,
             ("Go to loaded block\tg", lambda: self.grid.goto_link()), ("Go to named block…\tG", self.goto_name),
             ("Find load blocks\tR", lambda: self.grid.find_references()), ("Go back\tBackspace", lambda: self.grid.go_back()), None,
             ("Blocks full width\tTab", self.maximize), ("Bird's eye view\tY", lambda: self.grid.overview()))

    def fill_pages(self):
        names = pages.page_names(self.page)
        self.page_list.blockSignals(True)
        self.page_list.clear()
        self.page_list.addItems(names)
        self.page_list.setCurrentRow(names.index(self.grid.current) if self.grid.current in names else 0)
        self.page_list.blockSignals(False)

    def pick_page(self, name):
        if name:
            self.grid.set_current(name)

    def ask(self, title, text=""):
        name, ok = QInputDialog.getText(self, title, "Name", text=text)
        return name.strip() if ok else ""

    def change_pages(self, change, current):
        try:
            new = change()
        except ValueError as exc:
            self.say(str(exc))
            return
        self.grid.current, self.grid.chosen, self.shown = current, set(), None
        self.set_page(new)

    def add_page(self):
        name = self.ask("New page")
        if name:
            self.change_pages(lambda: pages.add_page(self.page, name), name)

    def rename_page(self):
        old = self.grid.current
        name = self.ask("Rename page", old)
        if name and name != old:
            self.change_pages(lambda: pages.rename_page(self.page, old, name), name)

    def delete_page(self):
        name = self.grid.current
        rest = [n for n in pages.page_names(self.page) if n != name]
        if rest:
            self.change_pages(lambda: pages.delete_page(self.page, name), rest[0])
        else:
            self.say("The last page with blocks stays")

    def goto_name(self):
        names = document.named(self.page["blocks"])
        if not names:
            self.say("No block has a name yet")
            return
        name, ok = QInputDialog.getItem(self, "Go to", "Named block", sorted(names), editable=False)
        if ok:
            self.grid.jump(names[name])

    def maximize(self):
        self.left.setVisible(not self.left.isVisible())

    def analyze(self):
        project, self.error, self.fault = pages.analyze(self.page)
        self.compiled = project
        project = copy.deepcopy(project) if project else pages.fallback(self.page)
        project.setdefault("score", score.default())
        self.project = project

    def say(self, text):
        self.statusBar().showMessage(text)

    def current_clip(self):
        """Index, start and length of the scene under the playhead."""
        scenes = self.compiled["scenes"] if self.compiled else [{}]
        return timeline.locate(scenes, self.page["seconds"], self.seek.value()/1000)

    def local_time(self):
        index, start, _ = self.current_clip()
        scene = self.compiled["scenes"][index] if self.compiled else {}
        return timeline.local_time(scene, self.seek.value()/1000 - start)

    def seek_local(self, seconds):
        """Move the playhead to a time of the current scene."""
        index, start, length = self.current_clip()
        clip = timeline.clip_of(self.compiled["scenes"][index]) if self.compiled else {}
        inside = (seconds - clip.get("start", 0))/(clip.get("speed", 1) or 1)
        self.seek.setValue(round(1000*(start + min(length - .001, max(0, inside)))))

    def open_curve(self, name):
        self.tabs.setCurrentWidget(self.curves)
        self.curves.open(name)

    def move_cut(self, index, seconds):
        self.set_page(pages.move_boundary(self.page, index, seconds), key="cut")

    def pick_clip(self, index):
        inputs = pages.timeline_inputs(self.page)
        if index < len(inputs):
            self.grid.goto(inputs[index])

    def refresh(self):
        self.ready = False
        d = self.project
        self.setWindowTitle(f"Dreamer Studio   /   {self.path.name if self.path else 'Untitled'}"
                            + (" *" if self.page != self.saved else ""))
        self.seek.setMaximum(d["seconds"]*1000-1)
        for key, entry in self.fields.items():
            entry.setText(str(d[key]))
        self.palette.setCurrentText(d["palette"])
        self.problem.setText(self.error)
        if self.fault is not None and self.fault < len(self.page["blocks"]):
            where = document.page_of(self.page["blocks"][self.fault])
            if len(pages.page_names(self.page)) > 1:
                self.problem.setText(f"{self.error} (page {where})")
        self.grid.set_page(self.page, self.fault, self.shown)
        self.fill_pages()
        self.inspector.show_selection(self.page, self.grid.chosen, self.local_time())
        self.curves.show_selection(self.page, self.grid.chosen, self.local_time())
        self.update_strip()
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

    def set_page(self, new, key=None, chosen=None):
        """Make new the current page. Quick edits with the same key share one undo step."""
        if new != self.page:
            self.stop()
            now = time.monotonic()
            if key is None or key != self.last_edit[0] or now - self.last_edit[1] > 1:
                self.history = (self.history + [(self.page, set(self.grid.chosen))])[-100:]
            self.last_edit = (key, now)
            self.future = []
            self.page = new
            self.analyze()
        if chosen is not None:
            self.grid.chosen = set(chosen)
        self.refresh()

    def commit(self, project):
        """Take over settings and sound edited outside the block grid."""
        try:
            dreamer.validate(project)
        except ValueError as exc:
            self.refresh()
            self.say(str(exc))
            return False
        changes = {k: project[k] for k in document.SETTINGS}
        if project["score"] != self.project["score"]:
            changes["score"] = copy.deepcopy(project["score"])
        self.set_page({**self.page, **changes})
        return True

    def grid_edit(self, new, chosen):
        if len(new["blocks"]) != len(self.page["blocks"]) and self.shown is not None:
            self.shown = None
        self.set_page(new, chosen=chosen)

    def param_edit(self, new, key):
        self.set_page(new, key=key)

    def selection_changed(self):
        self.inspector.show_selection(self.page, self.grid.chosen, self.local_time())
        self.curves.show_selection(self.page, self.grid.chosen, self.local_time())
        self.update_strip()

    def show_block(self, i):
        self.shown = i
        self.image.view = None
        self.grid.set_page(self.page, self.fault, i)
        self.preview()

    def _restore(self, source, target):
        if source:
            self.stop()
            target.append((self.page, set(self.grid.chosen)))
            self.page, chosen = source.pop()
            self.shown, self.last_edit = None, (None, 0)
            self.analyze()
            self.grid.chosen = chosen
            self.refresh()

    def undo(self):
        self._restore(self.history, self.future)

    def redo(self):
        self._restore(self.future, self.history)

    def new(self):
        self.path = None
        self.shown = None
        self.set_page(pages.new_page(), chosen=())

    def apply_view(self):
        """Write the free view into the camera block that is selected or feeds the picture."""
        view = self.image.view
        if not view:
            self.say("Drag in the preview first")
            return
        blocks = self.page["blocks"]
        cameras = [i for i in self.grid.chosen if blocks[i]["type"] == "camera"]
        if not cameras:
            inputs = document.connect(blocks)
            renders = [i for i, b in enumerate(blocks) if b["type"] == "render"]
            if self.shown in renders:
                renders = [self.shown]
            cameras = [c for i in renders[:1] for n in inputs[i]
                       if blocks[c := document.follow(blocks, n)]["type"] == "camera"]
        if not cameras:
            self.say("Select a camera block, or connect one to the render block")
            return
        new = self.page
        i = cameras[0]
        for name in ("position", "target"):
            stored = new["blocks"][i].get("params", {}).get(name)
            value = view[name]
            if isinstance(stored, dict):
                value = pages.set_key(stored, self.local_time(), value)
            new = pages.set_param(new, i, name, value)
        self.image.view = None
        self.set_page(new)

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

    def update_strip(self):
        names = []
        if self.compiled:
            names = [("3D" if s["source"] == "trace" else s["source"]) if isinstance(s, dict) else s
                     for s in self.compiled["scenes"]]
        keys = []
        for i in self.grid.chosen if len(self.grid.chosen) == 1 else ():
            for value in self.page["blocks"][i].get("params", {}).values():
                if isinstance(value, dict):
                    _, start, length = self.current_clip()
                    keys += [(start + t)/self.page["seconds"] for t, _ in value["keys"] if 0 <= t <= length]
        lengths = timeline.durations(self.compiled["scenes"], self.page["seconds"]) if self.compiled else []
        self.strip.set_state(names, lengths, self.seek.value()/max(1, self.seek.maximum()),
                             self.page["seconds"], self.page["bpm"], keys)

    def preview(self):
        """Request a picture. It is drawn in the background, the newest request wins."""
        self.wanted = True
        self.clock.setText(f'{self.seek.value()/1000:.2f} / {self.page["seconds"]} s')
        if self.drawing is None:
            self.draw()

    def draw(self):
        self.wanted = False
        width, height, samples = PREVIEW["Fast" if self.audio or self.image.last else self.quality.currentText()]
        args = (self.page, self.compiled, self.shown, self.seek.value()/1000, width, height, samples,
                self.image.view)
        self.drawing = self.painter.submit(pages.render, *args), width, height

    def collect(self):
        future, width, height = self.drawing
        self.drawing = None
        try:
            rgb, self.image.camera = future.result()
            self.image.show_rgb(rgb, width, height)
        except (ValueError, RuntimeError, OSError) as exc:
            self.image.picture = self.image.camera = None
            self.image.setText(str(exc))
        if self.wanted:
            self.draw()

    def scrub(self, ms):
        if self.ready:
            self.stop()
            self.position(ms)

    def position(self, ms):
        self.inspector.set_time(self.local_time())
        self.curves.set_time(self.local_time())
        self.update_strip()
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
        if not self.compiled:
            self.say(self.error)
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
        if self.drawing and self.drawing[0].done():
            self.collect()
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
        try:
            new = document.from_project({"score": score.default(), **d})
        except ValueError as exc:
            self.say(str(exc))
            return
        self.path = None
        self.shown = None
        self.set_page(new, chosen=())

    def load(self, name):
        path = Path(name)
        if path.suffix == ".dreamer":
            new = document.load(path, draft=True)
        else:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "blocks" in data:
                document.check_page(data)
                new = data
            else:
                new = document.from_project(data)
        self.shown = None
        self.set_page(new, chosen=())
        self.path, self.saved = path, new
        self.prompt.clear()
        self.image.view = None
        self.refresh()

    def open_file(self):
        name, _ = QFileDialog.getOpenFileName(self, "Open project", "", "Projects (*.dreamer *.json)")
        if name:
            try:
                self.load(name)
            except (OSError, ValueError) as exc:
                QMessageBox.warning(self, "Open project", str(exc))

    def save(self):
        name, _ = QFileDialog.getSaveFileName(self, "Save project", str(self.path or "project.dreamer"),
                                              "Dreamer (*.dreamer);;JSON (*.json)")
        if not name:
            return
        try:
            if name.endswith(".json"):
                data = (json.dumps(self.page, indent=2) + "\n").encode()
            else:
                data = document.to_bytes(self.page, draft=True)
        except ValueError as exc:
            QMessageBox.warning(self, "Save failed", str(exc))
            return
        file = QSaveFile(name)
        if not file.open(QIODevice.WriteOnly) or file.write(data) != len(data) or not file.commit():
            QMessageBox.warning(self, "Save failed", file.errorString())
            return
        self.path, self.saved = Path(name), self.page
        self.refresh()
        self.say(f"Saved, but not renderable yet: {self.error}" if self.error else f"Saved {name}")

    def export(self, kind, target="host"):
        if not self.compiled:
            self.say(self.error)
            return
        if kind == "native" and dreamer.video_only(self.project):
            self.say("3D scenes and timeline clips render to video only, not to native players")
            return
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
        if self.page != self.saved and QMessageBox.question(
                self, "Unsaved edits", "Close and discard unsaved changes?",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            event.ignore()
            return
        self.stop()
        self.timer.stop()
        self.pool.shutdown()
        self.painter.shutdown()
        self.temp.cleanup()
        event.accept()


STYLE = """
QWidget {background:#1b1d23;color:#d9dbe4;font-size:13px}
QMainWindow, QMenuBar, QStatusBar {background:#14161b}
QMenuBar::item {padding:4px 10px}
QMenuBar::item:selected, QMenu::item:selected {background:#3b4a63}
QMenu {background:#22252d;border:1px solid #3a3e4a}
QMenu::item {padding:5px 22px}
QLabel#brand {color:#bffc81;font-size:18px;font-weight:bold;padding-right:8px}
QLabel#problem {color:#ff8a8a}
QPushButton, QComboBox {background:#2b2f39;border:1px solid #3d4250;padding:4px 10px;border-radius:3px}
QPushButton:hover, QComboBox:hover {border-color:#bffc81}
QPushButton:checked {background:#6a5a1e;border-color:#ffd75e}
QPushButton#accent {background:#c2f887;color:#13200a;font-weight:bold}
QPushButton::menu-indicator {width:0}
QTabWidget::pane {border:1px solid #2c303a}
QTabBar::tab {background:#22252d;padding:5px 16px;border:1px solid #2c303a;border-bottom:none}
QTabBar::tab:selected {background:#2f3440;color:#bffc81}
QLineEdit, QTableWidget, QSpinBox, QDoubleSpinBox {background:#101217;border:1px solid #333844;
 padding:3px;border-radius:2px;selection-background-color:#514681}
QHeaderView::section {background:#2b2f39;padding:4px;border:none}
QScrollArea {border:1px solid #2c303a}
QSplitter::handle {background:#14161b}
QSlider::groove:horizontal {height:4px;background:#3a3f4d}
QSlider::handle:horizontal {background:#c2f887;width:12px;margin:-5px 0;border-radius:6px}
"""


def main():
    if getattr(sys, "frozen", False) and sys.platform.startswith("linux"):
        # External compilers and FFmpeg must use their own system libraries.
        os.environ["LD_LIBRARY_PATH"] = os.environ.get("LD_LIBRARY_PATH_ORIG", "")
    if getattr(sys, "frozen", False):
        bundled = Path(getattr(sys, "_MEIPASS", ".")) / "tracer"
        if (bundled / cpp.NAME).exists():
            os.environ.setdefault("DREAMER_BIN", str(bundled))
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    editor = Studio()
    editor.show()
    if "--smoke-test" in sys.argv:
        world = dict(render={}, camera={}, sky={},
                     objects=[dict(shape="sphere", params={}, material={}, steps=[])])
        tracer.frame(world, 0, 32, 18, 1)
        QTimer.singleShot(300, editor.close)
    sys.exit(app.exec())
