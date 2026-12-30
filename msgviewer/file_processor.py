import os
import re
from PyQt5.QtCore import QThread, pyqtSignal, QDate
from pathlib import Path
import datetime
from form_types import (detect_form_type, precedence_label, FORMS_WITH_PRECEDENCE, is_every_form_type,
                        flmsg_key, is_priority, is_status_alert, MESSAGE_EXTENSIONS)
import flmsg_forms
import mcforms
import winlink
import wrap_files

class FileProcessor(QThread):
    file_found = pyqtSignal()

    def __init__(self, directories, form_type, date_range, show_only_highlighted, selected_tags, tag_manager, show_only_sig_k2s=False,
                 show_only_with_note=False):
        super().__init__()
        self.directories = directories
        self.form_type = form_type
        self.date_range = date_range
        self.show_only_highlighted = show_only_highlighted
        self.selected_tags = selected_tags
        self.tag_manager = tag_manager
        self.show_only_sig_k2s = show_only_sig_k2s
        self.show_only_with_note = show_only_with_note
        self.files = []
        self._cancelled = False

    def cancel(self):
        """Ask a running scan to stop at the next file (safe, unlike QThread.terminate)."""
        self._cancelled = True

    def _has_note(self, file_path):
        """True if the message has note text. A note file holding only tags doesn't count."""
        note_path = Path(self.tag_manager.notes_dir) / f"{Path(file_path).stem}_note.txt"
        if not note_path.exists():
            return False
        try:
            with open(note_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except OSError:
            return True
        return bool(re.sub(r"\[Tags:.*?\]", "", content).strip())

    def _has_signature_block(self, content):
        """Check if content contains a PGP signature block."""
        return bool(re.search(r'-----BEGIN PGP SIGNATURE-----', content, re.IGNORECASE))

    def run(self):
        self.files = []
        now = datetime.datetime.now()
        start, end = self._calculate_date_range(now)
        supported_exts = MESSAGE_EXTENSIONS
        # .wrap files are listed only when damaged and there's no good copy
        damaged = wrap_files.damaged_to_list(
            [d for d in self.directories if Path(d).exists()],
            set(MESSAGE_EXTENSIONS) - {wrap_files.WRAP_EXTENSION})
        for directory in self.directories:
            dir_path = Path(directory)
            if not dir_path.exists():
                print(f"Error: Directory does not exist: {directory}")
                continue
            for file_path in dir_path.rglob('*'):
                if self._cancelled:
                    return
                if file_path.suffix.lower() not in supported_exts:
                    continue
                try:
                    file_mtime = file_path.stat().st_mtime
                    file_date = datetime.datetime.fromtimestamp(file_mtime)
                    if (start and file_date < start) or (end and file_date > end):
                        continue
                    wrapped = None
                    if file_path.suffix.lower() == wrap_files.WRAP_EXTENSION:
                        if file_path not in damaged:
                            continue
                        wrapped = wrap_files.read(file_path)
                        content = wrapped.text
                        form_type = detect_form_type(content, wrapped.name)
                        has_signature = False    # a damaged message can't be verified
                    elif file_path.suffix.lower() == '.b2s':
                        form_type = "B2s Blank"
                        content = self._quick_check_form_type(file_path) or ''
                        has_signature = self._has_signature_block(content)
                    else:
                        content = self._quick_check_form_type(file_path)
                        if not content:
                            continue
                        form_type = self._determine_form_type(content, file_path)
                        if form_type == 'Unknown' and file_path.suffix.lower() in flmsg_forms.EXT_TO_KEY:
                            continue   # e.g. an Outlook .msg file, not an FLMsg message
                        has_signature = self._has_signature_block(content)
                    if self.show_only_sig_k2s and not has_signature:
                        continue
                    is_mcf = file_path.suffix.lower() == mcforms.MCF_EXTENSION
                    is_b2f = file_path.suffix.lower() == winlink.B2F_EXTENSION
                    if not self.form_type or is_every_form_type(self.form_type) or form_type in self.form_type:
                        key = flmsg_key(form_type)
                        fields = (flmsg_forms.read_fields(wrapped.data if wrapped else file_path.read_bytes())
                                  if key else None)
                        if is_mcf:
                            prec_label = ''      # MCForms carry no precedence
                        elif is_b2f:
                            prec_label = winlink.precedence(winlink.read_file(file_path))
                        elif key:
                            prec_label = flmsg_forms.precedence(key, fields).title()
                        elif form_type == 'B2s Blank' and not wrapped:
                            prec_label = self._b2s_prec_label(file_path)
                        else:
                            prec_label = self._extract_prec_label(content)
                        map_pin_label = '' if (is_mcf or is_b2f) else self._extract_map_pin_label(content, form_type)
                        if wrapped and form_type == 'StatRep' and not re.search(r'^L06,[GYRU]', content, re.MULTILINE):
                            map_pin_label = 'Unknown'    # lost in transit: don't call it Green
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
                        if self.show_only_with_note and not has_note:
                            continue
                        self.files.append([
                            wrapped.name if wrapped else file_path.name,
                            form_type,
                            file_date_str,
                            Path(file_path).resolve().as_posix(),  # Normalize to absolute POSIX path
                            prec_label,
                            map_pin_label,
                            has_note,
                            has_signature,
                            (mcforms.summary(content) if is_mcf
                             else winlink.summary(file_path) if is_b2f
                             else self._flmsg_summary(key, fields, content) if key
                             else self._extract_summary(content, form_type,
                                                        Path(wrapped.name) if wrapped else file_path))
                        ])
                except Exception as e:
                    print(f"Error processing {file_path}: {e}")
                    continue
        if self._cancelled:
            return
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

    @staticmethod
    def _line_fields(content):
        """Collect the 'L01,value' style lines of an AmRRON custom form into a dict."""
        fields = {}
        for line in content.splitlines():
            m = re.match(r'^(L\d+[a-z]?),(.*)$', line)
            if m and m.group(1) not in fields:
                fields[m.group(1)] = m.group(2).strip()
        return fields

    @staticmethod
    def _snippet(text, limit=90):
        """Turn a long field (narrative/remarks) into a one-line preview for the list."""
        text = text.replace('\\n', ' ')
        text = re.sub(r'^FILE:\s*\S+\s*', '', text.strip())  # drop a leading "FILE: name.k2s"
        text = re.sub(r'\s+', ' ', text).strip()
        return text if len(text) <= limit else text[:limit - 1].rstrip() + '\u2026'

    def _extract_summary(self, content, form_type, file_path):
        """Pull From / Subject / DTG out of a message so the file list can show them.
        Empty strings when a form type doesn't carry that field."""
        summary = {'from': '', 'subject': '', 'dtg': ''}
        try:
            if file_path.suffix.lower() == '.b2s':
                data = file_path.read_bytes() if file_path.is_file() else content.encode('utf-8')
                summary.update(flmsg_forms.blank_summary(flmsg_forms.read_fields(data),
                                                         flmsg_forms.read_header(data)))
            else:
                f = self._line_fields(content)
                if form_type == 'AmRRON Blank':
                    summary.update({'from': f.get('L02', ''), 'subject': f.get('L05', ''), 'dtg': f.get('L04', '')})
                elif form_type == 'SitRep':
                    place = ' '.join(v for v in (f.get('L04', ''), f.get('L05', '')) if v)
                    text = self._snippet(f.get('L10', ''))
                    summary.update({'from': f.get('L02', ''), 'dtg': f.get('L07', ''),
                                    'subject': ' \u2014 '.join(v for v in (place, text) if v)})
                elif form_type == 'SpotRep':
                    # Subject = what was seen (Activity), with the location if there's room
                    activity = self._snippet(f.get('L06', ''), 60)
                    location = self._snippet(f.get('L07', ''), 40)
                    summary.update({'from': f.get('L02', ''), 'dtg': f.get('L04', ''),
                                    'subject': ' \u2014 '.join(v for v in (activity, location) if v)})
                elif form_type == 'MAGNET General':
                    summary.update({'from': f.get('L03', ''), 'subject': self._snippet(f.get('L05', '')),
                                    'dtg': f.get('L01', '')})
                elif form_type == 'MAGNET SitRep':
                    place = ' '.join(v for v in (f.get('L09', ''), f.get('L11', '')) if v)
                    what = ' \u2014 '.join(v for v in (f.get('L05', ''), place) if v)
                    text = self._snippet(f.get('L13', ''), 60)
                    summary.update({'from': f.get('L02', ''), 'dtg': f.get('L14', ''),
                                    'subject': ' \u2014 '.join(v for v in (what, text) if v)})
                elif form_type == 'MAGNET StatRep':
                    text = self._snippet(f.get('L12', ''))
                    summary.update({'from': f.get('L03', ''), 'dtg': f.get('L01', ''),
                                    'subject': ' \u2014 '.join(v for v in (f.get('L04', ''), text) if v)})
                elif form_type == 'StatRep':
                    place = ' '.join(v for v in (f.get('L04', ''), f.get('L05', '')) if v)
                    text = self._snippet(f.get('L18', ''))
                    summary.update({'from': f.get('L01b', ''), 'dtg': f.get('L03', ''),
                                    'subject': ' \u2014 '.join(v for v in (place, text) if v)})
                else:
                    m = re.search(r'^:(?:sb|subj|sub|subject):\d*\s*(.+)$', content, re.MULTILINE | re.IGNORECASE)
                    if m:
                        summary['subject'] = self._snippet(m.group(1))
            if not summary['from']:
                # Fall back to the first station that handled the message (flmsg header)
                m = re.search(r':hdr_fm:\d*\s+(\S+)', content)
                if m:
                    summary['from'] = m.group(1)
        except Exception as e:
            print(f"Could not read summary fields from {file_path}: {e}")
        return summary

    @staticmethod
    def _flmsg_summary(key, fields, content):
        """From / Subject / DTG for an FLMsg built-in form."""
        summary = flmsg_forms.summary(key, fields)
        if not summary['from']:
            # Fall back to the first station that handled the message (flmsg header)
            m = re.search(r':hdr_fm:\d*\s+(\S+)', content)
            if m:
                summary['from'] = m.group(1)
        return summary

    @staticmethod
    def _b2s_prec_label(file_path):
        """Precedence of a blank message: only some carry one (FLMsg's own blank form
        doesn't), so '' when there isn't one."""
        prec = flmsg_forms.read_fields(file_path.read_bytes()).get(':prec:', '').strip()
        return {'R': 'Routine', 'P': 'Priority', 'I': 'Immediate', 'F': 'Flash'}.get(prec.upper(), prec)

    def _extract_prec_label(self, content):
        return precedence_label(content)

    def _extract_map_pin_label(self, content, form_type=None):
        if form_type == 'MAGNET StatRep':
            # Local Status, e.g. "Yellow / Limited Disruption" -> "Yellow"
            status = self._line_fields(content).get('L07', '')
            return status.split('/')[0].strip().title() if status else ''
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
        if is_status_alert(form_type, map_pin_label):
            is_critical = True
        elif is_priority(form_type, prec_label):
            is_critical = True
        return is_critical