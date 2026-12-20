"""Desktop instrument track controls."""
from copy import deepcopy

from PySide6.QtWidgets import (QComboBox, QHBoxLayout, QLabel, QPushButton, QSpinBox,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from dreamer.instruments import PATCHES


class InstrumentEditor(QWidget):
    def __init__(self, studio):
        super().__init__()
        self.studio = studio
        self.index = 0
        layout = QVBoxLayout(self)
        picker = QHBoxLayout()
        layout.addLayout(picker)

        def combo(line, items=()):
            field = QComboBox()
            field.addItems(list(items))
            line.addWidget(field)
            return field

        def action(line, label, slot):
            btn = QPushButton(label)
            btn.clicked.connect(lambda: slot())
            line.addWidget(btn)
            return btn

        self.family = combo(picker, dict.fromkeys(p.family for p in PATCHES.values()))
        self.instrument = combo(picker)
        self.family.currentTextChanged.connect(self.filter)
        self.filter(self.family.currentText())
        action(picker, "+ Track", self.add)
        self.replace = action(picker, "Replace sound", lambda: self.set_track("instrument", self.instrument.currentText()))
        picker.addStretch()
        picker.addWidget(QLabel("Playback"))
        self.bank = combo(picker, ["synth", "soundfont"])
        self.bank.textActivated.connect(self.set_bank)

        controls = QHBoxLayout()
        layout.addLayout(controls)
        self.track = combo(controls)
        self.track.activated.connect(self.select)
        self.fields = {}
        for key, low in [("level", 0), ("pan", -100)]:
            controls.addWidget(QLabel(key.title()))
            field = QSpinBox()
            field.setRange(low, 100)
            field.setKeyboardTracking(False)
            field.valueChanged.connect(lambda value, k=key: self.set_track(k, value))
            controls.addWidget(field)
            self.fields[key] = field
        self.add_note = action(controls, "+ Note at playhead", self.insert)
        self.del_note = action(controls, "Delete note", self.remove_note)
        self.del_track = action(controls, "Delete track", self.remove)
        controls.addStretch()
        self.notes = QTableWidget(0, 4)
        self.notes.setHorizontalHeaderLabels(["Beat", "Length (beats)", "MIDI note", "Velocity (1–127)"])
        self.notes.setColumnWidth(1, 150)
        self.notes.setColumnWidth(3, 170)
        self.notes.cellChanged.connect(self.edit)
        layout.addWidget(self.notes)

    def filter(self, family):
        self.instrument.clear()
        for key, patch in PATCHES.items():
            if patch.family == family:
                self.instrument.addItem(key)

    def select(self, index):
        self.index = index
        self.refresh()

    def refresh(self):
        music = self.studio.project["score"]
        self.bank.setCurrentText(music.get("bank", "synth"))
        tracks = music.get("tracks", [])
        self.index = max(0, min(self.index, len(tracks)-1))
        self.track.clear()
        for i, t in enumerate(tracks):
            self.track.addItem(f'{i+1} · {t["instrument"]}')
        self.track.setCurrentIndex(self.index)
        for widget in [self.replace, self.del_track, self.add_note, self.del_note, *self.fields.values()]:
            widget.setEnabled(bool(tracks))
        self.notes.blockSignals(True)
        try:
            self.notes.setRowCount(0)
            if not tracks:
                return
            track = tracks[self.index]
            for key, field in self.fields.items():
                field.blockSignals(True)
                field.setValue(track[key])
                field.blockSignals(False)
            self.notes.setRowCount(len(track["notes"]))
            for i, note in enumerate(track["notes"]):
                for j, value in enumerate(note):
                    self.notes.setItem(i, j, QTableWidgetItem(str(value)))
        finally:
            self.notes.blockSignals(False)

    def set_bank(self, name):
        d = deepcopy(self.studio.project)
        d["score"]["bank"] = name
        self.studio.commit(d)

    def set_track(self, key, value):
        d = deepcopy(self.studio.project)
        d["score"]["tracks"][self.index][key] = value
        self.studio.commit(d)

    def add(self):
        d = deepcopy(self.studio.project)
        tracks = d["score"].setdefault("tracks", [])
        self.index = len(tracks)
        tracks.append(dict(instrument=self.instrument.currentText(), level=75, pan=0, notes=[]))
        self.studio.commit(d)

    def remove(self):
        d = deepcopy(self.studio.project)
        d["score"]["tracks"].pop(self.index)
        self.studio.commit(d)

    def insert(self):
        d = deepcopy(self.studio.project)
        track = d["score"]["tracks"][self.index]
        beat = int(self.studio.seek.value()*d["bpm"]/15000)/4
        track["notes"].append([beat, 1, PATCHES[track["instrument"]].drum or 60, 96])
        self.studio.commit(d)
        self.notes.scrollToBottom()

    def remove_note(self):
        if self.notes.currentRow() >= 0:
            d = deepcopy(self.studio.project)
            d["score"]["tracks"][self.index]["notes"].pop(self.notes.currentRow())
            self.studio.commit(d)

    def edit(self, i, j):
        d = deepcopy(self.studio.project)
        try:
            val = (float if j < 2 else int)(self.notes.item(i, j).text())
        except ValueError:
            self.studio.statusBar().showMessage("Use numbers for notes")
            self.refresh()
            return
        d["score"]["tracks"][self.index]["notes"][i][j] = val
        self.studio.commit(d)
