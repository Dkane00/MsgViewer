from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QGroupBox, QCheckBox, QHBoxLayout, QPushButton, QScrollArea,
                             QWidget, QGridLayout, QDateEdit, QLabel, QMessageBox, QComboBox, QToolButton)
from PyQt5.QtCore import Qt, QDate
from app_theme import AppTheme
from tag_manager import TagManager
from manage_tags_dialog import ManageTagsDialog
from form_types import FILTER_FORM_TYPES, FILTER_GROUPS, FILTER_TOOLTIPS

class GroupCheckBox(QCheckBox):
    """A section's tick box: ticked when everything in the section is ticked, half-filled
    when only some are. Clicking it ticks the whole section, or unticks it when it was
    already full (it never stops at half-filled)."""

    def nextCheckState(self):
        self.setCheckState(Qt.Unchecked if self.checkState() == Qt.Checked else Qt.Checked)


class ClickableLabel(QLabel):
    def __init__(self, text, on_click, parent=None):
        super().__init__(text, parent)
        self._on_click = on_click
        self.setCursor(Qt.PointingHandCursor)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._on_click()
        super().mousePressEvent(event)


class FormSection:
    """One section of the form types (e.g. ICS): a header with an arrow to fold the section
    away, a tick box for the whole section and a count, then the section's tick boxes."""

    def __init__(self, title, names, checkboxes, columns=4):
        self.names = names
        self.checkboxes = [checkboxes[n] for n in names]
        self.header = QWidget()
        row = QHBoxLayout(self.header)
        row.setContentsMargins(0, 6, 0, 0)
        row.setSpacing(6)
        self.arrow = QToolButton()
        self.arrow.setAutoRaise(True)
        self.arrow.setFixedSize(22, 22)
        self.arrow.setStyleSheet("QToolButton { font-size: 11pt; border: none; }")
        self.arrow.setToolTip("Show or hide this section")
        self.arrow.clicked.connect(self.toggle)
        row.addWidget(self.arrow)
        self.group_box = GroupCheckBox()
        self.group_box.setToolTip(f"Tick or untick everything in {title}")
        self.group_box.clicked.connect(self._group_clicked)
        row.addWidget(self.group_box)
        title_label = ClickableLabel(f"<b>{title.replace('&', '&amp;')}</b>", self.toggle)
        title_label.setToolTip("Show or hide this section")
        row.addWidget(title_label)
        self.count = QLabel()
        self.count.setStyleSheet(f"color: {AppTheme.COLORS.get('status_gray', '#777777')};")
        row.addWidget(self.count)
        row.addStretch()
        self.body = QWidget()
        grid = QGridLayout(self.body)
        grid.setContentsMargins(28, 0, 0, 4)
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(3)
        for i, cb in enumerate(self.checkboxes):
            grid.addWidget(cb, i // columns, i % columns)
            cb.toggled.connect(self.update_state)
        self.set_open(False)

    def set_open(self, open_):
        self.body.setVisible(open_)
        self.arrow.setText("\u25BC" if open_ else "\u25B6")     # down / right triangle

    def toggle(self):
        self.set_open(not self.body.isVisible())

    def _group_clicked(self):
        on = self.group_box.checkState() == Qt.Checked
        for cb in self.checkboxes:
            cb.setChecked(on)

    def ticked(self):
        return sum(cb.isChecked() for cb in self.checkboxes)

    def update_state(self, *args):
        n, total = self.ticked(), len(self.checkboxes)
        self.group_box.setCheckState(Qt.Checked if n == total else Qt.PartiallyChecked if n else Qt.Unchecked)
        self.count.setText(f"({n} of {total})" if n else f"({total})")


class FilterDialog(QDialog):
    def __init__(self, tag_manager, parent=None):
        super().__init__(parent)
        self.tag_manager = tag_manager
        self.setWindowTitle("Filter Settings")
        self.form_types = list(FILTER_FORM_TYPES)
        self.date_ranges = ['Last 24 Hours', 'Last 3 Days', 'Last 7 Days', 'Last 30 Days']
        self.CUSTOM_RANGE = 'Custom range'
        self.selected_forms = parent.form_type if hasattr(parent, 'form_type') and isinstance(parent.form_type, list) else []
        self.selected_date = parent.date_range if hasattr(parent, 'date_range') else None
        self.show_only_highlighted = parent.show_only_highlighted if hasattr(parent, 'show_only_highlighted') else False
        self.show_only_sig_k2s = parent.show_only_sig_k2s if hasattr(parent, 'show_only_sig_k2s') else False
        self.show_only_with_note = getattr(parent, 'show_only_with_note', False)
        self.selected_tags = parent.selected_tags if hasattr(parent, 'selected_tags') else []
        self.initUI()

    def initUI(self):
        self.resize(600, 680)
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(10, 10, 10, 10)

        form_group = QGroupBox("Form Type")
        form_outer = QVBoxLayout()
        form_buttons = QHBoxLayout()
        form_buttons.addStretch()
        all_forms_btn = QPushButton("All")
        all_forms_btn.setToolTip("Tick every form type")
        all_forms_btn.clicked.connect(lambda: self._set_all_forms(True))
        form_buttons.addWidget(all_forms_btn)
        no_forms_btn = QPushButton("None")
        no_forms_btn.setToolTip("Untick every form type (no form type filter)")
        no_forms_btn.clicked.connect(lambda: self._set_all_forms(False))
        form_buttons.addWidget(no_forms_btn)
        expand_btn = QPushButton("Expand All")
        expand_btn.setToolTip("Show every section")
        expand_btn.clicked.connect(lambda: self._open_all_sections(True))
        form_buttons.insertWidget(0, expand_btn)
        collapse_btn = QPushButton("Collapse All")
        collapse_btn.setToolTip("Fold every section away")
        collapse_btn.clicked.connect(lambda: self._open_all_sections(False))
        form_buttons.insertWidget(1, collapse_btn)
        form_outer.addLayout(form_buttons)
        # Sections (AmRRON, MAGNET, ICS ... Winlink), each folded away until opened, four
        # columns wide, in a scrolling box so the window still fits a small laptop screen
        form_widget = QWidget()
        form_layout = QVBoxLayout(form_widget)
        form_layout.setContentsMargins(0, 0, 0, 0)
        form_layout.setSpacing(0)
        self.form_checkboxes = {}
        self.form_sections = []
        for group, names in FILTER_GROUPS:
            for form in names:
                cb = QCheckBox(form.replace('&', '&&'))   # a single & would underline the next letter
                if form in FILTER_TOOLTIPS:
                    cb.setToolTip(FILTER_TOOLTIPS[form])
                self.form_checkboxes[form] = cb
            section = FormSection(group, names, self.form_checkboxes)
            self.form_sections.append(section)
            form_layout.addWidget(section.header)
            form_layout.addWidget(section.body)
        form_layout.addStretch()
        form_scroll = QScrollArea()
        form_scroll.setWidgetResizable(True)
        form_scroll.setFrameShape(QScrollArea.NoFrame)
        form_scroll.setWidget(form_widget)
        form_scroll.setMinimumHeight(300)
        widest = max([form_widget.sizeHint().width()]
                     + [section.body.sizeHint().width() for section in self.form_sections])
        form_scroll.setMinimumWidth(widest
                                    + form_scroll.verticalScrollBar().sizeHint().width() + 4)
        form_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        form_outer.addWidget(form_scroll, 1)
        form_group.setLayout(form_outer)
        layout.addWidget(form_group, 1)

        # Show only: switches that aren't form types (they used to be mixed in with them)
        show_group = QGroupBox("Show Only")
        show_layout = QGridLayout()
        show_layout.setSpacing(5)
        self.sig_checkbox = QCheckBox("Sig Files (PGP signed)")
        self.sig_checkbox.setToolTip("Only messages with a PGP signature (blue in the list)")
        self.highlight_checkbox = QCheckBox("Priority Files")
        self.highlight_checkbox.setToolTip("Only priority / critical messages (red in the list)")
        self.note_checkbox = QCheckBox("Has Note")
        self.note_checkbox.setToolTip("Only messages you've written a note on (\u2713 in the list)")
        show_layout.addWidget(self.sig_checkbox, 0, 0)
        show_layout.addWidget(self.highlight_checkbox, 0, 1)
        show_layout.addWidget(self.note_checkbox, 1, 0)
        show_group.setLayout(show_layout)
        layout.addWidget(show_group)

        date_group = QGroupBox("Date Range (date received)")
        date_main_layout = QVBoxLayout()
        # [x] Filter by date   [ Last 7 Days  v ]
        date_row = QHBoxLayout()
        self.date_filter_checkbox = QCheckBox("Filter by date")
        self.date_filter_checkbox.setToolTip("Turn the date filter on or off (your choice in the list is kept)")
        self.date_filter_checkbox.toggled.connect(self._update_date_controls)
        date_row.addWidget(self.date_filter_checkbox)
        self.date_combo = QComboBox()
        self.date_combo.addItems(self.date_ranges + [self.CUSTOM_RANGE])
        self.date_combo.setToolTip("Choosing a range turns the date filter on")
        # 'activated' = the user picked an item (even the one already showing)
        self.date_combo.activated.connect(self._date_choice_picked)
        date_row.addWidget(self.date_combo, 1)
        date_main_layout.addLayout(date_row)
        # From / To: only used for "Custom range"
        custom_layout = QHBoxLayout()
        self.from_label = QLabel("From:")
        custom_layout.addWidget(self.from_label)
        self.from_date = QDateEdit()
        self.from_date.setDate(QDate.currentDate())
        self.from_date.setCalendarPopup(True)
        custom_layout.addWidget(self.from_date)
        self.to_label = QLabel("To:")
        custom_layout.addWidget(self.to_label)
        self.to_date = QDateEdit()
        self.to_date.setDate(QDate.currentDate())
        self.to_date.setCalendarPopup(True)
        custom_layout.addWidget(self.to_date)
        for edit in (self.from_date, self.to_date):
            edit.dateChanged.connect(self._custom_date_edited)
            edit.calendarWidget().clicked.connect(self._custom_date_edited)
        date_main_layout.addLayout(custom_layout)
        date_group.setLayout(date_main_layout)
        layout.addWidget(date_group)

        tag_group = QGroupBox("Tags")
        tag_main_layout = QVBoxLayout()
        tag_buttons = QHBoxLayout()
        manage_tags_btn = QPushButton("Manage Tags")
        manage_tags_btn.clicked.connect(self.open_manage_tags)
        tag_buttons.addWidget(manage_tags_btn, 1)
        all_tags_btn = QPushButton("All")
        all_tags_btn.setToolTip("Tick every tag")
        all_tags_btn.clicked.connect(lambda: self._set_all_tags(True))
        tag_buttons.addWidget(all_tags_btn)
        no_tags_btn = QPushButton("None")
        no_tags_btn.setToolTip("Untick every tag")
        no_tags_btn.clicked.connect(lambda: self._set_all_tags(False))
        tag_buttons.addWidget(no_tags_btn)
        tag_main_layout.addLayout(tag_buttons)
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

    def _date_choice_picked(self, index=None):
        """Picking anything from the date list turns the date filter on."""
        self.date_filter_checkbox.setChecked(True)
        self._update_date_controls()

    def _custom_date_edited(self, *args):
        """Changing a From/To date (only possible for Custom range) turns the filter on."""
        if self.date_combo.currentText() == self.CUSTOM_RANGE:
            self.date_filter_checkbox.setChecked(True)

    def _update_date_controls(self, *args):
        """From/To can only be changed when 'Custom range' is chosen."""
        custom = self.date_combo.currentText() == self.CUSTOM_RANGE
        for widget in (self.from_label, self.from_date, self.to_label, self.to_date):
            widget.setEnabled(custom)

    def _set_initial_selections(self):
        for form in self.form_types:
            self.form_checkboxes[form].setChecked(form in self.selected_forms)
        for section in self.form_sections:
            section.update_state()
            # Open only the sections with something ticked, so the rest stay out of the way
            section.set_open(0 < section.ticked() < len(section.checkboxes))
        self.sig_checkbox.setChecked(self.show_only_sig_k2s)
        self.note_checkbox.setChecked(self.show_only_with_note)
        self.date_filter_checkbox.blockSignals(True)
        if isinstance(self.selected_date, str) and self.selected_date in self.date_ranges:
            self.date_combo.setCurrentText(self.selected_date)
            self.date_filter_checkbox.setChecked(True)
        elif isinstance(self.selected_date, tuple) and len(self.selected_date) == 2:
            self.date_combo.setCurrentText(self.CUSTOM_RANGE)
            from_date, to_date = self.selected_date
            self.from_date.setDate(from_date)
            self.to_date.setDate(to_date)
            self.date_filter_checkbox.setChecked(True)
        else:
            self.date_filter_checkbox.setChecked(False)
        self.date_filter_checkbox.blockSignals(False)
        self._update_date_controls()
        self.highlight_checkbox.setChecked(self.show_only_highlighted)

    def accept(self):
        """Apply, unless the custom range is backwards (From after To)."""
        custom_on = (self.date_filter_checkbox.isChecked()
                     and self.date_combo.currentText() == self.CUSTOM_RANGE)
        if custom_on and self.from_date.date() > self.to_date.date():
            QMessageBox.warning(
                self, "Date Range",
                "The From date is after the To date.\nPlease fix the dates (or click Clear All).")
            return
        super().accept()

    def _open_all_sections(self, open_):
        for section in self.form_sections:
            section.set_open(open_)

    def _set_all_forms(self, checked):
        for cb in self.form_checkboxes.values():
            cb.setChecked(checked)

    def _set_all_tags(self, checked):
        for cb in self.tag_checkboxes.values():
            cb.setChecked(checked)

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
        for edit in (self.from_date, self.to_date):
            edit.blockSignals(True)
            edit.setDate(QDate.currentDate())
            edit.blockSignals(False)
        self.date_combo.setCurrentIndex(0)
        self.date_filter_checkbox.setChecked(False)
        self._update_date_controls()
        self.selected_date = None
        for cb in self.tag_checkboxes.values():
            cb.setChecked(False)
        self.selected_tags = []
        self.highlight_checkbox.setChecked(False)
        self.show_only_highlighted = False
        self.sig_checkbox.setChecked(False)
        self.note_checkbox.setChecked(False)
        self.show_only_with_note = False

    def get_selections(self):
        selected_forms = [form for form, cb in self.form_checkboxes.items() if cb.isChecked()]
        show_only_sig_k2s = self.sig_checkbox.isChecked()
        selected_date = None
        if self.date_filter_checkbox.isChecked():
            if self.date_combo.currentText() == self.CUSTOM_RANGE:
                selected_date = (self.from_date.date(), self.to_date.date())
            else:
                selected_date = self.date_combo.currentText()
        selected_tags = [tag for tag, cb in self.tag_checkboxes.items() if cb.isChecked()]
        return (selected_forms, selected_date, self.highlight_checkbox.isChecked(), selected_tags,
                show_only_sig_k2s, self.note_checkbox.isChecked())