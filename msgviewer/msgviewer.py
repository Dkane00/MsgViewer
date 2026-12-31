import sys
import os
import subprocess
import shutil
import time
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import json
import datetime
from pathlib import Path
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTreeWidget, QTreeWidgetItem,
    QTextEdit, QScrollBar, QFileDialog, QStatusBar,
    QMessageBox, QMenu, QFrame, QCheckBox, QStackedWidget, QComboBox, QDialog,
    QGroupBox, QLineEdit, QListWidget, QListWidgetItem, QGridLayout, QSplitter, QHeaderView, QScrollArea,
    QStyledItemDelegate, QSizePolicy, QStyleOptionViewItem
)
from PyQt5.QtCore import QUrl, Qt, QTimer, QDate, QByteArray, QSize, QFileSystemWatcher
import unicodedata
from PyQt5.QtGui import QDesktopServices, QFont, QFontMetrics, QPalette, QColor, QIcon, QBrush, QTextCursor, QPixmap
from app_theme import AppTheme, use_message_list_font
from note_dialog import NoteDialog
from filter_dialog import FilterDialog
from file_processor import FileProcessor
from parser import Parser
from tag_manager import TagManager
from theme_manager import ThemeManagerDialog
from sidebar import Sidebar, SettingsPopout, NotesPopout, UpdatePopout, HelpPopout, AboutPopout
from seen_messages import SeenMessages
from quick_filters import QuickFilters, toggle_style
from signature_results import SignatureResults
from form_types import (detect_form_type, FORMS_WITH_PRECEDENCE, is_every_form_type,
                        flmsg_key, is_priority, is_status_alert, STATUS_FORMS, MESSAGE_EXTENSIONS, is_winlink,
                        refresh_winlink_filters)
import flmsg_forms
import mcforms
import winlink
import wrap_files
import updater
from pgp_utils import PGPUtils, SignatureViewer
import re
import webbrowser

APP_VERSION = "4.2.0"
APP_NAME = "MsgViewer"   # formerly FLMsgViewer (original program by Rich Whittington (KD9DSS))
updater.USER_AGENT = f"{APP_NAME}/{APP_VERSION}"


def _settings_dir(name):
    return Path.home() / (f".config/{name.lower()}" if os.name != 'nt' else f"AppData/Roaming/{name}")


def config_dir():
    """The settings folder (~/.config/msgviewer, or AppData/Roaming/MsgViewer on Windows).

    The app used to be called FLMsgViewer. The first time MsgViewer starts, it copies the
    old settings folder (~/.config/flmsgviewer or AppData/Roaming/FlmsgViewer) over, so
    saved folders, theme, window layout and read/unread marks carry on. The old folder is
    left in place as a backup.
    """
    new = _settings_dir(APP_NAME)
    old = Path.home() / (".config/flmsgviewer" if os.name != 'nt' else "AppData/Roaming/FlmsgViewer")
    if not new.exists() and old.is_dir():
        try:
            shutil.copytree(old, new)
        except OSError as e:
            print(f"Couldn't copy old settings from {old}: {e}")
    return new


def settings_file_path():
    return config_dir() / "settings.json"


def _is_old_program_dir(folder):
    """True for an old FLMsgViewer program folder (flmsgviewer3_8_Share, flmsgviewer3_9_2, ...)."""
    return Path(folder).name.lower().startswith("flmsgviewer")


def _notes_are_empty(notes_dir):
    """True if a notes folder has no notes yet (missing, or only an empty tags.json)."""
    notes_dir = Path(notes_dir)
    if not notes_dir.is_dir():
        return True
    if any(notes_dir.rglob("*_note.txt")):
        return False
    tags = notes_dir / "tags.json"
    try:
        return not tags.exists() or not json.loads(tags.read_text(encoding='utf-8') or "[]")
    except (OSError, ValueError):
        return False   # unreadable tags file: leave the folder alone


def notes_dir():
    """Where notes and tags are kept: MyNotesAnnotations in the settings folder.

    They used to live in the program folder, but an update replaces that folder, so
    since 4.1.0 they are kept with the settings instead.
    """
    return config_dir() / "MyNotesAnnotations"


def default_html_dir():
    """Default "Save to HTML" folder: Documents/MsgViewer Saved HTML (or in the home folder)."""
    docs = Path.home() / "Documents"
    return (docs if docs.is_dir() else Path.home()) / "MsgViewer Saved HTML"


def temp_form_path():
    """The scratch page View Form opens in the browser (kept out of the program folder)."""
    folder = config_dir()
    folder.mkdir(parents=True, exist_ok=True)
    return str(folder / "temp_form.html")


def _copy_new_files(src, dst):
    """Copy every file in src into dst that dst doesn't have yet. Returns how many."""
    copied = 0
    dst.mkdir(parents=True, exist_ok=True)
    for f in src.rglob("*"):
        target = dst / f.relative_to(src)
        if f.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        elif not target.exists():
            shutil.copy2(f, target)
            copied += 1
    return copied


def move_user_data(program_dir, old_dirs=()):
    """Bring notes, tags and saved HTML pages from older program folders to where they
    are kept now (see notes_dir() and default_html_dir()), so updates can't lose them.

    Looks in, most likely first:
    - this program folder (MsgViewer 4.0.x kept MyNotesAnnotations and Saved_HTML here);
    - old_dirs: folders the installer names (the folder it was run from, where the
      user put the new version over the old one);
    - the old FLMsgViewer program folder (flmsgviewer3_8_Share or similar), found from
      the saved HTML folder in the settings, next to this folder, or in the home,
      Documents, Downloads or Desktop folder.
    Notes are copied only if there are none in the new place yet. If the "Save to HTML"
    folder setting points into one of those program folders, its pages are copied to the
    new default folder and the setting is changed to it. Old folders are never changed,
    so they stay as a backup. Returns a list of short messages for the status bar.
    """
    program_dir = Path(program_dir).resolve()
    done = []
    settings_file = settings_file_path()
    try:
        settings = json.loads(settings_file.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        settings = {}

    candidates = [program_dir] + [Path(d) for d in old_dirs if Path(d).is_dir()]
    html_dir = settings.get('html_save_directory')
    if html_dir and Path(html_dir).name == "Saved_HTML" and _is_old_program_dir(Path(html_dir).parent):
        candidates.append(Path(html_dir).parent)
    # Old FLMsgViewer folders next to this one, or in the usual places people unpack to
    # (an installed copy lives far from where FLMsgViewer was unpacked)
    home = Path.home()
    old_dirs = []
    for parent in (program_dir.parent, home, home / "Documents", home / "Downloads", home / "Desktop"):
        try:
            old_dirs += [d for d in parent.iterdir()
                         if d.is_dir() and _is_old_program_dir(d) and (d / "MyNotesAnnotations").is_dir()]
        except OSError:
            pass
    old_dirs.sort(key=lambda d: (d / "MyNotesAnnotations").stat().st_mtime, reverse=True)
    candidates += old_dirs
    seen = []
    for d in candidates:
        d = d.resolve()
        if d not in seen:
            seen.append(d)
    candidates = seen

    # Notes and tags
    new_notes = notes_dir()
    if _notes_are_empty(new_notes):
        for old_dir in candidates:
            old_notes = old_dir / "MyNotesAnnotations"
            if old_notes.is_dir() and not _notes_are_empty(old_notes):
                try:
                    _copy_new_files(old_notes, new_notes)
                    # an empty tags.json may already be there; take the old one
                    if (old_notes / "tags.json").exists():
                        shutil.copy2(old_notes / "tags.json", new_notes / "tags.json")
                    name = "FLMsgViewer" if _is_old_program_dir(old_dir) else "your old MsgViewer folder"
                    done.append(f"Copied your notes and tags from {name} to the settings folder.")
                    print(f"Copied notes and tags from {old_notes} to {new_notes}")
                except OSError as e:
                    print(f"Couldn't copy notes from {old_notes}: {e}")
                break

    # "Save to HTML" folder: unset (old default = program folder's Saved_HTML) or set
    # to the Saved_HTML of one of the program folders above
    if html_dir:
        old_html = Path(html_dir)
    else:
        old_html = next((d / "Saved_HTML" for d in candidates if (d / "Saved_HTML").is_dir()),
                        program_dir / "Saved_HTML")
    if old_html.name == "Saved_HTML" and old_html.parent.resolve() in candidates \
            and (html_dir or old_html.is_dir()):
        new_html = default_html_dir()
        try:
            copied = _copy_new_files(old_html, new_html) if old_html.is_dir() else 0
            settings['html_save_directory'] = str(new_html)
            settings_file.parent.mkdir(parents=True, exist_ok=True)
            settings_file.write_text(json.dumps(settings, indent=4), encoding='utf-8')
            print(f"Save to HTML folder moved from {old_html} to {new_html} ({copied} files copied)")
            if copied:
                done.append(f"Copied your saved HTML pages to {new_html}.")
        except OSError as e:
            print(f"Couldn't move the Save to HTML folder: {e}")
    return done


def saved_theme_choice():
    """What AppTheme.apply() needs for the saved theme: (theme, custom colors)."""
    try:
        with open(settings_file_path(), 'r', encoding='utf-8') as f:
            return AppTheme.resolve(json.load(f))
    except Exception:
        return 'Auto', None


class MessageItem(QTreeWidgetItem):
    """A message list row. The symbol column has no text, so it sorts by a number."""

    def __lt__(self, other):
        col = self.treeWidget().sortColumn()
        if col == FileViewerApp.COL_MARK:
            return (self.data(col, Qt.UserRole) or 0) < (other.data(col, Qt.UserRole) or 0)
        return self.text(col) < other.text(col)


class OneLineRowDelegate(QStyledItemDelegate):
    """Makes every message-list row exactly one line of text tall, with or without an
    icon. (The list gives all rows the height of the top row, so one taller row, e.g. one
    with an icon, used to make the whole list look double-spaced after sorting.)"""
    def sizeHint(self, option, index):
        size = super().sizeHint(option, index)
        size.setHeight(option.fontMetrics.height())
        return size

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        if index.column() == FileViewerApp.COL_MARK:
            # Symbols line up on the right, so a single one has no gap after it
            option.decorationPosition = QStyleOptionViewItem.Right
            option.decorationAlignment = Qt.AlignRight | Qt.AlignVCenter


class OrphanedNotesDialog(QDialog):
    def __init__(self, notes_dir, directories, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Clean Up Orphaned Notes")
        self.notes_dir = Path(notes_dir)
        self.directories = directories
        self.orphaned_notes = []
        self.initUI()

    def initUI(self):
        self.setMinimumSize(640, 400)  # wide enough for its four buttons
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(10, 10, 10, 10)

        # Instructions
        instructions = QLabel("Select notes to move to Orphaned_Notes. These notes have no matching message files in the selected directories.")
        instructions.setWordWrap(True)
        layout.addWidget(instructions)

        # Orphaned Notes List
        notes_group = QGroupBox("Orphaned Notes")
        notes_layout = QVBoxLayout()
        notes_layout.setContentsMargins(10, 10, 10, 10)
        self.notes_list = QListWidget()
        self.notes_list.setSelectionMode(QListWidget.MultiSelection)
        self.populate_orphaned_notes()
        notes_layout.addWidget(self.notes_list)
        notes_group.setLayout(notes_layout)
        layout.addWidget(notes_group)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)
        select_all_btn = QPushButton("Select All")
        select_all_btn.clicked.connect(self.select_all)
        btn_layout.addWidget(select_all_btn)
        deselect_all_btn = QPushButton("Deselect All")
        deselect_all_btn.clicked.connect(self.deselect_all)
        btn_layout.addWidget(deselect_all_btn)
        move_btn = QPushButton("Move Selected to Orphaned_Notes")
        move_btn.clicked.connect(self.move_selected)
        btn_layout.addWidget(move_btn)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)
        # Make each button wide enough for its bold label (the styling makes text bold,
        # which the default size doesn't allow for, so the labels were cut off)
        bold = QFont(self.font()); bold.setBold(True)
        for button in (select_all_btn, deselect_all_btn, move_btn, cancel_btn):
            # (as a style rule: the window's "min-width: 60px" style overrides setMinimumWidth)
            button.setStyleSheet(f"min-width: {QFontMetrics(bold).horizontalAdvance(button.text()) + 24}px;")
        layout.addLayout(btn_layout)

    def showEvent(self, event):
        super().showEvent(event)
        # Styles are applied by now, which makes the buttons wider: grow to fit them
        self.resize(self.size().expandedTo(self.sizeHint()))

    def populate_orphaned_notes(self):
        self.orphaned_notes = []
        self.notes_list.clear()
        if not self.notes_dir.exists():
            return
        # Get all message filenames (stems) from directories
        message_stems = set()
        for directory in self.directories:
            if not os.path.isdir(directory):
                continue
            for file in Path(directory).rglob("*"):
                # '.k2s' was missing, so every note on a .k2s message was wrongly called orphaned
                if file.is_file() and file.suffix.lower() in MESSAGE_EXTENSIONS:
                    message_stems.add(file.stem)
        # Check notes in MyNotesAnnotations
        for note_file in self.notes_dir.glob("*.txt"):
            if note_file.is_file() and note_file.name.endswith("_note.txt"):
                note_stem = note_file.name[:-9]  # Remove "_note.txt"
                if note_stem not in message_stems:
                    self.orphaned_notes.append(note_file)
                    self.notes_list.addItem(note_file.name)

    def select_all(self):
        for i in range(self.notes_list.count()):
            self.notes_list.item(i).setSelected(True)

    def deselect_all(self):
        self.notes_list.clearSelection()

    def move_selected(self):
        selected_items = self.notes_list.selectedItems()
        if not selected_items:
            QMessageBox.information(self, "No Selection", "No notes selected to move.", QMessageBox.Ok)
            return
        reply = QMessageBox.question(self, "Confirm Move", 
                                     f"Move {len(selected_items)} selected notes to MyNotesAnnotations/Orphaned_Notes?", 
                                     QMessageBox.Yes | QMessageBox.No)
        if reply != QMessageBox.Yes:
            return
        orphaned_notes_dir = self.notes_dir / "Orphaned_Notes"
        orphaned_notes_dir.mkdir(exist_ok=True)
        moved_count = 0
        for item in selected_items:
            note_file = self.notes_dir / item.text()
            target_path = orphaned_notes_dir / item.text()
            # Handle filename conflicts
            base_name = target_path.stem
            suffix = target_path.suffix
            counter = 1
            while target_path.exists():
                target_path = orphaned_notes_dir / f"{base_name}_{counter}{suffix}"
                counter += 1
            try:
                shutil.move(str(note_file), str(target_path))
                moved_count += 1
            except (OSError, shutil.Error) as e:
                QMessageBox.critical(self, "Error", f"Failed to move {note_file.name}: {e}", QMessageBox.Ok)
        self.accept()
        if hasattr(self.parent(), 'show_styled_message'):
            self.parent().show_styled_message(f"Moved {moved_count} notes to MyNotesAnnotations/Orphaned_Notes", 8000, "#000000")

class DirectoriesDialog(QDialog):
    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Folder Settings")
        self.settings = settings
        self.no_directories = not settings.get('directories', [])
        self.initUI()

    def initUI(self):
        self.setMinimumWidth(640)
        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        layout.setContentsMargins(10, 8, 10, 10)
        folders_page = layout

        # Add/Remove/Clear buttons (in a column beside the folder list)
        file_btn_layout = QVBoxLayout()
        file_btn_layout.setSpacing(4)
        add_btn = QPushButton("Add")
        add_btn.clicked.connect(self.add_directory)
        remove_btn = QPushButton("Remove")
        remove_btn.clicked.connect(self.remove_directory)
        clear_btn = QPushButton("Clear")
        clear_btn.clicked.connect(self.clear_directories)
        file_btn_layout.addWidget(add_btn)
        file_btn_layout.addWidget(remove_btn)
        file_btn_layout.addWidget(clear_btn)

        # Message folders (where FLMsg and FLAMP save received messages)
        file_group = QGroupBox("Message Folders (FLMsg and FLAMP)")
        self.file_layout = QVBoxLayout()      # the list (or the first-start note)
        self.file_layout.setContentsMargins(0, 0, 0, 0)
        self.file_list = QListWidget()
        self.file_list.addItems(self.settings.get('directories', []))
        self._fit_rows(self.file_list, 3)      # room for the FLMsg and FLAMP folders
        self.file_list.setToolTip("Usually ~/.nbems/ICS/messages (FLMsg) and ~/.nbems/FLAMP/rx (FLAMP)")
        self.welcome_label = QLabel("Please add your FLMsg and FLAMP message folders.")
        self.welcome_label.setStyleSheet(f"font-weight: bold; font-size: 12pt; color: {AppTheme.COLORS['error']}; text-align: center;")
        self.welcome_label.setWordWrap(True)
        if self.no_directories:
            self.file_layout.addWidget(self.welcome_label)
            self.file_list.setVisible(False)
        else:
            self.file_layout.addWidget(self.file_list)
            self.welcome_label.setVisible(False)
        file_row = QHBoxLayout()
        file_row.addLayout(self.file_layout, 1)
        file_row.addLayout(file_btn_layout)
        self.auto_refresh_checkbox = QCheckBox("Automatic folder checking")
        self.auto_refresh_checkbox.setChecked(self.settings.get('auto_refresh', True))
        self.auto_refresh_checkbox.setToolTip(
            "Refresh the list by itself when FLMsg or FLAMP saves a new message")
        file_box = QVBoxLayout()
        file_box.addLayout(file_row)
        file_box.addWidget(self.auto_refresh_checkbox)
        file_group.setLayout(file_box)
        folders_page.addWidget(file_group)

        # Where Save to HTML puts its pages
        html_group = QGroupBox("HTML Save Folder")
        html_layout = QHBoxLayout()
        html_layout.setContentsMargins(10, 10, 10, 10)
        self.html_path = QLineEdit(self.settings.get('html_save_directory', str(default_html_dir())))
        self.html_path.setReadOnly(True)
        html_layout.addWidget(self.html_path)
        html_change_btn = QPushButton("Change")
        html_change_btn.clicked.connect(self.change_html_directory)
        html_layout.addWidget(html_change_btn)
        html_group.setLayout(html_layout)
        folders_page.addWidget(html_group)

        home = str(Path.home())
        short = lambda p: str(p).replace(home, '~', 1)

        # MCForms: read from JS8Call's own log(s) of directed messages
        mc_group = QGroupBox("MCForms (JS8Spotter)")
        mc_page = QVBoxLayout(mc_group)
        mc_page.setSpacing(4)
        self.mcforms_checkbox = QCheckBox("Show MCForms heard by JS8Call")
        self.mcforms_checkbox.setChecked(self.settings.get('mcforms_enabled', True))
        self.mcforms_checkbox.setToolTip("MCForms are read from JS8Call's DIRECTED.TXT log, "
                                         "so forms heard while MsgViewer was closed show too")
        mc_page.addWidget(self.mcforms_checkbox)
        mc_page.addWidget(QLabel("JS8Call logs (DIRECTED.TXT):"))
        self.logs_list = QListWidget()
        self.logs_list.setToolTip("JS8Call writes every directed message it hears to DIRECTED.TXT. "
                                  "Default: every JS8Call log in its usual place; a JS8Call started "
                                  "with --rig-name keeps its own log, and that one is read too.")
        self.logs_list.setTextElideMode(Qt.ElideMiddle)      # long paths: cut in the middle
        self.logs_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._fit_rows(self.logs_list, 2)
        logs_row = QHBoxLayout()
        logs_row.addWidget(self.logs_list, 1)
        logs_buttons = QVBoxLayout()
        logs_buttons.setSpacing(4)
        for text, slot in (("Add...", self.add_log), ("Remove", self.remove_log), ("Default", self.default_logs)):
            btn = QPushButton(text)
            btn.clicked.connect(slot)
            logs_buttons.addWidget(btn)
        logs_buttons.addStretch()
        logs_row.addLayout(logs_buttons)
        mc_page.addLayout(logs_row)
        chosen_logs = self.settings.get('js8call_logs') or []
        self._fill_logs(chosen_logs or [str(p) for p in mcforms.default_directed_logs()])
        self.mcforms_dir = self._folder_row(
            mc_page, "Extra or newer form files (.txt):",
            self.settings.get('mcforms_dir') or '', mcforms.default_user_forms_dir())
        layout.addWidget(mc_group)

        # Winlink: Pat's own mailbox folders, and its Standard_Forms for the form viewers
        wl_group = QGroupBox("Winlink (Pat)")
        wl_page = QVBoxLayout(wl_group)
        wl_page.setSpacing(4)
        self.winlink_checkbox = QCheckBox("Show Winlink messages received by Pat")
        self.winlink_checkbox.setChecked(self.settings.get('winlink_enabled', True))
        self.winlink_checkbox.setToolTip("Reads Pat's in and archive mailbox folders; "
                                         "Pat's messages aren't changed")
        wl_page.addWidget(self.winlink_checkbox)
        self.pat_mailbox = self._folder_row(
            wl_page, "Pat mailbox folder (its in and archive folders are read):",
            self.settings.get('pat_mailbox_dir') or '', winlink.default_mailbox_dir())
        self.pat_forms = self._folder_row(
            wl_page, "Pat forms folder (Winlink Standard Forms):",
            self.settings.get('pat_forms_dir') or '', winlink.default_forms_dir())
        forms_tip = QLabel("If this folder is empty, download the forms in Pat: Forms, Update.")
        forms_tip.setWordWrap(True)
        forms_tip.setStyleSheet(f"color: {AppTheme.COLORS.get('status_gray', '#777777')};")
        wl_page.addWidget(forms_tip)
        layout.addWidget(wl_group)
        layout.addStretch()


        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)
        btn_layout.addStretch()
        apply_btn = QPushButton("Apply")
        apply_btn.setDefault(True)
        apply_btn.clicked.connect(self.accept)
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(apply_btn)
        btn_layout.addWidget(self.cancel_btn)
        layout.addLayout(btn_layout)

        # Enforce directory selection on first run or no directories
        if self.no_directories:
            self.cancel_btn.setEnabled(False)
            self.file_list.itemSelectionChanged.connect(self.update_cancel_button)

    def update_cancel_button(self):
        """Enable Cancel button only if directories are selected."""
        self.cancel_btn.setEnabled(bool(self.file_list.count()))

    def add_directory(self):
        dialog = QFileDialog(self)
        dialog.setFileMode(QFileDialog.Directory)
        dialog.setOption(QFileDialog.ShowDirsOnly, True)
        if dialog.exec_():
            paths = dialog.selectedFiles()
            for path in paths:
                normalized_path = Path(path).resolve().as_posix()  # Normalize to absolute POSIX path
                if normalized_path not in [self.file_list.item(i).text() for i in range(self.file_list.count())]:
                    self.file_list.addItem(normalized_path)
            # Show file_list and hide welcome_label
            if self.file_list.count() > 0 and self.file_layout.indexOf(self.welcome_label) >= 0:
                self.file_layout.removeWidget(self.welcome_label)
                self.welcome_label.setVisible(False)
                self.file_layout.insertWidget(0, self.file_list)
                self.file_list.setVisible(True)
                self.file_layout.update()
            self.update_cancel_button()

    def remove_directory(self):
        selected = self.file_list.selectedItems()
        for item in selected:
            self.file_list.takeItem(self.file_list.row(item))
        # Show welcome_label and hide file_list if empty
        if self.file_list.count() == 0 and self.file_layout.indexOf(self.welcome_label) < 0:
            self.file_layout.removeWidget(self.file_list)
            self.file_list.setVisible(False)
            self.file_layout.insertWidget(0, self.welcome_label)
            self.welcome_label.setVisible(True)
            self.file_layout.update()
        self.update_cancel_button()

    def clear_directories(self):
        if self.file_list.count() > 0:
            reply = QMessageBox.warning(
                self, "Confirm Clear",
                "At least one directory is required to use the application. Clear all directories?",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply != QMessageBox.Yes:
                return
        self.file_list.clear()
        # Show welcome_label and hide file_list
        if self.file_layout.indexOf(self.welcome_label) < 0:
            self.file_layout.removeWidget(self.file_list)
            self.file_list.setVisible(False)
            self.file_layout.insertWidget(0, self.welcome_label)
            self.welcome_label.setVisible(True)
            self.file_layout.update()
        self.update_cancel_button()

    def _folder_row(self, page, title, chosen, default):
        """A box with a folder, a Change button and a Default button. Returns the line edit;
        its 'default' property holds the usual folder."""
        label = QLabel(title)
        label.setWordWrap(True)
        page.addWidget(label)
        row = QHBoxLayout()
        edit = QLineEdit(chosen or str(default))
        edit.setReadOnly(True)
        edit.setProperty('default', str(default))
        edit.setToolTip(edit.text())
        edit.textChanged.connect(edit.setToolTip)      # long paths are cut off: hover to read
        row.addWidget(edit, 1)
        change = QPushButton("Change")
        change.clicked.connect(lambda: self._pick_folder(edit, title))
        row.addWidget(change)
        reset = QPushButton("Default")
        reset.setToolTip(f"Use the usual folder: {default}")
        reset.clicked.connect(lambda: edit.setText(str(default)))
        row.addWidget(reset)
        page.addLayout(row)
        return edit

    @staticmethod
    def _fit_rows(widget, rows):
        """Make a list just tall enough for this many rows."""
        height = widget.fontMetrics().height() + 6
        widget.setFixedHeight(rows * height + 2 * widget.frameWidth() + 4)

    def _pick_folder(self, edit, title):
        path = QFileDialog.getExistingDirectory(self, title, edit.text())
        if path:
            edit.setText(Path(path).as_posix())

    @staticmethod
    def _chosen(edit):
        """'' when the usual folder is shown, so a moved default is still followed."""
        text = edit.text().strip()
        return '' if text == edit.property('default') else text

    def _add_log_item(self, path):
        """Shown with ~ for the home folder; the full path is kept on the item."""
        path = str(path)
        home = str(Path.home())
        item = QListWidgetItem(path.replace(home, '~', 1) if path.startswith(home) else path)
        item.setData(Qt.UserRole, path)
        item.setToolTip(path)
        self.logs_list.addItem(item)

    def _fill_logs(self, logs):
        self.logs_list.clear()
        for path in logs:
            self._add_log_item(path)

    def add_log(self):
        path, _ = QFileDialog.getOpenFileName(self, "Choose JS8Call's DIRECTED.TXT", str(Path.home()),
                                              "JS8Call log (DIRECTED.TXT *.TXT *.txt);;All files (*)")
        if path and Path(path).as_posix() not in self._logs():
            self._add_log_item(Path(path).as_posix())

    def remove_log(self):
        for item in self.logs_list.selectedItems():
            self.logs_list.takeItem(self.logs_list.row(item))

    def default_logs(self):
        self._fill_logs(mcforms.default_directed_logs())

    def _logs(self):
        return [self.logs_list.item(i).data(Qt.UserRole) for i in range(self.logs_list.count())]

    def change_html_directory(self):
        path = QFileDialog.getExistingDirectory(self, "Select HTML Save Directory", self.html_path.text())
        if path:
            self.html_path.setText(path)

    def get_directories(self):
        return [self.file_list.item(i).text() for i in range(self.file_list.count())]

    def get_settings(self):
        return {
            'directories': self.get_directories(),
            'auto_refresh': self.auto_refresh_checkbox.isChecked(),
            'html_save_directory': self.html_path.text(),
            'mcforms_enabled': self.mcforms_checkbox.isChecked(),
            'winlink_enabled': self.winlink_checkbox.isChecked(),
            # [] / '' = the usual place, so it is followed if it moves
            'js8call_logs': ([] if self._logs() == [str(p) for p in mcforms.default_directed_logs()]
                             else self._logs()),
            'mcforms_dir': self._chosen(self.mcforms_dir),
            'pat_mailbox_dir': self._chosen(self.pat_mailbox),
            'pat_forms_dir': self._chosen(self.pat_forms),
        }


class FileViewerApp(QMainWindow):
    # Columns of the message list. The file path is stored on column 0 (Qt.UserRole).
    # COL_MARK holds the row's symbol. It is numbered last, so saved layouts from before it
    # existed still line up, but it is always shown first (see _pin_mark_column).
    COL_RECEIVED, COL_FROM, COL_SUBJECT, COL_DTG, COL_PREC, COL_FORM, COL_FILE, COL_MARK = range(8)
    LIST_HEADERS = ['Received', 'From', 'Subject', 'DTG', 'Prec / Pin', 'Form Type', 'Filename', '']
    MARK_WIDTH = 42       # room for the widest symbol, "!" with a checkmark

    def __init__(self):
        super().__init__()
        self.selected_directories = []
        self._arranging_columns = False   # True while code is moving the list columns
        self._refit_received = False
        self.form_type = []
        self.date_range = None
        self.show_only_highlighted = False
        self.show_only_sig_k2s = False
        self.show_only_with_note = False
        self.selected_tags = []
        self.current_file_path = None
        self.has_sig_k2s = False
        self.has_kleopatra = False
        # Built-in signature checking/signing uses GnuPG directly (idea and first
        # version by KD9DSS). Kleopatra is now optional.
        self.gpg_path = PGPUtils.find_gpg()
        self.signing_keys = PGPUtils.get_private_keys() if self.gpg_path else []
        self.sig_result = None          # SignatureResult for the selected message
        self.sig_flash_on = False
        self.sig_flash_timer = QTimer(self)
        self.sig_flash_timer.setInterval(500)
        self.sig_flash_timer.timeout.connect(self._flash_sig_button)
        script_dir = os.path.dirname(os.path.abspath(__file__))
        # Notes, tags and saved HTML from an older version's program folder (or from
        # FLMsgViewer) are brought across to where they are kept now
        self.upgrade_messages = move_user_data(script_dir)
        self.notes_dir = str(notes_dir())
        os.makedirs(self.notes_dir, exist_ok=True)
        self.tag_manager = TagManager(self.notes_dir)
        self.statrep_fields = {
            'Map Pin', 'Power', 'Pub Water', 'Medical', 'Ovr Air Comms',
            'Travl Cndtns', 'Internet', 'Fuel', 'Food', 'Criminal Act', 'Civil', 'Political'
        }
        self.filter_button = self.create_styled_button('Filters', AppTheme.COLORS['primary'])
        self.default_button_stylesheet = self.filter_button.styleSheet()
        self._loading_note = False  # True while load_note() fills the editor (not a user edit)
        self.processor = FileProcessor([], [], self.date_range, self.show_only_highlighted, self.selected_tags, self.tag_manager)
        self.processor.file_found.connect(self._update_treeview)
        self.note_changed = False
        self.settings_load_error = None
        # Auto-refresh: the OS tells the watcher when files appear in the message folders;
        # we wait until they've been quiet for 2 s (a message is written in pieces), then
        # refresh the list without disturbing the message or note being read.
        self.folder_watcher = QFileSystemWatcher(self)
        self.folder_watcher.directoryChanged.connect(self._folder_changed)
        self.folder_watcher.fileChanged.connect(self._js8call_log_changed)
        self.auto_refresh_timer = QTimer(self)
        self.auto_refresh_timer.setSingleShot(True)
        self.auto_refresh_timer.setInterval(2000)
        self.auto_refresh_timer.timeout.connect(self._quiet_refresh)
        self._quiet_refresh_pending = False
        self._listed_paths = set()
        # Messages not opened yet are shown in bold ("new") until clicked
        self.seen = SeenMessages(settings_file_path().parent / "seen_messages.json")
        # Signature check results, for the colors of signed messages in the list
        self.sig_results = SignatureResults(settings_file_path().parent / "signature_results.json")
        self.initUI()
        self.kleopatra_path = self._find_kleopatra()
        self.has_kleopatra = bool(self.kleopatra_path)
        self.load_initial_settings()
        # Check for directories and open dialog if none
        if not self.selected_directories:
            QTimer.singleShot(100, self.open_directories_dialog)
            self.show_styled_message("No message file directories found, please add message directories", 6000, "#000000")
        else:
            if self.settings_load_error and 'No such file or directory' not in self.settings_load_error:
                self.set_status("Couldn't load settings: using defaults", 'error')
                self._show_error_dialog("Error", f"Unable to load settings: {self.settings_load_error}")
            if not self.gpg_path and not self.has_kleopatra:
                self.set_status("GnuPG not found: signature checking and signing are off", 'warning')
        if self.upgrade_messages:
            self.set_status(" ".join(self.upgrade_messages), 'new')
        updater.clean_up_old_copy()
        self._update_worker = None
        QTimer.singleShot(4000, self._startup_update_check)

    # How long each kind of status message stays (milliseconds; 0 = until the next message)
    STATUS_TIMEOUTS = {'info': 5000, 'new': 15000, 'warning': 30000, 'error': 0}

    def show_styled_message(self, text, timeout, color):
        """Older calls pass a color; it now just picks the kind of message.
        (The timeout passed in is no longer used: each kind has its own.)"""
        level = {'#CC0000': 'error', '#800000': 'warning'}.get(color.upper(), 'info')
        self.set_status(text, level)

    def set_status(self, text, level='info'):
        """Show a message in the status bar. level: 'info' (5 s), 'new' (new message, 15 s),
        'warning' (amber sign, 30 s) or 'error' (red, stays until the next message)."""
        c = AppTheme.COLORS
        icon_dir = os.path.dirname(os.path.abspath(__file__))
        size = self.status_text.fontMetrics().height() - 4
        self.status_icon.clear()
        if level == 'new':
            self.status_icon.setPixmap(QPixmap(os.path.join(icon_dir, 'check.png')).scaled(
                size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        elif level == 'error':
            self.status_icon.setPixmap(QPixmap(os.path.join(icon_dir, 'warning.png')).scaled(
                size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        elif level == 'warning':
            self.status_icon.setText("\u26A0")
            self.status_icon.setStyleSheet(f"color: {c['filter_on']}; font-weight: bold; border: none;")
        self.status_icon.setVisible(level != 'info')
        self.status_text.setStyleSheet(
            f"color: {c['error'] if level == 'error' else c['fg']}; border: none;")
        self.status_text.setText(text)
        self.status_text.setToolTip(text)
        self.status_timer.stop()
        timeout = self.STATUS_TIMEOUTS.get(level, 5000)
        if timeout:
            self.status_timer.start(timeout)

    def _clear_status(self):
        self.status_icon.clear()
        self.status_icon.setVisible(False)
        self.status_text.clear()
        self.status_text.setToolTip("")

    def _find_kleopatra(self):
        settings = self.load_settings()
        custom_path = settings.get('kleopatra_path')
        if custom_path and os.path.exists(custom_path):
            print(f"Kleopatra found at custom path: {custom_path}")
            return custom_path
        kleopatra_name = 'kleopatra.exe' if os.name == 'nt' else 'kleopatra'
        for name in [kleopatra_name, kleopatra_name.capitalize()]:
            path = shutil.which(name)
            if path:
                print(f"Kleopatra found in PATH: {path}")
                return path
        print("Kleopatra not found in system PATH")
        return None

    def _choose_kleopatra_path(self):
        dialog = QFileDialog(self)
        dialog.setFileMode(QFileDialog.ExistingFile)
        dialog.setWindowTitle("Select Kleopatra Executable")
        if os.name == 'nt':
            dialog.setNameFilter("Executables (*.exe)")
        else:
            dialog.setNameFilter("Executables (kleopatra Kleopatra)")
        if dialog.exec_() == QFileDialog.Accepted:
            selected_path = dialog.selectedFiles()[0]
            if os.path.exists(selected_path):
                if os.name != 'nt' and not os.access(selected_path, os.X_OK):
                    self.show_styled_message("Selected Kleopatra path is not executable", 10000, "#800000")
                    return None
                settings = self.load_settings()
                settings['kleopatra_path'] = selected_path
                self.save_settings(settings)
                self.show_styled_message(f"Kleopatra path set to {selected_path}", 8000, "#000000")
                self.has_kleopatra = True
                return selected_path
            else:
                self.show_styled_message("Invalid Kleopatra path selected", 10000, "#800000")
        return None

    def _get_file_signature_status(self, file_path):
        """Retrieve has_signature status for a file from processor.files."""
        normalized_file_path = str(Path(file_path).resolve())
        for file_data in self.processor.files:
            stored_path = str(Path(file_data[3]).resolve())
            if stored_path == normalized_file_path:
                has_signature = file_data[7]
                print(f"Signature status for {normalized_file_path}: {has_signature}")
                return has_signature
        print(f"No signature status found for {normalized_file_path}")
        return False

    def initUI(self):
        self.setGeometry(100, 100, 1000, 750)  # first-run size; later runs restore the saved size
        # Original author first; this copy's changes credited after (see CREDITS.md)
        self.setWindowTitle(f"{APP_NAME} v{APP_VERSION} \u2014 created by KD9DSS, updates by W6MZT")
        try:
            self.setWindowIcon(QIcon('app_icon.png'))
        except Exception as e:
            print(f"Warning: Failed to load icon: {e}")
        try:
            self.setStyleSheet(AppTheme.get_stylesheet())
        except Exception as e:
            print(f"Warning: Failed to apply stylesheet: {e}")
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.central_widget.setStyleSheet(f"""
            border: 1px solid {AppTheme.COLORS['border']};
            border-radius: 4px;
            background-color: {AppTheme.COLORS['background']};
        """)
        window_layout = QHBoxLayout(self.central_widget)
        self._create_sidebar()
        window_layout.addWidget(self.sidebar)
        self.layout = QVBoxLayout()      # everything to the right of the sidebar
        self.layout.setContentsMargins(0, 0, 0, 0)
        window_layout.addLayout(self.layout, 1)
        self._create_control_buttons()
        self._create_directory_display()
        # The message list and the message view share a draggable divider (splitter)
        self.splitter = QSplitter(Qt.Vertical)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.setHandleWidth(10)
        self.splitter.setStyleSheet("""
            QSplitter { border: none; }
            QSplitter::handle { background-color: %s; margin: 2px 120px; border-radius: 3px; }
            QSplitter::handle:hover { background-color: %s; }
        """ % (AppTheme.COLORS['splitter'], AppTheme.COLORS['splitter_hover']))
        self.layout.addWidget(self.splitter)
        self._create_file_tree()
        self._create_content_display()
        self._create_status_bar()
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 2)
        self.splitter.setSizes([260, 420])
        self.layout.setStretchFactor(self.control_buttons_frame, 0)
        self.layout.setStretchFactor(self.splitter, 1)
        self.file_treeview.itemSelectionChanged.connect(self.on_select)
        self.text_content.setContextMenuPolicy(Qt.CustomContextMenu)
        self.text_content.customContextMenuRequested.connect(self._create_context_menu)

    def _create_sidebar(self):
        self.sidebar = Sidebar()
        self.directories_button = self.sidebar.add_button(
            'folders', "Folders",
            "Folder Settings: message folders, automatic folder checking, MCForms and Winlink",
            self.open_directories_dialog)
        self.theme_button = self.sidebar.add_button(
            'themes', "Themes", "Theme Manager: choose or make a color theme",
            self.open_theme_manager)
        self.settings_button = self.sidebar.add_button(
            'settings', "Settings", "Notes & Tags and Update", self.show_settings_popout)
        self.help_button = self.sidebar.add_button(
            'help', "Help", "The user manual", self.show_help_popout)
        self.about_button = self.sidebar.add_button(
            'about', "About", "About MsgViewer", self.show_about_popout)

    def _create_control_buttons(self):
        self.control_buttons_frame = QWidget()
        self.layout.addWidget(self.control_buttons_frame)
        self.control_buttons_layout = QVBoxLayout()
        self.control_buttons_frame.setLayout(self.control_buttons_layout)
        button_row = QHBoxLayout()
        button_row.setSpacing(2)
        self.refresh_button = self.create_styled_button('Refresh', AppTheme.COLORS['primary'])
        self.refresh_button.clicked.connect(self.reload_directory)
        self.refresh_button.setToolTip("Refresh the file list")
        button_row.addWidget(self.refresh_button)
        self.filter_button.clicked.connect(self.open_filter_dialog)
        self.filter_button.setToolTip("Set filters for form type, date range, and tags")
        button_row.addWidget(self.filter_button)
        self.clear_filters_button = self.create_styled_button('Clear Filters', AppTheme.COLORS['primary'])
        self.clear_filters_button.clicked.connect(self.clear_filters)
        self.clear_filters_button.setToolTip("Turn off all filters and show every message")
        self.clear_filters_button.setVisible(False)
        button_row.addWidget(self.clear_filters_button)
        self.control_buttons_layout.addLayout(button_row)
        self.quick_filters = QuickFilters()
        self.quick_filters.change_requested.connect(self._change_quick_filter)
        self.control_buttons_layout.addLayout(self.quick_filters)
        self._update_filter_button()

    def _change_quick_filter(self, change):
        """A quick filter button or one of its tick boxes was clicked."""
        item = change[1]
        # A tick box under a button that's off changes nothing in the list yet
        rescan = change[0] == 'toggle' or item in self.quick_filters.on
        if rescan and self.note_changed:
            if self.quick_filters.popup:
                self.quick_filters.popup.close()
            if not self.check_unsaved_note():
                self.quick_filters.refresh()    # cancelled: the button stays as it was
                return
        self.quick_filters.apply(change)
        self.save_settings({'quick_filters': self.quick_filters.state()})
        if rescan:
            self._quiet_refresh_pending = False
            self._set_new_view(False)
            self._update_filter_button()
            self.reload_directory()

    def create_styled_button(self, text, color):
        button = QPushButton(text)
        button.setStyleSheet(self._button_stylesheet(color))
        return button

    def _button_stylesheet(self, color, text_color=None, hover=None):
        """The normal button look, in the given background color."""
        return (f"""
            QPushButton {{
                background-color: {color};
                color: {text_color or AppTheme.COLORS['button_fg']};
                font-weight: bold;
                border: 3px solid {AppTheme.COLORS['border']};
                padding: 2px 4px;
                min-width: 60px;
            }}
            QPushButton:hover {{
                background-color: {hover or AppTheme.COLORS['primary_hover']};
            }}
            QPushButton:disabled {{
                background-color: {AppTheme.COLORS['disabled_bg']};
                color: {AppTheme.COLORS['disabled_fg']};
            }}
        """)

    def _create_directory_display(self):
        self.directory_list_label = QLabel('Selected Directories:')
        self.directory_list_label.setStyleSheet("font-weight: bold; color: black; padding: 2px; background-color: #A0C4C4;")
        self.layout.addWidget(self.directory_list_label)
        self.directory_list = QTextEdit()
        self.directory_list.setStyleSheet(f"QTextEdit {{ background-color: #F8F7F2; color: black; border: 1px solid {AppTheme.COLORS['border']}; padding: 5px; }}")
        self.directory_list.setReadOnly(True)
        self.directory_list.setFixedHeight(60)
        self.layout.addWidget(self.directory_list)
        self.directory_list.setVisible(False)  # Always hidden
        self.directory_list_label.setVisible(False)  # Always hidden

    def _create_file_tree(self):
        self.left_frame = QWidget()
        self.left_frame.setStyleSheet(f"background-color: {AppTheme.COLORS['container_bg']};")
        self.splitter.addWidget(self.left_frame)
        self.left_frame_layout = QVBoxLayout()
        self.left_frame.setLayout(self.left_frame_layout)
        # Search box + message count above the list
        search_row = QHBoxLayout()
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search From, Subject, DTG, Form Type or Filename...")
        self.search_box.setClearButtonEnabled(True)
        self.search_box.setStyleSheet(f"color: {AppTheme.COLORS['fg']}; background-color: {AppTheme.COLORS['content_bg']}; padding: 3px;")
        self.search_box.textChanged.connect(self._apply_search_filter)
        search_row.addWidget(self.search_box, 1)
        self.list_count_label = QLabel("")
        self.list_count_label.setStyleSheet(f"color: {AppTheme.COLORS['fg']}; border: none; padding: 0 4px;")
        search_row.addWidget(self.list_count_label)
        # "(New 3)": click to list only the new messages. While on, _new_view holds the
        # messages opened there, with when, so they stay listed for a while; None = off.
        self._new_view = None
        self.new_button = QPushButton()
        self.new_button.setCheckable(True)
        self.new_button.setCursor(Qt.PointingHandCursor)
        self.new_button.clicked.connect(self._set_new_view)
        self.new_button.setVisible(False)
        search_row.addWidget(self.new_button)
        self._new_view_timer = QTimer(self)
        self._new_view_timer.setInterval(10000)
        self._new_view_timer.timeout.connect(self._expire_new_view)
        self.left_frame_layout.addLayout(search_row)
        self.file_treeview = QTreeWidget()
        use_message_list_font(self.file_treeview)
        self.file_treeview.setColumnCount(len(self.LIST_HEADERS))
        self.file_treeview.setHeaderLabels(self.LIST_HEADERS)
        self.file_treeview.setRootIsDecorated(False)   # no tree branch lines; it's a flat list
        self.file_treeview.setUniformRowHeights(True)  # every row as tall as the first one
        self.file_treeview.setItemDelegate(OneLineRowDelegate(self.file_treeview))
        # Icons no taller than the text, so a row with an icon isn't taller than the rest
        self.file_treeview.setIconSize(QSize(32, 14))  # 14 x 14, or wider for "!" with a checkmark
        self.file_treeview.setAllColumnsShowFocus(True)
        self.file_treeview.setSortingEnabled(True)      # click a column heading to sort
        self.file_treeview.sortByColumn(self.COL_RECEIVED, Qt.DescendingOrder)
        header = self.file_treeview.header()
        header.setSectionsMovable(True)  # columns can be dragged into a new order
        header.setToolTip("Drag a heading to move a column; click to sort; right-click to reset")
        header.setContextMenuPolicy(Qt.CustomContextMenu)
        header.customContextMenuRequested.connect(self._create_header_context_menu)
        header.sectionMoved.connect(lambda *_: self._pin_mark_column())
        self.file_treeview.headerItem().setToolTip(self.COL_MARK, "Symbols (click to group them)")
        c = AppTheme.COLORS
        self.file_treeview.setStyleSheet(f"""
            QTreeWidget {{
                background-color: {c['table_bg']};
                color: {c['table_fg']};
                border: 1px solid {c['border']};
            }}
            QHeaderView::section {{
                background-color: {c['header_bg']};
                color: {c['header_fg']};
                border: none;
                border-right: 1px solid {c['row_line']};
                border-bottom: 1px solid {c['row_line']};
                padding: 2px 4px;
            }}
        """)
        self._set_default_column_widths()
        self.file_treeview.header().setStretchLastSection(True)
        self._pin_mark_column()
        self.left_frame_layout.addWidget(self.file_treeview)
        # What the row colors and icons mean
        c = AppTheme.COLORS
        icon_dir = os.path.dirname(os.path.abspath(__file__))
        icon = lambda name: f"<img src='{Path(icon_dir, name).as_posix()}' width='14' height='14' style='vertical-align: middle;'>"
        # Each entry is kept whole with no-break spaces; a narrow window wraps between them
        entries = [
            f"<span style='color:{c['priority']}; font-weight:bold;'>{icon('warning.png')} Priority / critical</span>",
            f"<span style='color:{c['signed']}; font-weight:bold;'>PGP signed</span>",
            f"<span style='color:{c['sig_good']}; font-weight:bold;'>Good</span>",
            f"<span style='color:{c['sig_bad']}; font-weight:bold;'>\u2716 Bad</span>",
            f"<span style='color:{c['sig_unsure']}; font-weight:bold;'>Unconfirmed</span>",
            f"<span style='color:{c['fg']};'>{icon('check.png')} = Has a note</span>",
            f"<span style='color:{c['fg']};'><span style='color:#E0A800;'>\u25B2</span> = Checksum failed</span>",
            f"<span style='color:{c['fg']};'><b>Bold</b> = New (not opened yet)</span>",
        ]
        # (spaces inside the tags' attributes must stay ordinary ones)
        keep_whole = lambda html: re.sub(r" (?![^<>]*>)", "&nbsp;", html)
        self.legend_label = QLabel("&nbsp;&nbsp; ".join(keep_whole(e) for e in entries))
        self.legend_label.setWordWrap(True)
        self.legend_label.setStyleSheet(f"border: none; padding: 0 2px; color: {c['fg']};")
        self.legend_label.setToolTip("Priority rows: priority above Routine, or a StatRep map pin that isn't Green\n"
                                     "PGP signed: signature not checked yet (select the message to check it)\n"
                                     "Good: the signature matches (priority messages keep their color and get a checkmark)\n"
                                     "Bad: the message was changed after it was signed\n"
                                     "Unconfirmed: you don't have the sender's public key, or the key expired or was revoked\n"
                                     "Yellow triangle: a damaged message from fldigi's WRAP folder (no good copy was received)")
        self.legend_label.setMinimumWidth(1)   # a long legend must not stop the window getting narrower
        self.left_frame_layout.addWidget(self.legend_label)
        self.scrollbar = QScrollBar()
        self.file_treeview.setVerticalScrollBar(self.scrollbar)

    def _create_content_display(self):
        self.text_frame = QWidget()
        self.text_frame.setStyleSheet(f"background-color: {AppTheme.COLORS['container_bg']};")
        self.splitter.addWidget(self.text_frame)
        self.text_frame_layout = QVBoxLayout()
        self.text_frame.setLayout(self.text_frame_layout)

        # Buttons for the selected message
        self.main_button_layout = QHBoxLayout()
        self.verify_sig_button = self.create_styled_button('View Signature', AppTheme.COLORS['primary'])
        self.verify_sig_button.clicked.connect(self.verify_signature)
        self.verify_sig_button.setEnabled(False)
        self.main_button_layout.addWidget(self.verify_sig_button)
        self.sign_button = self.create_styled_button('Sign', AppTheme.COLORS['primary'])
        self.sign_button.clicked.connect(self.sign_current_message)
        self.sign_button.setEnabled(False)
        self.main_button_layout.addWidget(self.sign_button)
        self.view_form_button = self.create_styled_button('View Form', AppTheme.COLORS['primary'])
        self.view_form_button.clicked.connect(self.view_form_in_browser)
        self.view_form_button.setToolTip("Open the selected form in the default web browser")
        self.view_form_button.setEnabled(False)
        self.main_button_layout.addWidget(self.view_form_button)
        self.save_html_button = self.create_styled_button('Save to HTML', AppTheme.COLORS['primary'])
        self.save_html_button.clicked.connect(self._save_as_html)
        self.save_html_button.setToolTip("Save the form and note as an HTML file")
        self.save_html_button.setEnabled(False)
        self.main_button_layout.addWidget(self.save_html_button)
        self.text_frame_layout.addLayout(self.main_button_layout)

        # The message and its note share a second draggable divider
        self.content_splitter = QSplitter(Qt.Vertical)
        self.content_splitter.setChildrenCollapsible(False)
        self.content_splitter.setHandleWidth(10)
        self.content_splitter.setStyleSheet(self.splitter.styleSheet())
        self.text_frame_layout.addWidget(self.content_splitter)

        self.text_content = QTextEdit()
        self.text_content.setStyleSheet(f"""
            QTextEdit {{
                font-size: 12pt;
                font-family: Arial, sans-serif;
                line-height: 1.5;
                background-color: {AppTheme.COLORS['view_bg']};
                color: {AppTheme.COLORS['view_fg']};
                padding: 10px;
                border: 1px solid {AppTheme.COLORS['border']};
                border-radius: 5px;
            }}
        """)
        self.text_content.setReadOnly(True)
        self.text_content.setAcceptRichText(True)
        self.scrollbar_text = QScrollBar()
        self.text_content.setVerticalScrollBar(self.scrollbar_text)
        self.content_splitter.addWidget(self.text_content)

        # Note panel under the message. Its header bar always shows; the tags and note box
        # (the "body") can be hidden with the Show/Hide button so the message gets the space.
        self.note_panel_open = True
        self.tags_open = False
        self._note_open_sizes = None
        self.note_widget = QWidget()
        self.note_widget.setStyleSheet("QWidget { border: none; }")
        self.note_layout = QVBoxLayout()
        self.note_layout.setContentsMargins(0, 4, 0, 0)
        self.note_layout.setSpacing(4)
        self.note_widget.setLayout(self.note_layout)

        note_header = QHBoxLayout()
        # Tags button: shows/hides the tag tick-boxes. Bright when this message has tags.
        self.tags_toggle_button = QPushButton()
        self.tags_toggle_button.setCursor(Qt.PointingHandCursor)
        self.tags_toggle_button.clicked.connect(lambda: self.set_tags_section_open(not self.tags_open))
        note_header.addWidget(self.tags_toggle_button)
        self.note_toggle_button = QPushButton()
        self.note_toggle_button.setCursor(Qt.PointingHandCursor)
        self.note_toggle_button.setStyleSheet(f"""
            QPushButton {{
                background-color: {AppTheme.COLORS['toggle_bg']}; color: {AppTheme.COLORS['fg']}; font-weight: bold;
                border: 1px solid {AppTheme.COLORS['border']}; border-radius: 3px;
                padding: 2px 8px; min-width: 100px;
            }}
            QPushButton:hover {{ background-color: {AppTheme.COLORS['toggle_hover']}; }}
        """)
        self.note_toggle_button.clicked.connect(lambda: self.set_note_panel_open(not self.note_panel_open))
        note_header.addWidget(self.note_toggle_button)
        self.note_status_label = QLabel("")
        note_header.addWidget(self.note_status_label, 1)
        self.save_note_button = self.create_styled_button('Save Note', AppTheme.COLORS['primary'])
        self.save_note_button.clicked.connect(self.save_note)
        self.save_note_button.setToolTip("Save the note text (Ctrl+S). Tags save as soon as you tick them.")
        note_header.addWidget(self.save_note_button)
        self.delete_button = QPushButton('Delete Note')
        self.delete_button.setProperty('style', 'danger')
        self.delete_button.setStyleSheet(AppTheme.get_stylesheet())
        self.delete_button.clicked.connect(self.delete_note)
        self.delete_button.setToolTip("Delete the note text (tags are kept)")
        note_header.addWidget(self.delete_button)
        self.note_layout.addLayout(note_header)

        # Tags section: ticking or unticking a tag saves it straight away (no Save needed).
        self.tags_section = QScrollArea()
        self.tags_section.setWidgetResizable(True)
        self.tags_section.setFrameShape(QFrame.NoFrame)
        self.tags_section.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        tags_inner = QWidget()
        self.tag_layout = QVBoxLayout(tags_inner)
        self.tag_layout.setContentsMargins(2, 2, 2, 2)
        self.tag_layout.setSpacing(2)
        self.tags_section.setWidget(tags_inner)
        self.tags_section.setVisible(self.tags_open)
        self.note_layout.addWidget(self.tags_section)
        self.tag_checkboxes = {}
        self._update_tag_checkboxes()

        self.note_body = QWidget()
        self.note_body_layout = QVBoxLayout()
        self.note_body_layout.setContentsMargins(0, 0, 0, 0)
        self.note_body_layout.setSpacing(4)
        self.note_body.setLayout(self.note_body_layout)
        self.note_layout.addWidget(self.note_body, 1)


        self.note_text = QTextEdit()
        self.note_text.setAcceptRichText(False)
        self.note_text.setPlaceholderText("Type a note about this message here, then click Save Note...")
        self.note_text.setStyleSheet(f"""
            QTextEdit {{
                font-size: 12pt;
                font-family: Arial, sans-serif;
                background-color: {AppTheme.COLORS['content_bg']};
                color: {AppTheme.COLORS['fg']};
                padding: 6px;
                border: 1px solid {AppTheme.COLORS['border']};
                border-radius: 5px;
            }}
        """)
        self.note_text.textChanged.connect(self.mark_note_changed)
        self.note_text.setMinimumHeight(50)
        self.note_body_layout.addWidget(self.note_text, 1)
        self.content_splitter.addWidget(self.note_widget)
        self.content_splitter.setStretchFactor(0, 3)
        self.content_splitter.setStretchFactor(1, 1)
        self.content_splitter.setSizes([330, 170])
        self._update_note_toggle_text()
        self._update_note_status()

    def _create_status_bar(self):
        c = AppTheme.COLORS
        self.statusBar = QStatusBar()
        # Quiet: the window's own colors and font, with a thin line above
        self.statusBar.setStyleSheet(f"""
            QStatusBar {{
                background: {c['background']};
                border-top: 1px solid {c['statusbar_border']};
                color: {c['fg']};
            }}
            QStatusBar::item {{ border: none; }}
        """)
        self.statusBar.setSizeGripEnabled(False)
        self.status_icon = QLabel()
        self.status_icon.setStyleSheet("border: none;")
        self.statusBar.setContentsMargins(6, 0, 0, 0)  # a little room from the window edge
        self.status_icon.setVisible(False)
        self.statusBar.addWidget(self.status_icon)
        self.status_text = QLabel()
        self.status_text.setStyleSheet(f"color: {c['fg']}; border: none;")
        # Long messages are cut off rather than widening the window (hover shows all of it)
        self.status_text.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.statusBar.addWidget(self.status_text, 1)
        self.refresh_state_label = QLabel()
        self.refresh_state_label.setStyleSheet(f"color: {c['muted']}; border: none; padding-right: 6px;")
        self.statusBar.addPermanentWidget(self.refresh_state_label)
        self.status_timer = QTimer(self)
        self.status_timer.setSingleShot(True)
        self.status_timer.timeout.connect(self._clear_status)
        self._last_list_update = None
        self.statusBar.setContextMenuPolicy(Qt.CustomContextMenu)
        self.statusBar.customContextMenuRequested.connect(self._create_status_context_menu)
        self.setStatusBar(self.statusBar)

    def _create_status_context_menu(self, position):
        menu = QMenu()
        copy_action = menu.addAction("Copy Status Message")
        copy_action.triggered.connect(self._copy_status_message)
        menu.exec_(self.statusBar.mapToGlobal(position))

    def _copy_status_message(self):
        clipboard = QApplication.clipboard()
        message = self.status_text.text()
        if message:
            clipboard.setText(message)
            self.show_styled_message("Status message copied to clipboard", 5000, "#000000")
        else:
            self.show_styled_message("No status message to copy", 5000, "#CC0000")
            
    def _update_treeview(self):
        quiet = self._quiet_refresh_pending
        self._quiet_refresh_pending = False
        listed_before = set(self._listed_paths)
        scroll_position = self.file_treeview.verticalScrollBar().value()
        if quiet:
            # Automatic refresh: rebuild the list without telling the rest of the window,
            # so the message on screen and any unsaved note are left alone
            self.file_treeview.blockSignals(True)
        # Sorting is switched off while rows are added, then back on (it re-sorts once)
        self.file_treeview.setSortingEnabled(False)
        self.file_treeview.clear()
        for file_data in self.processor.files:
            filename, form_type, file_date, file_path, prec_label, map_pin_label, has_note, has_signature, summary = file_data
            highlight = False
            if is_status_alert(form_type, map_pin_label):
                highlight = True
            if is_priority(form_type, prec_label):
                highlight = True
            if form_type in STATUS_FORMS:
                prec_text = f"{STATUS_FORMS[form_type]}: {map_pin_label}" if map_pin_label else ''
            elif form_type in FORMS_WITH_PRECEDENCE or flmsg_key(form_type) or is_winlink(form_type):
                prec_text = prec_label
            else:
                prec_text = ''
            item = MessageItem(self.file_treeview)
            values = {
                self.COL_RECEIVED: file_date[:16],  # YYYY-MM-DD HH:MM (sorts correctly as text)
                self.COL_FROM: summary.get('from', ''),
                self.COL_SUBJECT: summary.get('subject', ''),
                self.COL_DTG: summary.get('dtg', ''),
                self.COL_PREC: prec_text,
                self.COL_FORM: summary.get('form', form_type),   # MCForms: 'MCForm F!104'
                self.COL_FILE: filename,
            }
            for col, text in values.items():
                item.setText(col, self._list_text(text))
            item.setToolTip(self.COL_SUBJECT, self._list_text(summary.get('subject', '')))
            item.setToolTip(self.COL_FILE, file_path)
            item.setData(0, Qt.UserRole, file_path)
            item.setData(0, Qt.UserRole + 1, highlight)
            item.setData(0, Qt.UserRole + 2, has_signature)
            item.setData(0, Qt.UserRole + 3, has_note)
            self._style_row(item)
            self._set_row_new(item, self.seen.is_new(file_path))
        self.file_treeview.setSortingEnabled(True)
        self._listed_paths = {self.file_treeview.topLevelItem(i).data(0, Qt.UserRole)
                              for i in range(self.file_treeview.topLevelItemCount())}
        self._last_list_update = datetime.datetime.now()
        self._update_refresh_state()
        if self.seen.needs_seeding and self._listed_paths:
            # First time: everything already here counts as read; only later arrivals are new
            self.seen.mark_all_seen(self._listed_paths)
        if quiet:
            if self.current_file_path:
                self._select_path_silently(self.current_file_path)
            self.file_treeview.blockSignals(False)
            self.file_treeview.verticalScrollBar().setValue(scroll_position)
            self._announce_arrivals(self._listed_paths - listed_before)
        if getattr(self, '_auto_size_columns', True) and self.file_treeview.topLevelItemCount():
            # First run (no saved column widths): fit the short columns to their contents
            self._fit_short_columns()
            self._auto_size_columns = False
        if self._refit_received and self.file_treeview.topLevelItemCount():
            self.file_treeview.resizeColumnToContents(self.COL_RECEIVED)
            self.file_treeview.setColumnWidth(
                self.COL_RECEIVED, self.file_treeview.columnWidth(self.COL_RECEIVED) + 8)
            self._refit_received = False
        self._apply_search_filter()

    def _pin_mark_column(self):
        """Keep the symbol column at the far left and at its own width."""
        if self._arranging_columns:
            return
        self._arranging_columns = True
        header = self.file_treeview.header()
        header.moveSection(header.visualIndex(self.COL_MARK), 0)
        header.setSectionResizeMode(self.COL_MARK, QHeaderView.Fixed)
        header.resizeSection(self.COL_MARK, self.MARK_WIDTH)
        self._arranging_columns = False

    def _set_default_column_widths(self):
        for col, width in ((self.COL_RECEIVED, 155), (self.COL_FROM, 110), (self.COL_SUBJECT, 340),
                           (self.COL_DTG, 155), (self.COL_PREC, 95), (self.COL_FORM, 125)):
            self.file_treeview.setColumnWidth(col, width)

    def _fit_short_columns(self):
        for col in (self.COL_RECEIVED, self.COL_FROM, self.COL_DTG, self.COL_PREC, self.COL_FORM):
            self.file_treeview.resizeColumnToContents(col)
            self.file_treeview.setColumnWidth(col, min(self.file_treeview.columnWidth(col) + 8, 220))

    def _create_header_context_menu(self, position):
        menu = QMenu()
        reset_action = menu.addAction("Reset Columns (original order, widths and sort)")
        if menu.exec_(self.file_treeview.header().mapToGlobal(position)) == reset_action:
            self._reset_columns()

    def _reset_columns(self):
        header = self.file_treeview.header()
        self._arranging_columns = True
        for col in range(self.COL_MARK):
            header.moveSection(header.visualIndex(col), col)
        self._arranging_columns = False
        self._pin_mark_column()
        self._set_default_column_widths()
        self._fit_short_columns()
        self.file_treeview.sortByColumn(self.COL_RECEIVED, Qt.DescendingOrder)
        self.show_styled_message("Columns reset", 5000, "#000000")

    @staticmethod
    def _list_text(text):
        """Text for one list cell: drop invisible control characters (damaged files can
        contain them, and they make the row taller) and keep it on one line."""
        text = ''.join(' ' if ch in '\r\n\t' else ch for ch in (text or '')
                       if ch in '\r\n\t' or unicodedata.category(ch)[0] != 'C')
        return ' '.join(text.split())

    def _apply_search_filter(self):
        """Hide list rows that don't contain the search text (any column, any case) and,
        with New on, rows that are neither new nor recently opened there."""
        text = self.search_box.text().strip().lower()
        total = self.file_treeview.topLevelItemCount()
        shown = 0
        new = 0
        for index in range(total):
            item = self.file_treeview.topLevelItem(index)
            match = not text or any(text in item.text(col).lower() for col in range(len(self.LIST_HEADERS)))
            path = item.data(0, Qt.UserRole)
            is_new = self.seen.is_new(path)
            if self._new_view is not None:
                match = match and (is_new or path in self._new_view)
            item.setHidden(not match)
            shown += match
            new += is_new
        filtered = text or self._new_view is not None
        self.list_count_label.setText(f"{shown} of {total} messages" if filtered else f"{total} messages")
        self._update_new_button(new)

    # ------------------------------------------------------------------ New only
    NEW_VIEW_SECONDS = 20 * 60     # how long an opened message stays in the New list

    def _update_new_button(self, new):
        on = self._new_view is not None
        self.new_button.setVisible(on or new > 0)    # stays while on, so it can be turned off
        self.new_button.setChecked(on)
        self.new_button.setText(f"(New {new})")
        self.new_button.setStyleSheet(toggle_style(on))
        self.new_button.setToolTip("Showing new messages only: click to show them all" if on
                                   else "Show only the new (unread) messages")

    def _set_new_view(self, on):
        self._new_view = {} if on else None
        if on:
            self._new_view_timer.start()
        else:
            self._new_view_timer.stop()
        self._apply_search_filter()

    def _expire_new_view(self):
        """Drop messages opened in the New list more than 20 minutes ago."""
        cutoff = time.time() - self.NEW_VIEW_SECONDS
        expired = [path for path, opened in (self._new_view or {}).items() if opened <= cutoff]
        for path in expired:
            del self._new_view[path]
        if expired:
            self._apply_search_filter()

    def _style_row(self, item):
        """A row's color and icon. Priority / critical is red, then signed messages by the
        result of their signature check: blue = not checked yet, green = good, amber = can't
        be confirmed. A bad signature goes before everything else: red with an X mark."""
        c = AppTheme.COLORS
        path, highlight, signed, has_note = (item.data(0, Qt.UserRole + i) for i in range(4))
        checked = self.sig_results.get(path) if signed else ''
        if checked == 'bad':
            color = c['sig_bad']
        elif highlight:
            color = c['priority']
        elif signed:
            color = c[{'good': 'sig_good', 'unsure': 'sig_unsure'}.get(checked, 'signed')]
        else:
            color = c['table_fg']
        # Every column, so a dark system theme can't draw any of it white-on-white
        for col in range(len(self.LIST_HEADERS)):
            item.setForeground(col, QBrush(QColor(color)))
        script_dir = os.path.dirname(os.path.abspath(__file__))
        damaged = wrap_files.is_wrap(path)
        if damaged:
            item.setIcon(self.COL_MARK, AppTheme.caution_icon())
        elif checked == 'bad':
            item.setIcon(self.COL_MARK, AppTheme.x_icon(color))
        elif highlight and checked == 'good':
            # The text stays the priority color, so a checkmark shows the good signature
            item.setIcon(self.COL_MARK, AppTheme.with_check_icon(os.path.join(script_dir, 'warning.png'), c['sig_good']))
        elif highlight:
            item.setIcon(self.COL_MARK, QIcon(os.path.join(script_dir, 'warning.png')))
        elif has_note:
            item.setIcon(self.COL_MARK, QIcon(os.path.join(script_dir, 'check.png')))
        else:
            item.setIcon(self.COL_MARK, QIcon())
        item.setToolTip(self.COL_MARK, {
            'good': "Signed: the signature is good",
            'bad': "BAD SIGNATURE: the message was changed after it was signed",
            'unsure': "Signed, but the signature can't be confirmed (click View Signature to see why)",
        }.get(checked, "Signed: select the message to check its signature") if signed else "")
        if damaged:
            item.setToolTip(self.COL_MARK, "Checksum failed: the text may be damaged")
        item.setData(self.COL_MARK, Qt.UserRole,
                     4 if highlight else 3 if damaged else 2 if checked == 'bad' else 1 if has_note else 0)

    # ------------------------------------------------------------------ new messages
    def _set_row_new(self, item, is_new):
        """New (not opened yet) messages are shown in bold."""
        for col in range(len(self.LIST_HEADERS)):
            font = item.font(col)
            font.setBold(is_new)
            item.setFont(col, font)

    def _mark_opened(self, file_path):
        """A message was clicked: it's no longer new."""
        if not self.seen.is_new(file_path):
            return
        self.seen.mark_seen(file_path)
        if self._new_view is not None:
            self._new_view[file_path] = time.time()
        for index in range(self.file_treeview.topLevelItemCount()):
            item = self.file_treeview.topLevelItem(index)
            if item.data(0, Qt.UserRole) == file_path:
                self._set_row_new(item, False)
                break
        self._apply_search_filter()  # update the "(New n)" count

    def _announce_arrivals(self, arrived_paths):
        new_items = []
        for index in range(self.file_treeview.topLevelItemCount()):
            item = self.file_treeview.topLevelItem(index)
            if item.data(0, Qt.UserRole) in arrived_paths and self.seen.is_new(item.data(0, Qt.UserRole)):
                new_items.append(item)
        if len(new_items) == 1:
            item = new_items[0]
            what = item.text(self.COL_SUBJECT) or item.text(self.COL_FILE)
            self.set_status(f"New message: {what}", 'new')
        elif new_items:
            self.set_status(f"{len(new_items)} new messages", 'new')

    # ------------------------------------------------------------------ auto-refresh
    def _setup_folder_watcher(self):
        """Watch every message folder and its subfolders (FLAMP makes one per day)."""
        watched = self.folder_watcher.directories()
        if watched:
            self.folder_watcher.removePaths(watched)
        watched_files = self.folder_watcher.files()
        if watched_files:
            self.folder_watcher.removePaths(watched_files)
        if self.load_settings().get('auto_refresh', True):
            for directory in self._scan_directories(self.selected_directories):
                self._watch_tree(directory)
            if self._mcforms_on():
                # JS8Call adds to its log as it hears; a new MCForm in it becomes an .mcf file
                logs = [str(p) for p in mcforms.find_directed_logs()]
                if logs:
                    self.folder_watcher.addPaths(logs)
        self._update_refresh_state()

    # ------------------------------------------------------------------ MCForms
    def _mcforms_on(self):
        return self.load_settings().get('mcforms_enabled', True)

    def _scan_directories(self, directories):
        """The message folders, plus MsgViewer's own MCForm folder when MCForms are on and
        Pat's received-mail folders when Winlink is on."""
        folders = list(directories or [])
        if self._mcforms_on():
            folder = mcforms.messages_dir()
            folder.mkdir(parents=True, exist_ok=True)
            folders.append(folder.as_posix())
        if self._winlink_on():
            folders += [p.as_posix() for p in winlink.received_folders()]
        folders += [p.as_posix() for p in wrap_files.recv_folders(directories)]
        return folders

    def _seed_wraps(self):
        """The damaged messages already received the first time aren't "new"."""
        if self.load_settings().get('wraps_seeded'):
            return
        if not self.seen.needs_seeding:
            paths = [p.resolve().as_posix()
                     for folder in wrap_files.recv_folders(self.selected_directories)
                     for p in folder.glob('*') if wrap_files.is_wrap(p)]
            if paths:
                self.seen.mark_all_seen(paths)
        self.save_settings({'wraps_seeded': True})

    # ------------------------------------------------------------------ Winlink (Pat)
    def _apply_source_folders(self, settings):
        """Point the MCForm and Winlink readers at the folders chosen in Folder Settings
        (empty = the usual place)."""
        mcforms.configure(settings.get('js8call_logs') or None, settings.get('mcforms_dir') or None)
        winlink.configure(settings.get('pat_mailbox_dir') or None, settings.get('pat_forms_dir') or None)
        refresh_winlink_filters()

    def _winlink_on(self):
        return self.load_settings().get('winlink_enabled', True)

    def _seed_winlink(self):
        """The Winlink messages already in Pat's mailbox the first time aren't "new"."""
        if not self._winlink_on() or self.load_settings().get('winlink_seeded'):
            return
        if not self.seen.needs_seeding:
            paths = [p.resolve().as_posix() for folder in winlink.received_folders()
                     for p in folder.glob('*') if winlink.is_b2f(p)]
            if paths:
                self.seen.mark_all_seen(paths)
        self.save_settings({'winlink_seeded': True})

    def _import_mcforms(self):
        """Save any new MCForms from JS8Call's log as .mcf files. Returns how many."""
        if not self._mcforms_on():
            return 0
        folder = mcforms.messages_dir()
        first_time = not folder.exists() or not any(folder.iterdir())
        try:
            written = mcforms.import_from_logs(folder)
        except Exception as e:
            print(f"Could not read MCForms from JS8Call's log: {e}")
            return 0
        if written and first_time and not self.seen.needs_seeding:
            # The forms already in the log when MCForms were first turned on aren't "new"
            self.seen.mark_all_seen(Path(p).resolve().as_posix() for p in written)
        return len(written)

    def _js8call_log_changed(self, path):
        if path not in self.folder_watcher.files() and os.path.exists(path):
            self.folder_watcher.addPath(path)   # the log was replaced: watch the new one
        if self._import_mcforms():
            self.auto_refresh_timer.start()

    def _update_refresh_state(self):
        """Right end of the status bar: is auto-refresh on, and when did the list last update."""
        if not hasattr(self, 'refresh_state_label'):
            return
        auto = self.load_settings().get('auto_refresh', True)
        checked = f" \u00b7 checked {self._last_list_update:%H:%M}" if self._last_list_update else ""
        self.refresh_state_label.setText(f"Auto-refresh {'on' if auto else 'off'}{checked}")
        folders = len(self.folder_watcher.directories())
        self.refresh_state_label.setToolTip(
            f"Watching {folders} folders for new messages" if auto
            else "Automatic folder checking is off (see Folder Settings). Use Refresh to update the list.")

    def _watch_tree(self, top):
        already = set(self.folder_watcher.directories())
        to_add = []
        for root, dirs, _files in os.walk(top):
            if root not in already:
                to_add.append(root)
        if to_add:
            self.folder_watcher.addPaths(to_add)

    def _folder_changed(self, path):
        # A new subfolder (e.g. FLAMP's folder for a new day) needs watching too
        if os.path.isdir(path):
            self._watch_tree(path)
        self.auto_refresh_timer.start()  # (re)start the 2-second wait

    def _quiet_refresh(self):
        if self.processor.isRunning():
            self.auto_refresh_timer.start()  # a scan is already running; try again shortly
            return
        self._quiet_refresh_pending = True
        self.process_directory_files(self.selected_directories)

    def _update_tag_checkboxes(self):
        """(Re)build the tag tick-boxes, keeping any ticks already set."""
        was_checked = {tag for tag, cb in self.tag_checkboxes.items() if cb.isChecked()}
        self._clear_layout(self.tag_layout)
        self.tag_checkboxes = {}
        tags = self.tag_manager.get_tags()
        if not tags:
            hint = QLabel("No tags yet. Create them in Filters \u2192 Manage Tags.")
            hint.setStyleSheet(f"color: {AppTheme.COLORS['muted']}; border: none;")
            self.tag_layout.addWidget(hint)
        row = None
        for i, tag in enumerate(tags):
            if i % 6 == 0:
                if row is not None:
                    row.addStretch()
                row = QHBoxLayout()
                self.tag_layout.addLayout(row)
            cb = QCheckBox(tag)
            cb.setChecked(tag in was_checked)
            cb.setEnabled(bool(self.current_file_path))
            cb.clicked.connect(lambda checked, t=tag: self._on_tag_clicked(t, checked))
            self.tag_checkboxes[tag] = cb
            row.addWidget(cb)
        if row is not None:
            row.addStretch()
        # Show up to 3 rows of tags; more than that scrolls inside the section
        margins = self.tag_layout.contentsMargins()
        row_heights = [self.tag_layout.itemAt(i).sizeHint().height() for i in range(self.tag_layout.count())]
        shown = row_heights[:3]
        height = margins.top() + margins.bottom() + sum(shown) + self.tag_layout.spacing() * max(len(shown) - 1, 0)
        # A few pixels of slack: the tick-box styling makes rows slightly taller than first
        # measured, which otherwise showed scroll arrows even for a single row of tags
        self.tags_section.setFixedHeight(height + 6)
        self._update_tags_button()
        self._fit_note_panel()

    def _on_tag_clicked(self, tag, checked):
        """Save the message's tags as soon as a tag is ticked or unticked.
        Only the tags are written; any unsaved typing in the note box is left alone."""
        if not self.current_file_path:
            return
        saved_text, _ = self._read_note_file()
        tags = [t for t, cb in self.tag_checkboxes.items() if cb.isChecked()]
        try:
            self._write_note_file(saved_text, tags)
        except OSError as e:
            self.tag_checkboxes[tag].setChecked(not checked)  # put the tick back how it was
            self.show_styled_message(f"Could not save tag '{tag}': {e}", 15000, "#CC0000")
            return
        self.show_styled_message(f"Tag '{tag}' {'added' if checked else 'removed'}", 5000, "#000000")
        self._update_note_status()
        self._update_tags_button()

    def _clear_layout(self, layout):
        """Remove and delete everything in a layout, including rows nested inside it."""
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self._clear_layout(item.layout())
                item.layout().deleteLater()

    def mark_note_changed(self):
        if self._loading_note or not self.current_file_path:
            return
        self.note_changed = True
        self._update_note_status()

    def _note_file(self):
        if not self.current_file_path:
            return None
        return Path(self.notes_dir) / f"{Path(self.current_file_path).stem}_note.txt"

    def _current_note(self):
        """The note text and ticked tags as they are on screen right now."""
        content = self.note_text.toPlainText().strip()
        tags = [tag for tag, cb in self.tag_checkboxes.items() if cb.isChecked()]
        return content, tags

    def _read_note_file(self):
        """(note text, tags) as saved on disk for the selected message."""
        note_file = self._note_file()
        if note_file is None or not note_file.exists():
            return "", []
        with open(note_file, "r", encoding="utf-8") as f:
            content = f.read()
        tags = []
        tag_section = re.search(r"\[Tags:.*?\]", content)
        if tag_section:
            tags = [t.strip() for t in tag_section.group(0)[6:-1].split(",") if t.strip()]
            content = content.replace(tag_section.group(0), "")
        return content.strip(), tags

    def _write_note_file(self, text, tags):
        """Save note text and tags in the existing file format (the text, then a
        '[Tags: a, b]' line). Removes the file when there's neither."""
        note_file = self._note_file()
        if not text and not tags:
            if note_file.exists():
                os.remove(note_file)
            return
        note_file.parent.mkdir(parents=True, exist_ok=True)
        with open(note_file, "w", encoding="utf-8") as f:
            f.write(text)
            if tags:
                f.write(f"\n[Tags: {', '.join(tags)}]")

    def _update_note_status(self):
        """Steady (non-flashing) note status line and button states. Only the note
        text counts as a note; tags are separate."""
        has_file = self.current_file_path is not None
        saved_text = self._read_note_file()[0] if has_file else ""
        self.note_text.setEnabled(has_file)
        for cb in self.tag_checkboxes.values():
            cb.setEnabled(has_file)
        if not has_file:
            text, color = "Note — select a message", AppTheme.COLORS['muted']
        elif self.note_changed:
            text, color = "Note — unsaved changes", AppTheme.COLORS['unsaved']
        elif saved_text:
            text, color = "Note — saved \u2713", AppTheme.COLORS['saved']
        else:
            text, color = "Note — none yet", AppTheme.COLORS['muted']
        self.note_status_label.setText(text)
        self.note_status_label.setStyleSheet(f"font-weight: bold; color: {color}; border: none;")
        self.save_note_button.setEnabled(has_file and self.note_changed)
        self.delete_button.setEnabled(has_file and (self.note_changed or bool(saved_text)))

    def _refresh_note_icon(self):
        """Update the \u2713 note icon on the selected row without rescanning every folder."""
        note_file = self._note_file()
        for index in range(self.file_treeview.topLevelItemCount()):
            item = self.file_treeview.topLevelItem(index)
            if item.data(0, Qt.UserRole) == self.current_file_path:
                item.setData(0, Qt.UserRole + 3, bool(self._read_note_file()[0]))  # note text, not just tags
                self._style_row(item)
                break

    # ------------------------------------------------------------------ Updates
    def show_settings_popout(self):
        """The Settings button's panel: Notes & Tags and Update."""
        self.settings_popout = SettingsPopout(
            self._button_stylesheet(AppTheme.COLORS['primary']),
            self.show_notes_popout, self.show_update_popout, self)
        self.settings_popout.show_beside(self.settings_button)

    def show_help_popout(self):
        """The Help button's panel: open the user manual."""
        self.help_popout = HelpPopout(
            self._button_stylesheet(AppTheme.COLORS['primary']), self.open_user_manual, self)
        self.help_popout.show_beside(self.help_button)

    def open_user_manual(self):
        """Open the manual PDF that came with this copy in the system's PDF viewer. If it
        isn't there or can't be opened, offer the copy on GitHub."""
        manual = Path(__file__).resolve().parent.parent / "docs" / "MsgViewer-User-Manual.pdf"
        if manual.is_file() and QDesktopServices.openUrl(QUrl.fromLocalFile(str(manual))):
            self.set_status("Opening the user manual...")
            return
        reply = QMessageBox.question(
            self, "User Manual",
            f"Couldn't open the user manual:\n{manual}\n\nOpen the copy on GitHub in your "
            "web browser instead?", QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
        if reply == QMessageBox.Yes:
            webbrowser.open(f"https://github.com/{updater.REPO}/blob/main/docs/{manual.name}")

    def show_about_popout(self):
        """The About button's panel: a short description, the version and the GitHub page."""
        self.about_popout = AboutPopout(
            APP_VERSION, self._button_stylesheet(AppTheme.COLORS['primary']),
            lambda: webbrowser.open(f"https://github.com/{updater.REPO}"), self)
        self.about_popout.show_beside(self.about_button)

    def show_notes_popout(self, settings_popout):
        """Beside Notes & Tags in the Settings panel: the folder, open it, Clean Up Notes."""
        self.notes_popout = NotesPopout(
            self.notes_dir, self._button_stylesheet(AppTheme.COLORS['primary']),
            self.open_notes_folder, self.clean_up_notes, settings_popout)
        self.notes_popout.show_beside(settings_popout.notes_button)

    def open_notes_folder(self):
        """Open the notes folder in the system's file manager (Windows, Linux or Mac)."""
        os.makedirs(self.notes_dir, exist_ok=True)
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(self.notes_dir)):
            QMessageBox.warning(self, "Open Notes Folder",
                                f"Couldn't open the folder. You can find it here:\n\n{self.notes_dir}")

    def show_update_popout(self, settings_popout):
        """Beside Update in the Settings panel: check now, and whether to check at startup."""
        self.update_popout = UpdatePopout(
            APP_VERSION, float(self.load_settings().get('last_update_check', 0) or 0),
            self._button_stylesheet(AppTheme.COLORS['primary']),
            lambda: self.check_for_updates(quiet=False),
            self.load_settings().get('check_updates', True),
            lambda on: self.save_settings({'check_updates': bool(on)}), settings_popout)
        self.update_popout.show_beside(settings_popout.update_button)

    def _startup_update_check(self):
        """Quiet check, at most once a day, unless turned off under Settings > Update."""
        settings = self.load_settings()
        if not settings.get('check_updates', True):
            return
        if time.time() - float(settings.get('last_update_check', 0) or 0) < 20 * 3600:
            return
        self.check_for_updates(quiet=True)

    def check_for_updates(self, quiet=False):
        """Ask GitHub for the latest release. quiet=True (at startup): say nothing unless
        there is a new version the user hasn't chosen to skip."""
        if self._update_worker:
            return
        if not quiet:
            self.set_status("Checking for updates...")
        worker = updater.Worker(updater.fetch_latest)
        worker.finished.connect(lambda info: self._update_check_done(info, quiet))
        worker.failed.connect(lambda msg: self._update_check_failed(msg, quiet))
        self._update_worker = worker
        worker.start()

    def _update_check_failed(self, message, quiet):
        self._update_worker = None
        print(f"Update check failed: {message}")
        if not quiet:
            self.set_status("Couldn't check for updates", 'warning')
            QMessageBox.warning(self, "Check for Updates",
                                f"Couldn't reach GitHub to check for a new version.\n\n{message}")

    def _update_check_done(self, info, quiet):
        self._update_worker = None
        self.save_settings({'last_update_check': time.time()})
        latest = info['tag'].lstrip('vV')
        if not updater.is_newer(latest, APP_VERSION):
            if not quiet:
                self.set_status(f"MsgViewer {APP_VERSION} is the latest version")
                QMessageBox.information(self, "Check for Updates",
                                        f"You have the latest version of MsgViewer ({APP_VERSION}).")
            return
        if quiet and self.load_settings().get('skipped_version') == latest:
            return
        self._offer_update(info, latest)

    def _offer_update(self, info, latest):
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Information)
        box.setWindowTitle("New Version Available")
        box.setText(f"<b>MsgViewer {latest}</b> is available. You have {APP_VERSION}.")
        notes = info.get('notes', '').strip()
        if notes:
            box.setDetailedText(notes)
        if updater.can_self_update():
            box.setInformativeText("Update now? MsgViewer restarts when it's done. "
                                   "Your settings, notes and tags are kept.")
            update_btn = box.addButton("Update Now", QMessageBox.AcceptRole)
        else:
            box.setInformativeText("This copy of MsgViewer wasn't set up by the installer, so it "
                                   "can't update itself. Open the download page?")
            update_btn = box.addButton("Open Download Page", QMessageBox.AcceptRole)
        skip_btn = box.addButton("Skip This Version", QMessageBox.RejectRole)
        box.addButton("Later", QMessageBox.RejectRole)
        box.setDefaultButton(update_btn)
        def widen_buttons():   # wide enough for their bold text (incl. Show Details...)
            for b in box.findChildren(QPushButton):
                f = QFont(b.font())
                f.setBold(True)
                b.setMinimumWidth(QFontMetrics(f).horizontalAdvance(b.text()) + 30)
            box.adjustSize()
        QTimer.singleShot(0, widen_buttons)
        box.exec_()
        clicked = box.clickedButton()
        if clicked is skip_btn:
            self.save_settings({'skipped_version': latest})
            self.set_status(f"Version {latest} skipped: Settings > Update still offers it")
        elif clicked is update_btn:
            if updater.can_self_update():
                self._install_update(info['tag'], latest)
            else:
                webbrowser.open(info.get('url') or updater.RELEASES_PAGE)

    def _install_update(self, tag, latest):
        if not self.check_unsaved_note():
            return
        self.set_status(f"Downloading MsgViewer {latest}...")
        self.setEnabled(False)
        QApplication.setOverrideCursor(Qt.WaitCursor)
        worker = updater.Worker(updater.install_release, tag)
        worker.finished.connect(lambda notes: self._update_installed(latest, notes))
        worker.failed.connect(self._update_install_failed)
        self._update_worker = worker
        worker.start()

    def _update_install_failed(self, message):
        self._update_worker = None
        QApplication.restoreOverrideCursor()
        self.setEnabled(True)
        self.set_status("Update failed", 'error')
        QMessageBox.warning(self, "Update Failed",
                            f"MsgViewer couldn't update itself. Nothing was changed.\n\n{message}")

    def _update_installed(self, latest, notes):
        self._update_worker = None
        QApplication.restoreOverrideCursor()
        self.setEnabled(True)
        text = f"MsgViewer {latest} is installed. It will start now."
        if notes:
            text += "\n\n" + "\n".join(notes)
        QMessageBox.information(self, "Update Installed", text)
        self.restart_app()

    def open_theme_manager(self):
        settings = self.load_settings()
        dialog = ThemeManagerDialog(settings, self)
        if not dialog.exec_():
            return
        new_settings = dialog.get_settings()
        before = AppTheme.resolve(settings)
        self.save_settings(new_settings)
        after = AppTheme.resolve(self.load_settings())
        if after != before:
            reply = QMessageBox.question(
                self, "Restart to Change Theme",
                f"The {new_settings['theme']} theme will be used after MsgViewer restarts.\n\nRestart now?",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
            if reply == QMessageBox.Yes:
                self.restart_app()

    def clean_up_notes(self):
        """Move notes whose message file can't be found to MyNotesAnnotations/Orphaned_Notes."""
        if not self.selected_directories:
            QMessageBox.warning(self, "No Message Folders",
                                "Add your message folders in Folder Settings first.", QMessageBox.Ok)
            return
        reply = QMessageBox.question(
            self, "Clean Up Notes",
            "Notes are checked against the message folders in Folder Settings. Make sure every "
            "folder with message files (including archives) is listed there first.\n\n"
            "Notes whose message can't be found are moved to MyNotesAnnotations/Orphaned_Notes "
            "(in MsgViewer's settings folder) with unique names. To recover one, move it back to MyNotesAnnotations or add the "
            "missing folder.\n\nContinue?",
            QMessageBox.Yes | QMessageBox.No)
        if reply != QMessageBox.Yes:
            return
        OrphanedNotesDialog(self.notes_dir, self._scan_directories(self.selected_directories), self).exec_()
        self.reload_directory()

    def open_directories_dialog(self):
        settings = self.load_settings()
        dialog = DirectoriesDialog(settings, self)
        if dialog.exec_():
            new_settings = dialog.get_settings()
            self.selected_directories = new_settings['directories']
            self.update_directory_list()
            self.save_settings(new_settings)
            self._apply_source_folders(self.load_settings())
            self.process_directory_files(self.selected_directories)
            self._setup_folder_watcher()
        elif not self.selected_directories:
            # Show warning if no directories selected
            self.show_styled_message("No message file directories selected, please add directories to continue", 6000, "#CC0000")
            QTimer.singleShot(100, self.open_directories_dialog)

    def restart_app(self):
        """Close and start the viewer again (used to apply a new theme)."""
        if not self.check_unsaved_note():
            return
        self._save_window_layout()
        self.note_changed = False  # already handled above; don't ask again on close
        from PyQt5.QtCore import QProcess
        QProcess.startDetached(sys.executable, [os.path.abspath(__file__)] + sys.argv[1:])
        QApplication.quit()

    def update_directory_list(self):
        self.directory_list.setPlainText('\n'.join(self.selected_directories))

    def load_note(self):
        """Fill the note box and tag ticks from what's saved for the selected message."""
        self._loading_note = True
        try:
            text, tags = self._read_note_file()
            self.note_text.setPlainText(text)
            for tag, cb in self.tag_checkboxes.items():
                cb.setChecked(tag in tags)
        finally:
            self._loading_note = False
        self.note_changed = False
        self._update_note_status()
        self._update_tags_button()

    def save_note(self):
        """Save the note text. (Tags are already saved when they're ticked.)"""
        if not self.current_file_path:
            return
        note_content, tags = self._current_note()
        had_text = bool(self._read_note_file()[0])
        try:
            self._write_note_file(note_content, tags)
        except OSError as e:
            self.show_styled_message(f"Could not save note: {e}", 15000, "#CC0000")
            return
        self.note_changed = False
        self._update_note_status()
        self._refresh_note_icon()
        if note_content:
            self.show_styled_message("Note saved", 8000, "#000000")
        elif had_text:
            self.show_styled_message("Empty note — note text removed", 8000, "#000000")

    def delete_note(self):
        """Delete the note text. Tags are kept (untick them to remove them)."""
        if not self.current_file_path:
            return
        saved_text, _ = self._read_note_file()
        if not saved_text:
            # Nothing saved yet: just throw away what was typed
            self.load_note()
            return
        reply = QMessageBox.question(
            self, "Delete Note",
            f"Delete the note for {Path(self.current_file_path).name}?\n"
            "Its tags are kept. This cannot be undone.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            tags = [t for t, cb in self.tag_checkboxes.items() if cb.isChecked()]
            self._write_note_file("", tags)
            self.load_note()
            self._refresh_note_icon()
            self.show_styled_message("Note deleted", 8000, "#000000")

    def check_unsaved_note(self):
        """If the note has unsaved changes, ask what to do. False means 'stay where you are'."""
        if not self.note_changed:
            return True
        msg_box = QMessageBox(self)
        msg_box.setIcon(QMessageBox.Question)
        msg_box.setWindowTitle("Unsaved Note")
        msg_box.setText("The note for this message has unsaved changes.")
        save_button = msg_box.addButton("Save", QMessageBox.AcceptRole)
        discard_button = msg_box.addButton("Discard Changes", QMessageBox.DestructiveRole)
        msg_box.addButton("Cancel", QMessageBox.RejectRole)
        msg_box.setDefaultButton(save_button)
        msg_box.exec_()
        if msg_box.clickedButton() == save_button:
            self.save_note()
            return not self.note_changed
        if msg_box.clickedButton() == discard_button:
            self.load_note()  # back to the saved version
            return True
        return False

    def closeEvent(self, event):
        if not self.check_unsaved_note():
            event.ignore()
        else:
            self._save_window_layout()
            event.accept()

    def set_note_panel_open(self, open_panel):
        """Show or hide the note box. When hidden only the slim note header bar remains,
        so the message gets the space; nothing ever covers the message."""
        if open_panel == self.note_panel_open:
            return
        if not open_panel:
            self._note_open_sizes = self.content_splitter.sizes()  # to come back to the same size
        self.note_panel_open = open_panel
        self.note_body.setVisible(open_panel)
        self.save_note_button.setVisible(open_panel)
        self.delete_button.setVisible(open_panel)
        self._fit_note_panel()
        if open_panel:
            self.content_splitter.setSizes(self._note_open_sizes or [3000, 1000])
        self._update_note_toggle_text()

    def set_tags_section_open(self, open_section):
        """Show or hide the tag tick-boxes (under the Tags / Note buttons)."""
        self.tags_open = open_section
        self.tags_section.setVisible(open_section)
        self._fit_note_panel()
        self._update_tags_button()

    def _fit_note_panel(self):
        """While the note box is hidden, the panel is only as tall as the button bar
        (plus the tags, if shown), so the message keeps the rest of the space."""
        if not hasattr(self, 'note_body'):
            return  # still building the window
        if self.note_panel_open:
            self.note_widget.setMaximumHeight(16777215)  # no limit
            self.content_splitter.handle(1).setEnabled(True)
        else:
            # Work the height out directly (Qt's own measurement lags behind show/hide)
            margins = self.note_layout.contentsMargins()
            bar = max(self.tags_toggle_button.sizeHint().height(),
                      self.note_toggle_button.sizeHint().height(),
                      self.note_status_label.sizeHint().height())
            height = margins.top() + bar + margins.bottom()
            if self.tags_open:
                height += self.note_layout.spacing() + self.tags_section.height()
            self.note_widget.setMaximumHeight(height)
            self.content_splitter.handle(1).setEnabled(False)  # nothing to drag while hidden

    def _update_tags_button(self):
        """Tags button: brighter green with a count when this message has tags, dim when not."""
        if not hasattr(self, 'tags_toggle_button'):
            return
        c = AppTheme.COLORS
        applied = [tag for tag, cb in self.tag_checkboxes.items() if cb.isChecked()] if self.current_file_path else []
        arrow = "\u25BE" if self.tags_open else "\u25B8"
        self.tags_toggle_button.setText(f"{arrow} Tags ({len(applied)})" if applied else f"{arrow} Tags")
        if applied:  # same green family as the other buttons, just brighter
            bg, fg, hover, border = c['tag_on'], c['tag_on_fg'], c['tag_on_hover'], c['border']
        else:
            bg, fg, hover, border = c['toggle_bg'], c['muted'], c['toggle_hover'], c['border']
        self.tags_toggle_button.setStyleSheet(f"""
            QPushButton {{
                background-color: {bg}; color: {fg}; font-weight: bold;
                border: 1px solid {border}; border-radius: 3px;
                padding: 2px 8px; min-width: 80px;
            }}
            QPushButton:hover {{ background-color: {hover}; }}
        """)
        action = "Hide" if self.tags_open else "Show"
        self.tags_toggle_button.setToolTip(
            (f"Tags on this message: {', '.join(applied)}\n" if applied else "No tags on this message\n")
            + f"Click to {action.lower()} the tag tick-boxes")

    def _update_note_toggle_text(self):
        if self.note_panel_open:
            self.note_toggle_button.setText("\u25BE Hide Note")
            self.note_toggle_button.setToolTip("Hide the note box to give the message more room")
        else:
            self.note_toggle_button.setText("\u25B8 Show Note")
            self.note_toggle_button.setToolTip("Show the note box under the message")
        # No drag bar while the note is hidden (there's nothing to resize)
        self.content_splitter.setHandleWidth(10 if self.note_panel_open else 0)

    def _save_window_layout(self):
        """Remember window size/position, divider position and list column widths/sort."""
        to_text = lambda data: bytes(data.toBase64()).decode('ascii')
        self.save_settings({
            'window_geometry': to_text(self.saveGeometry()),
            'splitter_state': to_text(self.splitter.saveState()),
            'note_panel_open': self.note_panel_open,
            'tags_open': self.tags_open,
            # size of message vs note while the note is open (even if it's hidden right now)
            'note_split_sizes': self.content_splitter.sizes() if self.note_panel_open else self._note_open_sizes,
            'list_header_state': to_text(self.file_treeview.header().saveState()),
            'list_columns': len(self.LIST_HEADERS),
            'list_font_family': self.file_treeview.font().family(),
            'list_font_points': self.file_treeview.font().pointSizeF(),
        })

    def _restore_window_layout(self, settings):
        from_text = lambda text: QByteArray.fromBase64(text.encode('ascii'))
        try:
            if settings.get('window_geometry'):
                self.restoreGeometry(from_text(settings['window_geometry']))
            if settings.get('splitter_state'):
                self.splitter.restoreState(from_text(settings['splitter_state']))
            # Message/note split: saved sizes, or on first run about 3/4 message, 1/4 note.
            # Done once the window is on screen so the real heights are known.
            sizes = settings.get('note_split_sizes') or [3000, 1000]
            self._note_open_sizes = sizes
            def apply_note_layout():
                self.content_splitter.setSizes(sizes)
                self.set_tags_section_open(settings.get('tags_open', False))
                self.set_note_panel_open(settings.get('note_panel_open', True))
            QTimer.singleShot(0, apply_note_layout)
            if settings.get('list_header_state'):
                # A layout saved before the symbol column is put back without it first
                old_layout = settings.get('list_columns', self.COL_MARK) == self.COL_MARK
                self._arranging_columns = True
                if old_layout:
                    self.file_treeview.setColumnCount(self.COL_MARK)
                self.file_treeview.header().restoreState(from_text(settings['list_header_state']))
                if old_layout:
                    self.file_treeview.setColumnCount(len(self.LIST_HEADERS))
                    self.file_treeview.setHeaderLabels(self.LIST_HEADERS)
                    # Received was widened to hold the symbols: fit it again, once
                    self._refit_received = True
                self._arranging_columns = False
                self._pin_mark_column()
                self._auto_size_columns = False  # keep the user's own column widths
                self._scale_columns_to_font(settings.get('list_font_family'),
                                            settings.get('list_font_points'))
        except Exception as e:
            print(f"Could not restore window layout: {e}")

    def _scale_columns_to_font(self, saved_family, saved_points):
        """Widen (or narrow) saved column widths when the list's font has changed since
        they were saved, so what fitted before still fits."""
        font = QFont(self.file_treeview.font())
        # Nothing recorded: the widths were made with the system's own font. Start from a
        # new QFont: a copy of the list's font keeps measuring as the list's family.
        old_font = QFont(saved_family or QApplication.font().family())
        old_font.setPointSizeF(saved_points if saved_points and saved_points > 0
                               else font.pointSizeF())
        font.setBold(True)       # new messages are bold, the widest a row gets
        old_font.setBold(True)
        sample = "2026-12-28 17:30 AmRRON Intelligence Brief"
        ratio = (QFontMetrics(font).horizontalAdvance(sample)
                 / QFontMetrics(old_font).horizontalAdvance(sample))
        if ratio == 1:
            return
        header = self.file_treeview.header()
        for col in range(self.COL_MARK):     # the symbol column keeps its width
            header.resizeSection(col, round(header.sectionSize(col) * ratio))

    def set_treeview_height(self, num_rows):
        font_metrics = QFontMetrics(self.file_treeview.font())
        row_height = font_metrics.height() + 2
        total_height = num_rows * row_height + 20
        self.file_treeview.setFixedHeight(total_height)

    def load_initial_settings(self):
        settings = self.load_settings()
        self.selected_directories = settings.get('directories', [])
        self._apply_source_folders(settings)
        self._restore_window_layout(settings)
        self.quick_filters.restore(settings.get('quick_filters'))
        self._update_filter_button()
        os.makedirs(self.notes_dir, exist_ok=True)
        self.tag_manager = TagManager(self.notes_dir)
        self.update_directory_list()
        self.process_directory_files(self.selected_directories)
        self._setup_folder_watcher()

    def load_settings(self):
        config_dir = settings_file_path().parent
        config_dir.mkdir(parents=True, exist_ok=True)
        settings_file = config_dir / "settings.json"
        html_default = str(default_html_dir())
        
        try:
            with open(settings_file, 'r', encoding='utf-8') as file:
                settings = json.load(file)
            return settings
        except (FileNotFoundError, PermissionError, json.JSONDecodeError) as e:
            print(f"No message file directories found, using default configuration")
            self.settings_load_error = str(e)
            return {
                'directories': [],
                'html_save_directory': html_default
            }

    def save_settings(self, settings):
        # Merge into what's already saved, so saving one setting (e.g. the directory list)
        # doesn't wipe the others (Kleopatra path, window layout).
        merged = self.load_settings()
        merged.update(settings)
        settings = merged
        config_dir = settings_file_path().parent
        try:
            config_dir.mkdir(parents=True, exist_ok=True)
            settings_file = config_dir / "settings.json"
            with open(settings_file, 'w', encoding='utf-8') as file:
                json.dump(settings, file, indent=4)
        except (PermissionError, OSError) as e:
            print(f"Failed to save settings to {settings_file}: {e}")
            self.set_status("Couldn't save settings", 'error')
            self._show_error_dialog("Error", f"Cannot save settings due to permissions issue: {e}")

    def reload_directory(self, first_content_view=False):
        if not self.check_unsaved_note():
            return
        selected_file_path = self.current_file_path
        self.file_treeview.clear()
        if self.selected_directories:
            self.process_directory_files(self.selected_directories, self.form_type, self.show_only_highlighted)
            QTimer.singleShot(200, lambda: self._reselect_file(selected_file_path))
        else:
            self._show_no_message()

    def _reselect_file(self, file_path, attempts=0):
        """After a rescan, select the message that was selected before (if it's still listed)."""
        if not file_path:
            return
        for index in range(self.file_treeview.topLevelItemCount()):
            item = self.file_treeview.topLevelItem(index)
            if item and item.data(0, Qt.UserRole) == file_path:
                self.file_treeview.setCurrentItem(item)
                return
        if attempts < 25:  # the folder scan runs in the background; keep trying for ~5 seconds
            QTimer.singleShot(200, lambda: self._reselect_file(file_path, attempts + 1))

    def update_note_button_state(self):
        """Enable the message buttons to match the selected message."""
        has_file = bool(self.current_file_path)
        self._update_signature_buttons(has_file)
        self.view_form_button.setEnabled(has_file)
        self.save_html_button.setEnabled(has_file)
        self._update_note_status()

    def _show_no_message(self):
        self.current_file_path = None
        self.has_sig_k2s = False
        self.sig_result = None
        self.text_content.clear()
        self.load_note()
        self.update_note_button_state()

    def _select_path_silently(self, file_path):
        """Put the list selection back on file_path without reloading anything."""
        self.file_treeview.blockSignals(True)
        try:
            self.file_treeview.clearSelection()
            for index in range(self.file_treeview.topLevelItemCount()):
                item = self.file_treeview.topLevelItem(index)
                if item.data(0, Qt.UserRole) == file_path:
                    self.file_treeview.setCurrentItem(item)
                    break
        finally:
            self.file_treeview.blockSignals(False)

    def _form_filter(self, panel_forms):
        """The form types the scan shows: the Filters window's plus the quick filters'."""
        if self.quick_filters.on and is_every_form_type(panel_forms):
            panel_forms = []    # all ticked means no form filter, so the buttons still narrow
        return self.quick_filters.form_filter(panel_forms)

    def process_directory_files(self, directories, form_type=None, show_only_highlighted=False):
        if hasattr(self, 'processor') and self.processor.isRunning():
            # Stop the scan that's still running and ignore its results. (Force-killing the
            # thread with terminate() could freeze the whole app.)
            old = self.processor
            old.cancel()
            try:
                old.file_found.disconnect()
            except TypeError:
                pass
            old.wait(5000)
        self._import_mcforms()
        self._seed_winlink()
        self._seed_wraps()
        self.processor = FileProcessor(
            self._scan_directories(directories),
            self._form_filter(form_type or self.form_type),
            self.date_range, 
            show_only_highlighted or self.show_only_highlighted,
            self.selected_tags, 
            self.tag_manager,
            show_only_sig_k2s=self.show_only_sig_k2s,
            show_only_with_note=self.show_only_with_note
        )
        self.processor.file_found.connect(self._update_treeview)
        self.processor.start()

    def display_content(self, content, form_type, file_path=""):
        if file_path and wrap_files.is_wrap(file_path):
            return self._damaged_body(file_path, form_type)
        if file_path and mcforms.is_mcf(file_path):
            # MCForm from JS8Call: answers matched to the form's questions (mcforms.py)
            try:
                content = Path(file_path).read_text(encoding='utf-8', errors='replace')
            except OSError:
                pass
            return mcforms.form_body(content, AppTheme.COLORS)
        if file_path and winlink.is_b2f(file_path):
            # Winlink message received by Pat: its text, attachments and form answers
            return winlink.message_body(file_path, AppTheme.COLORS)
        key = flmsg_key(form_type)
        if key:
            # FLMsg built-in form: shown with FLMsg's own layout (flmsg_forms.py).
            # Read the raw bytes: field lengths are counted in bytes.
            try:
                data = Path(file_path).read_bytes()
            except OSError:
                data = content
            return flmsg_forms.form_body(key, flmsg_forms.read_fields(data))
        if form_type in ['AmRRON Blank', 'B2s Blank']:
            if file_path.lower().endswith('.b2s'):
                try:
                    data = Path(file_path).read_bytes()   # lengths are counted in bytes
                except OSError:
                    data = content
                parsed_content = Parser.parse_b2s_form_content(data)
            else:
                parsed_content = Parser.parse_blank_form_content(content)
        elif form_type == 'SitRep':
            parsed_content = Parser.parse_sitrep_content(content)
        elif form_type == 'StatRep':
            parsed_content = Parser.parse_statrep_content(content, self.statrep_fields)
        elif form_type == 'SpotRep':
            parsed_content = Parser.parse_spotrep_content(content)
        elif form_type == 'MAGNET General':
            parsed_content = Parser.parse_magnet_general_content(content)
        elif form_type == 'MAGNET SitRep':
            parsed_content = Parser.parse_magnet_sitrep_content(content)
        elif form_type == 'MAGNET StatRep':
            parsed_content = Parser.parse_magnet_statrep_content(content)
        else:
            form_type, _ = self.get_file_info(file_path)
            parsed_content = self.parse_unknown_content(content, form_type)
        return parsed_content

    @staticmethod
    def _message_name(file_path):
        """The file name to show: for a damaged message, the one it was sent with."""
        if wrap_files.is_wrap(file_path):
            return wrap_files.read(file_path).name
        return Path(file_path).name

    def _damaged_body(self, file_path, form_type):
        """A message whose checksum failed: a warning, then as much of it as can be read."""
        message = wrap_files.read(file_path)
        key = flmsg_key(form_type)
        if key:
            body = flmsg_forms.form_body(key, flmsg_forms.read_fields(message.data))
        elif form_type == 'B2s Blank':
            body = Parser.parse_b2s_form_content(message.data)
        elif form_type in ['AmRRON Blank', 'SitRep', 'StatRep', 'SpotRep', 'MAGNET General',
                           'MAGNET SitRep', 'MAGNET StatRep']:
            body = self.display_content(message.text, form_type)
        else:
            body = self.parse_unknown_content(message.text, form_type)
        warning = ("<table width='100%' cellpadding='6' style='margin-bottom: 8px;'><tr>"
                   "<td bgcolor='#FFCC00' style='color: #000000;'><b>&#9888; Checksum failed: "
                   "this text may be damaged.</b><br>Check numbers, names and commands with "
                   "the sender, or ask for a resend."
                   + ("<br>A status lost in transit shows as Green." if form_type == 'StatRep' else "")
                   + "</td></tr></table>")
        return warning + body

    def parse_unknown_content(self, content, form_type):
        try:
            if form_type == 'HTML Form':
                content = re.sub(r'<[^>]+>', '', content)
            lines = content.splitlines()
            parsed_fields = []
            skip_patterns = [
                r'^\d+\.\d+\.\d+$',
                r'^---',
                r'^QTC',
                r'^[A-Z\s\d\.\$]+$'
            ]
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                if any(re.match(pattern, line, re.IGNORECASE) for pattern in skip_patterns):
                    continue
                match = re.match(r'^:?([a-zA-Z0-9]+):\d*\s*(.*)$', line)
                if match:
                    key, value = match.groups()
                    key = key.strip().lower()
                    value = value.strip()
                    if key in ['hdr_fm', 'hdr_ed']:
                        continue
                    parsed_fields.append((key, value))
                else:
                    if len(line) > 20:
                        parsed_fields.append((None, line))
            html = """
            <style>
                .field-table { width: 100%%; font-size: 12pt; line-height: 1.2; }
                .field-row { border-bottom: 1px solid %s; margin: 0; }
                .field-cell { padding: 2px; vertical-align: top; }
                .label { font-weight: bold; color: %s; min-width: 80px; }
                .value { color: %s; margin-left: 5px; }
                .long-text { white-space: pre-wrap; word-wrap: break-word; padding: 2px 0; margin-top: 4px; }
            </style>
            <table class="field-table">
            """ % (AppTheme.COLORS['row_line'], AppTheme.COLORS['text'], AppTheme.COLORS['text'])
            # A while loop (not 'for ... in range') so that 'i += 1' below really
            # skips the second field of a pair instead of showing it again.
            i = 0
            while i < len(parsed_fields):
                key, value = parsed_fields[i]
                is_last_field = i == len(parsed_fields) - 1
                is_long_text = key is None or '\n' in value or len(value) > 100 or is_last_field
                value = value.replace('<', '&lt;').replace('>', '&gt;')
                if is_long_text:
                    html += """
                    <tr class="field-row">
                        <td colspan="2" class="field-cell long-text">
                            %s<span class="value">%s</span>
                        </td>
                    </tr>
                    """ % (('<span class="label">%s:</span><br>' % key.upper()) if key else '', value)
                else:
                    html += '<tr class="field-row">'
                    html += """
                        <td class="field-cell"><span class="label">%s:</span><span class="value">%s</span></td>
                    """ % (key.upper(), value)
                    if i + 1 < len(parsed_fields) and not is_last_field:
                        key2, value2 = parsed_fields[i + 1]
                        is_long_text2 = key2 is None or '\n' in value2 or len(value2) > 100 or (i + 1 == len(parsed_fields) - 1)
                        value2 = value2.replace('<', '&lt;').replace('>', '&gt;')
                        if is_long_text2:
                            html += "</tr><tr class='field-row'>"
                            html += """
                            <td colspan="2" class="field-cell long-text">
                                %s<span class="value">%s</span>
                            </td>
                            </tr>
                            """ % (('<span class="label">%s:</span><br>' % key2.upper()) if key2 else '', value2)
                            i += 1
                        else:
                            html += """
                            <td class="field-cell"><span class="label">%s:</span><span class="value">%s</span></td>
                            </tr>
                            """ % (key2.upper(), value2)
                            i += 1
                    else:
                        html += "<td></td></tr>"
                i += 1
            html += "</table>"
            return html
        except Exception as e:
            return """
            <div style="font-size: 12pt; line-height: 1.5; color: %s;">
                <p>Error parsing content: %s</p>
                <p>%s</p>
            </div>
            """ % (AppTheme.COLORS['text'], str(e), content.replace('<', '&lt;').replace('>', '&gt;'))

    def view_form_in_browser(self):
        with AppTheme.use_light():
            self._view_form_in_browser()

    def _view_form_in_browser(self):
        selected_items = self.file_treeview.selectedItems()
        if selected_items:
            selected_item = selected_items[0]
            file_path = selected_item.data(0, Qt.UserRole)
            if not Path(file_path).exists():
                self.show_styled_message(f"File {file_path} does not exist", 10000, "#CC0000")
                return
            if winlink.is_b2f(file_path) and self._view_winlink_form(file_path):
                return
            try:
                with open(file_path, 'r', encoding='latin1', errors='replace') as file:
                    content = file.read().replace('\r\n', '\n').replace('\ufffd', '*')
                form_type = self.get_file_info(file_path)[0]
                if not content.strip():
                    raise ValueError("File is empty or contains only whitespace")
                parsed_content = self.display_content(content, form_type, file_path)
                note_content, tags = self._current_note() if self.current_file_path else ("", [])
                form_titles = {
                    'SitRep': 'AmRRON Situation Report Form',
                    'StatRep': 'AmRRON Status Report Form',
                    'AmRRON Blank': 'AmRRON Blank Form',
                    'SpotRep': 'AmRRON Spot Report Form',
                    'MAGNET General': 'MAGNET General Use Form',
                    'MAGNET SitRep': 'MAGNET Situation Report',
                    'MAGNET StatRep': 'MAGNET Station Status Report',
                    'B2s Blank': 'FLMsg B2s Blank Form',
                    'K2s Form': 'K2s Form',
                    **flmsg_forms.TITLES,
                    'HTML Form': 'HTML Form',
                    'Unknown': 'Unknown Form'
                }
                form_title = form_titles.get(form_type, 'Unknown Form')
                if mcforms.is_mcf(file_path):
                    form_title = mcforms.title(Path(file_path).read_text(encoding='utf-8', errors='replace'))
                elif winlink.is_b2f(file_path):
                    form_title = winlink.title(file_path)
                filename = self._message_name(file_path)
                html_content = f"""
                <!DOCTYPE html>
                <html>
                <head>
                    <title>{filename}</title>
                    <style>
                        body {{
                            font-family: Arial, sans-serif;
                            margin: 0.5in;
                            background-color: {AppTheme.COLORS['content_bg']};
                            color: {AppTheme.COLORS['text']};
                            line-height: 1.2;
                        }}
                        .form-title {{
                            font-size: 18pt;
                            font-weight: bold;
                            text-align: center;
                            border-bottom: 2px solid {AppTheme.COLORS['border']};
                            margin-bottom: 10px;
                            padding-bottom: 5px;
                            color: {AppTheme.COLORS['text']};
                        }}
                        .form-filename {{
                            font-size: 12pt;
                            text-align: center;
                            margin-bottom: 20px;
                            color: {AppTheme.COLORS['text']};
                        }}
                        .form-container {{
                            max-width: 800px;
                            margin: 0 auto;
                            padding: 20px;
                            border: 1px solid {AppTheme.COLORS['border']};
                            border-radius: 5px;
                        }}
                        .form-content {{
                            font-size: 12pt;
                        }}
                        .form-content table {{
                            width: 100%;
                            border-collapse: collapse;
                        }}
                        .form-content tr {{
                            border-bottom: 1px solid #E0E0E0;
                            margin: 0;
                        }}
                        .form-content td {{
                            padding: 2px;
                            text-align: left;
                            border: none;
                        }}
                        .analyst-note {{
                            margin-top: 20px;
                            padding: 10px;
                            background-color: {AppTheme.COLORS['background']};
                            border: 1px solid {AppTheme.COLORS['border']};
                            border-radius: 5px;
                        }}
                        .note-header {{
                            display: flex;
                            justify-content: space-between;
                            align-items: flex-start;
                            vertical-align: top;
                            margin-bottom: 10px;
                        }}
                        .note-header h2 {{
                            font-size: 14pt;
                            font-weight: bold;
                            color: {AppTheme.COLORS['text']};
                            border-bottom: 1px solid {AppTheme.COLORS['border']};
                            padding-bottom: 3px;
                            margin: 0;
                        }}
                        .note-header .analyst-title {{
                            margin-right: 20px;
                        }}
                        .note-header .tags-title {{
                            margin-left: 10px;
                        }}
                        .tags {{
                            display: flex;
                            flex-wrap: wrap;
                            gap: 5px;
                        }}
                        .tag {{
                            display: inline-block;
                            background-color: {AppTheme.COLORS['primary']};
                            color: white;
                            padding: 2px 8px;
                            border-radius: 3px;
                            font-size: 10pt;
                        }}
                        .note-content {{
                            font-size: 12pt;
                            margin: 10px 0 0 0;
                        }}
                        @media print {{
                            body {{
                                margin: 0.5in;
                                color: black;
                                background-color: white;
                            }}
                            .form-container {{
                                border: none;
                                padding: 10px;
                            }}
                            .form-content {{
                                border: none;
                                padding: 10px;
                            }}
                            .analyst-note {{
                                border: 1px solid black;
                                padding: 10px;
                                margin-top: 10px;
                                background-color: white;
                            }}
                            .tag {{
                                background-color: lightgray;
                                color: black;
                            }}
                            .form-title, .form-filename, .note-header h2 {{
                                color: black;
                            }}
                        }}
                    </style>
                </head>
                <body>
                    <h1 class="form-title">{form_title}</h1>
                    <p class="form-filename">{filename}</p>
                    <div class="form-container">
                        <div class="form-content">
                            {parsed_content}
                        </div>
                """
                if note_content or tags:
                    html_content += """
                        <div class="analyst-note">
                            <div class="note-header">
                                <h2 class="analyst-title">Analyst Note</h2>
                    """
                    if tags:
                        html_content += """
                                <div class="tags-title">
                                    <h2>Tags</h2>
                                    <div class="tags">
                        """
                        for tag in tags:
                            html_content += f"""
                                        <span class="tag">{tag}</span>
                            """
                        html_content += """
                                    </div>
                                </div>
                        """
                    html_content += """
                            </div>
                            <div class="note-content">
                    """
                    if note_content.strip():
                        formatted_content = note_content.replace('\n', '<br>')
                        html_content += f"""
                        <p>{formatted_content}</p>
                        """
                    else:
                        html_content += """
                                <p>[No note content]</p>
                        """
                    html_content += """
                            </div>
                        </div>
                    """
                html_content += """
                    </div>
                </body>
                </html>
                """
                temp_file = temp_form_path()
                with open(temp_file, 'w', encoding='utf-8') as f:
                    f.write(html_content)
                temp_path = Path(temp_file).absolute()
                file_url = temp_path.as_uri()
                webbrowser.open(file_url)
            except Exception as e:
                self.show_styled_message(f"Error generating form view: {e}", 10000, "#CC0000")
                return

    def _view_winlink_form(self, file_path):
        """Open a Winlink form message in the browser using the form's own Winlink viewer
        page, with the note and tags underneath. False when it isn't a form message or Pat
        doesn't have the viewer (then the usual page is shown)."""
        note_content, tags = self._current_note() if self.current_file_path else ("", [])
        extra = ""
        if note_content.strip() or tags:
            esc = lambda t: t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            extra = ("<div style='font-family: Arial, sans-serif; max-width: 800px; margin: 20px auto; "
                     "padding: 12px; border: 2px solid #009900; border-radius: 5px; background: #FFFFFF; "
                     "color: #000000;'><h2 style='margin-top: 0;'>Analyst Note</h2>")
            if tags:
                extra += "<p><b>Tags:</b> " + ", ".join(esc(t) for t in tags) + "</p>"
            extra += "<p>" + (esc(note_content).replace('\n', '<br>') or "[No note content]") + "</p></div>"
        try:
            page = winlink.filled_viewer(file_path, extra)
        except Exception as e:
            print(f"Could not fill the Winlink viewer for {file_path}: {e}")
            return False
        if page is None:
            return False
        temp_file = temp_form_path()
        with open(temp_file, 'w', encoding='utf-8') as f:
            f.write(page)
        webbrowser.open(Path(temp_file).absolute().as_uri())
        return True

    def _save_as_html(self):
        with AppTheme.use_light():
            self._save_as_html_light()

    def _save_as_html_light(self):
        selected_items = self.file_treeview.selectedItems()
        if not selected_items:
            self._show_error_dialog("Error", "No file selected.")
            return
        selected_item = selected_items[0]
        file_path = selected_item.data(0, Qt.UserRole)
        if not Path(file_path).exists():
            self.set_status(f"File not found: {Path(file_path).name}", 'error')
            self._show_error_dialog("Error", f"File {file_path} does not exist")
            return
        try:
            with open(file_path, 'r', encoding='latin1', errors='replace') as file:
                content = file.read().replace('\r\n', '\n').replace('\ufffd', '*')
            form_type = self.get_file_info(file_path)[0]
            if not content.strip():
                raise ValueError("File is empty or contains only whitespace")
            parsed_content = self.display_content(content, form_type, file_path)
            note_content, tags = self._current_note() if self.current_file_path else ("", [])
            form_titles = {
                'SitRep': 'AmRRON Situation Report Form',
                'StatRep': 'AmRRON Status Report Form',
                'AmRRON Blank': 'AmRRON Blank Form',
                'SpotRep': 'AmRRON Spot Report Form',
                'MAGNET General': 'MAGNET General Use Form',
                'MAGNET SitRep': 'MAGNET Situation Report',
                'MAGNET StatRep': 'MAGNET Station Status Report',
                'B2s Blank': 'FLMsg B2s Blank Form',
                'K2s Form': 'K2s Form',
                **flmsg_forms.TITLES,
                'HTML Form': 'HTML Form',
                'Unknown': 'Unknown Form'
            }
            form_title = form_titles.get(form_type, 'Unknown Form')
            if mcforms.is_mcf(file_path):
                form_title = mcforms.title(Path(file_path).read_text(encoding='utf-8', errors='replace'))
            elif winlink.is_b2f(file_path):
                form_title = winlink.title(file_path)
            filename = self._message_name(file_path)
            html_content = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <title>{filename}</title>
                <style>
                    body {{
                        font-family: Arial, sans-serif;
                        margin: 0.5in;
                        background-color: {AppTheme.COLORS['content_bg']};
                        color: {AppTheme.COLORS['text']};
                        line-height: 1.2;
                    }}
                    .form-title {{
                        font-size: 18pt;
                        font-weight: bold;
                        text-align: center;
                        border-bottom: 2px solid {AppTheme.COLORS['border']};
                        margin-bottom: 10px;
                        padding-bottom: 5px;
                        color: {AppTheme.COLORS['text']};
                    }}
                    .form-filename {{
                        font-size: 12pt;
                        text-align: center;
                        margin-bottom: 20px;
                        color: {AppTheme.COLORS['text']};
                    }}
                    .form-container {{
                        max-width: 800px;
                        margin: 0 auto;
                        padding: 20px;
                        border: 1px solid {AppTheme.COLORS['border']};
                        border-radius: 5px;
                    }}
                    .form-content {{
                        font-size: 12pt;
                    }}
                    .form-content table {{
                        width: 100%;
                        border-collapse: collapse;
                    }}
                    .form-content tr {{
                        border-bottom: 1px solid #E0E0E0;
                        margin: 0;
                    }}
                    .form-content td {{
                        padding: 2px;
                        text-align: left;
                        border: none;
                    }}
                    .analyst-note {{
                        margin-top: 20px;
                        padding: 10px;
                        background-color: {AppTheme.COLORS['background']};
                        border: 1px solid {AppTheme.COLORS['border']};
                        border-radius: 5px;
                    }}
                    .note-header {{
                        display: flex;
                        justify-content: space-between;
                        align-items: flex-start;
                        vertical-align: top;
                        margin-bottom: 10px;
                    }}
                    .note-header h2 {{
                        font-size: 14pt;
                        font-weight: bold;
                        color: {AppTheme.COLORS['text']};
                        border-bottom: 1px solid {AppTheme.COLORS['border']};
                        padding-bottom: 3px;
                        margin: 0;
                    }}
                    .note-header .analyst-title {{
                        margin-right: 20px;
                    }}
                    .note-header .tags-title {{
                        margin-left: 10px;
                    }}
                    .tags {{
                        display: flex;
                        flex-wrap: wrap;
                        gap: 5px;
                    }}
                    .tag {{
                        display: inline-block;
                        background-color: {AppTheme.COLORS['primary']};
                        color: white;
                        padding: 2px 8px;
                        border-radius: 3px;
                        font-size: 10pt;
                    }}
                    .note-content {{
                        font-size: 12pt;
                        margin: 10px 0 0 0;
                    }}
                    @media print {{
                        body {{
                            margin: 0.5in;
                            color: black;
                            background-color: white;
                        }}
                        .form-container {{
                            border: none;
                            padding: 10px;
                        }}
                        .form-content {{
                            border: none;
                            padding: 10px;
                        }}
                        .analyst-note {{
                            border: 1px solid black;
                            padding: 10px;
                            margin-top: 10px;
                            background-color: white;
                        }}
                        .tag {{
                            background-color: lightgray;
                            color: black;
                        }}
                        .form-title, .form-filename, .note-header h2 {{
                            color: black;
                        }}
                    }}
                </style>
            </head>
            <body>
                <h1 class="form-title">{form_title}</h1>
                <p class="form-filename">{filename}</p>
                <div class="form-container">
                    <div class="form-content">
                        {parsed_content}
                    </div>
            """
            if note_content or tags:
                html_content += """
                    <div class="analyst-note">
                        <div class="note-header">
                            <h2 class="analyst-title">Analyst Note</h2>
                """
                if tags:
                    html_content += """
                            <div class="tags-title">
                                <h2>Tags</h2>
                                <div class="tags">
                    """
                    for tag in tags:
                        html_content += f"""
                                    <span class="tag">{tag}</span>
                        """
                    html_content += """
                                </div>
                            </div>
                    """
                html_content += """
                        </div>
                        <div class="note-content">
                """
                if note_content.strip():
                    formatted_content = note_content.replace('\n', '<br>')
                    html_content += f"""
                    <p>{formatted_content}</p>
                    """
                else:
                    html_content += """
                            <p>[No note content]</p>
                """
                html_content += """
                        </div>
                    </div>
                """
            html_content += """
                </div>
            </body>
            </html>
            """
            settings = self.load_settings()
            html_dir = Path(settings.get('html_save_directory', str(default_html_dir())))
            html_dir.mkdir(parents=True, exist_ok=True)
            html_file = html_dir / f"{filename}.html"
            with open(html_file, 'w', encoding='utf-8') as f:
                f.write(html_content)
            self.show_styled_message(f"HTML saved to {html_file}", 15000, "#000000")
            msg_box = QMessageBox(self)
            msg_box.setIcon(QMessageBox.Information)
            msg_box.setWindowTitle("Save Successful")
            msg_box.setText(f"HTML file saved to:\n{html_file}")
            msg_box.setStandardButtons(QMessageBox.Ok)
            msg_box.exec_()
        except Exception as e:
            self.set_status("Couldn't save the HTML file", 'error')
            self._show_error_dialog("Error", f"Failed to save HTML file: {e}")

    # ----- PGP signatures -------------------------------------------------
    # Checking and signing use GnuPG directly (pgp_utils.py, first written by
    # KD9DSS for 3.9.2). Kleopatra is still offered if it's installed.

    def _check_signature(self):
        """Check the selected message's signature and tell the user the result."""
        self.sig_result = None
        if not (self.current_file_path and self.has_sig_k2s and self.gpg_path):
            return
        self.sig_result = PGPUtils.verify_signature(self.current_file_path)
        level = {'valid': 'info', 'bad': 'error', 'no_key': 'warning'}.get(self.sig_result.status, 'warning')
        self.set_status(self.sig_result.summary, level)
        before = self.sig_results.get(self.current_file_path)
        self.sig_results.record(self.current_file_path, self.sig_result)
        for index in range(self.file_treeview.topLevelItemCount()):
            item = self.file_treeview.topLevelItem(index)
            if item.data(0, Qt.UserRole) == self.current_file_path:
                item.setData(0, Qt.UserRole + 2, True)
                self._style_row(item)
                if self.sig_results.get(self.current_file_path) != before:
                    break

    def _update_signature_buttons(self, has_file):
        """View Signature: normal when valid, amber when the sender's key is missing,
        flashing red when the message was changed after signing, off when unsigned.
        Sign: on for unsigned messages when you have a signing key."""
        self.sig_flash_timer.stop()
        c = AppTheme.COLORS
        result = self.sig_result
        signed = has_file and self.has_sig_k2s
        self.verify_sig_button.setStyleSheet(self._button_stylesheet(c['primary']))
        if not signed:
            self.verify_sig_button.setEnabled(False)
            self.verify_sig_button.setToolTip("This message isn't signed" if has_file else "")
        elif result is None:
            # No GnuPG: Kleopatra can still be used (or its path chosen)
            self.verify_sig_button.setEnabled(True)
            self.verify_sig_button.setToolTip(
                "Check the signature in Kleopatra" if self.has_kleopatra else
                "GnuPG not found: install GnuPG (Gpg4win on Windows) or choose Kleopatra")
        else:
            self.verify_sig_button.setEnabled(True)
            self.verify_sig_button.setToolTip(result.summary + "\nClick for details")
            if result.status == 'bad':
                self.sig_flash_on = False
                self._flash_sig_button()
                self.sig_flash_timer.start()
            elif result.status in ('no_key', 'error'):
                self.verify_sig_button.setStyleSheet(self._button_stylesheet(
                    c['filter_on'], AppTheme.readable_text_on(c['filter_on']), c['filter_on_hover']))

        is_mcform = has_file and mcforms.is_mcf(self.current_file_path or '')
        is_damaged = has_file and wrap_files.is_wrap(self.current_file_path)
        can_sign = (has_file and not signed and not is_mcform and not is_damaged
                    and bool(self.gpg_path))
        self.sign_button.setEnabled(can_sign)
        if is_damaged:
            self.sign_button.setToolTip("A message that failed its checksum can't be signed")
        elif is_mcform:
            self.sign_button.setToolTip("MCForms heard on JS8Call can't be signed here")
        elif not self.gpg_path:
            self.sign_button.setToolTip("Signing needs GnuPG (Gpg4win on Windows)")
        elif signed:
            self.sign_button.setToolTip("This message is already signed")
        else:
            self.sign_button.setToolTip("Save a signed copy of this message (your PGP key)")

    def _flash_sig_button(self):
        """Alternate the View Signature button between two reds (tampered message)."""
        self.sig_flash_on = not self.sig_flash_on
        red = AppTheme.COLORS['flash_red'] if self.sig_flash_on else AppTheme.COLORS['danger']
        self.verify_sig_button.setStyleSheet(self._button_stylesheet(red, '#FFFFFF', red))

    def verify_signature(self):
        """View Signature button: show the result, or fall back to Kleopatra."""
        if not self.current_file_path:
            return
        if not Path(self.current_file_path).exists():
            self.set_status("The message file no longer exists", 'error')
            return
        if self.gpg_path:
            self._check_signature()          # the file may have changed since it was selected
            self._update_signature_buttons(True)
            dialog = SignatureViewer(
                self.current_file_path, self, result=self.sig_result,
                open_in_kleopatra=self._open_in_kleopatra if self.has_kleopatra else None)
            dialog.exec_()
            return
        if not self.has_kleopatra or not self.kleopatra_path:
            self.set_status("GnuPG not found: select Kleopatra to check signatures", 'warning')
            self.kleopatra_path = self._choose_kleopatra_path()
            if not self.kleopatra_path:
                return
            self.has_kleopatra = True
        self._open_in_kleopatra()

    def _open_in_kleopatra(self):
        """Open the selected message in Kleopatra without waiting for it to close."""
        if not (self.kleopatra_path and self.current_file_path):
            return
        try:
            subprocess.Popen([self.kleopatra_path, "--verify", self.current_file_path])
            self.set_status(f"Opened {Path(self.current_file_path).name} in Kleopatra")
        except OSError as e:
            self.set_status("Couldn't start Kleopatra", 'error')
            self._show_error_dialog("Kleopatra", f"Couldn't start Kleopatra:\n{e}")

    def sign_current_message(self):
        """Sign button: save a clear-signed copy of the selected message."""
        if not self.current_file_path:
            return
        path = Path(self.current_file_path)
        if PGPUtils.file_has_pgp_signature(path):
            self.set_status("This message is already signed", 'warning')
            return
        self.signing_keys = PGPUtils.get_private_keys()   # pick up keys added since start-up
        if not self.signing_keys:
            self._show_error_dialog(
                "No Signing Key",
                "No PGP key that can sign was found in your GnuPG keyring.\n\n"
                "Create or import your own key first (for example in Kleopatra), then try again.")
            return
        key_id = self.signing_keys[0][0]
        if len(self.signing_keys) > 1:
            dialog = QDialog(self)
            dialog.setWindowTitle("Choose Signing Key")
            layout = QVBoxLayout(dialog)
            layout.addWidget(QLabel("Sign with which key?"))
            combo = QComboBox()
            for fingerprint, user in self.signing_keys:
                combo.addItem(f"{user}  ({fingerprint[-16:]})", fingerprint)
            settings = self.load_settings()
            last = combo.findData(settings.get('last_signing_key'))
            if last >= 0:
                combo.setCurrentIndex(last)
            layout.addWidget(combo)
            row = QHBoxLayout()
            row.addStretch()
            ok = self.create_styled_button("Sign", AppTheme.COLORS['primary'])
            cancel = self.create_styled_button("Cancel", AppTheme.COLORS['primary'])
            ok.clicked.connect(dialog.accept)
            cancel.clicked.connect(dialog.reject)
            row.addWidget(ok)
            row.addWidget(cancel)
            layout.addLayout(row)
            if dialog.exec_() != QDialog.Accepted:
                return
            key_id = combo.currentData()

        settings = self.load_settings()
        start_dir = settings.get('last_sign_directory') or str(path.parent)
        if not os.path.isdir(start_dir):
            start_dir = str(path.parent)
        suggested = os.path.join(start_dir, f"{path.stem}-sig{path.suffix}")
        save_path, _ = QFileDialog.getSaveFileName(self, "Save Signed Copy As", suggested)
        if not save_path:
            return
        save_path = Path(save_path)
        settings = self.load_settings()
        settings['last_sign_directory'] = str(save_path.parent)
        settings['last_signing_key'] = key_id
        self.save_settings(settings)

        self.sign_button.setEnabled(False)
        self.sign_button.setText("Signing...")
        QApplication.processEvents()
        try:
            success, message = PGPUtils.sign_file(path, save_path, key_id)
        finally:
            self.sign_button.setText("Sign")
            self.update_note_button_state()
        if success:
            self.set_status(message, 'new')
            QTimer.singleShot(300, self._quiet_refresh)
        else:
            self.set_status(message, 'error')
            self._show_error_dialog("Signing Failed", message)

    def on_select(self):
        selected_items = self.file_treeview.selectedItems()
        new_path = selected_items[0].data(0, Qt.UserRole) if selected_items else None
        if new_path == self.current_file_path and new_path is not None:
            return
        if self.note_changed and self.current_file_path:
            if not self.check_unsaved_note():
                # Cancelled: stay on the message whose note is being edited
                self._select_path_silently(self.current_file_path)
                return
        if not new_path:
            self._show_no_message()
            return
        self.current_file_path = new_path
        self._mark_opened(new_path)
        self.has_sig_k2s = (not wrap_files.is_wrap(new_path) and    # damaged: can't be verified
                            (self._get_file_signature_status(self.current_file_path)
                             or PGPUtils.file_has_pgp_signature(self.current_file_path)))
        self._check_signature()
        try:
            with open(self.current_file_path, 'r', encoding='latin1', errors='replace') as file:
                content = file.read().replace('\r\n', '\n').replace('\ufffd', '*')
            form_type = self.get_file_info(self.current_file_path)[0]
            if not content.strip():
                raise ValueError("File is empty or contains only whitespace")
            self.text_content.clear()
            with AppTheme.for_message_view():  # the theme's message background/text colors
                html = self.display_content(content, form_type, self.current_file_path)
            self.text_content.insertHtml(html)
            self.text_content.moveCursor(QTextCursor.Start)
        except Exception as e:
            self.set_status(f"Couldn't read {Path(self.current_file_path).name}", 'error')
            self._show_error_dialog("Error", f"Error reading file {self.current_file_path}: {e}")
            self.text_content.clear()
            self.text_content.insertHtml(f"<p style='text-align: center; font-weight: bold; color: {AppTheme.COLORS['error']};'>Unable to decode file: {e}</p>")
        self.load_note()
        self.update_note_button_state()

    def get_file_info(self, file_path):
        try:
            file_date = datetime.datetime.fromtimestamp(Path(file_path).stat().st_mtime).strftime('%Y-%m-%d %H:%M:%S')
            with open(file_path, 'r', encoding='utf-8-sig', errors='replace') as f:
                content = f.read().replace('\r\n', '\n').replace('\ufffd', '*')
            if wrap_files.is_wrap(file_path):
                message = wrap_files.read(file_path)
                return detect_form_type(message.text, message.name), file_date
            form_type = detect_form_type(content, file_path)  # shared with the folder scan
            return form_type, file_date
        except Exception as e:
            self.set_status(f"Couldn't read {Path(file_path).name}", 'error')
            self._show_error_dialog("Error", f"Error reading file {file_path}: {e}")
            return 'Unknown', ''

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_R and event.modifiers() == Qt.ControlModifier:
            self.reload_directory()
        elif event.key() == Qt.Key_S and event.modifiers() == Qt.ControlModifier:
            if self.note_changed:
                self.save_note()

    def _create_context_menu(self, position):
        menu = QMenu()
        copy_action = menu.addAction("Copy Selected Text")
        copy_all_action = menu.addAction("Copy All Text")
        export_action = menu.addAction("Export")
        action = menu.exec_(self.text_content.viewport().mapToGlobal(position))
        if action == copy_action:
            cursor = self.text_content.textCursor()
            if cursor.hasSelection():
                cursor.copy()
        elif action == copy_all_action:
            self.text_content.selectAll()
            self.text_content.copy()
            self.text_content.setTextCursor(QTextCursor())
        elif action == export_action:
            self._export_selected_file()

    def _export_selected_file(self):
        selected_items = self.file_treeview.selectedItems()
        if not selected_items:
            return
        file_path = selected_items[0].data(0, Qt.UserRole)
        save_path, _ = QFileDialog.getSaveFileName(self, "Save File", file_path)
        if save_path:
            try:
                with open(file_path, 'r') as src, open(save_path, 'w') as dst:
                    dst.write(src.read())
            except Exception as e:
                self.set_status("Export failed", 'error')
                self._show_error_dialog("Export Error", str(e))

    def open_filter_dialog(self):
        try:
            dialog = FilterDialog(self.tag_manager, self)
            result = dialog.exec_()
            self._update_tag_checkboxes()  # tags may have been added/renamed in Manage Tags
            if result == QDialog.Accepted:
                before = self._filter_state()
                (selected_forms, selected_date, show_only_highlighted, selected_tags,
                 show_only_sig_k2s, show_only_with_note) = dialog.get_selections()
                self.form_type = selected_forms
                self.date_range = selected_date
                self.show_only_highlighted = show_only_highlighted
                self.selected_tags = selected_tags
                self.show_only_sig_k2s = show_only_sig_k2s
                self.show_only_with_note = show_only_with_note
                if self._filter_state() != before:
                    self._set_new_view(False)
                self._update_filter_button()
                self.reload_directory()
        except Exception as e:
            self.set_status("Couldn't apply the filters", 'error')
            self._show_error_dialog("Error", f"Failed to apply filters: {e}")

    def _filter_state(self):
        """The Filters window's settings, to tell whether Apply changed anything."""
        return (set(self.form_type), self.date_range, self.show_only_highlighted,
                set(self.selected_tags), self.show_only_sig_k2s, self.show_only_with_note)

    def clear_filters(self):
        self._set_new_view(False)
        self.form_type = []
        self.date_range = None
        self.show_only_highlighted = False
        self.selected_tags = []
        self.show_only_sig_k2s = False
        self.show_only_with_note = False
        if self.quick_filters.on:
            self.quick_filters.turn_all_off()     # the tick boxes are kept
            self.save_settings({'quick_filters': self.quick_filters.state()})
        self._update_filter_button()
        self.reload_directory()

    def _update_filter_button(self):
        """Steady (non-flashing) look: amber 'Filters: ON' with a summary tooltip while filtering."""
        parts = []
        if self.form_type and not is_every_form_type(self.form_type):  # all ticked = no filter
            parts.append("Forms: " + ", ".join(self.form_type))
        if self.quick_filters.on:
            parts.append("Quick filters: " + self.quick_filters.summary())
        if self.show_only_sig_k2s:
            parts.append("Signed files only")
        if isinstance(self.date_range, str):
            parts.append(self.date_range)
        elif isinstance(self.date_range, tuple):
            parts.append(f"{self.date_range[0].toString('yyyy-MM-dd')} to {self.date_range[1].toString('yyyy-MM-dd')}")
        if self.show_only_highlighted:
            parts.append("Priority files only")
        if self.show_only_with_note:
            parts.append("Messages with a note only")
        if self.selected_tags:
            parts.append("Tags: " + ", ".join(self.selected_tags))
        active = bool(parts)
        background = AppTheme.COLORS['filter_on'] if active else AppTheme.COLORS['primary']
        hover = AppTheme.COLORS['filter_on_hover'] if active else AppTheme.COLORS['primary_hover']
        text_color = 'black' if active else AppTheme.COLORS['button_fg']  # black on amber, else like the other buttons
        self.filter_button.setStyleSheet(f"""
            QPushButton {{
                background-color: {background};
                color: {text_color};
                font-weight: bold;
                border: 3px solid {AppTheme.COLORS['border']};
                padding: 2px 4px;
                min-width: 60px;
            }}
            QPushButton:hover {{
                background-color: {hover};
                color: {text_color};
            }}
        """)
        self.filter_button.setText("Filters: ON" if active else "Filters")
        self.filter_button.setToolTip("Active filters:\n" + "\n".join(parts) if active
                                      else "Set filters for form type, date range, and tags")
        self.clear_filters_button.setVisible(active)

    def _show_error_dialog(self, title, message):
        msg_box = QMessageBox(self)
        msg_box.setIcon(QMessageBox.Critical)
        msg_box.setWindowTitle(title)
        msg_box.setText(message)
        msg_box.setStandardButtons(QMessageBox.Ok)
        msg_box.exec_()

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--move-data-from':
        # Used by the installers: bring notes, tags and saved HTML pages from the folder
        # the user put this version into (their old version's folder), then stop.
        results = move_user_data(os.path.dirname(os.path.abspath(__file__)), sys.argv[2:])
        for line in results or ["No notes, tags or saved HTML pages needed moving."]:
            print(line)
        sys.exit(0)
    os.environ['QT_QPA_PLATFORMTHEME'] = os.environ.get('QT_QPA_PLATFORMTHEME', 'gtk')
    app = QApplication(sys.argv)
    AppTheme.apply(app, *saved_theme_choice())  # Auto / Light / Dark / one of the user's themes
    ex = FileViewerApp()
    ex.show()
    sys.exit(app.exec_())