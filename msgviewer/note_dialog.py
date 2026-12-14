from PyQt5.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QTextEdit, QPushButton, QCheckBox, QGroupBox
from tag_manager import TagManager
import os
import re

class NoteDialog(QDialog):
    def __init__(self, parent, file_path):
        super().__init__(parent)
        self.file_path = file_path
        self.filename = os.path.splitext(os.path.basename(file_path))[0]
        self.tag_manager = TagManager(os.path.join(os.path.dirname(__file__), "MyNotesAnnotations"))
        self.note_file = os.path.join(os.path.dirname(__file__), "MyNotesAnnotations", f"{self.filename}_note.txt")
        self.setWindowTitle(f"Note for {self.filename}")
        self.initUI()

    def initUI(self):
        layout = QVBoxLayout()

        # Note Text
        self.note_text = QTextEdit()
        self.note_text.setPlaceholderText("Enter your note here...")
        layout.addWidget(self.note_text)

        # Tag Checkboxes
        tag_group = QGroupBox("Tags")
        tag_layout = QVBoxLayout()
        self.tag_checkboxes = {}
        for tag in self.tag_manager.get_tags():
            cb = QCheckBox(tag)
            self.tag_checkboxes[tag] = cb
            tag_layout.addWidget(cb)
        tag_group.setLayout(tag_layout)
        layout.addWidget(tag_group)

        # Buttons
        btn_layout = QHBoxLayout()
        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self.save_note)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        delete_btn = QPushButton("Delete")
        delete_btn.clicked.connect(self.delete_note)
        btn_layout.addWidget(save_btn)
        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(delete_btn)
        layout.addLayout(btn_layout)

        self.setLayout(layout)
        self.load_note()

    def load_note(self):
        if os.path.exists(self.note_file):
            with open(self.note_file, "r", encoding="utf-8") as f:
                content = f.read()
            # Extract tags
            tag_section = re.search(r"\[Tags:.*?\]", content)
            if tag_section:
                tags = [t.strip() for t in tag_section.group(0)[6:-1].split(",") if t.strip()]
                content = content.replace(tag_section.group(0), "").rstrip()
                for tag in tags:
                    if tag in self.tag_checkboxes:
                        self.tag_checkboxes[tag].setChecked(True)
            self.note_text.setPlainText(content)

    def save_note(self):
        note_content = self.note_text.toPlainText().strip()
        selected_tags = [tag for tag, cb in self.tag_checkboxes.items() if cb.isChecked()]
        if note_content or selected_tags:
            with open(self.note_file, "w", encoding="utf-8") as f:
                f.write(note_content)
                if selected_tags:
                    f.write(f"\n[Tags: {', '.join(selected_tags)}]")
            self.accept()
        else:
            self.delete_note()

    def delete_note(self):
        if os.path.exists(self.note_file):
            os.remove(self.note_file)
        self.accept()