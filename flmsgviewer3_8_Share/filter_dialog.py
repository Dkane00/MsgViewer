from PyQt5.QtWidgets import QDialog, QVBoxLayout, QGroupBox, QCheckBox, QHBoxLayout, QPushButton, QScrollArea, QWidget, QGridLayout, QDateEdit, QLabel, QMessageBox
from PyQt5.QtCore import Qt, QDate
from app_theme import AppTheme
from tag_manager import TagManager
from manage_tags_dialog import ManageTagsDialog

class FilterDialog(QDialog):
    def __init__(self, tag_manager, parent=None):
        super().__init__(parent)
        self.tag_manager = tag_manager
        self.setWindowTitle("Filter Settings")
        self.form_types = [
            'SitRep', 'AmRRON Blank', 'B2s Blank', 'StatRep', 'SpotRep',
            'ICS 213 Form', 'K2s Form', 'ICS 25a Form', 'ICS 309 Form',
            'W2s Form', 'S2s Form', 'HTML Form', 'Sig Files'
        ]
        self.date_ranges = ['Last 24 Hours', 'Last 3 Days', 'Last 7 Days', 'Last 30 Days']
        self.selected_forms = parent.form_type if hasattr(parent, 'form_type') and isinstance(parent.form_type, list) else []
        self.selected_date = parent.date_range if hasattr(parent, 'date_range') else None
        self.show_only_highlighted = parent.show_only_highlighted if hasattr(parent, 'show_only_highlighted') else False
        self.show_only_sig_k2s = parent.show_only_sig_k2s if hasattr(parent, 'show_only_sig_k2s') else False
        self.selected_tags = parent.selected_tags if hasattr(parent, 'selected_tags') else []
        # True once a custom From/To range is in use (picking dates, or one already applied).
        # Before, a custom range only counted if a date differed from today, so
        # "today to today" was ignored.
        self.custom_date_chosen = isinstance(self.selected_date, tuple)
        self.initUI()

    def initUI(self):
        self.resize(400, 500)
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(10, 10, 10, 10)

        form_group = QGroupBox("Form Type")
        form_layout = QGridLayout()
        form_layout.setSpacing(5)
        self.form_checkboxes = {}
        for i, form in enumerate(self.form_types):
            cb = QCheckBox(form)
            self.form_checkboxes[form] = cb
            col = 0 if i < 6 else 1
            row = i if i < 6 else i - 6
            form_layout.addWidget(cb, row, col)
        form_group.setLayout(form_layout)
        layout.addWidget(form_group)

        date_group = QGroupBox("Date Range")
        date_main_layout = QVBoxLayout()
        predefined_layout = QGridLayout()
        predefined_layout.setSpacing(5)
        self.date_checkboxes = {}
        for i, date in enumerate(self.date_ranges):
            cb = QCheckBox(date)
            cb.toggled.connect(lambda checked, d=date: self._handle_date_checkbox(checked, d))
            self.date_checkboxes[date] = cb
            col = 0 if i < 2 else 1
            row = i if i < 2 else i - 2
            predefined_layout.addWidget(cb, row, col)
        date_main_layout.addLayout(predefined_layout)
        custom_layout = QHBoxLayout()
        custom_layout.addWidget(QLabel("From:"))
        self.from_date = QDateEdit()
        self.from_date.setDate(QDate.currentDate())
        self.from_date.setCalendarPopup(True)
        self.from_date.dateChanged.connect(self._handle_custom_date)
        custom_layout.addWidget(self.from_date)
        custom_layout.addWidget(QLabel("To:"))
        self.to_date = QDateEdit()
        self.to_date.setDate(QDate.currentDate())
        self.to_date.setCalendarPopup(True)
        self.to_date.dateChanged.connect(self._handle_custom_date)
        custom_layout.addWidget(self.to_date)
        # Picking a date counts as choosing a custom range even if it's the date already
        # shown (e.g. today to today), which doesn't fire dateChanged
        for edit in (self.from_date, self.to_date):
            edit.calendarWidget().clicked.connect(self._handle_custom_date)
        date_main_layout.addLayout(custom_layout)
        date_group.setLayout(date_main_layout)
        layout.addWidget(date_group)

        tag_group = QGroupBox("Tags")
        tag_main_layout = QVBoxLayout()
        manage_tags_btn = QPushButton("Manage Tags")
        manage_tags_btn.clicked.connect(self.open_manage_tags)
        tag_main_layout.addWidget(manage_tags_btn)
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_widget = QWidget()
        self.tag_layout = QGridLayout()
        self.tag_layout.setSpacing(5)
        self.tag_checkboxes = {}
        self._update_tag_checkboxes()
        scroll_widget.setLayout(self.tag_layout)
        scroll_area.setWidget(scroll_widget)
        tag_main_layout.addWidget(scroll_area)
        self.highlight_checkbox = QCheckBox("Show Priority Files")
        self.highlight_checkbox.setChecked(self.show_only_highlighted)
        tag_main_layout.addWidget(self.highlight_checkbox)
        tag_group.setLayout(tag_main_layout)
        layout.addWidget(tag_group)

        btn_layout = QHBoxLayout()
        ok_btn = QPushButton("Apply")
        ok_btn.clicked.connect(self.accept)
        clear_btn = QPushButton("Clear All")
        clear_btn.clicked.connect(self.clear_all)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(ok_btn)
        btn_layout.addWidget(clear_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)

        self._set_initial_selections()
        self.setLayout(layout)

    def _handle_date_checkbox(self, checked, date):
        if checked:
            for d, cb in self.date_checkboxes.items():
                if d != date:
                    cb.setChecked(False)
            self.from_date.blockSignals(True)
            self.to_date.blockSignals(True)
            self.from_date.setDate(QDate.currentDate())
            self.to_date.setDate(QDate.currentDate())
            self.from_date.blockSignals(False)
            self.to_date.blockSignals(False)
            self.custom_date_chosen = False

    def _handle_custom_date(self):
        for cb in self.date_checkboxes.values():
            cb.setChecked(False)
        self.custom_date_chosen = True

    def _set_initial_selections(self):
        for form in self.form_types:
            self.form_checkboxes[form].setChecked(form in self.selected_forms or (form == 'Sig Files' and self.show_only_sig_k2s))
        if isinstance(self.selected_date, str) and self.selected_date in self.date_checkboxes:
            self.date_checkboxes[self.selected_date].setChecked(True)
        elif isinstance(self.selected_date, tuple) and len(self.selected_date) == 2:
            from_date, to_date = self.selected_date
            self.from_date.setDate(from_date)
            self.to_date.setDate(to_date)
        self.highlight_checkbox.setChecked(self.show_only_highlighted)

    def accept(self):
        """Apply, unless the custom range is backwards (From after To)."""
        no_preset = not any(cb.isChecked() for cb in self.date_checkboxes.values())
        if no_preset and self.custom_date_chosen and self.from_date.date() > self.to_date.date():
            QMessageBox.warning(
                self, "Date Range",
                "The From date is after the To date.\nPlease fix the dates (or click Clear All).")
            return
        super().accept()

    def open_manage_tags(self):
        dialog = ManageTagsDialog(self.tag_manager, self)
        dialog.exec_()
        self._update_tag_checkboxes()

    def _update_tag_checkboxes(self):
        while self.tag_layout.count():
            item = self.tag_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        self.tag_checkboxes = {}
        tags = self.tag_manager.get_tags()
        for i, tag in enumerate(tags):
            cb = QCheckBox(tag)
            cb.setChecked(tag in self.selected_tags)
            self.tag_checkboxes[tag] = cb
            col = 0 if i < (len(tags) + 1) // 2 else 1
            row = i if i < (len(tags) + 1) // 2 else i - (len(tags) + 1) // 2
            self.tag_layout.addWidget(cb, row, col)
        self.tag_layout.update()

    def clear_all(self):
        for cb in self.form_checkboxes.values():
            cb.setChecked(False)
        self.selected_forms = []
        self.show_only_sig_k2s = False
        for cb in self.date_checkboxes.values():
            cb.setChecked(False)
        self.from_date.blockSignals(True)
        self.to_date.blockSignals(True)
        self.from_date.setDate(QDate.currentDate())
        self.to_date.setDate(QDate.currentDate())
        self.from_date.blockSignals(False)
        self.to_date.blockSignals(False)
        self.custom_date_chosen = False
        self.selected_date = None
        for cb in self.tag_checkboxes.values():
            cb.setChecked(False)
        self.selected_tags = []
        self.highlight_checkbox.setChecked(False)
        self.show_only_highlighted = False

    def get_selections(self):
        selected_forms = [form for form, cb in self.form_checkboxes.items() if cb.isChecked() and form != 'Sig Files']
        show_only_sig_k2s = self.form_checkboxes['Sig Files'].isChecked()
        selected_date = next((d for d, cb in self.date_checkboxes.items() if cb.isChecked()), None)
        if selected_date is None and self.custom_date_chosen:
            selected_date = (self.from_date.date(), self.to_date.date())
        selected_tags = [tag for tag, cb in self.tag_checkboxes.items() if cb.isChecked()]
        return selected_forms, selected_date, self.highlight_checkbox.isChecked(), selected_tags, show_only_sig_k2s