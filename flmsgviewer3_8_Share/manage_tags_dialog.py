from PyQt5.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem, QPushButton, QLineEdit, QMessageBox, QCheckBox
from PyQt5.QtCore import Qt

class ManageTagsDialog(QDialog):
    def __init__(self, tag_manager, parent=None):
        super().__init__(parent)
        self.tag_manager = tag_manager
        self.setWindowTitle("Manage Tags")
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        self.tag_list = QListWidget()
        self.update_tag_list()
        layout.addWidget(self.tag_list)
        self.tag_input = QLineEdit()
        self.tag_input.setPlaceholderText("Enter new tag name or edit selected tag")
        layout.addWidget(self.tag_input)
        button_layout = QHBoxLayout()
        self.create_btn = QPushButton("Create")
        self.edit_btn = QPushButton("Edit")
        self.delete_btn = QPushButton("Delete")
        self.close_btn = QPushButton("Close")
        self.create_btn.clicked.connect(self.create_tag)
        self.edit_btn.clicked.connect(self.edit_tag)
        self.delete_btn.clicked.connect(self.delete_tag)
        self.close_btn.clicked.connect(self.reject)
        self.create_btn.setToolTip("Create a new tag with the name entered above")
        self.edit_btn.setToolTip("Edit the selected tag to the name entered above (select exactly one tag)")
        self.delete_btn.setToolTip("Delete all selected tags")
        self.close_btn.setToolTip("Close the dialog without saving changes")
        button_layout.addWidget(self.create_btn)
        button_layout.addWidget(self.edit_btn)
        button_layout.addWidget(self.delete_btn)
        button_layout.addWidget(self.close_btn)
        layout.addLayout(button_layout)
        self.setLayout(layout)

    def update_tag_list(self):
        self.tag_list.clear()
        for tag in self.tag_manager.get_tags():
            item = QListWidgetItem()
            checkbox = QCheckBox(tag)
            item.setSizeHint(checkbox.sizeHint())
            self.tag_list.addItem(item)
            self.tag_list.setItemWidget(item, checkbox)

    def get_selected_tags(self):
        selected_tags = []
        for index in range(self.tag_list.count()):
            item = self.tag_list.item(index)
            checkbox = self.tag_list.itemWidget(item)
            if checkbox.isChecked():
                selected_tags.append(checkbox.text())
        return selected_tags

    def create_tag(self):
        tag_name = self.tag_input.text().strip()
        if self.tag_manager.create_tag(tag_name):
            self.update_tag_list()
            self.tag_input.clear()
        else:
            QMessageBox.warning(self, "Error", "Tag already exists or invalid name.")

    def edit_tag(self):
        selected_tags = self.get_selected_tags()
        if len(selected_tags) != 1:
            QMessageBox.warning(self, "Error", "Select exactly one tag to edit.")
            return
        old_tag = selected_tags[0]
        new_tag = self.tag_input.text().strip()
        if self.tag_manager.edit_tag(old_tag, new_tag):
            self.update_tag_list()
            self.tag_input.clear()
        else:
            QMessageBox.warning(self, "Error", "New tag name invalid or already exists.")

    def delete_tag(self):
        selected_tags = self.get_selected_tags()
        if not selected_tags:
            QMessageBox.warning(self, "Error", "Select at least one tag to delete.")
            return
        msg_box = QMessageBox(self)
        msg_box.setIcon(QMessageBox.Warning)
        msg_box.setWindowTitle("Confirm Deletion")
        msg_box.setText("Are you sure you want to delete the selected tag(s)? This will remove them from all associated notes.")
        msg_box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        msg_box.setDefaultButton(QMessageBox.No)
        if msg_box.exec_() == QMessageBox.Yes:
            for tag in selected_tags:
                self.tag_manager.delete_tag(tag)
            self.update_tag_list()
            self.tag_input.clear()