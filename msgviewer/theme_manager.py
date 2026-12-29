# Copyright (c) 2026 David Kane W6MZT
# Co-authored by Claude Opus 5.5 (Anthropic)
#
# Licensed under the GNU General Public License v3.0.
"""Theme Manager window (Settings > Theme Manager).

Left: the list of themes. The built-in ones (Auto, Light, Dark) can't be changed; the
user's own themes can be made (New, Copy), renamed, deleted, exported to a file and
imported from one. Right: a live preview of the selected theme, and under it the colors
of the selected theme. Every change shows in the preview straight away. Apply saves
everything and uses the selected theme (after a restart); Cancel throws the changes away.

A built-in theme can be edited too, but only as a draft: the preview shows the changes,
and when Apply is pressed with an edited built-in theme selected, MsgViewer asks for a
name and saves the draft as a new theme. The built-in theme itself never changes.

A user theme is stored in settings.json under 'user_themes' as
{name: {'base': 'Light'|'Dark', 'accent', 'background', 'panel', 'textbox', 'text'}},
where an empty color means "the Light/Dark base theme's color". Colors that carry a
fixed meaning inside a message (StatRep Green, Yellow and Red) can't be changed.
"""
import json
import os
import re

from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QColor, QFont
from PyQt5.QtWidgets import (
    QColorDialog, QComboBox, QDialog, QFileDialog, QFrame, QGridLayout, QGroupBox,
    QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox,
    QPushButton, QStyledItemDelegate, QTabWidget, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget
)

from app_theme import AppTheme

HERE = os.path.dirname(os.path.abspath(__file__))
FILE_FORMAT = "MsgViewer theme"
FILE_FILTER = "MsgViewer theme (*.mvtheme);;All files (*)"
HEX = re.compile(r'^#[0-9A-Fa-f]{6}$')


def migrate_settings(settings):
    """Settings from before the Theme Manager had one 'Custom' theme (custom_theme). Make it
    a named user theme called "My Theme". Returns (user_themes, selected theme name)."""
    user_themes = dict(settings.get('user_themes') or {})
    theme = settings.get('theme', 'Auto')
    old = settings.get('custom_theme') or {}
    if 'user_themes' not in settings and (theme == 'Custom' or any(old.values())):
        user_themes['My Theme'] = dict(AppTheme.CUSTOM_DEFAULT, **old)
    if theme == 'Custom':
        theme = 'My Theme' if 'My Theme' in user_themes else 'Auto'
    if theme not in AppTheme.BUILT_IN and theme not in user_themes:
        theme = 'Auto'
    return user_themes, theme


LIST_EXTRA_POINTS = 2   # the message and theme lists, over the system's font size
ROW_PADDING = 4         # pixels of breathing room per list row


def use_list_font(widget):
    """Give a list the larger, easier-to-read text."""
    font = widget.font()
    if font.pointSizeF() > 0:
        font.setPointSizeF(font.pointSizeF() + LIST_EXTRA_POINTS)
        widget.setFont(font)
        if isinstance(widget, QTreeWidget):   # a styled heading doesn't follow by itself
            widget.header().setFont(font)


class OneLineRowDelegate(QStyledItemDelegate):
    """Makes every list row exactly one line of text tall (plus a little padding), with or
    without an icon. (The message list gives all rows the height of the top row, so one
    taller row, e.g. one with an icon, used to make the whole list look double-spaced
    after sorting.)"""
    def sizeHint(self, option, index):
        size = super().sizeHint(option, index)
        size.setHeight(option.fontMetrics.height() + ROW_PADDING)
        return size


class ThemePreview(QFrame):
    """A small copy of the main window, colored with whatever theme it is given."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(600)
        line = self.fontMetrics().lineSpacing()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(8, 8, 8, 8)
        outer.setSpacing(6)

        top = QHBoxLayout()
        self.b_settings, self.b_refresh, self.b_filters = (QPushButton(t) for t in ("Settings", "Refresh", "Filters"))
        for b in (self.b_settings, self.b_refresh, self.b_filters):
            top.addWidget(b)
        outer.addLayout(top)

        # Message list panel
        self.list_panel = QWidget()
        lp = QVBoxLayout(self.list_panel)
        lp.setContentsMargins(6, 6, 6, 6)
        lp.setSpacing(4)
        search_row = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search From, Subject, DTG...")
        search_row.addWidget(self.search, 1)
        self.count = QLabel("7 messages (1 new)")
        search_row.addWidget(self.count)
        lp.addLayout(search_row)
        self.tree = QTreeWidget()
        use_list_font(self.tree)
        self.tree.setItemDelegate(OneLineRowDelegate(self.tree))
        self.tree.setHeaderLabels(["Received", "Subject", "From"])
        self.tree.setRootIsDecorated(False)
        self.tree.setIconSize(QSize(32, 14))   # as in the main window
        self.tree.setColumnWidth(0, 165)
        self.tree.setColumnWidth(1, 240)
        self.tree.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.tree.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.tree.setFocusPolicy(Qt.NoFocus)
        rows = [("2026-12-07 17:24", "AmRRON Intelligence Brief", "N1CALL", 'signed', False),
                ("2026-12-06 17:20", "Signature checked: good", "N1CALL", 'sig_good', False),
                ("2026-12-06 08:03", "Signature checked: bad", "N5CALL", 'sig_bad', False),
                ("2026-12-05 19:47", "Signature can't be confirmed", "N6CALL", 'sig_unsure', False),
                ("2026-12-05 09:12", "EXAMPLE Shelter needs water", "N2CALL", 'priority', False),
                ("2026-12-04 21:31", "Weekly net check-in", "N3CALL", 'fg', True),
                ("2026-12-02 15:35", "Sandbags needed at the bridge", "N4CALL", 'fg', False)]
        self.rows = []
        for received, subject, sender, kind, new in rows:
            item = QTreeWidgetItem([received, subject, sender])
            if new:
                font = QFont()
                font.setBold(True)
                for col in range(3):
                    item.setFont(col, font)
            self.tree.addTopLevelItem(item)
            self.rows.append((item, kind))
        self.tree.setCurrentItem(self.rows[-1][0])
        # header + 7 rows (sizes from the font, as the rows aren't laid out yet)
        row = self.tree.fontMetrics().lineSpacing()
        self.tree.setFixedHeight(self.tree.header().sizeHint().height() + (row + ROW_PADDING) * 7 + 16)
        lp.addWidget(self.tree)
        self.legend = QLabel()
        lp.addWidget(self.legend)
        outer.addWidget(self.list_panel)

        self.handle = QFrame()
        self.handle.setFixedHeight(6)
        handle_row = QHBoxLayout()
        handle_row.setContentsMargins(120, 0, 120, 0)
        handle_row.addWidget(self.handle)
        outer.addLayout(handle_row)

        # Message panel
        self.msg_panel = QWidget()
        mp = QVBoxLayout(self.msg_panel)
        mp.setContentsMargins(6, 6, 6, 6)
        mp.setSpacing(6)
        buttons = QHBoxLayout()
        self.b_sig = QPushButton("View Signature")
        self.b_sign = QPushButton("Sign")
        self.b_form = QPushButton("View Form")
        self.b_form.setEnabled(False)
        for b in (self.b_sig, self.b_sign, self.b_form):
            buttons.addWidget(b)
        mp.addLayout(buttons)
        self.message = QLabel()
        self.message.setTextFormat(Qt.RichText)
        self.message.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.message.setMinimumHeight(3 * line + 26)
        mp.addWidget(self.message, 1)
        bottom = QHBoxLayout()
        self.b_tags = QPushButton("▸ Tags")
        self.b_tags_on = QPushButton("▸ Tags (2)")
        self.b_note = QPushButton("▾ Hide Note")
        self.b_delete = QPushButton("Delete Note")
        for b in (self.b_tags, self.b_tags_on, self.b_note):
            bottom.addWidget(b)
        bottom.addStretch()
        bottom.addWidget(self.b_delete)
        mp.addLayout(bottom)
        outer.addWidget(self.msg_panel, 1)

        status = QHBoxLayout()
        self.status_left = QLabel("✓ New message from N1CALL")
        self.status_right = QLabel("Auto-refresh on · checked 22:48")
        status.addWidget(self.status_left, 1)
        status.addWidget(self.status_right)
        self.status_line = QFrame()
        self.status_line.setFixedHeight(1)
        outer.addWidget(self.status_line)
        outer.addLayout(status)

    def show_colors(self, c):
        """Color every part from the color set c (same keys as AppTheme.COLORS)."""
        self.setPalette(AppTheme.palette(c))
        self.setAutoFillBackground(True)
        self.setStyleSheet(f"ThemePreview {{ background-color: {c['background']}; border: 1px solid {c['border']}; }}")
        button = (f"QPushButton {{ background-color: {c['primary']}; color: {c['button_fg']}; font-weight: bold;"
                  f" border: 3px solid {c['border']}; padding: 2px 8px; min-width: 60px; }}"
                  f" QPushButton:disabled {{ background-color: {c['disabled_bg']}; color: {c['disabled_fg']}; }}")
        for b in (self.b_settings, self.b_refresh, self.b_filters, self.b_sig, self.b_sign, self.b_form):
            b.setStyleSheet(button)
        small = "font-weight: bold; border-radius: 3px; padding: 2px 8px;"
        self.b_tags.setStyleSheet(f"QPushButton {{ background-color: {c['toggle_bg']}; color: {c['muted']};"
                                  f" border: 1px solid {c['border']}; {small} }}")
        self.b_tags_on.setStyleSheet(f"QPushButton {{ background-color: {c['tag_on']}; color: {c['tag_on_fg']};"
                                     f" border: 1px solid {c['border']}; {small} }}")
        self.b_note.setStyleSheet(f"QPushButton {{ background-color: {c['toggle_bg']}; color: {c['fg']};"
                                  f" border: 1px solid {c['border']}; {small} }}")
        self.b_delete.setStyleSheet(f"QPushButton {{ background-color: {c['danger']}; color: white;"
                                    f" border: 3px solid {c['border']}; {small} }}")
        for panel in (self.list_panel, self.msg_panel):
            panel.setAutoFillBackground(True)
            panel.setPalette(AppTheme.palette(c))
            panel.setStyleSheet(f"QWidget {{ background-color: {c['container_bg']}; }}"
                                f" QLabel {{ color: {c['fg']}; border: none; }}")
        self.search.setStyleSheet(f"QLineEdit {{ color: {c['fg']}; background-color: {c['content_bg']};"
                                  f" border: 1px solid {c['row_line']}; padding: 3px; }}")
        self.tree.setPalette(AppTheme.palette(c))
        self.tree.setStyleSheet(f"QTreeWidget {{ background-color: {c['table_bg']}; color: {c['table_fg']};"
                                f" border: 1px solid {c['border']}; }}")
        # Set on the header itself: through the table's style sheet, it stayed plain gray
        # when the window opened
        self.tree.header().setStyleSheet(
            f"QHeaderView::section {{ background-color: {c['header_bg']}; color: {c['header_fg']};"
            f" border: none; border-right: 1px solid {c['row_line']};"
            f" border-bottom: 1px solid {c['row_line']}; padding: 2px 4px; }}")
        for item, kind in self.rows:
            for col in range(3):
                item.setForeground(col, QColor(c['table_fg' if kind == 'fg' else kind]))
            if kind == 'sig_bad':
                item.setIcon(0, AppTheme.x_icon(c['sig_bad']))
            elif kind == 'priority':   # shown as checked and good, to preview the checkmark
                item.setIcon(0, AppTheme.with_check_icon(os.path.join(HERE, 'warning.png'), c['sig_good']))
        self.legend.setText(
            f"<span style='color:{c['priority']}; font-weight:bold;'>Priority / critical</span>&nbsp;&nbsp;"
            f"<span style='color:{c['signed']}; font-weight:bold;'>PGP signed</span>&nbsp;&nbsp;"
            f"<span style='color:{c['sig_good']}; font-weight:bold;'>Good</span>&nbsp;&nbsp;"
            f"<span style='color:{c['sig_bad']}; font-weight:bold;'>\u2716 Bad</span>&nbsp;&nbsp;"
            f"<span style='color:{c['sig_unsure']}; font-weight:bold;'>Unconfirmed</span>&nbsp;&nbsp;"
            f"<span style='color:{c['fg']};'><b>Bold</b> = New</span>")
        status = lambda key, word: f"<span style='color:{c[key]}; font-weight:bold;'>{word}</span>"
        self.message.setText(
            f"<b>To:</b> QST &nbsp; <b>From:</b> N4CALL &nbsp; <b>Grid:</b> EM79<br>"
            f"<b>Power:</b> {status('status_green', 'Green')} &nbsp; <b>Water:</b> {status('status_orange', 'Yellow')}"
            f" &nbsp; <b>Medical:</b> {status('status_red', 'Red')}<br>"
            f"<span style='color:{AppTheme.mix(c['view_fg'], c['view_bg'], 0.4)};'>Remarks:</span>"
            f" Sandbags needed at the bridge by 1800.")
        self.message.setStyleSheet(f"QLabel {{ background-color: {c['view_bg']}; color: {c['view_fg']};"
                                   f" border: 1px solid {c['border']}; border-radius: 5px; padding: 8px; }}")
        self.handle.setStyleSheet(f"background-color: {c['splitter']}; border-radius: 3px;")
        self.status_line.setStyleSheet(f"background-color: {c['statusbar_border']};")
        self.status_left.setStyleSheet(f"color: {c['fg']}; background: transparent;")
        self.status_right.setStyleSheet(f"color: {c['muted']}; background: transparent;")


class ThemeManagerDialog(QDialog):
    # Tabs of color rows. Each row: (label, background, text), where background and text are
    # (setting key, the color key in a full color set that it shows), or None if the item
    # has no such color. Background always comes first on the line, then text.
    TABS = [
        ("Main", [
            ("Main color (buttons, borders)", ('accent', 'primary'), None),
            ("Main window", ('background', 'background'), ('text', 'fg')),
            ("Panels", ('panel', 'container_bg'), None),
            ("Note and search boxes", ('textbox', 'content_bg'), None),
        ]),
        ("Message List", [
            ("Table", ('table_bg', 'table_bg'), ('table_text', 'table_fg')),
            ("Table header", ('header_bg', 'header_bg'), ('header_text', 'header_fg')),
        ]),
        ("Message", [
            ("Viewed message", ('message_bg', 'view_bg'), ('message_text', 'view_fg')),
        ]),
        ("Important Text", [
            ("Priority / critical (normally red)", None, ('priority', 'priority')),
            ("PGP signed, not checked yet (normally blue)", None, ('signed', 'signed')),
            ("Good signature and its checkmark (normally green)", None, ('sig_good', 'sig_good')),
            ("Bad signature and its X mark (normally red)", None, ('sig_bad', 'sig_bad')),
            ("Signature can't be confirmed (normally amber)", None, ('sig_unsure', 'sig_unsure')),
        ]),
    ]
    TIPS = {
        'text': "Text everywhere except the table and the viewed message",
        'accent': "Buttons, borders and highlights (button text is picked to be readable)",
    }
    # Flat list (setting key, label, color key), used to show and pick colors
    ROWS = [(part[0], f"{label} {kind}", part[1]) for _, rows in TABS for label, bg, fg in rows
            for kind, part in (("background", bg), ("text", fg)) if part]

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Theme Manager")
        self.themes, self.active = migrate_settings(settings)
        self.saved_themes = json.loads(json.dumps(self.themes))   # to spot unsaved changes
        self.saved_active = self.active
        self.drafts = {}      # edits to built-in themes, by name (become a new theme on Apply)
        self.swatches = {}
        self.defaults = {}
        self._build()
        self._fill_list(select=self.active)

    def showEvent(self, event):
        super().showEvent(event)
        # Styles are applied by now, which makes some parts taller: grow to fit them
        self.resize(self.size().expandedTo(self.sizeHint()))

    # ------------------------------------------------------------------ layout
    def _build(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        main = QHBoxLayout()
        main.setSpacing(12)
        layout.addLayout(main, 1)

        # Left: theme list and its buttons
        left = QVBoxLayout()
        left.addWidget(QLabel("<b>Themes</b>"))
        self.list = QListWidget()
        use_list_font(self.list)
        self.list.setItemDelegate(OneLineRowDelegate(self.list))
        self.list.setMinimumWidth(260)   # room for the longest name in the larger text
        self.list.currentItemChanged.connect(lambda *_: self._selection_changed())
        left.addWidget(self.list, 1)
        grid = QGridLayout()
        grid.setSpacing(6)
        self.new_btn = QPushButton("New")
        self.new_btn.setToolTip("Make a new theme, starting from Light")
        self.copy_btn = QPushButton("Copy")
        self.copy_btn.setToolTip("Make a new theme from the selected one")
        self.rename_btn = QPushButton("Rename")
        self.delete_btn = QPushButton("Delete")
        self.import_btn = QPushButton("Import...")
        self.import_btn.setToolTip("Load a theme from a .mvtheme file")
        self.export_btn = QPushButton("Export...")
        self.export_btn.setToolTip("Save the selected theme to a .mvtheme file to share it")
        for i, (b, f) in enumerate(((self.new_btn, self._new), (self.copy_btn, self._copy),
                                    (self.rename_btn, self._rename), (self.delete_btn, self._delete),
                                    (self.import_btn, self._import), (self.export_btn, self._export))):
            b.clicked.connect(f)
            grid.addWidget(b, i // 2, i % 2)
        left.addLayout(grid)
        main.addLayout(left)

        # Right: preview, then the selected theme's colors
        right = QVBoxLayout()
        right.setSpacing(8)
        self.preview_title = QLabel()
        right.addWidget(self.preview_title)
        self.preview = ThemePreview()
        right.addWidget(self.preview, 1)

        colors = QGroupBox("Colors")
        colors_layout = QVBoxLayout()
        start_row = QHBoxLayout()
        start_row.addWidget(QLabel("Start from"))
        self.base_combo = QComboBox()
        self.base_combo.addItems(['Light', 'Dark'])
        self.base_combo.setToolTip("The light or dark theme this theme's colors are put on top of")
        self.base_combo.currentTextChanged.connect(self._base_changed)
        start_row.addWidget(self.base_combo)
        start_row.addStretch()
        colors_layout.addLayout(start_row)
        self.tabs = QTabWidget()
        for title, rows in self.TABS:
            page = QWidget()
            grid = QGridLayout(page)
            grid.setHorizontalSpacing(6)
            grid.setColumnStretch(0, 1)
            grid.setColumnMinimumWidth(4, 14)   # gap between the background and text halves
            for row, (label, bg, fg) in enumerate(rows):
                grid.addWidget(QLabel(label), row, 0)
                if bg:
                    self._add_color(grid, row, 1, "Background", bg[0])
                if fg:
                    self._add_color(grid, row, 5, "Text", fg[0])
            grid.setRowStretch(len(rows), 1)
            self.tabs.addTab(page, title)
        colors_layout.addWidget(self.tabs)
        self.color_hint = QLabel()
        self.color_hint.setWordWrap(True)
        self.color_hint.setStyleSheet(f"color: {AppTheme.COLORS['muted']}; font-size: 10pt; border: none;")
        colors_layout.addWidget(self.color_hint)
        self.problem_label = QLabel()
        self.problem_label.setWordWrap(True)
        self.problem_label.setStyleSheet(f"color: {AppTheme.COLORS['error']}; font-weight: bold; border: none;")
        self.problem_label.hide()
        colors_layout.addWidget(self.problem_label)
        colors.setLayout(colors_layout)
        right.addWidget(colors)
        main.addLayout(right, 1)

        # Bottom
        self._build_bottom(layout)

    def _add_color(self, grid, row, col, kind, key):
        """A "Background" or "Text" label, its color button and a Default button."""
        name = QLabel(f"{kind}:")
        name.setStyleSheet(f"color: {AppTheme.COLORS['fg']}; font-weight: bold; border: none;")
        grid.addWidget(name, row, col, Qt.AlignRight)
        swatch = QPushButton()
        swatch.setCursor(Qt.PointingHandCursor)
        swatch.setToolTip(self.TIPS.get(key, f"Click to choose the {kind.lower()} color"))
        swatch.clicked.connect(lambda _, k=key: self._choose(k))
        self.swatches[key] = swatch
        grid.addWidget(swatch, row, col + 1)
        reset = QPushButton("Default")
        reset.setToolTip("Use the color from the Light or Dark theme it starts from")
        reset.clicked.connect(lambda _, k=key: self._set(k, ''))
        self.defaults[key] = reset
        grid.addWidget(reset, row, col + 2)

    def _build_bottom(self, layout):
        bottom = QHBoxLayout()
        hint = QLabel("Apply uses the theme selected in the list. A new theme shows after MsgViewer restarts.")
        hint.setWordWrap(True)
        hint.setStyleSheet(f"color: {AppTheme.COLORS['muted']}; font-size: 10pt; border: none;")
        bottom.addWidget(hint, 1)
        apply_btn = QPushButton("Apply")
        apply_btn.setDefault(True)
        apply_btn.clicked.connect(self.accept)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        bottom.addWidget(apply_btn)
        bottom.addWidget(cancel_btn)
        layout.addLayout(bottom)

    # ------------------------------------------------------------------ list
    def _fill_list(self, select=None):
        self.list.blockSignals(True)
        self.list.clear()
        for name in AppTheme.BUILT_IN + sorted(self.themes, key=str.lower):
            built_in = name in AppTheme.BUILT_IN
            item = QListWidgetItem(self._item_text(name))
            item.setData(Qt.UserRole, name)
            if name == 'Auto':
                item.setToolTip("Light or Dark, following your computer's setting")
            self.list.addItem(item)
            if name == select:
                self.list.setCurrentItem(item)
        self.list.blockSignals(False)
        if not self.list.currentItem():
            self.list.setCurrentRow(0)
        self._selection_changed()

    def _item_text(self, name):
        text = name
        if name in AppTheme.BUILT_IN:
            text += "   (built-in, edited)" if self._edited(name) else "   (built-in)"
        if name == self.saved_active:
            text += "   ✓ in use"
        return text

    def _edited(self, name):
        """True if a built-in theme has a draft that differs from the theme itself."""
        draft = self.drafts.get(name)
        if not draft:
            return False
        return draft != AppTheme.settings_for(name)

    def _editable(self, name=None):
        """The color settings being edited: a user theme, or a built-in theme's draft
        (made on the first change)."""
        name = name or self.selected()
        if name in self.themes:
            return self.themes[name]
        if name not in self.drafts:
            self.drafts[name] = AppTheme.settings_for(name)
        return self.drafts[name]

    def _after_edit(self):
        item = self.list.currentItem()
        if item:
            item.setText(self._item_text(self.selected()))
        self._refresh()

    def _settings(self, name=None):
        """The settings of a theme as shown now: a user theme, an edited built-in's draft,
        or the built-in theme itself."""
        name = name or self.selected()
        if name in self.themes:
            return self.themes[name]
        if self._edited(name):
            return self.drafts[name]
        return AppTheme.settings_for(name)

    def selected(self):
        item = self.list.currentItem()
        return item.data(Qt.UserRole) if item else 'Auto'

    def _is_user(self, name=None):
        return (name or self.selected()) in self.themes

    def _selection_changed(self):
        name = self.selected()
        user = self._is_user(name)
        for b in (self.rename_btn, self.delete_btn, self.export_btn):
            b.setEnabled(user)
        settings = self.themes.get(name) or self.drafts.get(name)
        if settings:
            self.base_combo.blockSignals(True)
            self.base_combo.setCurrentText(settings.get('base', 'Light'))
            self.base_combo.blockSignals(False)
        if user:
            self.color_hint.setText("The Important Text colors are how priority and signed messages stand out "
                                    "in the list: pick ones that are easy to see on the table background.")
        else:
            self.color_hint.setText("This is a built-in theme, so it doesn't change: you can try colors here, "
                                    "and when you press Apply they are saved as a new theme with a name you choose.")
        self._refresh()

    # ------------------------------------------------------------------ colors
    def _colors(self, name=None):
        name = name or self.selected()
        if name in self.themes:
            return AppTheme.colors_for('Custom', self.themes[name])
        if self._edited(name):
            return AppTheme.colors_for('Custom', self.drafts[name])
        return AppTheme.colors_for(name)

    def _refresh(self):
        """Show the selected theme's colors on the swatches and in the preview."""
        name = self.selected()
        c, light_dark = self._colors(name)
        custom = self.themes.get(name) or (self.drafts.get(name) if self._edited(name) else None) \
            or AppTheme.PRESETS.get(name) or {}
        for key, _, color_key in self.ROWS:
            color = c[color_key]
            chosen = bool(custom.get(key))
            self.swatches[key].setText(color if chosen else f"Default {color}")
            self.swatches[key].setStyleSheet(
                f"QPushButton {{ background-color: {color}; color: {AppTheme.readable_text_on(color)};"
                f" border: 1px solid #888888; border-radius: 3px; padding: 4px 6px; min-width: 125px;"
                f" font-weight: {'bold' if chosen else 'normal'}; }}")
        if not self._is_user(name) and not self._edited(name):
            base = light_dark if name == 'Auto' else AppTheme.settings_for(name)['base']
            self.base_combo.blockSignals(True)
            self.base_combo.setCurrentText(base)
            self.base_combo.blockSignals(False)
        extra = f" (your computer is set to {light_dark} now)" if name == 'Auto' else ""
        if self._edited(name):
            extra += " \u2014 edited, will be saved as a new theme"
        self.preview_title.setText(f"<b>Preview: {name}</b>{extra}")
        self.preview.show_colors(c)
        problems = AppTheme.readability_problems(self._settings(name))
        self.problem_label.setVisible(bool(problems))
        self.problem_label.setText("\u26a0 Hard to read: " + "; ".join(
            f"{p['label']} on {p['bg_label']} ({p['ratio']:.1f} to 1, needs {p['minimum']:g})" for p in problems)
            + (". The important text ones must be changed before Apply." if any(p['important'] for p in problems)
               else ". You can still apply it.") if problems else "")

    def _base_changed(self, base):
        self._editable()['base'] = base
        self._after_edit()

    def _choose(self, key):
        c, _ = self._colors()
        current = QColor(c[dict((k, ck) for k, _, ck in self.ROWS)[key]])
        color = QColorDialog.getColor(current, self, "Choose a color")
        if color.isValid():
            self._set(key, color.name().upper())

    def _set(self, key, value):
        text_settings = {check[0] for check in AppTheme.CHECKS}
        if key in text_settings and value:
            trial = dict(self._settings(), **{key: value})
            problems = AppTheme.readability_problems(trial, only=key)
            if any(p['important'] for p in problems):
                self._too_hard_to_read(value, problems)
                return
            if problems and not self._use_anyway(value, problems):
                return
        self._editable()[key] = value
        self._after_edit()

    @staticmethod
    def _problem_lines(problems):
        """One short line per background, then which way to go and the minimum."""
        lines = [f"\u2022 {p['bg_label'][4:].capitalize()} ({p['bg_color']}): {p['ratio']:.1f} to 1"
                 for p in problems]
        darker = sum(AppTheme.luminance(p['bg_color']) > 0.18 for p in problems) * 2 >= len(problems)
        return ("\n".join(lines) + f"\n\nNeeds at least {problems[0]['minimum']:g} to 1. "
                f"A {'darker' if darker else 'lighter'} color would be easier to read.")

    def _too_hard_to_read(self, value, problems):
        """Explain why an important-text color was not used."""
        box = QMessageBox(QMessageBox.Warning, "Color Too Hard to Read",
            f"{value} can't be used for {problems[0]['label']}. It would be hard to read on:\n\n"
            + self._problem_lines(problems)
            + "\n\nPriority and signature colors have to stand out, so this can't be skipped.",
            parent=self)
        box.setStyleSheet("QLabel { min-width: 440px; }")
        box.exec_()

    def _use_anyway(self, value, problems):
        """Warn that a normal-text color is hard to read. Returns True for Apply Anyway."""
        box = QMessageBox(QMessageBox.Warning, "Hard to Read",
                          f"{value} may be hard to read as {problems[0]['label']} on:\n\n"
                          + self._problem_lines(problems)
                          + "\n\nUse it anyway?", parent=self)
        box.setStyleSheet("QLabel { min-width: 440px; }")
        anyway = box.addButton("Apply Anyway", QMessageBox.AcceptRole)
        box.addButton(QMessageBox.Cancel)
        box.setDefaultButton(QMessageBox.Cancel)
        box.exec_()
        return box.clickedButton() is anyway

    # ------------------------------------------------------------------ list buttons
    def _ask_name(self, title, label, start=""):
        """Ask for a theme name that isn't taken. Returns None if cancelled."""
        name = start
        while True:
            name, ok = QInputDialog.getText(self, title, label, QLineEdit.Normal, name)
            if not ok:
                return None
            name = name.strip()
            taken = {n.lower() for n in AppTheme.BUILT_IN + list(self.themes) + ['Custom']}
            if not name:
                QMessageBox.warning(self, title, "Please type a name.")
            elif name.lower() in taken:
                QMessageBox.warning(self, title, f"There is already a theme called \"{name}\".")
            else:
                return name

    def _unique_name(self, name):
        taken = {n.lower() for n in AppTheme.BUILT_IN + list(self.themes) + ['Custom']}
        if name.lower() not in taken:
            return name
        n = 2
        while f"{name} ({n})".lower() in taken:
            n += 1
        return f"{name} ({n})"

    def _new(self):
        name = self._ask_name("New Theme", "Name for the new theme:", self._unique_name("My Theme"))
        if name:
            self.themes[name] = dict(AppTheme.CUSTOM_DEFAULT)
            self._fill_list(select=name)

    def _copy(self):
        source = self.selected()
        name = self._ask_name("Copy Theme", f"Name for the copy of {source}:", self._unique_name(f"{source} copy"))
        if not name:
            return
        if source in self.themes:
            self.themes[name] = dict(self.themes[source])
        elif self._edited(source):  # an edited built-in: copy the edits
            self.themes[name] = dict(self.drafts.pop(source))
        else:  # a built-in: start from its colors
            self.themes[name] = AppTheme.settings_for(source)
        self._fill_list(select=name)

    def _rename(self):
        old = self.selected()
        if old not in self.themes:
            return
        name = self._ask_name("Rename Theme", f"New name for {old}:", old)
        if name and name != old:
            self.themes[name] = self.themes.pop(old)
            if self.active == old:
                self.active = name
            if self.saved_active == old:
                self.saved_active = name
            self._fill_list(select=name)

    def _delete(self):
        name = self.selected()
        if name not in self.themes:
            return
        note = "\n\nIt is the theme in use, so MsgViewer will go back to Auto." if name == self.saved_active else ""
        if QMessageBox.question(self, "Delete Theme", f"Delete the theme \"{name}\"?{note}",
                                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            return
        del self.themes[name]
        if self.saved_active == name:
            self.saved_active = 'Auto'
        self._fill_list(select='Auto')

    def _export(self):
        name = self.selected()
        if name not in self.themes:
            return
        safe = re.sub(r'[^\w\- ]+', '', name).strip() or "theme"
        path, _ = QFileDialog.getSaveFileName(self, "Export Theme", os.path.join(os.path.expanduser("~"), f"{safe}.mvtheme"),
                                              FILE_FILTER)
        if not path:
            return
        if not os.path.splitext(path)[1]:
            path += ".mvtheme"
        data = dict({'format': FILE_FORMAT, 'version': 1, 'name': name}, **self.themes[name])
        try:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)
        except OSError as e:
            QMessageBox.warning(self, "Export Theme", f"Couldn't save the theme:\n{e}")

    def _import(self):
        path, _ = QFileDialog.getOpenFileName(self, "Import Theme", os.path.expanduser("~"), FILE_FILTER)
        if not path:
            return
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if not isinstance(data, dict) or data.get('format') != FILE_FORMAT:
                raise ValueError("this isn't a MsgViewer theme file")
            theme = dict(AppTheme.CUSTOM_DEFAULT)
            theme['base'] = 'Dark' if data.get('base') == 'Dark' else 'Light'
            for key in (k for k in AppTheme.CUSTOM_DEFAULT if k != 'base'):
                value = str(data.get(key) or '')
                if value and not HEX.match(value):
                    raise ValueError(f"the {key} color \"{value}\" isn't a color like #1A2B3C")
                theme[key] = value.upper()
        except (OSError, ValueError) as e:
            QMessageBox.warning(self, "Import Theme", f"Couldn't load the theme: {e}")
            return
        name = self._unique_name(str(data.get('name') or os.path.splitext(os.path.basename(path))[0]).strip() or "Imported")
        self.themes[name] = theme
        self._fill_list(select=name)

    # ------------------------------------------------------------------ closing
    def changed(self):
        return self.themes != self.saved_themes or self.selected() != self.saved_active

    def accept(self):
        """An edited built-in theme is saved as a new theme: ask for its name first.
        Cancelling the name keeps the Theme Manager open."""
        name = self.selected()
        problems = [p for p in AppTheme.readability_problems(self._settings(name)) if p['important']]
        if problems:
            QMessageBox.warning(
                self, "Hard to Read",
                f"Some important text in {name} would be hard to read:\n\n"
                + "\n".join(f"\u2022 {p['label']} ({p['color']}) on {p['bg_label']} ({p['bg_color']}): "
                             f"{p['ratio']:.1f} to 1, needs {p['minimum']:g}" for p in problems)
                + "\n\nPriority and signature colors have to stand out. Change the text or "
                  "background colors listed, then press Apply again.")
            return
        if name in AppTheme.BUILT_IN and self._edited(name):
            new = self._ask_name(
                "Save as a New Theme",
                f"{name} is a built-in theme, so your changes will be saved as a new theme.\n\n"
                "Name for the new theme:", self._unique_name(f"My {name}"))
            if not new:
                return
            self.themes[new] = dict(self.drafts.pop(name))
            self._fill_list(select=new)
        super().accept()

    def reject(self):
        edited = any(self._edited(n) for n in AppTheme.BUILT_IN)
        if (self.themes != self.saved_themes or edited) and QMessageBox.question(
                self, "Discard Changes", "Throw away the changes to your themes?",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            return
        super().reject()

    def get_settings(self):
        """What to save: the theme selected in the list, and all the user's themes."""
        return {'theme': self.selected(), 'user_themes': self.themes}
