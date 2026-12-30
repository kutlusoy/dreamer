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
    """The inputs of the timeline as equal slots. Click or drag to move the playhead."""
    seek = Signal(int)

    def __init__(self):
        super().__init__()
        self.setFixedHeight(30)
        self.names = []
        self.position = 0.0
        self.keys = []

    def set_state(self, names, position, keys=()):
        self.names, self.position, self.keys = names, position, keys
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        width, height = self.width(), self.height()
        p.fillRect(self.rect(), QColor("#101219"))
        for i, name in enumerate(self.names):
            r = QRect(i*width//len(self.names), 0, max(1, width//len(self.names) - 1), height)
            p.fillRect(r, QColor("#3a3f55" if i % 2 else "#2d3246"))
            p.setPen(QColor("#e3e5ef"))
            p.drawText(r.adjusted(4, 0, -2, 0), Qt.AlignVCenter, f"{i + 1} {name}")
        for share in self.keys:
            p.fillRect(int(share*(width - 3)), height - 7, 3, 7, QColor("#ffd75e"))
        p.fillRect(int(self.position*(width - 2)), 0, 2, height, QColor("#bffc81"))

    def mousePressEvent(self, event):
        self.seek.emit(int(1000*min(.999, max(0, event.position().x()/max(1, self.width())))))

    mouseMoveEvent = mousePressEvent
