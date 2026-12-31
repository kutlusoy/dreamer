"""The block page: place, move, resize and switch operator blocks.

Mouse and keys follow the page window of Werkkzeug3.
"""
from PySide6.QtCore import QEvent, QPoint, QRect, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QMenu, QScrollArea, QWidget

from dreamer import document, operators, page as pages

COLORS = dict(source="#2f6f8f", effect="#5b4a8a", texture="#1f7a72", shape="#3f7a4a", mesh="#2f7d5f", modify="#8a6a2f",
              scene="#80505f", render="#9a3f3f", link="#6b6b2a", timeline="#55606f")
CATEGORIES = ("source", "effect", "texture", "shape", "mesh", "modify", "scene", "render", "link", "timeline")


class BlockGrid(QWidget):
    """Blocks read the blocks in the row above that overlap them, left to right."""
    selected = Signal()
    edit = Signal(object, object)
    show_block = Signal(object)
    message = Signal(str)
    maximize = Signal()
    open_page = Signal(str)
    names_wanted = Signal()

    def __init__(self):
        super().__init__()
        self.page = pages.new_page()
        self.current = document.MAIN
        self.jumps = []
        self.chosen = set()
        self.cursor = (2, 0)
        self.shown = self.fault = None
        self.clip = []
        self.zoom = 1.0
        self.drag = None
        self.inputs = []
        self.back = []
        self.before_overview = None
        self.setContextMenuPolicy(Qt.PreventContextMenu)
        self.catalogue = operators.catalogue()
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMouseTracking(True)

    @property
    def cell(self):
        return max(1, round(44*self.zoom)), max(14, round(28*self.zoom))

    def set_page(self, page, fault=None, shown=None):
        if shown != self.shown:
            self.back = (self.back + [self.shown])[-50:]
        self.page, self.fault, self.shown = page, fault, shown
        self.inputs = document.connect(page["blocks"])
        if self.current not in pages.page_names(page):
            self.current = pages.page_names(page)[0]
        self.chosen = {i for i in self.chosen if i < len(page["blocks"]) and self.here(page["blocks"][i])}
        self.resize_to_fit()
        self.update()

    def here(self, block):
        return document.page_of(block) == self.current

    def visible_blocks(self):
        return [(i, b) for i, b in enumerate(self.page["blocks"]) if self.here(b)]

    def set_current(self, name):
        if name != self.current:
            self.current, self.chosen = name, set()
            self.resize_to_fit()
            self.update()
            self.selected.emit()

    def resize_to_fit(self):
        w, h = self.cell
        blocks = [b for _, b in self.visible_blocks()]
        right = max((b["x"] + b["width"] for b in blocks), default=0)
        bottom = max((b["y"] + 1 for b in blocks), default=0)
        area = self.parent().size() if self.parent() else self.size()
        self.resize(max(area.width(), (right + 24)*w), max(area.height(), (bottom + 8)*h))

    def rect_of(self, block, dx=0, dy=0, dw=0):
        w, h = self.cell
        return QRect((block["x"] + dx)*w, (block["y"] + dy)*h, max(1, block["width"] + dw)*w, h)

    def paintEvent(self, event):
        p = QPainter(self)
        w, h = self.cell
        area = event.rect()
        p.fillRect(area, QColor("#101219"))
        p.setPen(QColor("#1d212c"))
        for x in range(area.left()//w*w, area.right() + 1, w) if w >= 8 else ():
            p.drawLine(x, area.top(), x, area.bottom())
        for y in range(area.top()//h*h, area.bottom() + 1, h):
            p.drawLine(area.left(), y, area.right(), y)
        font = QFont(self.font())
        font.setPixelSize(max(8, round(12*self.zoom)))
        p.setFont(font)
        feeding = {n for i in self.chosen for n in self.inputs[i]}
        for i, block in self.visible_blocks():
            dx, dy, dw = self.offset(i)
            r = self.rect_of(block, dx, dy, dw)
            if r.intersects(area):
                self.draw(p, i, block, r.adjusted(1, 1, -1, -1), i in feeding)
        x, y = self.cursor
        p.setPen(QPen(QColor("#bffc81"), 1, Qt.DotLine))
        p.setBrush(Qt.NoBrush)
        p.drawRect(x*w, y*h, 3*w - 1, h - 1)

    def draw(self, p, i, block, r, feeds):
        color = QColor(COLORS[self.catalogue[block["type"]]["category"]])
        if block.get("hidden"):
            color.setAlpha(60)
        p.setClipRect(r)
        p.fillRect(r, color.darker(220) if block.get("bypass") else color)
        if block.get("bypass"):
            p.fillRect(r, QColor(255, 255, 255, 35))
        border = ("#ff5050" if i == self.fault else "#ffffff" if i in self.chosen
                  else "#ffd75e" if feeds else None)
        if border:
            p.setPen(QPen(QColor(border), 2))
            p.drawRect(r.adjusted(1, 1, -1, -1))
        p.fillRect(r.right() - 4, r.top() + 4, 2, r.height() - 8, QColor(255, 255, 255, 110))
        label = block.get("name") or block["type"]
        if block["type"] == "load":
            label = "< " + (block.get("params", {}).get("from") or "load")
        if any(isinstance(v, dict) for v in block.get("params", {}).values()):
            label += " ~"
        if i == self.shown:
            label = "▶ " + label
        p.setPen(QColor("#9aa0b4" if block.get("hidden") else "#f4f5fa"))
        # Narrow blocks show as much of the name as fits.
        text = r.adjusted(3, 0, -5, 0)
        # Keep the name of a wide block in view while the page is scrolled.
        text.setLeft(max(text.left(), min(self.visibleRegion().boundingRect().left() + 3, text.right() - 60)))
        p.drawText(text, Qt.AlignVCenter | Qt.AlignLeft, label)
        p.setClipping(False)

    def offset(self, i):
        if not self.drag or i not in self.chosen:
            return 0, 0, 0
        mode, _, dx, dy = self.drag
        return (dx, dy, 0) if mode == "move" else (0, 0, dx)

    def cell_at(self, pos):
        w, h = self.cell
        return max(0, int(pos.x())//w), max(0, int(pos.y())//h)

    def block_at(self, pos):
        return pages.at(self.page, *self.cell_at(pos), self.current)

    def on_edge(self, i, pos):
        return i is not None and self.rect_of(self.page["blocks"][i]).right() - pos.x() <= 8

    def select(self, chosen):
        self.chosen = set(chosen)
        self.update()
        self.selected.emit()

    def mousePressEvent(self, event):
        self.setFocus()
        pos, button = event.position(), event.button()
        if button == Qt.MiddleButton:
            self.drag = ("scroll", event.globalPosition().toPoint(), 0, 0)
            return
        i = self.block_at(pos)
        self.cursor = self.cell_at(pos)
        control, shift = event.modifiers() & Qt.ControlModifier, event.modifiers() & Qt.ShiftModifier
        if i is None:
            self.select(self.chosen if control or shift else ())
            if button == Qt.LeftButton:
                self.drag = ("rect", self.cursor, 0, 0)
            return
        if shift:
            self.select(self.chosen ^ {i})
            return
        if i not in self.chosen:
            self.select(self.chosen | {i} if control else {i})
        if button == Qt.RightButton:
            self.select({i})
            self.drag = ("resize", self.cell_at(pos), 0, 0)
        elif self.on_edge(i, pos):
            self.select({i})
            self.drag = ("resize", self.cell_at(pos), 0, 0)
        else:
            self.drag = ("copy" if control else "move", self.cell_at(pos), 0, 0)

    def mouseMoveEvent(self, event):
        pos = event.position()
        if not self.drag:
            self.setCursor(Qt.SizeHorCursor if self.on_edge(self.block_at(pos), pos) else Qt.ArrowCursor)
            return
        mode, start, *_ = self.drag
        if mode == "scroll":
            now = event.globalPosition().toPoint()
            self.scroll_by(start - now)
            self.drag = (mode, now, 0, 0)
            return
        x, y = self.cell_at(pos)
        self.drag = (mode, start, x - start[0], y - start[1])
        self.update()

    def mouseReleaseEvent(self, event):
        if not self.drag:
            if event.button() == Qt.RightButton:
                self.menu().exec(event.globalPosition().toPoint())
            return
        mode, start, dx, dy = self.drag
        self.drag = None
        if mode == "resize" and dx:
            i = min(self.chosen)
            width = max(1, self.page["blocks"][i]["width"] + dx)
            self.apply(lambda: (pages.update(self.page, i, width=width), self.chosen))
        elif mode == "move" and (dx or dy):
            self.shift(dx, dy)
        elif mode == "copy" and (dx or dy):
            blocks = [self.page["blocks"][i] for i in sorted(self.chosen)]
            x, y = min(b["x"] for b in blocks) + dx, min(b["y"] for b in blocks) + dy
            self.apply(lambda: pages.paste(self.page, blocks, max(0, x), max(0, y), self.current))
        elif mode == "rect" and (dx or dy):
            self.select(self.chosen | self.inside(start, dx, dy))
        elif event.button() == Qt.RightButton:
            self.menu().exec(event.globalPosition().toPoint())
        self.update()

    def inside(self, start, dx, dy):
        left, right = sorted((start[0], start[0] + dx))
        top, bottom = sorted((start[1], start[1] + dy))
        return {i for i, b in self.visible_blocks()
                if top <= b["y"] <= bottom and b["x"] <= right and b["x"] + b["width"] > left}

    def mouseDoubleClickEvent(self, event):
        i = self.block_at(event.position())
        if i is None:
            self.drag = None
            self.cursor = self.cell_at(event.position())
            self.menu().exec(event.globalPosition().toPoint())
        else:
            self.show_block.emit(i)

    def scroll_area(self):
        area = self.parent().parent() if self.parent() else None
        return area if isinstance(area, QScrollArea) else None

    def scroll_by(self, delta: QPoint):
        area = self.scroll_area()
        if area:
            area.horizontalScrollBar().setValue(area.horizontalScrollBar().value() + delta.x())
            area.verticalScrollBar().setValue(area.verticalScrollBar().value() + delta.y())

    def overview(self):
        """Toggle a far zoomed out view. The cursor stays in view."""
        area = self.scroll_area()
        if self.before_overview is None:
            right = max((b["x"] + b["width"] for _, b in self.visible_blocks()), default=1)
            self.before_overview = self.zoom
            self.zoom = max(.02, min(self.zoom, (area.viewport().width() if area else 900)/((right + 4)*44)))
        else:
            self.zoom, self.before_overview = self.before_overview, None
        self.resize_to_fit()
        self.update()
        if area:
            w, h = self.cell
            area.ensureVisible(self.cursor[0]*w, self.cursor[1]*h, 200, 60)

    def wheelEvent(self, event):
        if not event.modifiers() & Qt.ControlModifier:
            event.ignore()
            return
        self.zoom = min(2.5, max(.02, self.zoom*(1.15 if event.angleDelta().y() > 0 else 1/1.15)))
        self.resize_to_fit()
        self.update()

    def menu(self):
        menu = QMenu(self)
        for number, category in enumerate(CATEGORIES[:-1], 1):
            self.fill(menu.addMenu(f"Add {category}\t{number}"), category)
        self.fill(menu.addMenu("Add timeline"), "timeline")
        if self.chosen:
            menu.addSeparator()
            for label, action in (("Show this block\tS", self.show_chosen), ("Bypass\tB", lambda: self.toggle("bypass")),
                                  ("Hide\tH", lambda: self.toggle("hidden")), ("Duplicate\tCtrl+D", self.duplicate),
                                  ("Copy\tC", self.copy), ("Cut\tX", self.cut),
                                  ("Delete\tDel", self.delete),
                                  ("Select inputs\tI", self.select_inputs), ("Go to loaded block\tg", self.goto_link),
                                  ("Find load blocks\tR", self.find_references)):
                menu.addAction(label).triggered.connect(lambda _=False, run=action: run())
        if self.clip:
            menu.addAction("Paste\tV").triggered.connect(lambda _=False: self.paste())
        return menu

    def fill(self, menu, category):
        for name, spec in self.catalogue.items():
            if spec["category"] == category:
                action = menu.addAction(name)
                action.setToolTip(spec["description"])
                action.triggered.connect(lambda _=False, kind=name: self.add(kind))
        return menu

    def popup(self, menu):
        menu.exec(self.mapToGlobal(self.rect_of(dict(x=self.cursor[0], y=self.cursor[1], width=1)).bottomLeft()))

    def apply(self, change):
        try:
            page, chosen = change()
        except ValueError as exc:
            self.message.emit(str(exc))
            return
        self.edit.emit(page, set(chosen))

    def add(self, kind):
        def change():
            page, i = pages.add(self.page, kind, *self.cursor, name=self.current)
            return page, {i}
        self.apply(change)

    def shift(self, dx, dy):
        if self.chosen:
            self.apply(lambda: (pages.move(self.page, self.chosen, dx, dy), self.chosen))

    def toggle(self, flag):
        if not self.chosen:
            return
        value = not all(self.page["blocks"][i].get(flag) for i in self.chosen)

        def change():
            page = self.page
            for i in self.chosen:
                page = pages.update(page, i, **{flag: value})
            return page, self.chosen
        self.apply(change)

    def delete(self):
        if not self.chosen:
            return
        if len(self.chosen) == len(self.page["blocks"]):
            self.message.emit("A page needs at least one block")
            return
        self.shown = None
        self.show_block.emit(None)
        self.apply(lambda: (pages.delete(self.page, self.chosen), ()))

    def copy(self):
        self.clip = [dict(self.page["blocks"][i]) for i in sorted(self.chosen)]

    def cut(self):
        self.copy()
        self.delete()

    def paste(self):
        if self.clip:
            self.apply(lambda: pages.paste(self.page, self.clip, *self.cursor, self.current))

    def duplicate(self):
        if not self.chosen:
            return
        self.copy()
        blocks = [self.page["blocks"][i] for i in self.chosen]
        right = max(b["x"] + b["width"] for b in blocks)
        self.cursor = (right, min(b["y"] for b in blocks))
        self.paste()

    def jump(self, i):
        """Open the page of block i, select it and remember where we came from."""
        self.jumps = (self.jumps + [(self.current, set(self.chosen))])[-50:]
        self.goto(i)

    def goto(self, i):
        name = document.page_of(self.page["blocks"][i])
        self.set_current(name)
        self.open_page.emit(name)
        self.select({i})
        self.cursor = (self.page["blocks"][i]["x"], self.page["blocks"][i]["y"])
        self.reveal(i)

    def goto_link(self):
        """From a load block to what it loads."""
        if len(self.chosen) != 1:
            return
        block = self.page["blocks"][min(self.chosen)]
        target = document.named(self.page["blocks"]).get(block.get("params", {}).get("from"))
        if target is None:
            self.message.emit("Select a load block that names an existing block")
        else:
            self.jump(target)

    def find_references(self):
        """Step through the load blocks that read the selected one."""
        if len(self.chosen) != 1:
            return
        block = self.page["blocks"][min(self.chosen)]
        name = block.get("params", {}).get("from") if block["type"] == "load" else block.get("name")
        found = pages.references(self.page, name) if name else []
        if not found:
            self.message.emit("No load block reads this one")
            return
        i = min(self.chosen)
        self.jump(next((n for n in found if n > i), found[0]))
        self.message.emit(f"{len(found)} load blocks read {name}")

    def go_back(self):
        """Return from a jump, otherwise show the block that was on screen before."""
        if self.jumps:
            name, chosen = self.jumps.pop()
            if name in pages.page_names(self.page):
                self.set_current(name)
                self.open_page.emit(name)
                self.select({i for i in chosen if i < len(self.page["blocks"])})
                if self.chosen:
                    self.reveal(min(self.chosen))
        elif self.back:
            i = self.back.pop()
            if i is None or i < len(self.page["blocks"]):
                self.show_block.emit(i)
                self.back.pop()

    def show_chosen(self):
        if len(self.chosen) == 1:
            self.show_block.emit(min(self.chosen))

    def select_inputs(self):
        found = {n for i in self.chosen for n in self.inputs[i]}
        if found:
            self.select(found)

    def reveal(self, i):
        area = self.scroll_area()
        if area:
            c = self.rect_of(self.page["blocks"][i]).center()
            area.ensureVisible(c.x(), c.y(), 120, 60)

    def event(self, event):
        if event.type() == QEvent.KeyPress and event.key() == Qt.Key_Tab:
            self.maximize.emit()
            return True
        return super().event(event)

    def keyPressEvent(self, event):
        key, ctrl = event.key(), event.modifiers() & Qt.ControlModifier
        arrows = {Qt.Key_Left: (-1, 0), Qt.Key_Right: (1, 0), Qt.Key_Up: (0, -1), Qt.Key_Down: (0, 1)}
        actions = {Qt.Key_X: self.cut, Qt.Key_C: self.copy, Qt.Key_V: self.paste, Qt.Key_Delete: self.delete,
                   Qt.Key_B: lambda: self.toggle("bypass"), Qt.Key_H: lambda: self.toggle("hidden"),
                   Qt.Key_S: self.show_chosen, Qt.Key_T: lambda: self.show_block.emit(None),
                   Qt.Key_I: self.select_inputs, Qt.Key_Y: self.overview, Qt.Key_Backspace: self.go_back,
                   Qt.Key_R: self.find_references,
                   Qt.Key_A: lambda: self.popup(self.menu())}
        for number, category in enumerate(CATEGORIES[:-1]):
            actions[Qt.Key_1 + number] = lambda c=category: self.popup(self.fill(QMenu(self), c))
        control_actions = {Qt.Key_X: self.cut, Qt.Key_C: self.copy, Qt.Key_V: self.paste, Qt.Key_D: self.duplicate,
                           Qt.Key_A: lambda: self.select(i for i, _ in self.visible_blocks())}
        if key == Qt.Key_G and not ctrl:
            (self.names_wanted.emit if event.modifiers() & Qt.ShiftModifier else self.goto_link)()
        elif key in arrows:
            dx, dy = arrows[key]
            if self.chosen:
                self.shift(dx, dy)
            else:
                self.cursor = (max(0, self.cursor[0] + dx), max(0, self.cursor[1] + dy))
                self.update()
        elif key in (control_actions if ctrl else actions):
            (control_actions if ctrl else actions)[key]()
        else:
            super().keyPressEvent(event)
