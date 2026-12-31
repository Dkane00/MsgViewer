# Copyright (c) 2026 David Kane W6MZT
# Co-authored by Claude Opus 5.5 (Anthropic)
#
# Licensed under the GNU General Public License v3.0.
"""MCForms: the JS8Call "micro forms" of JS8Spotter (KF7MIX) and SitRepNet (KN4AM).

An MCForm never travels as a file. Only the answers go on the air, as ordinary
JS8Call text:

    N0CALL: @SITREP F!104 100 GR[EM78]ST[KY] comment #LBKA

- F!104   which form (its form file holds the questions)
- 100     one answer code per question, in order
- XX[..]  typed-in fields (grid, state, ...)
- comment free text
- #LBKA   when the form was filled in: month A-L, day A-Z then 0-4,
          hour A-X, minute in 2-minute steps A-Z then 0-3. This is the
          sender's own clock time, not UTC: on David's log every form's code
          was the sender's local time (e.g. 13:52 for a form heard at 18:53 UTC
          from Georgia).

A form file (mcform_files/*.txt) looks like this:

    @SITREP Basic Check-in|F!104
    ! Section title
    ? Current status
    @1 *All operations normal - Green      (* = the default answer)
    @2 Degraded - Yellow
    [GR] Maidenhead Grid Square:

JS8Call writes every directed message it hears to DIRECTED.TXT. MsgViewer reads
the MCForms out of that log and saves each one as a small .mcf message file in
its own folder (see import_from_logs), so MCForms get notes, tags, the
"new message" marking and the date filter just like FLMsg messages.

The built-in form files are the ones JS8Map Spotter 1.76 (KW3KW) ships:
JS8Spotter forms by KF7MIX, SitRepNet forms by KN4AM and others. A .txt form file
in the user's own forms folder (user_forms_dir) adds a form or replaces a built-in.
"""
import datetime
import glob
import html as html_lib
import os
import re
import sys
from pathlib import Path

BUILT_IN_DIR = Path(__file__).resolve().parent / 'mcform_files'
MCF_EXTENSION = '.mcf'

# The form types offered in the Filters window, by form number. These are the
# series the form makers use (JS8Map Spotter colors its badges the same way).
SERIES = [
    ('1', 'MCForm 100s', 'Operator, station and net forms (100 series)'),
    ('3', 'MCForm 300s', 'Situation and status reports (300 series)'),
    ('5', 'MCForm 500s', 'Surveys and assessments (500 series)'),
    ('7', 'MCForm 700s', 'Group and net forms (700 series)'),
]
OTHER_SERIES = ('MCForm Other', 'Any other MCForm number (test forms and the like)')
FILTER_NAMES = [name for _, name, _ in SERIES] + [OTHER_SERIES[0]]
FILTER_TOOLTIPS = {name: tip for _, name, tip in SERIES}
FILTER_TOOLTIPS[OTHER_SERIES[0]] = OTHER_SERIES[1]


def series_name(form_id):
    """'MCForm 700s' for 'F!702A', and so on."""
    number = form_id[2:] if form_id.upper().startswith('F!') else form_id
    if len(number) >= 3 and number[:3].isdigit():
        for first, name, _ in SERIES:
            if number[0] == first:
                return name
    return OTHER_SERIES[0]


# ---------------------------------------------------------------- answer colors

# Questions whose answers say how well something is working get a status color in
# the message pane: G = good / working (green), Y = partly working (yellow),
# R = mostly not working or destroyed (red), U = unknown (gray). The form files
# don't say which answers are good or bad, and each form numbers its answers its
# own way (3 is best on F!505, 1 is best on F!301), so the rules are listed here
# by hand. A rule covers the questions whose text starts with one of its prefixes
# ('*' = every question), and only when the question's answer codes are exactly
# the rule's codes, so a changed or user-replaced form is left uncolored rather
# than colored wrong. Questions that aren't a better/worse scale (categories,
# times, sizes, evacuation steps) are left plain.
_WORKING_4 = {'1': 'G', '2': 'Y', '3': 'R', '4': 'U'}            # Yes / Partially / No / Unknown
_CELL_5 = {'1': 'G', '2': 'Y', '3': 'Y', '4': 'R', '5': 'U'}      # Yes / calls only / texts only / No / Unknown
_GOOD_FAIR_BAD = {'1': 'G', '2': 'Y', '3': 'R'}
_SUPPLY_5 = {'1': 'G', '2': 'Y', '3': 'Y', '4': 'R', '5': 'U'}    # Normal / slow / very limited / none / Unknown
_SUPPLY_6 = {'1': 'G', '2': 'Y', '3': 'Y', '4': 'Y', '5': 'R', '6': 'U'}

RATINGS = {
    'F!104': [(('Current status',), _GOOD_FAIR_BAD)],
    'F!301': [
        (('Phone landline', 'Local AM/FM/TV', 'Internet', 'Public water', 'Commercial power',
          'Natural gas', 'NOAA Weather'), _WORKING_4),
        (('Cell phone',), _CELL_5),
    ],
    'F!303': [
        (('Overall ability',), {'1': 'G', '2': 'Y', '3': 'Y', '4': 'R', '5': 'R', 'U': 'U'}),
        (('Hospital COMMUNICATION: Internet',), {'1': 'G', '2': 'R', '3': 'Y', 'U': 'U'}),
        (('Hospital COMMUNICATION: Landline',),
         {'1': 'G', '2': 'Y', '3': 'Y', '4': 'Y', '5': 'Y', '6': 'Y', '7': 'Y', 'U': 'U'}),
        (('Hospital COMMUNICATION: Amateur',),
         {'1': 'G', '2': 'Y', '3': 'Y', '4': 'Y', '5': 'Y', '6': 'Y', 'U': 'U'}),
        (('Hospital UTILITIES: Power', 'Hospital UTILITIES: Water'),
         {'1': 'G', '2': 'G', '3': 'Y', 'N': 'R', 'U': 'U'}),
        (('Hospital UTILITIES: HVAC',), {'1': 'G', '2': 'Y', 'N': 'R', 'U': 'U'}),
        (('Casualties',), {'1': 'G', '2': 'Y', '3': 'Y', '4': 'R', '5': 'R', '6': 'R', '7': 'R'}),
    ],
    'F!304': [
        (('Phone landline', 'Local AM/FM/TV', 'Internet', 'Public water', 'NOAA Weather'), _WORKING_4),
        (('Cell phone',), _CELL_5),
        (('Commercial or backup power',), _SUPPLY_6),
        (('Natural gas or propane',), {'1': 'G', '2': 'Y', '3': 'Y', '4': 'R', '5': 'U'}),
    ],
    'F!306': [(('Power status',),
               {'0': 'G', '1': 'G', '2': 'Y', '3': 'Y', '4': 'R', '5': 'R', '6': 'Y', '7': 'R', '8': 'R'})],
    'F!307': [(('Air Quality',), {'1': 'G', '2': 'Y', '3': 'Y', '4': 'R', '5': 'R', 'U': 'U'})],
    'F!309': [(('Severity',), {'1': 'G', '2': 'Y', '3': 'R', '4': 'R', '5': 'U'})],
    'F!500': [
        (('Mood',), {'1': 'G', '2': 'Y', '3': 'Y', '4': 'R', '5': 'R', '6': 'R', '7': 'U'}),
        (('Eggs', 'Milk', 'Bread', 'Bottled water', 'Propane', 'Batteries', 'Gasoline storage',
          'Ammunition', 'Building Repair'), _SUPPLY_5),
        (('Gasoline', 'Diesel'), _SUPPLY_6),
    ],
    'F!505': [(('*',), {'3': 'G', '2': 'Y', '1': 'R', '0': 'R', 'X': 'U'})],
    'F!506': [
        (('Subjective assessment',), {'0': 'U', '1': 'G', '2': 'Y', '3': 'R', '4': 'R'}),
        (('Road Debris', 'Road Damage'), {'0': 'U', '1': 'G', '2': 'Y', '3': 'R', '4': 'R', '5': 'R'}),
        (('Power Infrastructure',), {'0': 'U', '1': 'G', '2': 'Y', '3': 'R', '4': 'R'}),
        # Flooding lists 0 twice (Unknown and No flooding); MsgViewer shows "No flooding"
        (('Flooding',), {'0': 'G', '1': 'Y', '2': 'R', '3': 'R', '4': 'R'}),
    ],
    'F!701B': [
        (('LOCAL STATUS', 'COMMUNICATIONS', 'MOBILITY', 'RESOURCES'), _GOOD_FAIR_BAD),
        (('GRID POWER',), {'1': 'G', '2': 'R', '3': 'Y'}),       # Present / Outage / Unstable
    ],
    'F!701C': [(('Current Operational Status',), _GOOD_FAIR_BAD)],
}

RATING_COLOR_KEYS = {'G': 'status_green', 'Y': 'status_orange', 'R': 'status_red', 'U': 'status_gray'}


def rating(form, question, code):
    """'G', 'Y', 'R', 'U' for a rated answer, or None for one that isn't a rating."""
    item = next((it for it in form.items if it[0] == 'question' and it[1] == question), None)
    if item is None:
        return None
    codes = {c for c, _ in item[2]}
    q = question.lower()
    for prefixes, levels in RATINGS.get(form.id, []):
        if any(p == '*' or q.startswith(p.lower()) for p in prefixes):
            return levels.get(code) if set(levels) == codes else None
    return None


# ---------------------------------------------------------------- form files

class Form:
    def __init__(self, form_id, title, items):
        self.id = form_id          # 'F!104'
        self.title = title
        # ('section', text) / ('question', text, [(code, answer), ...]) / ('field', code, label)
        self.items = items

    @property
    def question_count(self):
        return sum(1 for item in self.items if item[0] == 'question')

    @classmethod
    def parse(cls, text):
        lines = text.lstrip('\ufeff').splitlines()
        if not lines or '|' not in lines[0]:
            return None
        title, form_id = lines[0].strip().rsplit('|', 1)
        form_id = form_id.strip().upper()
        if not form_id.startswith('F!'):
            return None
        items = []
        for line in lines[1:]:
            line = line.rstrip()
            if line.startswith('?'):
                items.append(['question', line[1:].strip(), []])
            elif line.startswith('@') and len(line) > 1:
                if items and items[-1][0] == 'question':
                    answer = line[2:].strip().lstrip('*').strip()
                    items[-1][2].append((line[1].upper(), answer))
            elif line.startswith('['):
                if ']' in line:
                    code, label = line[1:].split(']', 1)
                    items.append(['field', code.strip().upper(), label.strip().rstrip(':').strip()])
            elif line.startswith('!'):
                heading = line.lstrip('!').strip()
                if heading:
                    items.append(['section', heading])
        return cls(form_id, title.strip(), items)


def _settings_base():
    """MsgViewer's settings folder (the same one msgviewer.config_dir() uses)."""
    return Path.home() / ('.config/msgviewer' if os.name != 'nt' else 'AppData/Roaming/MsgViewer')


# Folders chosen in Folder Settings; None means the usual place (see configure())
_chosen = {'logs': None, 'user_dir': None}


def configure(logs=None, user_dir=None):
    """Use the JS8Call logs and the extra-forms folder picked in Folder Settings.
    None (or empty) means the usual place."""
    _chosen['logs'] = [Path(p) for p in logs] if logs else None
    _chosen['user_dir'] = Path(user_dir) if user_dir else None


def default_user_forms_dir():
    """The usual place for the user's own form files (next to settings.json)."""
    return _settings_base() / 'mcforms'


def user_forms_dir():
    """Where the user's own form files go."""
    return _chosen['user_dir'] or default_user_forms_dir()


def messages_dir():
    """Where the MCForms read from JS8Call's log are kept, one .mcf file each."""
    return _settings_base() / 'mcform_messages'


_catalog = None
_catalog_stamp = None


def _forms_stamp():
    """Changes when a user form file is added, removed or edited."""
    folder = user_forms_dir()
    try:
        return (str(folder),) + tuple(sorted((p.name, p.stat().st_mtime) for p in folder.glob('*.txt')))
    except OSError:
        return (str(folder),)


def catalog():
    """{'F!104': Form, ...}: the built-in forms, then the user's (which win)."""
    global _catalog, _catalog_stamp
    stamp = _forms_stamp()
    if _catalog is not None and stamp == _catalog_stamp:
        return _catalog
    forms = {}
    for folder in (BUILT_IN_DIR, user_forms_dir()):
        for path in sorted(Path(folder).glob('*.txt')) if Path(folder).is_dir() else []:
            try:
                form = Form.parse(path.read_text(encoding='utf-8', errors='replace'))
            except OSError:
                form = None
            if form:
                forms[form.id] = form
    _catalog, _catalog_stamp = forms, stamp
    return forms


# ---------------------------------------------------------------- messages on the air

class Message:
    def __init__(self, form_id, answers, fields, comment, datecode):
        self.form_id = form_id     # 'F!104'
        self.answers = answers     # '100'
        self.fields = fields       # [('GR', 'EM78'), ...]
        self.comment = comment
        self.datecode = datecode   # 'LBKA' or ''


def parse_message(text):
    """The MCForm in a line of JS8Call text, or None. A request for a form
    ('E? F!305') isn't a form."""
    t = text.replace('\u2662', '').strip()     # JS8Call's end-of-message diamond
    i = t.find('F!')
    if i < 0 or t[:i].rstrip().endswith('E?'):
        return None
    m = re.match(r'[A-Za-z0-9]+', t[i + 2:])
    if not m:
        return None
    form_id = 'F!' + m.group(0).upper()
    body = t[i + 2 + m.end():]

    fields = []
    def take_field(match):
        fields.append((match.group(1).upper(), match.group(2).strip()))
        return ' '
    body = re.sub(r'([A-Za-z0-9]{2})\[([^\]]*)\]', take_field, body)

    datecode = ''
    m = re.search(r'#([A-Za-z0-9]{4})\s*$', body)
    if m:
        datecode = m.group(1).upper()
        body = body[:m.start()]

    body = body.strip()
    first, _, rest = body.partition(' ')
    if first and first.isalnum():
        answers, comment = first.upper(), rest.strip()
    else:
        answers, comment = '', body
    return Message(form_id, answers, fields, re.sub(r'\s+', ' ', comment), datecode)


def datecode_time(code, heard):
    """When the form was filled in (the sender's local time), from its '#MDHm'
    code, in the year that puts it closest before `heard` (UTC; a day of slack
    allowed, which also covers the time-zone difference)."""
    if len(code) != 4:
        return None

    def letter(ch, limit):
        v = ord(ch) - ord('A')
        return v if 0 <= v < limit else None

    month = letter(code[0], 12)
    day = letter(code[1], 26) if code[1].isalpha() else (
        ord(code[1]) - ord('0') + 26 if code[1] in '01234' else None)
    hour = letter(code[2], 24)
    minute = letter(code[3], 26) if code[3].isalpha() else (
        ord(code[3]) - ord('0') + 26 if code[3] in '0123' else None)
    if None in (month, day, hour, minute):
        return None
    for year in (heard.year, heard.year - 1):
        try:
            t = datetime.datetime(year, month + 1, day + 1, hour, minute * 2)
        except ValueError:
            continue
        if t <= heard + datetime.timedelta(days=1):
            return t
    return None


def decode(form, msg):
    """Match the answers to the form's questions.
    Returns (answers, fields, problems): answers = [(section, question, code,
    answer, ok)], fields = [(code, label, value)], problems = [text]."""
    answers, fields, problems = [], [], []
    codes = list(msg.answers)
    section = ''
    qi = 0
    for item in form.items:
        if item[0] == 'section':
            section = item[1]
        elif item[0] == 'question':
            _, text, options = item
            if qi < len(codes):
                code = codes[qi]
                answer = dict(options).get(code)
                if answer is None:
                    answers.append((section, text, code, 'not a choice on this form', False))
                else:
                    answers.append((section, text, code, answer, True))
            else:
                answers.append((section, text, '\u2013', 'not received', False))
            qi += 1
        else:
            _, code, label = item
            value = next((v for c, v in msg.fields if c == code), '')
            fields.append((code, label, value))
    n = form.question_count
    if len(codes) < n:
        problems.append(f"{len(codes)} of {n} answers received \u2014 the end may have been lost, "
                        "or the sender has another version of the form.")
    elif len(codes) > n:
        problems.append(f"{len(codes)} answers for {n} questions \u2014 the sender may have "
                        "another version of the form.")
    for code, value in msg.fields:
        if not any(f[0] == code for f in fields):
            fields.append((code, '', value))
    return answers, fields, problems


# ---------------------------------------------------------------- JS8Call's log -> .mcf files

def find_directed_logs():
    """The JS8Call logs to read: the ones picked in Folder Settings, or else every
    DIRECTED.TXT in the usual place."""
    if _chosen['logs']:
        return list(_chosen['logs'])
    return default_directed_logs()


def default_directed_logs():
    """Every JS8Call DIRECTED.TXT in the usual place on this computer. A JS8Call started
    with --rig-name keeps its own folder ('JS8Call - subspace'), so all are read."""
    home = Path.home()
    if sys.platform.startswith('win'):
        bases = [Path(os.environ.get('LOCALAPPDATA', home / 'AppData' / 'Local'))]
    elif sys.platform == 'darwin':
        bases = [home / 'Library' / 'Application Support']
    else:
        bases = [Path(os.environ.get('XDG_DATA_HOME', home / '.local' / 'share'))]
    logs = []
    for base in bases:
        for path in sorted(glob.glob(str(base / 'JS8Call*' / 'DIRECTED.TXT'))):
            logs.append(Path(path))
    return logs


# DIRECTED.TXT line: "2026-12-03 18:53:57<TAB>7.110000<TAB>2322<TAB>-13<TAB>N0CALL: @SEEN F!702A N11 ..."
_LOG_LINE = re.compile(r'^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\t([^\t]*)\t([^\t]*)\t([^\t]*)\t(.*)$')

# How far each log has been read: {path: (size, mtime, offset)}
_log_positions = {}


def _safe(text):
    return re.sub(r'[^A-Za-z0-9]+', '', text) or 'X'


def _mcf_text(heard, freq, offset, snr, line_text, log_path):
    sender, _, rest = line_text.partition(':')
    to = rest.split()[0] if rest.split() else ''
    return (
        "MCForm (JS8Call micro form)\n"
        f"Heard: {heard:%Y-%m-%d %H:%M:%S} UTC\n"
        f"From: {sender.strip()}\n"
        f"To: {to}\n"
        f"Frequency: {freq.strip()} MHz\n"
        f"Offset: {offset.strip()} Hz\n"
        f"SNR: {snr.strip()} dB\n"
        f"Log: {log_path}\n"
        f"Text: {line_text.replace(chr(0x2662), '').strip()}\n"
    )


def import_from_logs(out_dir, logs=None):
    """Save each MCForm in JS8Call's logs as an .mcf file in out_dir (once).
    Only the part of a log added since the last call is read. Returns the
    paths of the files written."""
    out_dir = Path(out_dir)
    written = []
    for log in (find_directed_logs() if logs is None else logs):
        try:
            st = log.stat()
        except OSError:
            continue
        size, mtime, offset = _log_positions.get(log, (0, 0, 0))
        if st.st_size == size and st.st_mtime == mtime:
            continue
        if st.st_size < offset:
            offset = 0     # the log was cleared or replaced: start again
        try:
            with open(log, 'rb') as f:
                f.seek(offset)
                data = f.read()
        except OSError:
            continue
        end = data.rfind(b'\n') + 1     # only whole lines; the rest is read next time
        _log_positions[log] = (st.st_size, st.st_mtime, offset + end)
        for raw in data[:end].decode('utf-8', errors='replace').splitlines():
            if 'F!' not in raw:
                continue
            m = _LOG_LINE.match(raw)
            if not m or not parse_message(m.group(5)):
                continue
            when, freq, audio, snr, text = m.groups()
            try:
                heard = datetime.datetime.strptime(when, '%Y-%m-%d %H:%M:%S')
            except ValueError:
                continue
            sender = text.partition(':')[0]
            form_id = parse_message(text).form_id
            name = f"{heard:%Y%m%d-%H%M%S}_{_safe(sender)}_{_safe(form_id)}{MCF_EXTENSION}"
            path = out_dir / name
            if path.exists():
                continue
            try:
                out_dir.mkdir(parents=True, exist_ok=True)
                path.write_text(_mcf_text(heard, freq, audio, snr, text, log), encoding='utf-8')
                # The file's date is when the form was heard (the list's Received column)
                stamp = heard.replace(tzinfo=datetime.timezone.utc).timestamp()
                os.utime(path, (stamp, stamp))
                written.append(path)
            except OSError as e:
                print(f"Could not save MCForm {path}: {e}")
    return written


# ---------------------------------------------------------------- .mcf files

def read_mcf(content):
    """{'heard', 'from', 'to', 'frequency', 'offset', 'snr', 'log', 'text'} from an .mcf file."""
    info = {}
    for line in (content or '').splitlines():
        key, sep, value = line.partition(':')
        if sep:
            info.setdefault(key.strip().lower(), value.strip())
    return info


def is_mcf(file_path):
    return Path(file_path).suffix.lower() == MCF_EXTENSION


def form_type(content):
    """The Filters form type ('MCForm 300s' ...) of an .mcf file."""
    msg = parse_message(read_mcf(content).get('text', ''))
    return series_name(msg.form_id) if msg else OTHER_SERIES[0]


def _heard_time(info):
    try:
        return datetime.datetime.strptime(info.get('heard', '')[:19], '%Y-%m-%d %H:%M:%S')
    except ValueError:
        return None


def summary(content):
    """From / Subject / DTG for the message list, plus the Form Type column text."""
    info = read_mcf(content)
    msg = parse_message(info.get('text', ''))
    if not msg:
        return {'from': info.get('from', ''), 'subject': info.get('text', ''), 'dtg': ''}
    form = catalog().get(msg.form_id)
    subject = f"{msg.form_id} {form.title}" if form else msg.form_id
    if msg.comment:
        subject += ' \u2014 ' + msg.comment
    heard = _heard_time(info)
    filled = datecode_time(msg.datecode, heard) if heard and msg.datecode else None
    return {
        'from': info.get('from', ''),
        'subject': subject,
        'dtg': f"{filled:%Y-%m-%d %H:%M}" if filled else '',     # sender's local time
        'form': f"MCForm {msg.form_id}",
    }


def title(content):
    """Heading for View Form / Save HTML."""
    msg = parse_message(read_mcf(content).get('text', ''))
    form = catalog().get(msg.form_id) if msg else None
    if form:
        return f"MCForm {form.id} \u2014 {form.title}"
    return f"MCForm {msg.form_id}" if msg else "MCForm"


def form_body(content, colors):
    """The message, as HTML for the message pane (colors = AppTheme.COLORS)."""
    e = lambda s: html_lib.escape(str(s), quote=False)
    info = read_mcf(content)
    msg = parse_message(info.get('text', ''))
    c = colors
    out = [f"""
    <style>
        .mc-table {{ width: 100%; border-collapse: collapse; color: {c['fg']}; }}
        .mc-label {{ font-weight: bold; }}
        .mc-section {{ font-size: 13pt; font-weight: bold; color: {c['accent']};
                       border-bottom: 1px solid {c['row_line']}; padding-top: 8px; }}
        .mc-bad {{ color: {c['status_red']}; font-weight: bold; }}
        .mc-code {{ color: {c['status_gray']}; }}
        .mc-box {{ background-color: {c['message_bg']}; color: {c['fg']}; padding: 8px;
                   border-left: 4px solid {c['accent']}; white-space: pre-wrap; }}
    </style>"""]
    if not msg:
        out.append(f"<p>{e(info.get('text', 'No MCForm found in this file.'))}</p>")
        return ''.join(out)

    form = catalog().get(msg.form_id)
    heard = _heard_time(info)
    filled = datecode_time(msg.datecode, heard) if heard and msg.datecode else None
    form_name = f"{msg.form_id} \u2014 {form.title}" if form else msg.form_id
    details = [
        ('Form', form_name),
        ('From', info.get('from', '')),
        ('To', info.get('to', '')),
        ('Heard', info.get('heard', '')),
        ('Filled in', f"{filled:%Y-%m-%d %H:%M} (sender's time)" if filled else ''),
        ('Frequency', info.get('frequency', '')),
        ('SNR', info.get('snr', '')),
        ('Offset', info.get('offset', '')),
    ]
    details = [(k, v) for k, v in details if v]
    out.append("<table class='mc-table' width='100%'>")
    for i in range(0, len(details), 2):
        out.append("<tr>")
        for k, v in details[i:i + 2]:
            out.append(f"<td width='50%' style='padding-right: 12px;'><span class='mc-label'>{e(k)}:</span> {e(v)}</td>")
        if len(details[i:i + 2]) == 1:
            out.append("<td></td>")
        out.append("</tr>")
    out.append("</table>")

    if form:
        answers, fields, problems = decode(form, msg)
        for p in problems:
            out.append(f"<p class='mc-bad'>{e(p)}</p>")
        section = None
        out.append("<table class='mc-table' width='100%' cellpadding='2'>")
        for sec, question, code, answer, ok in answers:
            if sec != section:
                section = sec
                if sec:
                    out.append(f"<tr><td colspan='2' class='mc-section'>{e(sec)}</td></tr>")
            level = rating(form, question, code) if ok else None
            if level:
                color = c[RATING_COLOR_KEYS[level]]
                shown = f"<span style='color: {color};'>● {e(answer)}</span>"
            elif ok:
                shown = e(answer)
            else:
                shown = f"<span class='mc-bad'>{e(answer)}</span>"
            out.append(f"<tr><td width='45%' valign='top'>{e(question)}</td>"
                       f"<td valign='top'><b>{shown}</b> <span class='mc-code'>({e(code)})</span></td></tr>")
        filled_fields = [f for f in fields if f[2]]
        if filled_fields:
            out.append("<tr><td colspan='2' class='mc-section'>Typed-in fields</td></tr>")
            for code, label, value in filled_fields:
                out.append(f"<tr><td width='45%' valign='top'>{e(label or code)}</td>"
                           f"<td valign='top'><b>{e(value)}</b></td></tr>")
        out.append("</table>")
    else:
        out.append(f"<p class='mc-bad'>MsgViewer doesn't have the form file for {e(msg.form_id)}, "
                   "so the answers can't be matched to their questions. To add it, put the "
                   f"form's .txt file in {e(user_forms_dir())}.</p>")
        out.append("<table class='mc-table' width='100%' cellpadding='2'>")
        if msg.answers:
            out.append(f"<tr><td width='45%'>Answer codes</td><td><b>{e(msg.answers)}</b></td></tr>")
        for code, value in msg.fields:
            out.append(f"<tr><td width='45%'>{e(code)}</td><td><b>{e(value)}</b></td></tr>")
        out.append("</table>")

    if msg.comment:
        out.append(f"<p class='mc-label'>Comment:</p><div class='mc-box'>{e(msg.comment)}</div>")
    out.append(f"<p class='mc-code'>As received: {e(info.get('text', ''))}</p>")
    return ''.join(out)
