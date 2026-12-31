"""Preview picture with a free camera, and the scene strip below it."""
from PySide6.QtCore import QRect, Qt, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPixmap
from PySide6.QtWidgets import QLabel, QSizePolicy, QWidget

from dreamer import page as pages


class Viewport(QLabel):
    """Drag to orbit, right drag to pan, wheel to zoom. The view is not saved until it is applied."""
    moved = Signal()

    def __init__(self):
        super().__init__()
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumSize(320, 180)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.setStyleSheet("background:#060611")
        self.camera = None
        self.view = None
        self.last = None
        self.picture = None

    def show_rgb(self, rgb, width, height):
        image = QImage(rgb, width, height, 3*width, QImage.Format_RGB888)
        self.picture = QPixmap.fromImage(image)
        self.fit()

    def fit(self):
        if self.picture:
            self.setPixmap(self.picture.scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit()

    def turn(self, **amounts):
        base = self.view or self.camera
        if base:
            self.view = pages.orbit(base, **amounts)
            self.moved.emit()

    def reset(self):
        self.view = None
        self.moved.emit()

    def mousePressEvent(self, event):
        self.last = event.position()

    def mouseMoveEvent(self, event):
        if self.last is None:
            return
        delta = event.position() - self.last
        self.last = event.position()
        if event.buttons() & (Qt.RightButton | Qt.MiddleButton):
            self.turn(pan_x=-delta.x()*.002, pan_y=delta.y()*.002)
        else:
            self.turn(yaw=-delta.x()*.008, pitch=delta.y()*.008)

    def mouseReleaseEvent(self, _event):
        self.last = None

    def wheelEvent(self, event):
        self.turn(zoom=.88 if event.angleDelta().y() > 0 else 1/.88)


class SceneStrip(QWidget):
    """The clips of the timeline with a beat ruler. Click to move the playhead, drag a cut to move it."""
    seek = Signal(int)
    cut = Signal(int, float)
    picked = Signal(int)

    def __init__(self):
        super().__init__()
        self.setFixedHeight(42)
        self.setMouseTracking(True)
        self.names, self.lengths, self.keys = [], [], []
        self.position, self.seconds, self.bpm = 0.0, 1.0, 120
        self.dragged = None

    def set_state(self, names, lengths, position, seconds, bpm, keys=()):
        self.names, self.lengths, self.position, self.keys = names, lengths, position, keys
        self.seconds, self.bpm = seconds, bpm
        self.update()

    def x_of(self, seconds):
        return int(seconds/self.seconds*(self.width() - 2))

    def cut_at(self, x):
        total = 0.0
        for i, length in enumerate(self.lengths[:-1]):
            total += length
            if abs(self.x_of(total) - x) <= 4:
                return i
        return None

    def paintEvent(self, _event):
        p = QPainter(self)
        width, height = self.width(), self.height()
        p.fillRect(self.rect(), QColor("#101219"))
        beat = 60/self.bpm
        # One tick per bar, thinned out until they are readable.
        every = 4*beat
        while self.x_of(every) < 28:
            every *= 2
        n = 0
        while n*every <= self.seconds:
            x = self.x_of(n*every)
            p.fillRect(x, 0, 1, 5, QColor("#59607a"))
            p.setPen(QColor("#8b91a6"))
            if x < width - 24:
                p.drawText(x + 3, 10, str(1 + round(n*every/(4*beat))))
            n += 1
        start = 0.0
        for i, (name, length) in enumerate(zip(self.names, self.lengths)):
            left = self.x_of(start)
            r = QRect(left, 13, max(1, self.x_of(start + length) - left - 1), height - 13)
            p.fillRect(r, QColor("#3a3f55" if i % 2 else "#2d3246"))
            p.setPen(QColor("#e3e5ef"))
            p.drawText(r.adjusted(4, 0, -2, 0), Qt.AlignVCenter, f"{i + 1} {name}  {length:.1f}s")
            start += length
        for share in self.keys:
            p.fillRect(int(share*(width - 3)), height - 7, 3, 7, QColor("#ffd75e"))
        p.fillRect(int(self.position*(width - 2)), 0, 2, height, QColor("#bffc81"))

    def mousePressEvent(self, event):
        x = event.position().x()
        self.dragged = self.cut_at(x)
        if self.dragged is None:
            self.scrub(x)
            total = 0.0
            for i, length in enumerate(self.lengths):
                total += length
                if x < self.x_of(total):
                    self.picked.emit(i)
                    break

    def scrub(self, x):
        self.seek.emit(int(1000*min(.999, max(0, x/max(1, self.width())))))

    def mouseMoveEvent(self, event):
        x = event.position().x()
        if not event.buttons():
            self.setCursor(Qt.SizeHorCursor if self.cut_at(x) is not None else Qt.ArrowCursor)
        elif self.dragged is None:
            self.scrub(x)
        else:
            # Cuts snap to half beats.
            step = 30/self.bpm
            self.cut.emit(self.dragged, round(x/max(1, self.width() - 2)*self.seconds/step)*step)

    def mouseReleaseEvent(self, _event):
        self.dragged = None
