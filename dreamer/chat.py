"""The Assistant tab: talk to a local model that edits the page."""
import threading
from queue import Empty, Queue

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget

from dreamer import assistant


class Request(QPlainTextEdit):
    send = Signal()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Return, Qt.Key_Enter) and not event.modifiers() & Qt.ShiftModifier:
            self.send.emit()
        else:
            super().keyPressEvent(event)


class AssistantPanel(QWidget):
    def __init__(self, current_page, apply_page):
        super().__init__()
        self.current_page, self.apply_page = current_page, apply_page
        self.history = []
        self.results = Queue()
        self.running = 0
        self.ticket = 0
        layout = QVBoxLayout(self)
        line = QHBoxLayout()
        layout.addLayout(line)
        self.kind = QComboBox()
        self.kind.addItems(list(assistant.SERVERS))
        self.kind.currentTextChanged.connect(self.change_server)
        line.addWidget(self.kind)
        self.address = QLineEdit(assistant.SERVERS["Ollama"])
        line.addWidget(self.address, 1)
        line.addWidget(QLabel("Model"))
        self.model = QComboBox()
        self.model.setEditable(True)
        self.model.setMinimumWidth(190)
        line.addWidget(self.model)
        find = QPushButton("Find models")
        find.clicked.connect(lambda: self.find_models())
        line.addWidget(find)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setPlaceholderText(
            "A model on your computer builds and changes the demo for you, for example:\n"
            "  build a night scene with a glowing ring, sparks and the title HELLO\n"
            "  make the camera circle slower and add a choir\n\n"
            "Start Ollama, LM Studio or a llama.cpp server, press Find models and write below.\n"
            "Undo (Ctrl+Z) takes back a change. Larger models follow the format better.")
        layout.addWidget(self.log, 1)
        line = QHBoxLayout()
        layout.addLayout(line)
        self.request = Request()
        self.request.setPlaceholderText("What should change? Enter sends, Shift+Enter starts a line.")
        self.request.setFixedHeight(70)
        self.request.send.connect(self.send)
        line.addWidget(self.request, 1)
        self.button = QPushButton("Send")
        self.button.setObjectName("accent")
        self.button.clicked.connect(lambda: self.cancel() if self.running else self.send())
        line.addWidget(self.button)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.collect)

    def change_server(self, kind):
        self.address.setText(assistant.SERVERS[kind])
        self.model.clear()

    def say(self, who, text):
        self.log.appendPlainText(f"{who}: {text}\n" if who else text)

    def start(self, job, done):
        """Run job in the background. A daemon thread never keeps the program open."""
        self.ticket += 1
        ticket = self.ticket
        self.running = ticket
        self.button.setText("Stop")

        def work():
            try:
                self.results.put((ticket, done, job(), None))
            except Exception as exc:
                self.results.put((ticket, done, None, exc))

        threading.Thread(target=work, daemon=True).start()
        self.timer.start(100)

    def finish(self):
        self.running = 0
        self.button.setText("Send")
        self.timer.stop()

    def cancel(self):
        self.finish()
        self.say("", "Stopped waiting. The answer will be ignored.")

    def collect(self):
        while True:
            try:
                ticket, done, result, error = self.results.get_nowait()
            except Empty:
                return
            if ticket is None:
                if result == self.running:
                    self.say("", error)
                continue
            if ticket != self.running:
                continue
            self.finish()
            if error:
                self.say("Problem", str(error))
            else:
                done(result)

    def find_models(self):
        if self.running:
            return
        kind, address = self.kind.currentText(), self.address.text()

        def show(names):
            self.model.clear()
            self.model.addItems(names)
            self.say("", f"{len(names)} models found." if names else "The server has no models yet.")

        self.start(lambda: assistant.models(kind, address), show)

    def send(self):
        text = self.request.toPlainText().strip()
        kind, address, model = self.kind.currentText(), self.address.text(), self.model.currentText().strip()
        if self.running or not text:
            return
        if not model:
            self.say("", "Choose a model first, Find models lists them.")
            return
        self.request.clear()
        self.say("You", text)
        page, history = self.current_page(), list(self.history[-6:])
        ticket = self.ticket + 1

        def job():
            return assistant.ask(page, text, lambda messages: assistant.chat(kind, address, model, messages),
                                 history, lambda note: self.results.put((None, None, ticket, note)))

        def done(result):
            new, reply = result
            if self.current_page() is not page:
                self.say("", "You edited while the model worked. Undo brings your version back.")
            self.history += [dict(role="user", content=text), dict(role="assistant", content=reply)]
            self.say(model, reply)
            if new != self.current_page():
                self.apply_page(new)

        self.say("", "Waiting for the model…")
        self.start(job, done)
