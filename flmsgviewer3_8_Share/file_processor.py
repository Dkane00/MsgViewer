import os
import re
from PyQt5.QtCore import QThread, pyqtSignal, QDate
from pathlib import Path
import datetime
from form_types import detect_form_type, precedence_label, FORMS_WITH_PRECEDENCE

class FileProcessor(QThread):
    file_found = pyqtSignal()

    def __init__(self, directories, form_type, date_range, show_only_highlighted, selected_tags, tag_manager, show_only_sig_k2s=False):
        super().__init__()
        self.directories = directories
        self.form_type = form_type
        self.date_range = date_range
        self.show_only_highlighted = show_only_highlighted
        self.selected_tags = selected_tags
        self.tag_manager = tag_manager
        self.show_only_sig_k2s = show_only_sig_k2s
        self.files = []

    def _has_note(self, file_path):
        note_path = Path(self.tag_manager.notes_dir) / f"{Path(file_path).stem}_note.txt"
        return note_path.exists()

    def _has_signature_block(self, content):
        """Check if content contains a PGP signature block."""
        return bool(re.search(r'-----BEGIN PGP SIGNATURE-----', content, re.IGNORECASE))

    def run(self):
        self.files = []
        now = datetime.datetime.now()
        start, end = self._calculate_date_range(now)
        supported_exts = ('.k2s', '.b2s', '.213', '.25a', '.309', '.w2s', '.s2s', '.html')
        for directory in self.directories:
            dir_path = Path(directory)
            if not dir_path.exists():
                print(f"Error: Directory does not exist: {directory}")
                continue
            for file_path in dir_path.rglob('*'):
                if file_path.suffix.lower() not in supported_exts:
                    continue
                try:
                    file_mtime = file_path.stat().st_mtime
                    file_date = datetime.datetime.fromtimestamp(file_mtime)
                    if (start and file_date < start) or (end and file_date > end):
                        continue
                    if file_path.suffix.lower() == '.b2s':
                        form_type = "B2s Blank"
                        content = ''
                        has_signature = False
                    else:
                        content = self._quick_check_form_type(file_path)
                        if not content:
                            continue
                        form_type = self._determine_form_type(content, file_path)
                        has_signature = self._has_signature_block(content)
                    if self.show_only_sig_k2s and not has_signature:
                        continue
                    if not self.form_type or form_type in self.form_type:
                        prec_label = self._extract_prec_label(content)
                        map_pin_label = self._extract_map_pin_label(content)
                        is_critical = self._is_critical_message(form_type, prec_label, map_pin_label)
                        if self.show_only_highlighted and not is_critical:
                            print(f"Skipped non-critical file: {file_path.name}, form_type={form_type}, prec_label={prec_label}, map_pin_label={map_pin_label}")
                            continue
                        if self.selected_tags:
                            tag_files = set()
                            for tag in self.selected_tags:
                                tag_files.update(self.tag_manager.get_files_with_tag(tag))
                            if Path(file_path).stem not in tag_files:
                                continue
                        file_date_str = file_date.strftime('%Y-%m-%d %H:%M:%S')
                        has_note = self._has_note(file_path)
                        self.files.append([
                            file_path.name,
                            form_type,
                            file_date_str,
                            Path(file_path).resolve().as_posix(),  # Normalize to absolute POSIX path
                            prec_label,
                            map_pin_label,
                            has_note,
                            has_signature
                        ])
                except Exception as e:
                    print(f"Error processing {file_path}: {e}")
                    continue
        self.files.sort(key=lambda x: Path(x[3]).stat().st_mtime, reverse=True)
        print(f"Processed {len(self.files)} files, show_only_highlighted={self.show_only_highlighted}, show_only_sig_k2s={self.show_only_sig_k2s}")
        self.file_found.emit()

    def _calculate_date_range(self, now):
        """(start, end) datetimes for the date filter; None means no limit on that side.
        A custom range covers both days in full, e.g. Jul 1 00:00 to Jul 31 23:59:59."""
        if not self.date_range:
            return None, None
        if isinstance(self.date_range, tuple) and len(self.date_range) == 2:
            from_date, to_date = self.date_range
            start = datetime.datetime(from_date.year(), from_date.month(), from_date.day(), 0, 0, 0)
            end = datetime.datetime(to_date.year(), to_date.month(), to_date.day(), 23, 59, 59)
            return start, end
        return self._calculate_cutoff(now), None

    def _calculate_cutoff(self, now):
        """Start time for the 'Last 24 Hours' / 'Last N Days' choices."""
        if not self.date_range:
            return None
        if isinstance(self.date_range, str):
            time_deltas = {
                "Last 24 Hours": 24,
                "Last 3 Days": 3 * 24,
                "Last 7 Days": 7 * 24,
                "Last 30 Days": 30 * 24
            }
            delta_hours = time_deltas.get(self.date_range, 0)
            return now - datetime.timedelta(hours=delta_hours)
        elif isinstance(self.date_range, tuple) and len(self.date_range) == 2:
            from_date, to_date = self.date_range
            from_dt = datetime.datetime(from_date.year(), from_date.month(), from_date.day(), 0, 0)
            to_dt = datetime.datetime(to_date.year(), to_date.month(), to_date.day(), 23, 59, 59)
            return from_dt if from_dt <= now and from_dt <= to_dt else None
        return None

    def _quick_check_form_type(self, file_path):
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                return f.read()
        except Exception:
            return None

    def _determine_form_type(self, content, file_path):
        return detect_form_type(content, file_path)  # shared with the message display

    def _extract_prec_label(self, content):
        return precedence_label(content)

    def _extract_map_pin_label(self, content):
        map_pin_match = re.search(r'L06\s*,?\s*([GYRU])', content, re.IGNORECASE)
        map_pin_code = map_pin_match.group(1) if map_pin_match else 'G'
        return {
            'G': 'Green',
            'Y': 'Yellow',
            'R': 'Red',
            'U': 'Unknown'
        }.get(map_pin_code.upper(), 'Unknown')

    def _is_critical_message(self, form_type, prec_label, map_pin_label):
        is_critical = False
        if form_type == 'StatRep' and map_pin_label not in ['Green', 'G', '']:
            is_critical = True
        elif form_type in FORMS_WITH_PRECEDENCE and prec_label not in ['Routine', 'R', '']:
            is_critical = True
        return is_critical