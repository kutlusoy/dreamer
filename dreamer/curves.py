"""Curve editor for the keyframes of the selected block."""
import math

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from dreamer import page as pages, tracer

CHANNELS = ("#ff6b6b", "#7bd88f", "#6aa9ff")


class Plot(QWidget):
    """Drag keys, double click to add one, Delete removes, wheel zooms time, Ctrl wheel values, F frames."""
    changed = Signal(object)
    seek = Signal(float)

    def __init__(self):
        super().__init__()
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMinimumHeight(220)
        self.value = None
        self.time = 0.0
        self.span = (0.0, 1.0)
        self.range = (-1.0, 1.0)
        self.picked = None
        self.drag = False

    def show_value(self, value, time, reframe=False):
        self.value, self.time = value, time
        if value and self.picked and self.picked[0] >= len(value["keys"]):
            self.picked = None
        if reframe:
            self.frame_all()
        self.update()

    def channels(self):
        first = self.value["keys"][0][1]
        return len(first) if isinstance(first, list) else 1

    def part(self, value, channel):
        return value[channel] if isinstance(value, list) else value

    def frame_all(self):
        if not self.value:
            return
        keys = self.value["keys"]
        end = max(self.value.get("loop", 0), keys[-1][0], 1.0)
        values = [self.part(v, c) for _, v in keys for c in range(self.channels())]
        low, high = min(values), max(values)
        margin = max((high - low)*.15, .5)
        self.span, self.range = (-end*.04, end*1.04), (low - margin, high + margin)
        self.update()

    def to_screen(self, t, v):
        (a, b), (low, high) = self.span, self.range
        return QPointF((t - a)/(b - a)*self.width(), (high - v)/(high - low)*self.height())

    def from_screen(self, point):
        (a, b), (low, high) = self.span, self.range
        return a + point.x()/self.width()*(b - a), high - point.y()/self.height()*(high - low)

    def key_at(self, point):
        for i, (t, v) in enumerate(self.value["keys"]):
            for c in range(self.channels()):
                if (self.to_screen(t, self.part(v, c)) - point).manhattanLength() <= 9:
                    return i, c
        return None

    def paintEvent(self, _event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#101219"))
        if not self.value:
            p.setPen(QColor("#9aa0b4"))
            p.drawText(self.rect(), Qt.AlignCenter, "Select a block with an animated value (~)")
            return
        p.setRenderHint(QPainter.Antialiasing)
        (a, b), (low, high) = self.span, self.range
        for axis, start, end in (("t", a, b), ("v", low, high)):
            raw = (end - start)/8
            unit = 10.0**math.floor(math.log10(raw))
            step = unit*next(m for m in (1, 2, 5, 10) if m*unit >= raw)
            line = step*math.ceil(start/step)
            while line <= end:
                p.setPen(QColor("#2c303c" if abs(line) > step/2 else "#59607a"))
                if axis == "t":
                    x = self.to_screen(line, 0).x()
                    p.drawLine(QPointF(x, 0), QPointF(x, self.height()))
                    p.setPen(QColor("#8b91a6"))
                    p.drawText(QPointF(x + 3, self.height() - 4), f"{line:g}")
                else:
                    y = self.to_screen(0, line).y()
                    p.drawLine(QPointF(0, y), QPointF(self.width(), y))
                    p.setPen(QColor("#8b91a6"))
                    p.drawText(QPointF(4, y - 3), f"{line:g}")
                line += step
        samples = [a + (b - a)*n/max(1, self.width()//3) for n in range(max(1, self.width()//3) + 1)]
        curve = [(t, tracer.value_at(self.value, max(0.0, t))) for t in samples]
        for c in range(self.channels()):
            path = QPainterPath(self.to_screen(curve[0][0], self.part(curve[0][1], c)))
            for t, v in curve[1:]:
                path.lineTo(self.to_screen(t, self.part(v, c)))
            p.setPen(QPen(QColor(CHANNELS[c]), 1.6))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
            for i, (t, v) in enumerate(self.value["keys"]):
                p.setBrush(QColor("#ffffff" if self.picked == (i, c) else CHANNELS[c]))
                p.drawRect(QRectF(self.to_screen(t, self.part(v, c)) - QPointF(4, 4),
                                  self.to_screen(t, self.part(v, c)) + QPointF(4, 4)))
        x = self.to_screen(self.time, 0).x()
        p.setPen(QPen(QColor("#bffc81"), 1.4))
        p.drawLine(QPointF(x, 0), QPointF(x, self.height()))

    def _keys(self):
        return [[t, list(v) if isinstance(v, list) else v] for t, v in self.value["keys"]]

    def _set(self, keys, index, channel, value):
        if isinstance(keys[index][1], list):
            keys[index][1][channel] = value
        else:
            keys[index][1] = value

    def mousePressEvent(self, event):
        if not self.value:
            return
        self.setFocus()
        self.picked = self.key_at(event.position())
        self.drag = self.picked is not None
        if not self.drag:
            self.seek.emit(max(0.0, self.from_screen(event.position())[0]))
        self.update()

    def mouseMoveEvent(self, event):
        if not self.value:
            return
        t, v = self.from_screen(event.position())
        if not self.drag:
            if event.buttons() & Qt.LeftButton:
                self.seek.emit(max(0.0, t))
            return
        i, c = self.picked
        keys = self._keys()
        # A key stays between its neighbours. Ctrl keeps the time.
        if not event.modifiers() & Qt.ControlModifier:
            lower = keys[i-1][0] + .01 if i else 0.0
            upper = keys[i+1][0] - .01 if i + 1 < len(keys) else 3600.0
            keys[i][0] = round(min(upper, max(lower, t)), 3)
        self._set(keys, i, c, round(v, 4))
        self.changed.emit({**self.value, "keys": keys})

    def mouseReleaseEvent(self, _event):
        self.drag = False

    def mouseDoubleClickEvent(self, event):
        if not self.value or self.key_at(event.position()):
            return
        t, v = self.from_screen(event.position())
        t = round(max(0.0, t), 3)
        here = tracer.value_at(self.value, t)
        near = min(range(self.channels()), key=lambda c: abs(self.part(here, c) - v))
        keys = pages.set_key(self.value, t, list(here) if isinstance(here, list) else here)["keys"]
        keys = [[k, list(x) if isinstance(x, list) else x] for k, x in keys]
        index = min(range(len(keys)), key=lambda n: abs(keys[n][0] - t))
        self._set(keys, index, near, round(v, 4))
        self.picked = (index, near)
        self.changed.emit({**self.value, "keys": keys})

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Delete, Qt.Key_Backspace) and self.picked and len(self.value["keys"]) > 1:
            keys = self._keys()
            del keys[self.picked[0]]
            self.picked = None
            self.changed.emit({**self.value, "keys": keys})
        elif event.key() == Qt.Key_F:
            self.frame_all()
        else:
            super().keyPressEvent(event)

    def wheelEvent(self, event):
        if not self.value:
            return
        factor = .85 if event.angleDelta().y() > 0 else 1/.85
        t, v = self.from_screen(event.position())
        if event.modifiers() & Qt.ControlModifier:
            self.range = tuple(v + (x - v)*factor for x in self.range)
        else:
            self.span = tuple(t + (x - t)*factor for x in self.span)
        self.update()


class CurveEditor(QWidget):
    """The animated values of one block, one at a time."""
    edit = Signal(object, object)
    seek = Signal(float)
    message = Signal(str)

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        line = QHBoxLayout()
        layout.addLayout(line)
        line.addWidget(QLabel("Value"))
        self.param = QComboBox()
        self.param.setMinimumWidth(150)
        self.param.activated.connect(lambda _: self.refresh(True))
        line.addWidget(self.param)
        line.addWidget(QLabel("Curve"))
        self.curve = QComboBox()
        self.curve.addItems(tracer.CURVES)
        self.curve.textActivated.connect(self.set_curve)
        line.addWidget(self.curve)
        hint = QLabel("Drag keys • double click adds • Delete removes • wheel zooms • F frames")
        hint.setStyleSheet("color:#8b91a6")
        line.addWidget(hint)
        line.addStretch()
        self.plot = Plot()
        self.plot.changed.connect(self.store)
        self.plot.seek.connect(self.seek.emit)
        layout.addWidget(self.plot, 1)
        self.page = self.index = None
        self.time = 0.0

    def show_selection(self, page, chosen, time):
        index = min(chosen) if len(chosen) == 1 else None
        params = page["blocks"][index].get("params", {}) if index is not None else {}
        animated = [k for k, v in params.items() if isinstance(v, dict)]
        other = index != self.index or animated != [self.param.itemText(i) for i in range(self.param.count())]
        self.page, self.index, self.time = page, index, time
        if other:
            current = self.param.currentText()
            self.param.clear()
            self.param.addItems(animated)
            if current in animated:
                self.param.setCurrentText(current)
        self.refresh(other)

    def open(self, name):
        self.param.setCurrentText(name)
        self.refresh(True)

    def set_time(self, time):
        self.time = time
        self.plot.time = time
        self.plot.update()

    def stored(self):
        name = self.param.currentText()
        return self.page["blocks"][self.index]["params"][name] if name else None

    def refresh(self, reframe=False):
        value = self.stored() if self.index is not None else None
        self.curve.setEnabled(bool(value))
        if value:
            self.curve.setCurrentText(tracer.curve_of(value))
        self.plot.show_value(value, self.time, reframe)

    def store(self, value):
        name = self.param.currentText()
        try:
            new = pages.set_param(self.page, self.index, name, value)
        except ValueError as exc:
            self.message.emit(str(exc))
            return
        self.edit.emit(new, (self.index, "curve:" + name))

    def set_curve(self, text):
        value = {k: v for k, v in self.stored().items() if k != "linear"}
        self.store({**value, "curve": text})
