"""Parameters and keyframes of the selected block."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QDoubleSpinBox, QHBoxLayout, QLabel, QLineEdit,
                               QPushButton, QScrollArea, QSpinBox, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QWidget)

from dreamer import document, operators, page as pages, timeline, tracer

COLOR_PARAMS = {"color", "tint", "color0", "color1", "joint", "color2", "sun_color", "zenith", "horizon"}


def _spin(spec):
    box = QSpinBox() if spec["type"] == "int" else QDoubleSpinBox()
    if spec["type"] != "int":
        box.setDecimals(4)
        span = spec["max"] - spec["min"]
        box.setSingleStep(.05 if span <= 4 else 5 if span > 10000 else .1)
    box.setRange(spec["min"], spec["max"])
    box.setKeyboardTracking(False)
    box.setMinimumWidth(56)
    return box


def _button(layout, text, action, tip=""):
    widget = QPushButton(text)
    widget.setStyleSheet("padding:3px 4px")
    widget.setToolTip(tip)
    widget.clicked.connect(lambda _=False: action())
    layout.addWidget(widget)
    return widget


class Inspector(QScrollArea):
    edit = Signal(object, object)
    message = Signal(str)
    curve_wanted = Signal(str)

    def __init__(self):
        super().__init__()
        self.setWidgetResizable(True)
        self.catalogue = operators.catalogue()
        self.page = self.index = self.signature = None
        self.time = 0
        self.fields = {}

    def show_selection(self, page, chosen, time):
        self.page, self.time = page, time
        self.index = min(chosen) if len(chosen) == 1 else None
        if self.index is None:
            signature = ("none", len(chosen))
        else:
            block = page["blocks"][self.index]
            animated = tuple(sorted((k, len(v["keys"])) for k, v in block.get("params", {}).items()
                                    if isinstance(v, dict)))
            names = tuple(sorted(document.named(page["blocks"]))) if block["type"] == "load" else ()
            signature = (self.index, block["type"], animated, names, self.index in pages.timeline_inputs(page))
        if signature != self.signature:
            self.signature = signature
            self.build(len(chosen))
        self.refresh()

    def set_time(self, time):
        self.time = time
        if self.index is not None:
            self.refresh()

    def block(self):
        return self.page["blocks"][self.index]

    def apply(self, change):
        try:
            page = change()
        except ValueError as exc:
            self.message.emit(str(exc))
            self.refresh()
            return
        self.edit.emit(page, (self.index, self.sender_name))

    sender_name = None

    def build(self, count):
        self.fields = {}
        body = QWidget()
        layout = QVBoxLayout(body)
        layout.setAlignment(Qt.AlignTop)
        if self.index is None:
            text = (f"{count} blocks selected" if count else
                    "Select a block to edit it.\n\nDouble click an empty cell or press A to add one.\n"
                    "Blocks read the row above them, left to right.")
            label = QLabel(text)
            label.setWordWrap(True)
            layout.addWidget(label)
            self.setWidget(body)
            return
        block = self.block()
        spec = self.catalogue[block["type"]]
        title = QLabel(f"<b>{block['type']}</b>  ({spec['category']})")
        layout.addWidget(title)
        text = QLabel(spec["description"])
        text.setWordWrap(True)
        layout.addWidget(text)
        line = QHBoxLayout()
        layout.addLayout(line)
        for key in ("x", "y", "width"):
            line.addWidget(QLabel(key))
            box = QSpinBox()
            box.setRange(0 if key != "width" else 1, pages.LIMIT)
            box.setKeyboardTracking(False)
            box.valueChanged.connect(lambda value, k=key: self.change_block(**{k: value}))
            line.addWidget(box)
            # Parameters may be called x or y too, so the block's own fields carry an @.
            self.fields["@" + key] = box
        for key in ("bypass", "hidden"):
            box = QCheckBox(key)
            box.clicked.connect(lambda value, k=key: self.change_block(**{k: value}))
            line.addWidget(box)
            self.fields["@" + key] = box
        line = QHBoxLayout()
        layout.addLayout(line)
        label = QLabel("name")
        label.setMinimumWidth(80)
        label.setToolTip("A named block can be loaded from any page.")
        line.addWidget(label)
        name = QLineEdit()
        name.setMaxLength(32)
        name.editingFinished.connect(self.rename)
        line.addWidget(name, 1)
        self.fields["name*"] = name
        if self.index in pages.timeline_inputs(self.page):
            self.add_clip(layout)
        for name, param in spec["params"].items():
            self.add_param(layout, name, param, block.get("params", {}).get(name))
        self.setWidget(body)

    def add_clip(self, layout):
        layout.addWidget(QLabel("<b>Clip on the timeline</b>"))
        for n, (key, label, default) in enumerate((("seconds", "length", None), ("fade", "fade", None),
                                                   ("speed", "speed", 1), ("start", "from", 0))):
            if n % 2 == 0:
                line = QHBoxLayout()
                layout.addLayout(line)
            line.addWidget(QLabel(label))
            box = QDoubleSpinBox()
            low, high = timeline.CLIP[key]
            box.setDecimals(2)
            box.setSingleStep(.25)
            box.setKeyboardTracking(False)
            box.setMinimumWidth(56)
            if default is None:
                # Below the lowest value means automatic.
                box.setRange(low - 1, high)
                box.setSpecialValueText("auto")
            else:
                box.setRange(low, high)
            box.valueChanged.connect(lambda value, k=key, d=default: self.change_clip(k, value, d))
            line.addWidget(box)
            self.fields["clip:" + key] = box

    def change_clip(self, key, value, default):
        low = timeline.CLIP[key][0]
        value = None if value == default or default is None and value < low else round(value, 3)
        self.sender_name = "clip:" + key
        self.apply(lambda: pages.set_clip(self.page, self.index, **{key: value}))

    def add_param(self, layout, name, spec, value):
        line = QHBoxLayout()
        layout.addLayout(line)
        label = QLabel(name)
        label.setMinimumWidth(80)
        label.setToolTip(spec["description"])
        line.addWidget(label)
        widgets = []
        if spec["type"] == "string":
            box = QLineEdit()
            box.setMaxLength(spec["length"])
            box.editingFinished.connect(lambda b=box, n=name: self.write(n, b))
            line.addWidget(box, 1)
            widgets = [box]
        elif spec["type"] == "text":
            box = QComboBox()
            box.addItems(sorted(document.named(self.page["blocks"])))
            box.textActivated.connect(lambda text, n=name: self.change(n, text))
            line.addWidget(box, 1)
            widgets = [box]
        elif spec["type"] == "choice":
            box = QComboBox()
            box.addItems(spec["choices"])
            box.textActivated.connect(lambda text, n=name: self.change(n, text))
            line.addWidget(box, 1)
            widgets = [box]
        else:
            for _ in range(3 if spec["type"] == "vector" else 1):
                box = _spin(spec)
                box.valueChanged.connect(lambda _v, n=name: self.typed(n))
                line.addWidget(box, 1)
                widgets.append(box)
        if name in COLOR_PARAMS:
            swatch = _button(line, "  ", lambda n=name: self.pick_color(n), "Pick a color")
            swatch.setFixedWidth(30)
            self.fields[name + ":swatch"] = swatch
        if spec.get("animatable"):
            key = _button(line, "~", lambda n=name: self.toggle_keys(n), "Animate with keyframes")
            key.setCheckable(True)
            key.setChecked(isinstance(value, dict))
            key.setFixedWidth(30)
        _button(line, "×", lambda n=name: self.change(n, None), "Back to the default").setFixedWidth(30)
        self.fields[name] = widgets
        if isinstance(value, dict):
            self.add_keys(layout, name, spec)

    def add_keys(self, layout, name, spec):
        size = 3 if spec["type"] == "vector" else 1
        table = QTableWidget(0, size + 1)
        table.setHorizontalHeaderLabels(["seconds"] + (["x", "y", "z"] if size == 3 else ["value"]))
        table.verticalHeader().hide()
        table.setMaximumHeight(170)
        table.setMinimumHeight(110)
        for column in range(size + 1):
            table.setColumnWidth(column, 74)
        table.cellChanged.connect(lambda row, column, n=name: self.edit_key(n, row, column))
        layout.addWidget(table)
        line = QHBoxLayout()
        layout.addLayout(line)
        _button(line, "+ Key at playhead", lambda n=name: self.add_key(n))
        _button(line, "Remove key", lambda n=name: self.remove_key(n))
        line = QHBoxLayout()
        layout.addLayout(line)
        curve = QComboBox()
        curve.addItems(tracer.CURVES)
        curve.setToolTip("Way between the keys")
        curve.textActivated.connect(lambda text, n=name: self.change_keys(n, curve=text, linear=None))
        line.addWidget(curve)
        line.addWidget(QLabel("loop s"))
        loop = QDoubleSpinBox()
        loop.setRange(0, 3600)
        loop.setDecimals(4)
        loop.setKeyboardTracking(False)
        loop.valueChanged.connect(lambda seconds, n=name: self.change_keys(n, loop=seconds or None))
        line.addWidget(loop)
        self.fields[name + ":keys"] = table
        self.fields[name + ":curve"] = curve
        _button(line, "Edit curve", lambda n=name: self.curve_wanted.emit(n))
        self.fields[name + ":loop"] = loop

    def refresh(self):
        if self.index is None:
            return
        block = self.block()
        for key in ("x", "y", "width"):
            self.quiet(self.fields["@" + key], block[key])
        if not self.fields["name*"].hasFocus() or not self.fields["name*"].isModified():
            self.fields["name*"].setText(block.get("name", ""))
        if "clip:seconds" in self.fields:
            clip = block.get("clip", {})
            for key, empty in (("seconds", -1), ("fade", -1), ("speed", 1), ("start", 0)):
                box = self.fields["clip:" + key]
                self.quiet(box, float(clip.get(key, box.minimum() if empty < 0 else empty)))
        for key in ("bypass", "hidden"):
            self.fields["@" + key].setChecked(bool(block.get(key)))
        for name, spec in self.catalogue[block["type"]]["params"].items():
            stored = block.get("params", {}).get(name, spec["default"])
            value = tracer.value_at(stored, self.time)
            widgets = self.fields[name]
            if spec["type"] == "string":
                if not widgets[0].hasFocus() or not widgets[0].isModified():
                    widgets[0].setText(value)
            elif spec["type"] == "text":
                widgets[0].setCurrentIndex(widgets[0].findText(value))
            elif spec["type"] == "choice":
                widgets[0].setCurrentText(value)
            else:
                for box, part in zip(widgets, value if spec["type"] == "vector" else [value]):
                    if not box.hasFocus() or isinstance(stored, dict):
                        self.quiet(box, int(part) if spec["type"] == "int" else float(part))
            if name + ":swatch" in self.fields:
                color = QColor.fromRgbF(*value).name()
                self.fields[name + ":swatch"].setStyleSheet(f"background:{color};padding:3px 4px")
            if isinstance(stored, dict):
                self.fill_keys(name, stored)

    def quiet(self, box, value):
        box.blockSignals(True)
        box.setValue(value)
        box.blockSignals(False)

    def fill_keys(self, name, stored):
        table = self.fields[name + ":keys"]
        rows = [[t, *(v if isinstance(v, list) else [v])] for t, v in stored["keys"]]
        table.blockSignals(True)
        table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            for j, value in enumerate(row):
                text = f"{value:.6g}"
                if not table.item(i, j) or table.item(i, j).text() != text:
                    table.setItem(i, j, QTableWidgetItem(text))
        table.blockSignals(False)
        self.fields[name + ":curve"].setCurrentText(tracer.curve_of(stored))
        self.quiet(self.fields[name + ":loop"], stored.get("loop", 0))

    def rename(self):
        if self.index is None:
            return
        field = self.fields["name*"]
        text = field.text().strip()
        field.setModified(False)
        if text != self.block().get("name", ""):
            self.sender_name = "name"
            self.apply(lambda: pages.rename(self.page, self.index, text))

    def write(self, name, field):
        if self.index is None or not field.isModified():
            return
        field.setModified(False)
        self.change(name, field.text())

    def change_block(self, **changes):
        self.sender_name = next(iter(changes))
        self.apply(lambda: pages.update(self.page, self.index, **changes))

    def change(self, name, value):
        self.sender_name = name
        self.apply(lambda: pages.set_param(self.page, self.index, name, value))

    def current(self, name):
        spec = self.catalogue[self.block()["type"]]["params"][name]
        values = [box.value() for box in self.fields[name]]
        if spec["type"] == "int":
            return values[0]
        values = [round(v, 4) for v in values]
        return values if spec["type"] == "vector" else values[0]

    def typed(self, name):
        stored = self.block().get("params", {}).get(name)
        new = self.current(name)
        self.change(name, pages.set_key(stored, self.time, new) if isinstance(stored, dict) else new)

    def pick_color(self, name):
        stored = self.block().get("params", {}).get(name)
        old = [box.value() for box in self.fields[name]]
        color = QColorDialog.getColor(QColor.fromRgbF(*old), self)
        if color.isValid():
            new = [round(color.redF(), 4), round(color.greenF(), 4), round(color.blueF(), 4)]
            self.change(name, pages.set_key(stored, self.time, new) if isinstance(stored, dict) else new)

    def toggle_keys(self, name):
        stored = self.block().get("params", {}).get(name)
        if isinstance(stored, dict):
            self.change(name, tracer.value_at(stored, self.time))
        else:
            self.change(name, dict(keys=[[round(self.time, 3), self.current(name)]]))

    def add_key(self, name):
        stored = self.block()["params"][name]
        self.change(name, pages.set_key(stored, self.time, tracer.value_at(stored, self.time)))

    def remove_key(self, name):
        stored = self.block()["params"][name]
        row = self.fields[name + ":keys"].currentRow()
        if row >= 0:
            keys = [k for i, k in enumerate(stored["keys"]) if i != row]
            self.change(name, {**stored, "keys": keys} if keys else None)

    def edit_key(self, name, row, column):
        stored = self.block()["params"][name]
        keys = [list(k) for k in stored["keys"]]
        try:
            number = float(self.fields[name + ":keys"].item(row, column).text())
        except ValueError:
            self.message.emit("Keys need numbers")
            self.refresh()
            return
        if column == 0:
            keys[row][0] = number
        elif isinstance(keys[row][1], list):
            keys[row][1] = list(keys[row][1])
            keys[row][1][column - 1] = number
        else:
            keys[row][1] = number
        self.change(name, {**stored, "keys": sorted(keys, key=lambda k: k[0])})

    def change_keys(self, name, **options):
        value = {**self.block()["params"][name], **options}
        self.change(name, {k: v for k, v in value.items() if v is not None})
