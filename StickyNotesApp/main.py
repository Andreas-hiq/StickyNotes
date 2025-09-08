import sys
import os
import json
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QPushButton, QListWidget, QTextEdit, QListWidgetItem
)
from PySide6.QtCore import Qt, QPoint, QEvent
from PySide6.QtGui import QColor, QTextCursor, QFont

# Import for frosted glass effect on Windows
import platform
FROSTED_GLASS_AVAILABLE = False
if platform.system() == 'Windows':
    try:
        from PySide6.QtWinExtras import QtWin
        FROSTED_GLASS_AVAILABLE = True
    except ImportError:
        print("QtWinExtras not found. Frosted glass effect will be disabled.")

STYLESHEET = """
#MainWindow {
    background-color: #2E4034;
}

#NoteWindowContainer {
    background-color: rgba(230, 230, 230, 220);
    border-radius: 8px;
    border: 3px solid transparent;
}

#NoteWindowContainer[pinned="true"] {
    border: 3px outset rgba(245, 245, 245, 220);
}

#DragHandle {
    background-color: rgba(200, 200, 200, 200);
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
}

QListWidget {
    background-color: #3C5042;
    color: white;
    border: none;
    font-size: 11pt;
    padding: 5px;
}

QListWidget::item {
    padding: 8px;
}

QListWidget::item:selected {
    background-color: #4A6853;
}

QTextEdit {
    background-color: transparent;
    color: black;
    border: none;
    font-size: 11pt;
}

#NoteWindowContainer[pinned="true"] QTextEdit {
    font-size: 10pt;
    background-color: rgba(215, 215, 215, 220);
    border: 3px inset #C0C0C0;
}

QPushButton {
    background-color: #4A6853;
    color: white;
    border: none;
    padding: 8px 16px;
    border-radius: 4px;
    font-size: 10pt;
}

QPushButton:hover {
    background-color: #5A7863;
}

QPushButton:pressed {
    background-color: #3A5843;
}

#NoteButton {
    background-color: rgba(200, 200, 200, 180);
    color: black;
    min-width: 60px;
}

#NoteButton:hover {
    background-color: rgba(210, 210, 210, 200);
}

#NoteButton:pressed {
    background-color: rgba(190, 190, 190, 180);
}

#BoldButton {
    font-weight: bold;
    min-width: 40px;
}
"""

class NoteWindow(QWidget):
    def __init__(self, app, filename=None, position=None):
        super().__init__()
        self.app = app
        self.filename = filename
        self.is_pinned = False
        self.is_dragging = False
        self.drag_position = QPoint()

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)

        self.container = QWidget(self)
        self.container.setObjectName("NoteWindowContainer")
        
        self.container_layout = QVBoxLayout(self.container)
        self.container_layout.setContentsMargins(0, 0, 0, 10)
        self.container_layout.setSpacing(0)

        self.drag_handle = QWidget()
        self.drag_handle.setObjectName("DragHandle")
        self.drag_handle.setFixedHeight(25)
        self.container_layout.addWidget(self.drag_handle)

        self.text_area = QTextEdit()
        self.text_area.setContentsMargins(10, 10, 10, 0)
        self.container_layout.addWidget(self.text_area)

        button_layout = QHBoxLayout()
        button_layout.setContentsMargins(10, 0, 10, 0)
        self.save_button = QPushButton("Save")
        self.pin_button = QPushButton("Pin")
        self.bold_button = QPushButton("B")
        self.bold_button.setObjectName("BoldButton")
        self.close_button = QPushButton("Close")
        
        for btn in [self.save_button, self.pin_button, self.bold_button, self.close_button]:
            btn.setObjectName("NoteButton")
            button_layout.addWidget(btn)

        self.container_layout.addLayout(button_layout)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(self.container)
        self.setLayout(main_layout)

        self.save_button.clicked.connect(self.save_note)
        self.pin_button.clicked.connect(self.toggle_pin)
        self.bold_button.clicked.connect(self.toggle_bold)
        self.close_button.clicked.connect(self.close)

        if self.filename:
            self.load_note_content()

        if position:
            self.move(QPoint(position['x'], position['y']))
            self.pin_note(initial_pin=True)
        else:
            self.resize(300, 300)

        if FROSTED_GLASS_AVAILABLE:
            QtWin.extendFrameIntoClientArea(self, -1, -1, -1, -1)

    def save_note(self):
        content = self.text_area.toHtml() # Save as HTML to preserve formatting
        if not self.filename:
            first_line = self.text_area.toPlainText().split('\n')[0]
            self.filename = f"{first_line.strip()}.html" if first_line.strip() else "untitled.html"
            self.filename = "".join([c for c in self.filename if c.isalpha() or c.isdigit() or c in (' ', '.', '_')]).rstrip()
            if not self.filename:
                self.filename = "untitled.html"

        filepath = os.path.join(self.app.notes_dir, self.filename)
        with open(filepath, "w", encoding='utf-8') as f:
            f.write(content)
        self.app.update_notes_list()

    def load_note_content(self):
        filepath = os.path.join(self.app.notes_dir, self.filename)
        try:
            with open(filepath, "r", encoding='utf-8') as f:
                content = f.read()
            self.text_area.setHtml(content)
        except FileNotFoundError:
            self.text_area.setPlainText("Note file not found.")

    def toggle_pin(self):
        if self.is_pinned:
            self.unpin_note()
        else:
            self.pin_note()

    def pin_note(self, initial_pin=False):
        if not self.filename:
            self.save_note()
        
        if not initial_pin:
            self.app.add_pinned_note(self.filename, {"x": self.pos().x(), "y": self.pos().y()})
        
        self.is_pinned = True
        self.pin_button.setText("Unpin")
        self.container.setProperty("pinned", True)
        self.style().unpolish(self.container)
        self.style().polish(self.container)

    def unpin_note(self):
        self.app.remove_pinned_note(self.filename)
        self.is_pinned = False
        self.pin_button.setText("Pin")
        self.container.setProperty("pinned", False)
        self.style().unpolish(self.container)
        self.style().polish(self.container)

    def toggle_bold(self):
        cursor = self.text_area.textCursor()
        char_format = cursor.charFormat()
        font_weight = char_format.fontWeight()

        if font_weight == QFont.Bold:
            char_format.setFontWeight(QFont.Normal)
        else:
            char_format.setFontWeight(QFont.Bold)

        cursor.mergeCharFormat(char_format)
        self.text_area.mergeCurrentCharFormat(char_format)

    def mousePressEvent(self, event):
        if not self.is_pinned and self.drag_handle.underMouse():
            self.is_dragging = True
            self.drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if not self.is_pinned and self.is_dragging and event.buttons() == Qt.LeftButton:
            self.move(event.globalPosition().toPoint() - self.drag_position)
            event.accept()

    def mouseReleaseEvent(self, event):
        self.is_dragging = False
        event.accept()

class StickyNotesApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Sticky Notes")
        self.setObjectName("MainWindow")
        self.setMinimumSize(350, 450)
        self.windows = []

        self.notes_dir = "notes"
        if not os.path.exists(self.notes_dir):
            os.makedirs(self.notes_dir)

        self.config_file = "config.json"
        self.pinned_notes = self.load_pinned_notes()

        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.layout = QVBoxLayout(self.central_widget)

        self.notes_list_widget = QListWidget()
        self.notes_list_widget.itemDoubleClicked.connect(self.load_note)
        self.layout.addWidget(self.notes_list_widget)

        button_layout = QHBoxLayout()
        self.new_note_button = QPushButton("New Note")
        self.load_note_button = QPushButton("Load Note")
        self.delete_button = QPushButton("Delete Note")
        self.refresh_button = QPushButton("Refresh")
        button_layout.addWidget(self.new_note_button)
        button_layout.addWidget(self.load_note_button)
        button_layout.addWidget(self.delete_button)
        button_layout.addWidget(self.refresh_button)
        self.layout.addLayout(button_layout)

        self.new_note_button.clicked.connect(self.new_note)
        self.load_note_button.clicked.connect(self.load_note)
        self.delete_button.clicked.connect(self.delete_note)
        self.refresh_button.clicked.connect(self.update_notes_list)

        self.update_notes_list()
        self.open_pinned_notes()

    def new_note(self):
        note_win = NoteWindow(self)
        note_win.show()
        self.windows.append(note_win)

    def load_note(self):
        selected_item = self.notes_list_widget.currentItem()
        if selected_item:
            note_win = NoteWindow(self, filename=selected_item.text())
            note_win.show()
            self.windows.append(note_win)

    def delete_note(self):
        selected_item = self.notes_list_widget.currentItem()
        if not selected_item:
            return

        filename = selected_item.text()
        filepath = os.path.join(self.notes_dir, filename)

        if os.path.exists(filepath):
            os.remove(filepath)

        self.remove_pinned_note(filename)
        self.update_notes_list()

    def update_notes_list(self):
        self.notes_list_widget.clear()
        try:
            for filename in os.listdir(self.notes_dir):
                if filename.endswith(".html"):
                    self.notes_list_widget.addItem(QListWidgetItem(filename))
        except FileNotFoundError:
            pass

    def load_pinned_notes(self):
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, "r") as f:
                    return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return []
        return []

    def open_pinned_notes(self):
        for note_info in self.pinned_notes:
            note_win = NoteWindow(self, filename=note_info["filename"], position=note_info["position"])
            note_win.show()
            self.windows.append(note_win)

    def add_pinned_note(self, filename, position):
        self.pinned_notes = [p for p in self.pinned_notes if p['filename'] != filename]
        self.pinned_notes.append({"filename": filename, "position": position})
        self.save_pinned_notes()

    def remove_pinned_note(self, filename):
        self.pinned_notes = [p for p in self.pinned_notes if p['filename'] != filename]
        self.save_pinned_notes()

    def save_pinned_notes(self):
        with open(self.config_file, "w") as f:
            json.dump(self.pinned_notes, f, indent=4)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLESHEET)
    main_win = StickyNotesApp()
    main_win.show()
    sys.exit(app.exec())