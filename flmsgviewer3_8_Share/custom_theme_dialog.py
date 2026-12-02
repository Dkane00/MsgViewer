from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QGroupBox, QLabel, QPushButton,
    QComboBox, QColorDialog, QFrame, QWidget
)
from PyQt5.QtGui import QColor
from PyQt5.QtCore import Qt
from app_theme import AppTheme


class CustomThemeDialog(QDialog):
    """Pick the colours for the Custom theme, with a live preview.

    Only colours that don't carry a meaning can be changed. Red (priority), blue (signed),
    the StatRep status colours, warnings, saved/unsaved, Filters ON and Delete stay as they are.
    """

    # (setting key, label, the colour key in a full colour set that it shows/replaces)
    ROWS = [
        ('accent', "Main colour (buttons, borders, highlights)", 'primary'),
        ('background', "Window background", 'background'),
        ('panel', "Panels and message list", 'container_bg'),
        ('textbox', "Message, note and search boxes", 'content_bg'),
        ('text', "Text", 'fg'),
    ]

    def __init__(self, custom, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Custom Theme")
        self.custom = dict(AppTheme.CUSTOM_DEFAULT, **(custom or {}))
        self.swatches = {}
        self._build()
        self._refresh()
        self.adjustSize()  # fit everything after the colours (and so the sizes) are set

    # ------------------------------------------------------------------ layout
    def _build(self):
        self.setMinimumWidth(700)
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        base_row = QHBoxLayout()
        base_row.addWidget(QLabel("Start from:"))
        self.base_combo = QComboBox()
        self.base_combo.addItems(['Light', 'Dark'])
        self.base_combo.setCurrentText(self.custom['base'])
        self.base_combo.setToolTip("The light or dark theme your colours are applied on top of")
        self.base_combo.currentTextChanged.connect(self._base_changed)
        base_row.addWidget(self.base_combo)
        base_row.addStretch()
        layout.addLayout(base_row)

        colours = QGroupBox("Colours")
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        for row, (key, label, _) in enumerate(self.ROWS):
            grid.addWidget(QLabel(label), row, 0)
            swatch = QPushButton()
            swatch.setMinimumWidth(170)
            swatch.setCursor(Qt.PointingHandCursor)
            swatch.setToolTip("Click to choose a colour")
            swatch.clicked.connect(lambda _, k=key: self._choose(k))
            self.swatches[key] = swatch
            grid.addWidget(swatch, row, 1)
            reset = QPushButton("Default")
            reset.setToolTip("Use the colour from the Light/Dark theme you started from")
            reset.clicked.connect(lambda _, k=key: self._set(k, ''))
            grid.addWidget(reset, row, 2)
        colours.setLayout(grid)
        layout.addWidget(colours)

        note = QLabel("Colours that mean something stay the same in every theme: red = priority, "
                      "blue = PGP signed, StatRep Green/Yellow/Red, warnings, unsaved/saved, "
                      "the amber Filters: ON and the red Delete button.")
        note.setWordWrap(True)
        note.setStyleSheet(f"color: {AppTheme.COLORS['muted']}; font-size: 10pt; border: none;")
        layout.addWidget(note)

        preview_group = QGroupBox("Preview")
        preview_layout = QVBoxLayout()
        self.preview = QFrame()
        self.preview_layout = QVBoxLayout(self.preview)
        self.preview_layout.setContentsMargins(10, 10, 10, 10)
        self.preview_layout.setSpacing(8)
        preview_layout.addWidget(self.preview)
        preview_group.setLayout(preview_layout)
        layout.addWidget(preview_group)
        self._build_preview()

        buttons = QHBoxLayout()
        reset_all = QPushButton("Reset All")
        reset_all.setToolTip("Back to the plain Light or Dark colours")
        reset_all.clicked.connect(self._reset_all)
        buttons.addWidget(reset_all)
        buttons.addStretch()
        ok = QPushButton("OK")
        ok.clicked.connect(self.accept)
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        buttons.addWidget(ok)
        buttons.addWidget(cancel)
        layout.addLayout(buttons)

    def _build_preview(self):
        """Sample widgets, styled directly from the colours being chosen."""
        row1 = QHBoxLayout()
        self.p_button = QPushButton("Button")
        self.p_disabled = QPushButton("Unavailable")
        self.p_disabled.setEnabled(False)
        self.p_tags_dim = QPushButton("▸ Tags")
        self.p_tags_on = QPushButton("▸ Tags (2)")
        self.p_note = QPushButton("▾ Hide Note")
        for w in (self.p_button, self.p_disabled, self.p_tags_dim, self.p_tags_on, self.p_note):
            row1.addWidget(w)
        row1.addStretch()
        self.preview_layout.addLayout(row1)

        self.p_list = QLabel()
        self.p_list.setTextFormat(Qt.RichText)
        self.preview_layout.addWidget(self.p_list)

        self.p_box = QLabel("To: AmRRON Nets From: W6MZT\nThis is how message and note text will look.")
        self.p_box.setWordWrap(True)
        self.preview_layout.addWidget(self.p_box)
        # Fixed heights so the sample lines always fit (their padding comes from stylesheets)
        line = self.fontMetrics().lineSpacing()
        self.p_list.setMinimumHeight(3 * line + 18)
        self.p_box.setMinimumHeight(2 * line + 24)

    def showEvent(self, event):
        super().showEvent(event)
        # Styles are applied by now, which makes some parts taller: grow to fit them
        self.resize(self.size().expandedTo(self.sizeHint()))

    # ------------------------------------------------------------------ actions
    def _colours(self):
        return AppTheme.custom_colours(self.custom)

    def _base_changed(self, base):
        self.custom['base'] = base
        self._refresh()

    def _choose(self, key):
        current = QColor(self._colours()[dict((k, c) for k, _, c in self.ROWS)[key]])
        colour = QColorDialog.getColor(current, self, "Choose a colour")
        if colour.isValid():
            self._set(key, colour.name().upper())

    def _set(self, key, value):
        self.custom[key] = value
        self._refresh()

    def _reset_all(self):
        base = self.custom['base']
        self.custom = dict(AppTheme.CUSTOM_DEFAULT, base=base)
        self._refresh()

    def get_custom(self):
        return dict(self.custom)

    # ------------------------------------------------------------------ drawing
    def _refresh(self):
        c = self._colours()
        for key, _, colour_key in self.ROWS:
            colour = c[colour_key]
            chosen = bool(self.custom.get(key))
            text = colour if chosen else f"Default ({colour})"
            self.swatches[key].setText(text)
            self.swatches[key].setStyleSheet(
                f"QPushButton {{ background-color: {colour}; color: {AppTheme.readable_text_on(colour)};"
                f" border: 1px solid #888888; border-radius: 3px; padding: 4px 8px; min-width: 170px;"
                f" font-weight: {'bold' if chosen else 'normal'}; }}")
        self._refresh_preview(c)

    def _refresh_preview(self, c):
        self.preview.setStyleSheet(
            f"QFrame {{ background-color: {c['background']}; border: 1px solid {c['border']}; border-radius: 4px; }}")
        button = (f"background-color: {c['primary']}; color: {c['button_fg']}; font-weight: bold;"
                  f" border: 3px solid {c['border']}; padding: 2px 8px;")
        self.p_button.setStyleSheet(f"QPushButton {{ {button} }}")
        self.p_disabled.setStyleSheet(
            f"QPushButton {{ background-color: {c['disabled_bg']}; color: {c['disabled_fg']}; font-weight: bold;"
            f" border: 3px solid {c['border']}; padding: 2px 8px; }}")
        small = "font-weight: bold; border-radius: 3px; padding: 2px 8px;"
        self.p_tags_dim.setStyleSheet(
            f"QPushButton {{ background-color: {c['toggle_bg']}; color: {c['muted']}; border: 1px solid {c['border']}; {small} }}")
        self.p_tags_on.setStyleSheet(
            f"QPushButton {{ background-color: {c['tag_on']}; color: {c['tag_on_fg']}; border: 1px solid {c['border']}; {small} }}")
        self.p_note.setStyleSheet(
            f"QPushButton {{ background-color: {c['toggle_bg']}; color: {c['fg']}; border: 1px solid {c['border']}; {small} }}")
        self.p_list.setText(
            f"<div style='background-color:{c['container_bg']};'>"
            f"<span style='color:{c['fg']};'>2026-11-30 15:54&nbsp;&nbsp;Normal message</span><br>"
            f"<span style='color:{c['priority']};'>2026-07-24 20:00&nbsp;&nbsp;Priority message</span><br>"
            f"<span style='color:{c['signed']};'>2026-07-22 00:29&nbsp;&nbsp;PGP signed message</span></div>")
        self.p_list.setStyleSheet(
            f"QLabel {{ background-color: {c['container_bg']}; border: 1px solid {c['border']}; padding: 4px; }}")
        self.p_box.setStyleSheet(
            f"QLabel {{ background-color: {c['content_bg']}; color: {c['fg']}; border: 1px solid {c['border']};"
            f" border-radius: 5px; padding: 8px; }}")
