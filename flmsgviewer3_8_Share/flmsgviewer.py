import sys
import os
import shlex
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
    QGroupBox, QLineEdit, QListWidget, QGridLayout, QSplitter, QHeaderView
)
from PyQt5.QtCore import Qt, QTimer, QDate, QByteArray
from PyQt5.QtGui import QFontMetrics, QPalette, QColor, QIcon, QBrush, QTextCursor
from app_theme import AppTheme
from note_dialog import NoteDialog
from filter_dialog import FilterDialog
from file_processor import FileProcessor
from parser import Parser
from tag_manager import TagManager
import re
import webbrowser

class OrphanedNotesDialog(QDialog):
    def __init__(self, notes_dir, directories, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Clean Up Orphaned Notes")
        self.notes_dir = Path(notes_dir)
        self.directories = directories
        self.orphaned_notes = []
        self.initUI()

    def initUI(self):
        self.setMinimumSize(500, 400)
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
        layout.addLayout(btn_layout)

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
                if file.is_file() and file.suffix.lower() in {'.b2s', '.213', '.25a', '.309', '.w2s', '.s2s', '.html'}:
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
        self.setWindowTitle("Directory Settings")
        self.settings = settings
        self.no_directories = not settings.get('directories', [])
        self.initUI()

    def initUI(self):
        self.setMinimumSize(500, 400)
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(10, 10, 10, 10)

        # Add/Remove/Clear buttons at the top
        file_btn_layout = QHBoxLayout()
        file_btn_layout.setSpacing(10)
        add_btn = QPushButton("Add")
        add_btn.clicked.connect(self.add_directory)
        remove_btn = QPushButton("Remove")
        remove_btn.clicked.connect(self.remove_directory)
        clear_btn = QPushButton("Clear")
        clear_btn.clicked.connect(self.clear_directories)
        cleanup_btn = QPushButton("Clean Up Notes")
        cleanup_btn.clicked.connect(self.clean_up_notes)
        file_btn_layout.addWidget(add_btn)
        file_btn_layout.addWidget(remove_btn)
        file_btn_layout.addWidget(clear_btn)
        file_btn_layout.addWidget(cleanup_btn)
        layout.addLayout(file_btn_layout)

        # File Directories
        file_group = QGroupBox("File Directories")
        self.file_layout = QVBoxLayout()
        self.file_layout.setContentsMargins(10, 10, 10, 10)
        self.file_list = QListWidget()
        self.file_list.addItems(self.settings.get('directories', []))
        self.welcome_label = QLabel("Please add message directories.")
        self.welcome_label.setStyleSheet("font-weight: bold; font-size: 12pt; color: #CC0000; text-align: center;")
        self.welcome_label.setWordWrap(True)
        if self.no_directories:
            self.file_layout.addWidget(self.welcome_label)
            self.file_list.setVisible(False)
        else:
            self.file_layout.addWidget(self.file_list)
            self.welcome_label.setVisible(False)
        file_group.setLayout(self.file_layout)
        layout.addWidget(file_group)

        # HTML Save Directory
        html_group = QGroupBox("HTML Save Directory")
        html_layout = QHBoxLayout()
        html_layout.setContentsMargins(10, 10, 10, 10)
        self.html_path = QLineEdit(self.settings.get('html_save_directory', os.path.join(os.path.dirname(os.path.abspath(__file__)), "Saved_HTML")))
        self.html_path.setReadOnly(True)
        html_layout.addWidget(self.html_path)
        html_change_btn = QPushButton("Change")
        html_change_btn.clicked.connect(self.change_html_directory)
        html_layout.addWidget(html_change_btn)
        html_group.setLayout(html_layout)
        layout.addWidget(html_group)

        # Help Text
        help_label = QLabel("Notes are moved to MyNotesAnnotations/Orphaned_Notes with unique names (e.g., note_1.txt). Recover by moving them back to MyNotesAnnotations or adding the correct directory.")
        help_label.setWordWrap(True)
        help_label.setStyleSheet("font-size: 10pt; color: #555555;")
        layout.addWidget(help_label)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)
        apply_btn = QPushButton("Apply")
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
                self.file_layout.addWidget(self.file_list)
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
            self.file_layout.addWidget(self.welcome_label)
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
            self.file_layout.addWidget(self.welcome_label)
            self.welcome_label.setVisible(True)
            self.file_layout.update()
        self.update_cancel_button()

    def change_html_directory(self):
        path = QFileDialog.getExistingDirectory(self, "Select HTML Save Directory", self.html_path.text())
        if path:
            self.html_path.setText(path)

    def clean_up_notes(self):
        if not self.file_list.count():
            QMessageBox.warning(self, "No Directories", "No directories selected. Add directories to check for orphaned notes.", QMessageBox.Ok)
            return
        reply = QMessageBox.question(self, "Add Directories", 
                                     "Ensure all directories containing message files (including archives) are added. Add directories now?",
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.add_directory()
        dialog = OrphanedNotesDialog(self.parent().notes_dir, self.get_directories(), self.parent())
        dialog.exec_()
        self.refresh_directories()

    def get_directories(self):
        return [self.file_list.item(i).text() for i in range(self.file_list.count())]

    def get_settings(self):
        return {
            'directories': self.get_directories(),
            'html_save_directory': self.html_path.text()
        }

class FileViewerApp(QMainWindow):
    # Columns of the message list. The file path is stored on column 0 (Qt.UserRole).
    COL_RECEIVED, COL_FROM, COL_SUBJECT, COL_DTG, COL_PREC, COL_FORM, COL_FILE = range(7)
    LIST_HEADERS = ['Received', 'From', 'Subject', 'DTG', 'Prec / Pin', 'Form Type', 'Filename']

    def __init__(self):
        super().__init__()
        self.selected_directories = []
        self.form_type = []
        self.date_range = None
        self.show_only_highlighted = False
        self.show_only_sig_k2s = False
        self.selected_tags = []
        self.current_file_path = None
        self.has_sig_k2s = False
        self.has_kleopatra = False
        script_dir = os.path.dirname(os.path.abspath(__file__))
        self.notes_dir = os.path.join(script_dir, "MyNotesAnnotations")
        os.makedirs(self.notes_dir, exist_ok=True)
        self.tag_manager = TagManager(self.notes_dir)
        self.statrep_fields = {
            'Map Pin', 'Power', 'Pub Water', 'Medical', 'Ovr Air Comms',
            'Travl Cndtns', 'Internet', 'Fuel', 'Food', 'Criminal Act', 'Civil', 'Political'
        }
        self.filter_button = self.create_styled_button('Filters', AppTheme.COLORS['primary'])
        self.default_button_stylesheet = self.filter_button.styleSheet()
        self.filter_timer = QTimer(self)
        self.filter_timer.setInterval(500)
        self.filter_timer.timeout.connect(self.toggle_filter_button_color)
        self.note_button_timer = QTimer(self)
        self.note_button_timer.setInterval(500)
        self.note_button_timer.timeout.connect(self.toggle_note_button_color)
        self.processor = FileProcessor([], [], self.date_range, self.show_only_highlighted, self.selected_tags, self.tag_manager)
        self.processor.file_found.connect(self._update_treeview)
        self.note_changed = False
        self.settings_load_error = None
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
                self.show_styled_message(f"Using default settings due to error: {self.settings_load_error}", 15000, "#CC0000")
                self._show_error_dialog("Error", f"Unable to load settings: {self.settings_load_error}")
            if not self.has_kleopatra:
                self.show_styled_message("Kleopatra not installed, signature verification disabled", 10000, "#800000")

    def show_styled_message(self, text, timeout, color):
        """Display a styled message in the status bar with tooltip."""
        self.statusBar.setStyleSheet(f"""
            QStatusBar {{
                background: #D6E4FF;
                border: 1px solid #CCCCCC;
                font-family: Arial;
                font-size: 12pt;
                font-weight: bold;
                color: {color};
            }}
        """)
        self.statusBar.setToolTip(text)
        self.statusBar.showMessage(text, timeout)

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
        self.setWindowTitle("Flmsg Viewer v3.8.0 by KD9DSS")
        try:
            self.setWindowIcon(QIcon('app_icon.png'))
        except Exception as e:
            print(f"Warning: Failed to load icon: {e}")
        palette = self.palette()
        palette.setColor(QPalette.Background, QColor(220, 220, 220))
        self.setPalette(palette)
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
        self.layout = QVBoxLayout()
        self.central_widget.setLayout(self.layout)
        self._create_control_buttons()
        self._create_directory_display()
        # The message list and the message view share a draggable divider (splitter)
        self.splitter = QSplitter(Qt.Vertical)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.setHandleWidth(10)
        self.splitter.setStyleSheet("""
            QSplitter { border: none; }
            QSplitter::handle { background-color: #9CC79C; margin: 2px 120px; border-radius: 3px; }
            QSplitter::handle:hover { background-color: #33CC33; }
        """)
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

    def _create_control_buttons(self):
        self.control_buttons_frame = QWidget()
        self.layout.addWidget(self.control_buttons_frame)
        self.control_buttons_layout = QVBoxLayout()
        self.control_buttons_frame.setLayout(self.control_buttons_layout)
        button_row = QHBoxLayout()
        button_row.setSpacing(2)
        self.directories_button = self.create_styled_button('Directories', AppTheme.COLORS['primary'])
        self.directories_button.clicked.connect(self.open_directories_dialog)
        self.directories_button.setToolTip("Manage directories for files and HTML saving")
        button_row.addWidget(self.directories_button)
        self.refresh_button = self.create_styled_button('Refresh', AppTheme.COLORS['primary'])
        self.refresh_button.clicked.connect(self.reload_directory)
        self.refresh_button.setToolTip("Refresh the file list")
        button_row.addWidget(self.refresh_button)
        self.filter_button.setStyleSheet(f"""
            QPushButton {{
                background-color: {AppTheme.COLORS['primary']};
                color: black;
                font-weight: bold;
                border: 3px solid {AppTheme.COLORS['border']};
                padding: 2px 4px;
                min-width: 60px;
            }}
            QPushButton:hover {{
                background-color: {AppTheme.COLORS['primary_hover']};
                color: black;
            }}
        """)
        self.filter_button.clicked.connect(self.open_filter_dialog)
        self.filter_button.setToolTip("Set filters for form type, date range, and tags")
        button_row.addWidget(self.filter_button)
        self.control_buttons_layout.addLayout(button_row)

    def create_styled_button(self, text, color):
        button = QPushButton(text)
        button.setStyleSheet(f"""
            QPushButton {{
                background-color: {color};
                color: white;
                font-weight: bold;
                border: 3px solid {AppTheme.COLORS['border']};
                padding: 2px 4px;
                min-width: 60px;
            }}
            QPushButton:hover {{
                background-color: {AppTheme.COLORS['primary_hover']};
            }}
            QPushButton:disabled {{
                background-color: #cccccc;
                color: #666666;
            }}
        """)
        return button

    def _create_directory_display(self):
        self.directory_list_label = QLabel('Selected Directories:')
        self.directory_list_label.setStyleSheet("font-weight: bold; color: black; padding: 2px; background-color: #A0C4C4;")
        self.layout.addWidget(self.directory_list_label)
        self.directory_list = QTextEdit()
        self.directory_list.setStyleSheet(f"background-color: #F8F7F2; color: black; border: 1px solid {AppTheme.COLORS['border']}; padding: 5px;")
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
        self.search_box.setStyleSheet("color: black; background-color: white; padding: 3px;")
        self.search_box.textChanged.connect(self._apply_search_filter)
        search_row.addWidget(self.search_box, 1)
        self.list_count_label = QLabel("")
        self.list_count_label.setStyleSheet("color: black; border: none; padding: 0 4px;")
        search_row.addWidget(self.list_count_label)
        self.left_frame_layout.addLayout(search_row)
        self.file_treeview = QTreeWidget()
        self.file_treeview.setColumnCount(len(self.LIST_HEADERS))
        self.file_treeview.setHeaderLabels(self.LIST_HEADERS)
        self.file_treeview.setRootIsDecorated(False)   # no tree branch lines; it's a flat list
        self.file_treeview.setUniformRowHeights(True)
        self.file_treeview.setAllColumnsShowFocus(True)
        self.file_treeview.setSortingEnabled(True)      # click a column heading to sort
        self.file_treeview.sortByColumn(self.COL_RECEIVED, Qt.DescendingOrder)
        header = self.file_treeview.header()
        header.setSectionsMovable(True)  # columns can be dragged into a new order
        header.setToolTip("Drag a heading to move a column; click to sort; right-click to reset")
        header.setContextMenuPolicy(Qt.CustomContextMenu)
        header.customContextMenuRequested.connect(self._create_header_context_menu)
        self.file_treeview.setStyleSheet(f"""
            background-color: {AppTheme.COLORS['container_bg']};
            color: black;
            border: 1px solid {AppTheme.COLORS['border']};
        """)
        self._set_default_column_widths()
        self.file_treeview.header().setStretchLastSection(True)
        self.left_frame_layout.addWidget(self.file_treeview)
        self.scrollbar = QScrollBar()
        self.file_treeview.setVerticalScrollBar(self.scrollbar)

    def _create_content_display(self):
        self.text_frame = QWidget()
        self.text_frame.setStyleSheet(f"background-color: {AppTheme.COLORS['container_bg']};")
        self.splitter.addWidget(self.text_frame)
        self.text_frame_layout = QVBoxLayout()
        self.text_frame.setLayout(self.text_frame_layout)
        
        # Create main content widget for content_stack
        self.main_content_widget = QWidget()
        self.main_content_layout = QVBoxLayout()
        self.main_content_widget.setLayout(self.main_content_layout)
        
        # Button layout for main view
        self.main_button_layout = QHBoxLayout()
        self.main_note_toggle_button = self.create_styled_button('View or Edit Note', AppTheme.COLORS['primary'])
        self.main_note_toggle_button.clicked.connect(self.toggle_content_display)
        self.main_note_toggle_button.setToolTip("Add, view, or edit notes")
        self.main_note_toggle_button.setEnabled(False)
        self.default_note_button_stylesheet = self.main_note_toggle_button.styleSheet()
        self.main_button_layout.addWidget(self.main_note_toggle_button)
        self.main_delete_button = QPushButton('Delete Note')
        self.main_delete_button.setProperty('style', 'danger')
        self.main_delete_button.setStyleSheet(AppTheme.get_stylesheet())
        self.main_delete_button.clicked.connect(self.delete_note)
        self.main_delete_button.setToolTip("Delete note and tags")
        self.main_delete_button.setVisible(False)
        self.main_button_layout.addWidget(self.main_delete_button)
        self.verify_sig_button = self.create_styled_button('Verify Sig', AppTheme.COLORS['primary'])
        self.verify_sig_button.clicked.connect(self.verify_signature)
        self.verify_sig_button.setToolTip(
            "Verify file signature with Kleopatra" if self.has_kleopatra else
            "Kleopatra required for signature verification"
        )
        self.verify_sig_button.setEnabled(False)
        self.main_button_layout.addWidget(self.verify_sig_button)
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
        self.main_content_layout.addLayout(self.main_button_layout)
        
        # Add text_content to main_content_widget
        self.text_content = QTextEdit()
        self.text_content.setStyleSheet(f"""
            font-size: 12pt;
            font-family: Arial, sans-serif;
            line-height: 1.5;
            background-color: {AppTheme.COLORS['content_bg']};
            color: black;
            padding: 10px;
            border: 1px solid {AppTheme.COLORS['border']};
            border-radius: 5px;
        """)
        self.text_content.setReadOnly(True)
        self.text_content.setAcceptRichText(True)
        self.scrollbar_text = QScrollBar()
        self.text_content.setVerticalScrollBar(self.scrollbar_text)
        self.main_content_layout.addWidget(self.text_content)
        
        # Set up content_stack
        self.content_stack = QStackedWidget()
        self.text_frame_layout.addWidget(self.content_stack)
        self.content_stack.addWidget(self.main_content_widget)
        
        # Create note widget for content_stack
        self.note_widget = QWidget()
        self.note_layout = QVBoxLayout()
        self.note_widget.setLayout(self.note_layout)
        
        # Button layout for note view (at top)
        self.note_button_layout = QHBoxLayout()
        self.note_toggle_button = self.create_styled_button('Add Note', AppTheme.COLORS['primary'])
        self.note_toggle_button.clicked.connect(self.toggle_content_display)
        self.note_toggle_button.setToolTip("Add, view, or edit notes")
        self.note_toggle_button.setEnabled(False)
        self.note_button_layout.addWidget(self.note_toggle_button)
        self.delete_button = QPushButton('Delete Note')
        self.delete_button.setProperty('style', 'danger')
        self.delete_button.setStyleSheet(AppTheme.get_stylesheet())
        self.delete_button.clicked.connect(self.delete_note)
        self.delete_button.setToolTip("Delete note and tags")
        self.delete_button.setVisible(False)
        self.note_button_layout.addWidget(self.delete_button)
        self.note_layout.addLayout(self.note_button_layout)
        
        self.note_layout.addSpacing(10)
        self.tag_checkboxes = {}
        self.tag_layout = QVBoxLayout()
        self._update_tag_checkboxes()
        self.note_layout.addLayout(self.tag_layout)
        self.note_text = QTextEdit()
        self.note_text.setPlaceholderText("Enter note here...")
        self.note_text.setStyleSheet(f"""
            font-size: 12pt;
            font-family: Arial, sans-serif;
            line-height: 1.5;
            background-color: {AppTheme.COLORS['content_bg']};
            color: black;
            padding: 10px;
            border: 1px solid {AppTheme.COLORS['border']};
            border-radius: 5px;
        """)
        self.note_text.textChanged.connect(self.mark_note_changed)
        self.note_layout.addWidget(self.note_text)
        
        self.content_stack.addWidget(self.note_widget)

    def _create_status_bar(self):
        self.statusBar = QStatusBar()
        self.statusBar.setStyleSheet("""
            QStatusBar {
                background: #D6E4FF;
                border: 1px solid #CCCCCC;
                font-family: Arial;
                font-size: 12pt;
                font-weight: bold;
                color: #000000;
            }
        """)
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
        message = self.statusBar.currentMessage()
        if message:
            clipboard.setText(message)
            self.show_styled_message("Status message copied to clipboard", 5000, "#000000")
        else:
            self.show_styled_message("No status message to copy", 5000, "#CC0000")
            
    def _update_treeview(self):
        script_dir = os.path.dirname(os.path.abspath(__file__))
        check_icon = QIcon(os.path.join(script_dir, 'check.png'))
        warning_icon = QIcon(os.path.join(script_dir, 'warning.png'))
        # Sorting is switched off while rows are added, then back on (it re-sorts once)
        self.file_treeview.setSortingEnabled(False)
        self.file_treeview.clear()
        for file_data in self.processor.files:
            filename, form_type, file_date, file_path, prec_label, map_pin_label, has_note, has_signature, summary = file_data
            highlight = False
            if form_type == 'StatRep' and map_pin_label not in ['Green', 'G', '']:
                highlight = True
            if form_type in ['AmRRON Blank', 'B2s Blank', 'SitRep'] and prec_label not in ['Routine', 'R']:
                highlight = True
            if form_type == 'StatRep':
                prec_text = f"Pin: {map_pin_label}"
            elif form_type in ['AmRRON Blank', 'B2s Blank', 'SitRep']:
                prec_text = prec_label
            else:
                prec_text = ''
            item = QTreeWidgetItem(self.file_treeview)
            values = {
                self.COL_RECEIVED: file_date[:16],  # YYYY-MM-DD HH:MM (sorts correctly as text)
                self.COL_FROM: summary.get('from', ''),
                self.COL_SUBJECT: summary.get('subject', ''),
                self.COL_DTG: summary.get('dtg', ''),
                self.COL_PREC: prec_text,
                self.COL_FORM: form_type,
                self.COL_FILE: filename,
            }
            # Red = priority/critical, blue = PGP signed, black = normal. Whole row, every
            # column, so a dark system theme can't draw any of it white-on-white.
            colour = Qt.red if highlight else (Qt.blue if has_signature else Qt.black)
            for col, text in values.items():
                item.setText(col, text)
                item.setForeground(col, QBrush(colour))
            item.setToolTip(self.COL_SUBJECT, summary.get('subject', ''))
            item.setToolTip(self.COL_FILE, file_path)
            item.setData(0, Qt.UserRole, file_path)
            if highlight:
                item.setIcon(0, warning_icon)
            elif has_note:
                item.setIcon(0, check_icon)
        self.file_treeview.setSortingEnabled(True)
        if getattr(self, '_auto_size_columns', True) and self.file_treeview.topLevelItemCount():
            # First run (no saved column widths): fit the short columns to their contents
            self._fit_short_columns()
            self._auto_size_columns = False
        self._apply_search_filter()

    def _set_default_column_widths(self):
        for col, width in ((self.COL_RECEIVED, 140), (self.COL_FROM, 110), (self.COL_SUBJECT, 340),
                           (self.COL_DTG, 135), (self.COL_PREC, 95), (self.COL_FORM, 105)):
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
        for col in range(len(self.LIST_HEADERS)):
            header.moveSection(header.visualIndex(col), col)
        self._set_default_column_widths()
        self._fit_short_columns()
        self.file_treeview.sortByColumn(self.COL_RECEIVED, Qt.DescendingOrder)
        self.show_styled_message("Columns reset", 5000, "#000000")

    def _apply_search_filter(self):
        """Hide list rows that don't contain the search text (any column, any case)."""
        text = self.search_box.text().strip().lower()
        total = self.file_treeview.topLevelItemCount()
        shown = 0
        for index in range(total):
            item = self.file_treeview.topLevelItem(index)
            match = not text or any(text in item.text(col).lower() for col in range(len(self.LIST_HEADERS)))
            item.setHidden(not match)
            shown += match
        self.list_count_label.setText(f"{shown} of {total} messages" if text else f"{total} messages")

    def _update_tag_checkboxes(self):
        while self.tag_layout.count():
            item = self.tag_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        self.tag_checkboxes = {}
        tags = self.tag_manager.get_tags()
        print(f"Updating tag checkboxes with tags: {tags}")
        current_row = 0
        current_layout = QHBoxLayout()
        for i, tag in enumerate(tags):
            if i > 0 and i % 5 == 0:
                self.tag_layout.addLayout(current_layout)
                current_layout = QHBoxLayout()
                current_row += 1
                if current_row >= 3:
                    break
            cb = QCheckBox(tag)
            cb.clicked.connect(self.mark_note_changed)
            self.tag_checkboxes[tag] = cb
            current_layout.addWidget(cb)
        if current_layout.count():
            self.tag_layout.addLayout(current_layout)
        self.tag_layout.addStretch()

    def mark_note_changed(self):
        self.note_changed = True
        self.note_toggle_button.setText('Save and Exit')
        self.main_note_toggle_button.setText('Save and Exit')
        if not self.note_button_timer.isActive():
            self.note_button_timer.start()

    def toggle_content_display(self):
        current_index = self.content_stack.currentIndex()
        if current_index == 1:
            if self.note_toggle_button.text() == 'Save and Exit':
                self.save_note()
                self.content_stack.setCurrentIndex(0)
                self.delete_button.setVisible(False)
                self.view_form_button.setVisible(True)
                self.save_html_button.setVisible(True)
                self.update_note_button_state()
                return
            if self.note_changed and self.current_file_path:
                if not self.check_unsaved_note():
                    return
            self.content_stack.setCurrentIndex(0)
            self.delete_button.setVisible(False)
            self.view_form_button.setVisible(True)
            self.save_html_button.setVisible(True)
            self.update_note_button_state()
        else:
            self.content_stack.setCurrentIndex(1)
            self.delete_button.setVisible(True)
            self.view_form_button.setVisible(False)
            self.save_html_button.setVisible(False)
            note_file = Path(self.notes_dir) / f"{Path(self.current_file_path).stem}_note.txt" if self.current_file_path else None
            self.note_toggle_button.setText('Edit Note or Exit' if note_file and note_file.exists() else 'Add or Exit')
            self.main_note_toggle_button.setText('Edit Note or Exit' if note_file and note_file.exists() else 'Add or Exit')
            self.note_changed = False
            self._update_tag_checkboxes()
            self.load_note()

    def open_directories_dialog(self):
        settings = self.load_settings()
        dialog = DirectoriesDialog(settings, self)
        if dialog.exec_():
            new_settings = dialog.get_settings()
            self.selected_directories = new_settings['directories']
            self.update_directory_list()
            self.save_settings(new_settings)
            self.process_directory_files(self.selected_directories)
        elif not self.selected_directories:
            # Show warning if no directories selected
            self.show_styled_message("No message file directories selected, please add directories to continue", 6000, "#CC0000")
            QTimer.singleShot(100, self.open_directories_dialog)

    def update_directory_list(self):
        self.directory_list.setPlainText('\n'.join(self.selected_directories))

    def load_note(self):
        if not self.current_file_path:
            return "", []
        note_file = Path(self.notes_dir) / f"{Path(self.current_file_path).stem}_note.txt"
        self.note_text.clear()
        for tag, cb in self.tag_checkboxes.items():
            cb.setChecked(False)
        note_content = ""
        tags = []
        if note_file.exists():
            with open(note_file, "r", encoding="utf-8") as f:
                content = f.read()
            tag_section = re.search(r"\[Tags:.*?\]", content)
            if tag_section:
                tags = [t.strip() for t in tag_section.group(0)[6:-1].split(",") if t.strip()]
                content = content.replace(tag_section.group(0), "").rstrip()
            note_content = content
            for tag in tags:
                if tag in self.tag_checkboxes:
                    self.tag_checkboxes[tag].setChecked(True)
        self.note_text.setPlainText(note_content)
        self.note_changed = False
        note_file_exists = note_file.exists()
        self.note_toggle_button.setText('Edit Note or Exit' if note_file_exists else 'Add or Exit')
        self.main_note_toggle_button.setText('Edit Note or Exit' if note_file_exists else 'Add or Exit')
        if note_file_exists:
            self.note_button_timer.start()
        else:
            self.note_button_timer.stop()
            self.note_toggle_button.setStyleSheet(self.default_note_button_stylesheet)
            self.main_note_toggle_button.setStyleSheet(self.default_note_button_stylesheet)
        print(f"Loaded note: content='{note_content}', tags={tags}")
        return note_content, tags

    def save_note(self):
        if not self.current_file_path:
            self._show_error_dialog("Error", "No file selected.")
            return
        note_content = self.note_text.toPlainText().strip()
        selected_tags = [tag for tag, cb in self.tag_checkboxes.items() if cb.isChecked()]
        print(f"Saving note: content='{note_content}', selected_tags={selected_tags}")
        note_dir = Path(self.notes_dir)
        note_dir.mkdir(parents=True, exist_ok=True)
        note_file = note_dir / f"{Path(self.current_file_path).stem}_note.txt"
        if not note_content and not selected_tags:
            self._show_error_dialog("Info", "No content or tags to save.")
            self.note_changed = False
            return
        with open(note_file, "w", encoding="utf-8") as f:
            f.write(note_content)
            if selected_tags:
                f.write(f"\n[Tags: {', '.join(selected_tags)}]")
        try:
            self.tag_manager.save_tags(selected_tags)
        except Exception as e:
            self.show_styled_message(f"Failed to save tags: {e}", 15000, "#CC0000")
            self._show_error_dialog("Warning", f"Note saved, but tags not updated: {e}")
            self.note_changed = False
            return
        self.show_styled_message("Note saved", 8000, "#000000")
        self.note_changed = False
        self._update_tag_checkboxes()
        self.reload_directory(first_content_view=True)

    def delete_note(self):
        if not self.current_file_path:
            self._show_error_dialog("Error", "No file selected.")
            return
        note_file = Path(self.notes_dir) / f"{Path(self.current_file_path).stem}_note.txt"
        if note_file.exists():
            msg_box = QMessageBox(self)
            msg_box.setIcon(QMessageBox.Question)
            msg_box.setWindowTitle("Confirm Delete")
            msg_box.setText("Are you sure you want to delete the note?")
            msg_box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
            if msg_box.exec_() == QMessageBox.Yes:
                os.remove(note_file)
                self.note_text.clear()
                for tag, cb in self.tag_checkboxes.items():
                    cb.setChecked(False)
                self.show_styled_message("Note deleted", 8000, "#000000")
                self.note_changed = False
                self._update_tag_checkboxes()
                self.content_stack.setCurrentIndex(0)
                self.delete_button.setVisible(False)
                self.view_form_button.setVisible(True)
                self.save_html_button.setVisible(True)
                self.update_note_button_state()
                self.reload_directory(first_content_view=True)
        else:
            self._show_error_dialog("Info", "No note to delete")
            self.note_toggle_button.setText('Add or Exit')
            self.main_note_toggle_button.setText('Add or Exit')
            self.note_button_timer.stop()
            self.note_toggle_button.setStyleSheet(self.default_note_button_stylesheet)
            self.main_note_toggle_button.setStyleSheet(self.default_note_button_stylesheet)
            self.content_stack.setCurrentIndex(0)
            self.delete_button.setVisible(False)
            self.view_form_button.setVisible(True)
            self.save_html_button.setVisible(True)
            self.update_note_button_state()

    def check_unsaved_note(self):
        if self.note_changed:
            msg_box = QMessageBox(self)
            msg_box.setIcon(QMessageBox.Question)
            msg_box.setWindowTitle("Unsaved Changes")
            msg_box.setText("You have unsaved changes to the note. What would you like to do?")
            save_button = msg_box.addButton("Save", QMessageBox.AcceptRole)
            delete_button = msg_box.addButton("Delete", QMessageBox.DestructiveRole)
            cancel_button = msg_box.addButton("Cancel", QMessageBox.RejectRole)
            msg_box.exec_()
            if msg_box.clickedButton() == save_button:
                self.save_note()
                return not self.note_changed
            elif msg_box.clickedButton() == delete_button:
                self.note_text.clear()
                for tag, cb in self.tag_checkboxes.items():
                    cb.setChecked(False)
                self.note_changed = False
                self.content_stack.setCurrentIndex(0)
                self.delete_button.setVisible(False)
                self.view_form_button.setVisible(True)
                self.save_html_button.setVisible(True)
                self.update_note_button_state()
                return True
            else:
                return False
        return True

    def closeEvent(self, event):
        if not self.check_unsaved_note():
            event.ignore()
        else:
            self._save_window_layout()
            event.accept()

    def _save_window_layout(self):
        """Remember window size/position, divider position and list column widths/sort."""
        to_text = lambda data: bytes(data.toBase64()).decode('ascii')
        self.save_settings({
            'window_geometry': to_text(self.saveGeometry()),
            'splitter_state': to_text(self.splitter.saveState()),
            'list_header_state': to_text(self.file_treeview.header().saveState()),
        })

    def _restore_window_layout(self, settings):
        from_text = lambda text: QByteArray.fromBase64(text.encode('ascii'))
        try:
            if settings.get('window_geometry'):
                self.restoreGeometry(from_text(settings['window_geometry']))
            if settings.get('splitter_state'):
                self.splitter.restoreState(from_text(settings['splitter_state']))
            if settings.get('list_header_state'):
                self.file_treeview.header().restoreState(from_text(settings['list_header_state']))
                self._auto_size_columns = False  # keep the user's own column widths
        except Exception as e:
            print(f"Could not restore window layout: {e}")

    def set_treeview_height(self, num_rows):
        font_metrics = QFontMetrics(self.file_treeview.font())
        row_height = font_metrics.height() + 2
        total_height = num_rows * row_height + 20
        self.file_treeview.setFixedHeight(total_height)

    def load_initial_settings(self):
        settings = self.load_settings()
        self.selected_directories = settings.get('directories', [])
        self._restore_window_layout(settings)
        os.makedirs(self.notes_dir, exist_ok=True)
        self.tag_manager = TagManager(self.notes_dir)
        self.update_directory_list()
        self.process_directory_files(self.selected_directories)

    def load_settings(self):
        config_dir = Path.home() / (".config/flmsgviewer" if os.name != 'nt' else "AppData/Roaming/FlmsgViewer")
        config_dir.mkdir(parents=True, exist_ok=True)
        settings_file = config_dir / "settings.json"
        default_html_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Saved_HTML")
        
        try:
            with open(settings_file, 'r', encoding='utf-8') as file:
                settings = json.load(file)
            os.makedirs(settings.get('html_save_directory', default_html_dir), exist_ok=True)
            return settings
        except (FileNotFoundError, PermissionError, json.JSONDecodeError) as e:
            print(f"No message file directories found, using default configuration")
            self.settings_load_error = str(e)
            return {
                'directories': [],
                'html_save_directory': default_html_dir
            }

    def save_settings(self, settings):
        # Merge into what's already saved, so saving one setting (e.g. the directory list)
        # doesn't wipe the others (Kleopatra path, window layout).
        merged = self.load_settings()
        merged.update(settings)
        settings = merged
        config_dir = Path.home() / (".config/flmsgviewer" if os.name != 'nt' else "AppData/Roaming/FlmsgViewer")
        try:
            config_dir.mkdir(parents=True, exist_ok=True)
            settings_file = config_dir / "settings.json"
            with open(settings_file, 'w', encoding='utf-8') as file:
                json.dump(settings, file, indent=4)
        except (PermissionError, OSError) as e:
            print(f"Failed to save settings to {settings_file}: {e}")
            self.show_styled_message(f"Cannot save settings due to permissions issue: {e}", 15000, "#CC0000")
            self._show_error_dialog("Error", f"Cannot save settings due to permissions issue: {e}")

    def reload_directory(self, first_content_view=False):
        if not self.check_unsaved_note():
            return
        selected_file_path = self.current_file_path
        was_in_notes = self.content_stack.currentIndex() == 1 and not first_content_view
        if self.selected_directories:
            self.file_treeview.clear()
            self.process_directory_files(self.selected_directories, self.form_type, self.show_only_highlighted)
            QTimer.singleShot(200, lambda: self._reselect_file(selected_file_path, was_in_notes))
        else:
            self.file_treeview.clear()
            self.current_file_path = None
            self.has_sig_k2s = False
            self.text_content.clear()
            self.note_text.clear()
            self.main_note_toggle_button.setText('View or Edit Note')
            self.note_toggle_button.setText('Add Note')
            self.note_button_timer.stop()
            self.main_note_toggle_button.setStyleSheet(self.default_note_button_stylesheet)
            self.note_toggle_button.setStyleSheet(self.default_note_button_stylesheet)
        self.show_styled_message("Directory reloaded successfully", 8000, "#000000")

    def _reselect_file(self, file_path, was_in_notes):
        if file_path:
            for index in range(self.file_treeview.topLevelItemCount()):
                item = self.file_treeview.topLevelItem(index)
                if item and item.data(0, Qt.UserRole) == file_path:
                    self.file_treeview.setCurrentItem(item)
                    if was_in_notes:
                        self.content_stack.setCurrentIndex(1)
                        self.delete_button.setVisible(True)
                        self.view_form_button.setVisible(False)
                        self.save_html_button.setVisible(False)
                        self.load_note()
                    else:
                        self.content_stack.setCurrentIndex(0)
                        self.delete_button.setVisible(False)
                        self.view_form_button.setVisible(True)
                        self.save_html_button.setVisible(True)
                        self.update_note_button_state()
                    return
            QTimer.singleShot(200, lambda: self._reselect_file(file_path, was_in_notes))

    def update_note_button_state(self):
        if not self.current_file_path:
            self.main_note_toggle_button.setText('View or Edit Note')
            self.note_toggle_button.setText('Add Note')
            self.note_button_timer.stop()
            self.main_note_toggle_button.setStyleSheet(self.default_note_button_stylesheet)
            self.note_toggle_button.setStyleSheet(self.default_note_button_stylesheet)
            self.main_note_toggle_button.setEnabled(False)
            self.note_toggle_button.setEnabled(False)
            self.verify_sig_button.setEnabled(False)
            self.view_form_button.setEnabled(False)
            self.save_html_button.setEnabled(False)
            return
        note_file = Path(self.notes_dir) / f"{Path(self.current_file_path).stem}_note.txt"
        if note_file.exists():
            self.main_note_toggle_button.setText('View or Edit Note')
            self.note_toggle_button.setText('View or Edit Note')
            self.note_button_timer.start()
        else:
            self.main_note_toggle_button.setText('View or Edit Note')
            self.note_toggle_button.setText('Add Note')
            self.note_button_timer.stop()
            self.main_note_toggle_button.setStyleSheet(self.default_note_button_stylesheet)
            self.note_toggle_button.setStyleSheet(self.default_note_button_stylesheet)
        self.main_note_toggle_button.setEnabled(True)
        self.note_toggle_button.setEnabled(True)
        self.verify_sig_button.setEnabled(self.has_sig_k2s and self.has_kleopatra)
        self.verify_sig_button.setToolTip(
            "Verify file signature with Kleopatra" if self.has_kleopatra else
            "Kleopatra required for signature verification"
        )
        if self.has_sig_k2s and not self.has_kleopatra:
            self.show_styled_message("Kleopatra not found. Select Kleopatra path to verify signatures.", 10000, "#CC0000")
        self.view_form_button.setEnabled(True)
        self.save_html_button.setEnabled(True)

    def process_directory_files(self, directories, form_type=None, show_only_highlighted=False):
        if hasattr(self, 'processor') and self.processor.isRunning():
            self.processor.terminate()
        self.processor = FileProcessor(
            directories, 
            form_type or self.form_type, 
            self.date_range, 
            show_only_highlighted or self.show_only_highlighted,
            self.selected_tags, 
            self.tag_manager,
            show_only_sig_k2s=self.show_only_sig_k2s
        )
        self.processor.file_found.connect(self._update_treeview)
        self.processor.start()

    def toggle_note_button_color(self):
        current_style = self.note_toggle_button.styleSheet()
        main_current_style = self.main_note_toggle_button.styleSheet()
        if "background-color: rgb(255, 0, 0)" in current_style or "background-color: #FF0000" in current_style:
            self.note_toggle_button.setStyleSheet(self.default_note_button_stylesheet)
            self.main_note_toggle_button.setStyleSheet(self.default_note_button_stylesheet)
        else:
            flash_style = f"""
                background-color: {AppTheme.COLORS['flash_red']};
                color: white;
                font-weight: bold;
                border: 3px solid {AppTheme.COLORS['border']};
                padding: 2px 8px;
                min-width: 60px;
            """
            self.note_toggle_button.setStyleSheet(flash_style)
            self.main_note_toggle_button.setStyleSheet(flash_style)

    def toggle_filter_button_color(self):
        current_style = self.filter_button.styleSheet()
        if "background-color: rgb(255, 0, 0)" in current_style or "background-color: #FF0000" in current_style:
            self.filter_button.setStyleSheet(f"""
                QPushButton {{
                    background-color: {AppTheme.COLORS['primary']};
                    color: black;
                    font-weight: bold;
                    border: 3px solid {AppTheme.COLORS['border']};
                    padding: 2px 4px;
                    min-width: 60px;
                }}
                QPushButton:hover {{
                    background-color: {AppTheme.COLORS['primary_hover']};
                    color: black;
                }}
            """)
        else:
            self.filter_button.setStyleSheet(f"""
                background-color: {AppTheme.COLORS['flash_red']};
                color: black;
                font-weight: bold;
                border: 3px solid {AppTheme.COLORS['border']};
                padding: 2px 4px;
                min-width: 60px;
            """)

    def display_content(self, content, form_type, file_path=""):
        if form_type in ['AmRRON Blank', 'B2s Blank']:
            if file_path.endswith('.b2s'):
                parsed_content = Parser.parse_b2s_form_content(content)
            else:
                parsed_content = Parser.parse_blank_form_content(content)
        elif form_type == 'SitRep':
            parsed_content = Parser.parse_sitrep_content(content)
        elif form_type == 'StatRep':
            parsed_content = Parser.parse_statrep_content(content, self.statrep_fields)
        else:
            form_type, _ = self.get_file_info(file_path)
            parsed_content = self.parse_unknown_content(content, form_type)
        return parsed_content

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
                .field-row { border-bottom: 1px solid #E0E0E0; margin: 0; }
                .field-cell { padding: 2px; vertical-align: top; }
                .label { font-weight: bold; color: %s; min-width: 80px; }
                .value { color: %s; margin-left: 5px; }
                .long-text { white-space: pre-wrap; word-wrap: break-word; padding: 2px 0; margin-top: 4px; }
            </style>
            <table class="field-table">
            """ % (AppTheme.COLORS['text'], AppTheme.COLORS['text'])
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
        selected_items = self.file_treeview.selectedItems()
        if selected_items:
            selected_item = selected_items[0]
            file_path = selected_item.data(0, Qt.UserRole)
            if not Path(file_path).exists():
                self.show_styled_message(f"File {file_path} does not exist", 10000, "#CC0000")
                return
            try:
                with open(file_path, 'r', encoding='latin1', errors='replace') as file:
                    content = file.read().replace('\r\n', '\n').replace('\ufffd', '*')
                form_type = self.get_file_info(file_path)[0]
                if not content.strip():
                    raise ValueError("File is empty or contains only whitespace")
                parsed_content = self.display_content(content, form_type, file_path)
                note_content, tags = self.load_note() if self.current_file_path else ("", [])
                form_titles = {
                    'SitRep': 'AmRRON Situation Report Form',
                    'StatRep': 'AmRRON Status Report Form',
                    'AmRRON Blank': 'AmRRON Blank Form',
                    'B2s Blank': 'FLMsg B2s Blank Form',
                    'ICS 213 Form': 'ICS 213 Form',
                    'K2s Form': 'K2s Form',
                    'ICS 25a Form': 'ICS 25a Form',
                    'ICS 309 Form': 'ICS 309 Form',
                    'W2s Form': 'W2s Form',
                    'S2s Form': 'S2s Form',
                    'HTML Form': 'HTML Form',
                    'Unknown': 'Unknown Form'
                }
                form_title = form_titles.get(form_type, 'Unknown Form')
                filename = Path(file_path).name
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
                        html_content += f"""
                                <p>{note_content.replace('\n', '<br>')}</p>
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
                temp_file = os.path.join(os.path.dirname(__file__), "temp_form.html")
                with open(temp_file, 'w', encoding='utf-8') as f:
                    f.write(html_content)
                temp_path = Path(temp_file).absolute()
                file_url = temp_path.as_uri()
                webbrowser.open(file_url)
            except Exception as e:
                self.show_styled_message(f"Error generating form view: {e}", 10000, "#CC0000")
                return

    def _save_as_html(self):
        selected_items = self.file_treeview.selectedItems()
        if not selected_items:
            self._show_error_dialog("Error", "No file selected.")
            return
        selected_item = selected_items[0]
        file_path = selected_item.data(0, Qt.UserRole)
        if not Path(file_path).exists():
            self.show_styled_message(f"File {file_path} does not exist", 10000, "#CC0000")
            self._show_error_dialog("Error", f"File {file_path} does not exist")
            return
        try:
            with open(file_path, 'r', encoding='latin1', errors='replace') as file:
                content = file.read().replace('\r\n', '\n').replace('\ufffd', '*')
            form_type = self.get_file_info(file_path)[0]
            if not content.strip():
                raise ValueError("File is empty or contains only whitespace")
            parsed_content = self.display_content(content, form_type, file_path)
            note_content, tags = self.load_note() if self.current_file_path else ("", [])
            form_titles = {
                'SitRep': 'AmRRON Situation Report Form',
                'StatRep': 'AmRRON Status Report Form',
                'AmRRON Blank': 'AmRRON Blank Form',
                'B2s Blank': 'FLMsg B2s Blank Form',
                'ICS 213 Form': 'ICS 213 Form',
                'K2s Form': 'K2s Form',
                'ICS 25a Form': 'ICS 25a Form',
                'ICS 309 Form': 'ICS 309 Form',
                'W2s Form': 'W2s Form',
                'S2s Form': 'S2s Form',
                'HTML Form': 'HTML Form',
                'Unknown': 'Unknown Form'
            }
            form_title = form_titles.get(form_type, 'Unknown Form')
            filename = Path(file_path).name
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
                    html_content += f"""
                            <p>{note_content.replace('\n', '<br>')}</p>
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
            html_dir = Path(settings.get('html_save_directory', os.path.join(os.path.dirname(__file__), "Saved_HTML")))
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
            self.show_styled_message(f"Error saving HTML: {e}", 10000, "#CC0000")
            self._show_error_dialog("Error", f"Failed to save HTML file: {e}")

    def verify_signature(self):
        if not self.has_kleopatra or not self.kleopatra_path:
            self.show_styled_message("Kleopatra not found. Please select the Kleopatra executable path.", 10000, "#CC0000")
            self.kleopatra_path = self._choose_kleopatra_path()
            if not self.kleopatra_path:
                self.show_styled_message("Kleopatra path not set", 10000, "#CC0000")
                return
            self.has_kleopatra = True
        if not self.current_file_path or not self.has_sig_k2s:
            self.show_styled_message("Signature verification failed: No verifiable signature found.", 10000, "#CC0000")
            return
        if not Path(self.current_file_path).exists():
            print(f"File not found: {self.current_file_path}")
            self.show_styled_message("Signature verification failed: File not found. Please ensure the file exists.", 10000, "#CC0000")
            return
        quoted_file_path = shlex.quote(self.current_file_path)
        command = [self.kleopatra_path, "--verify", quoted_file_path]
        print(f"Attempting to verify: {self.current_file_path}")
        print(f"Executing command: {' '.join(command)}")
        try:
            result = subprocess.run(command, check=True, capture_output=True, text=True)
            print(f"Kleopatra output: {result.stdout}")
            self.show_styled_message(f"Opened {Path(self.current_file_path).name} in Kleopatra for verification", 8000, "#000000")
        except subprocess.CalledProcessError as e:
            print(f"Kleopatra failed: {e}\nError output: {e.stderr}")
            self.show_styled_message("Signature verification failed: File not accessible. Check the file path and permissions.", 10000, "#CC0000")
        except FileNotFoundError as e:
            print(f"FileNotFoundError: {e}")
            self.show_styled_message("Kleopatra executable not found. Please check the path.", 10000, "#CC0000")

          
            
            

    def on_select(self):
        if self.content_stack.currentIndex() == 1:
            if self.note_changed:
                if not self.check_unsaved_note():
                    self.file_treeview.clearSelection()
                    return
            else:
                self.file_treeview.clearSelection()
                return
        if self.note_changed and self.current_file_path:
            if not self.check_unsaved_note():
                self.file_treeview.clearSelection()
                return
        selected_items = self.file_treeview.selectedItems()
        self.note_button_timer.stop()
        self.main_note_toggle_button.setStyleSheet(self.default_note_button_stylesheet)
        self.note_toggle_button.setStyleSheet(self.default_note_button_stylesheet)
        self.content_stack.setCurrentIndex(0)
        self.delete_button.setVisible(False)
        self.view_form_button.setVisible(True)
        self.save_html_button.setVisible(True)
        if selected_items:
            selected_item = selected_items[0]
            self.current_file_path = selected_item.data(0, Qt.UserRole)
            self.has_sig_k2s = self._get_file_signature_status(self.current_file_path)
            print(f"Selected file: {self.current_file_path}, has_sig_k2s: {self.has_sig_k2s}, has_kleopatra: {self.has_kleopatra}")
            try:
                with open(self.current_file_path, 'r', encoding='latin1', errors='replace') as file:
                    content = file.read().replace('\r\n', '\n').replace('\ufffd', '*')
                form_type = self.get_file_info(self.current_file_path)[0]
                if not content.strip():
                    raise ValueError("File is empty or contains only whitespace")
                self.text_content.clear()
                self.text_content.insertHtml(self.display_content(content, form_type, self.current_file_path))
                self.update_note_button_state()
            except Exception as e:
                self.show_styled_message(f"Error reading file {self.current_file_path}: {e}", 15000, "#CC0000")
                self._show_error_dialog("Error", f"Error reading file {self.current_file_path}: {e}")
                self.text_content.clear()
                self.text_content.insertHtml(f"<p style='text-align: center; font-weight: bold; color: red;'>Unable to decode file: {e}</p>")
        else:
            self.current_file_path = None
            self.has_sig_k2s = False
            self.view_form_button.setEnabled(False)
            self.main_note_toggle_button.setEnabled(False)
            self.note_toggle_button.setEnabled(False)
            self.verify_sig_button.setEnabled(False)
            self.save_html_button.setEnabled(False)
            self.text_content.clear()
            self.note_text.clear()
            for tag, cb in self.tag_checkboxes.items():
                cb.setChecked(False)
            self.note_changed = False
            self.main_note_toggle_button.setText('View or Edit Note')
            self.note_toggle_button.setText('Add Note')
            self.note_button_timer.stop()
            self.main_note_toggle_button.setStyleSheet(self.default_note_button_stylesheet)
            self.note_toggle_button.setStyleSheet(self.default_note_button_stylesheet)

    def get_file_info(self, file_path):
        try:
            file_date = datetime.datetime.fromtimestamp(Path(file_path).stat().st_mtime).strftime('%Y-%m-%d %H:%M:%S')
            with open(file_path, 'r', encoding='utf-8-sig', errors='replace') as f:
                content = f.read().replace('\r\n', '\n').replace('\ufffd', '*')
            form_type = 'Unknown'
            if "blank_Form_V5.00" in content:
                form_type = "AmRRON Blank"
            elif "sitrep_V5.00" in content:
                form_type = "SitRep"
            elif "statrep_V5.1" in content:
                form_type = "StatRep"
            elif Path(file_path).suffix.lower() == '.b2s':
                form_type = "B2s Blank"
            else:
                extension_map = {
                    '.213': 'ICS 213 Form',
                    '.25a': 'ICS 25a Form',
                    '.309': 'ICS 309 Form',
                    '.w2s': 'W2s Form',
                    '.s2s': 'S2s Form',
                    '.html': 'HTML Form'
                }
                suffix = Path(file_path).suffix.lower()
                form_type = extension_map.get(suffix, 'Unknown')
            return form_type, file_date
        except Exception as e:
            self.show_styled_message(f"Error reading file {file_path}: {e}", 15000, "#CC0000")
            self._show_error_dialog("Error", f"Error reading file {file_path}: {e}")
            return 'Unknown', ''

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_R and event.modifiers() == Qt.ControlModifier:
            self.reload_directory()
        elif event.key() == Qt.Key_D and event.modifiers() == Qt.ControlModifier:
            pass  # Removed directory list toggle functionality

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
                self.show_styled_message(f"Export error: {e}", 15000, "#CC0000")
                self._show_error_dialog("Export Error", str(e))

    def open_filter_dialog(self):
        try:
            dialog = FilterDialog(self.tag_manager, self)
            result = dialog.exec_()
            if result == QDialog.Accepted:
                selected_forms, selected_date, show_only_highlighted, selected_tags, show_only_sig_k2s = dialog.get_selections()
                self.form_type = selected_forms
                self.date_range = selected_date
                self.show_only_highlighted = show_only_highlighted
                self.selected_tags = selected_tags
                self.show_only_sig_k2s = show_only_sig_k2s
                filter_active = bool(selected_forms or selected_date or show_only_highlighted or selected_tags or show_only_sig_k2s)
                self.filter_timer.stop()
                self.filter_button.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {AppTheme.COLORS['primary']};
                        color: black;
                        font-weight: bold;
                        border: 3px solid {AppTheme.COLORS['border']};
                        padding: 2px 4px;
                        min-width: 60px;
                    }}
                    QPushButton:hover {{
                        background-color: {AppTheme.COLORS['primary_hover']};
                        color: black;
                    }}
                """)
                if filter_active:
                    self.filter_button.setText("Filter On")
                    self.filter_timer.start()
                else:
                    self.filter_button.setText("Filters")
                self.reload_directory()
        except Exception as e:
            self.show_styled_message(f"Failed to apply filters: {e}", 15000, "#CC0000")
            self._show_error_dialog("Error", f"Failed to apply filters: {e}")

    def _show_error_dialog(self, title, message):
        msg_box = QMessageBox(self)
        msg_box.setIcon(QMessageBox.Critical)
        msg_box.setWindowTitle(title)
        msg_box.setText(message)
        msg_box.setStandardButtons(QMessageBox.Ok)
        msg_box.exec_()

if __name__ == '__main__':
    os.environ['QT_QPA_PLATFORMTHEME'] = os.environ.get('QT_QPA_PLATFORMTHEME', 'gtk')
    app = QApplication(sys.argv)
    start_time = time.time()
    ex = FileViewerApp()
    end_time = time.time()
    ex.show_styled_message(f"Application initialization took {end_time - start_time:.2f} seconds", 6000, "#0000CC")
    ex.show()
    sys.exit(app.exec_())