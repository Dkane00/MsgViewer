"""FLMsg's built-in forms: reading their fields and showing them.

FLMsg saves every built-in form the same way:

    <flmsg>4.0.24
    :hdr_fm:... (who sent / relayed it)
    :hdr_ed:... (who edited it)
    <ics213>                 <- which form
    :to:9 W6MZT EOC          <- field "to", 9 characters long
    :mg:23 Message body that
    can span lines           <- the length says where the value ends
    :chk: T                  <- a tick box (T = ticked)

FLMsg shows a form by filling its HTML layout (a "template") with those values.
The templates in flmsg_forms/ are copied from FLMsg (tools/extract_flmsg_forms.py),
so a form looks the same here as in FLMsg. FLMsg is by David Freese, W1HKJ, and is
GPL-3.0-or-later like this program.
"""
import csv
import html as html_lib
import io
import re
import textwrap
from pathlib import Path

TEMPLATE_DIR = Path(__file__).resolve().parent / 'flmsg_forms'

# key -> details. 'name' is what the message list and Filters show.
# 'prec' = (field, list of names by number) for forms whose precedence is saved as a
# number; 'urgent' = the precedence names shown as priority (red) in the list.
# 'from' / 'subject' / 'dtg' = fields used for the list columns (first one that has a value).
# 'tick_tags' = tick boxes. FLMsg saves them in different ways (':tag: T', ':tag:1 T' or
# ':tag:1 1', and leaves unticked ones out), and some layouts draw them as |x| or [x];
# here they are all shown as a real box, ticked or not ('ticked' / 'not_ticked' override
# the box for forms whose FLMsg layout writes words such as YES instead).
FORMS = {
    'ics203':     {'name': 'ICS 203', 'header': 'ics203', 'ext': ['.203'],
                   'subject': [':inc:'], 'dtg': [':dat:'], 'time': [':tim:'], 'from': [':pre:']},
    'ics205':     {'name': 'ICS 205', 'header': 'ics205', 'ext': ['.205'],
                   'subject': [':nam:'], 'dtg': [':dt1:'], 'from': [':prp:']},
    'ics205a':    {'name': 'ICS 205A', 'header': 'ics205a', 'ext': ['.25a'],
                   'subject': [':inc:'], 'dtg': [':dtm:'], 'from': [':pre:']},
    'ics206':     {'name': 'ICS 206', 'header': 'ics206', 'ext': ['.206'],
                   'subject': [':nam:'], 'dtg': [':dat:'], 'time': [':tim:'], 'from': [':prep:'],
                   'ticked': 'YES', 'not_ticked': ''},    # FLMsg writes YES in these table cells
    'ics213':     {'name': 'ICS 213', 'header': 'ics213', 'ext': ['.213'],
                   'subject': [':sb:', ':inc:'], 'dtg': [':d1:'], 'time': [':t1:'], 'from': [':fm:']},
    'ics214':     {'name': 'ICS 214', 'header': 'ics214', 'ext': ['.214'],
                   'subject': [':inc:'], 'dtg': [':dat:'], 'time': [':tim:'], 'from': [':pre:']},
    'ics216':     {'name': 'ICS 216', 'header': 'ics216', 'ext': ['.216'],
                   'subject': [':inc:'], 'dtg': [':dat:'], 'time': [':tim:'], 'from': [':pre:']},
    'ics309':     {'name': 'ICS 309', 'header': 'ics309', 'ext': ['.309'],
                   'subject': [':inc:', ':net:'], 'dtg': [':dtm:'], 'from': [':opr:', ':pre:']},
    'hics203':    {'name': 'HICS 203', 'header': 'hics203', 'ext': ['.h203'],
                   'subject': [':inc:'], 'dtg': [':dat:'], 'time': [':tim:'], 'from': [':pre:'],
                   'grid_lines': True},   # its cell lines come from style classes the viewer can't draw
    'hics206':    {'name': 'HICS 206', 'header': 'hics206', 'ext': ['.h206'],
                   'subject': [':1:'], 'dtg': [':2:'], 'time': [':3:'], 'from': []},
    'hics213':    {'name': 'HICS 213', 'header': 'hics213', 'ext': ['.h213'],
                   'subject': [':8:'], 'dtg': [':3:'], 'time': [':4:'], 'from': [':1:'],
                   'urgent_ticks': [':7a:'],           # "High" priority ticked
                   'tick_tags': [':5a:', ':5b:', ':5c:', ':6a:', ':6b:', ':7a:', ':7b:', ':7c:']},
    'hics214':    {'name': 'HICS 214', 'header': 'hics214', 'ext': ['.h214'],
                   'subject': [':1:'], 'dtg': [':2:'], 'from': [':7:']},
    'radiogram':  {'name': 'Radiogram', 'header': 'radiogram', 'ext': ['.m2s'],
                   'subject': [':msg:'], 'dtg': [':d1:'], 'time': [':t1:'], 'from': [':sig:', ':sta:'],
                   'prec': (':prec:', ['ROUTINE', 'WELFARE', 'PRIORITY', 'EMERGENCY',
                                       'TEST ROUTINE', 'TEST WELFARE', 'TEST PRIORITY', 'TEST EMERGENCY']),
                   'urgent': {'PRIORITY', 'EMERGENCY', 'TEST PRIORITY', 'TEST EMERGENCY'},
                   'tick_tags': [':svc:'],         # the SVC box (saved as T or F)
                   'labels': {':svc:': 'SVC (service message)'},
                   'ticked': 'YES', 'not_ticked': ''},
    'iaru':       {'name': 'IARU Message', 'header': 'iaru', 'ext': ['.i2s'],
                   'subject': [':msg:'], 'dtg': [':d1:'], 'time': [':t1:'], 'from': [':fm:', ':sta:'],
                   'prec': (':prec:', ['ROUTINE', 'PRIORITY', 'EMERGENCY']),
                   'urgent': {'PRIORITY', 'EMERGENCY'},
                   'ticked': 'YES', 'not_ticked': ''},
    'netlog':     {'name': 'Net Log', 'header': 'netlog', 'ext': ['.fnet'],
                   'subject': [':inc:', ':net:'], 'dtg': [':dtm:', ':dfm:'], 'from': [':opr:', ':pre:']},
    'plaintext':  {'name': 'Plaintext', 'header': 'plaintext', 'ext': ['.p2s'],
                   'subject': [':sb:', ':tt:'], 'dtg': [':dt:'], 'time': [':tm:'], 'from': [':fm:']},
    'csvform':    {'name': 'CSV', 'header': 'csvform', 'ext': ['.c2s'],
                   'subject': [':mg:'], 'dtg': [], 'from': []},
    'mars_daily': {'name': 'MARS Daily', 'header': 'mars_daily', 'ext': ['.mds'],
                   'subject': [':md_inc:'], 'dtg': [':md_dtg:'], 'from': [':md_fcl:', ':md_fnm:'],
                   'prec_text': ':md_pre:'},
    'mars_ineei': {'name': 'MARS IN/EEI', 'header': 'mars_ineei', 'ext': ['.mis'],
                   'subject': [':incident:'], 'dtg': [':dtg:'], 'from': [':fm:'], 'prec_text': ':prec:'},
    'mars_net':   {'name': 'MARS Net', 'header': 'mars_net', 'ext': ['.mns'],
                   'subject': [':incident:', ':netsb:'], 'dtg': [':dtg:'], 'from': [':fmcall:', ':fmname:'],
                   'prec_text': ':prec:'},
    'mars_army':  {'name': 'MARS Army', 'header': 'mars_army', 'ext': ['.nas'],
                   'subject': [':subj:', ':text:'], 'dtg': [':dtg:'], 'from': [':fm:'], 'prec_text': ':pre:',
                   'merged': [':subj:']},          # shown inside the text (see _compose)
    'mars_msg':   {'name': 'MARS Message', 'header': 'mars_msg', 'ext': ['.msg'],
                   'subject': [':subj:', ':text:'], 'dtg': [':dtg:'], 'from': [':fm:'], 'prec_text': ':pre:',
                   'merged': [':de:', ':serno:', ':info:', ':subj:']},   # see _compose
    'nhc_wx':     {'name': 'Hurricane Report', 'header': 'nhc_wx', 'ext': ['.w2s'],
                   'subject': [':city:', ':cmmts:'], 'dtg': [':date:'], 'time': [':time:'], 'from': [':rptsta:'],
                   'tick_tags': [':meas:', ':est:']},
    'severe_wx':  {'name': 'Severe Weather', 'header': 'severe_wx', 'ext': ['.s2s'],
                   'subject': [':city:', ':county:', ':narrative:'], 'dtg': [':date:'], 'time': [':time:'], 'from': [],
                   'tick_tags': [':exact:', ':not_exact:', ':tornado:', ':funnel_cloud:', ':wall_cloud:',
                                 ':hail:', ':high_wind:', ':measured:', ':estimated:', ':flood:',
                                 ':flash_flood:', ':other:', ':dmg_yes:', ':dmg_no:', ':inj_yes:', ':inj_no:']},
    'storm_wx':   {'name': 'Storm Report', 'header': 'storm_wx', 'ext': ['.fstm2s'],
                   'subject': [':location:', ':county:', ':details:'], 'dtg': [':date:'], 'time': [':time:'],
                   'from': [':o_name:'],
                   'tick_tags': [':tornado:', ':hail:', ':high_wind:', ':flood:', ':damage:', ':snow:',
                                 ':f_rain:', ':h_rain:']},
    'cap105':     {'name': 'CAP 105', 'header': 'cap105', 'ext': ['.c105f'],
                   'subject': [':subj:', ':msgtxt:'], 'dtg': [':dtm:'], 'from': [':from:'],
                   'prec': (':prec:', ['ROUTINE', 'PRIORITY', 'IMMEDIATE', 'FLASH']),
                   'urgent': {'PRIORITY', 'IMMEDIATE', 'FLASH'}},
    'cap110':     {'name': 'CAP 110', 'header': 'cap110', 'ext': ['.c110f'],
                   'subject': [':mnbr:', ':sta:'], 'dtg': [':date:'], 'from': [':sta:'],
                   'grid_lines': True},   # a log grid drawn by style classes
    'f126':       {'name': 'RAFAC F126', 'header': 'f126', 'ext': ['.f126f'],
                   'subject': [':subj:', ':msgtxt:'], 'dtg': [':dtm:'], 'from': [':from:'],
                   'prec': (':prec:', ['ROUTINE', 'PRIORITY', 'IMMEDIATE', 'FLASH']),
                   'urgent': {'PRIORITY', 'IMMEDIATE', 'FLASH'},
                   'ticked': 'YES', 'not_ticked': ''},
}

# Full titles (View Form / Save HTML page headings)
TITLES = {
    'ICS 203': 'ICS 203 Organization Assignment List', 'ICS 205': 'ICS 205 Radio Communications Plan',
    'ICS 205A': 'ICS 205A Communications List', 'ICS 206': 'ICS 206 Medical Plan',
    'ICS 213': 'ICS 213 General Message', 'ICS 214': 'ICS 214 Activity Log',
    'ICS 216': 'ICS 216 Radio Requirements Worksheet', 'ICS 309': 'ICS 309 Communications Log',
    'HICS 203': 'HICS 203 Organization Assignment List', 'HICS 206': 'HICS 206 Staff Medical Plan',
    'HICS 213': 'HICS 213 Incident Message Form', 'HICS 214': 'HICS 214 Operational Log',
    'Radiogram': 'ARRL Radiogram', 'IARU Message': 'IARU Message', 'Net Log': 'Net Log',
    'Plaintext': 'Plaintext Message', 'CSV': 'CSV Spreadsheet', 'MARS Daily': 'MARS Daily Report',
    'MARS IN/EEI': 'MARS IN/EEI Report', 'MARS Net': 'MARS Net Report', 'MARS Army': 'MARS Army Message',
    'MARS Message': 'MARS Message', 'Hurricane Report': 'Hurricane Report (NHC)',
    'Severe Weather': 'Severe Weather Report', 'Storm Report': 'Storm Report',
    'CAP 105': 'CAP 105 Radio Message', 'CAP 110': 'CAP 110 Communications Log',
    'RAFAC F126': 'RAFAC F126 Radio Message',
}

# Form type name (as shown in the list) -> key
NAME_TO_KEY = {info['name']: key for key, info in FORMS.items()}
HEADER_TO_KEY = {info['header']: key for key, info in FORMS.items()}
EXT_TO_KEY = {ext: key for key, info in FORMS.items() for ext in info['ext']}
FILE_EXTENSIONS = sorted(EXT_TO_KEY)

_FIELD_RE = re.compile(rb':([^:\n]{1,40}):(?:(\d+) | ([TF])(?:\r?\n|$))')
_HEADER_RE = re.compile(r'^<([a-z0-9_]+)>\s*$', re.MULTILINE)


def form_key(content, file_path=''):
    """Which built-in form a message is (e.g. 'ics213'), or None. Looks at the
    form line (<ics213>) first, then at the file extension."""
    content = content or ''
    for m in _HEADER_RE.finditer(content):
        if m.group(1) in HEADER_TO_KEY:
            return HEADER_TO_KEY[m.group(1)]
        if m.group(1) not in ('flmsg',):
            return None    # a different form (customform, blankform ...)
    # No form line: go by the extension, but only for FLMsg files (a .msg file
    # could just as well be an Outlook e-mail)
    if file_path and (content.startswith('<flmsg>') or ':hdr_fm:' in content[:500]):
        return EXT_TO_KEY.get(Path(file_path).suffix.lower())
    return None


class Fields(dict):
    """{':tag:': value}. .ticks holds the tags that are tick boxes (saved as T)."""
    def __init__(self, *args):
        super().__init__(*args)
        self.ticks = set()


def read_fields(data):
    """All the fields of a message: {':to:': 'value', ...}. Ticked boxes come back
    as 'T' (and are listed in .ticks). Values are read by their saved length, so
    multi-line text stays whole."""
    if isinstance(data, str):
        data = data.encode('utf-8', errors='replace')
    data = data.replace(b'\r\n', b'\n')   # copied from Windows: lengths count \n only
    # Only the part after the form line holds the form's own fields
    start = 0
    header = re.search(rb'^<(?!flmsg>)[a-z0-9_]+>\s*$', data, re.MULTILINE)
    if header:
        start = header.end()
    fields = Fields()
    pos = start
    while True:
        m = _FIELD_RE.search(data, pos)
        if not m:
            break
        tag = ':' + m.group(1).decode('utf-8', errors='replace') + ':'
        if m.group(2) is not None:
            length = int(m.group(2))
            value = data[m.end():m.end() + length]
            pos = m.end() + length
        else:
            value = m.group(3)
            pos = m.end()
            if value == b'T':
                fields.ticks.add(tag)
        if tag not in fields:
            fields[tag] = value.decode('utf-8', errors='replace')
    return fields


def _stamp(text):
    """FLMsg's header time 'YYYYDDMMhhmmss' (UTC) as '2026-12-04 18:15Z' ('' if odd)."""
    m = re.fullmatch(r'(\d{4})(\d{2})(\d{2})(\d{2})(\d{2})(\d{2})', text or '')
    if not m:
        return ''
    year, day, month, hour, minute, _ = m.groups()
    if not (1 <= int(month) <= 12 and 1 <= int(day) <= 31):
        return ''
    return f'{year}-{month}-{day} {hour}:{minute}Z'


def read_header(data):
    """Who handled a message, from FLMsg's header lines:
    {'from': [(call, time), ...], 'edited': [(call, time), ...]}, oldest first.
    'from' lists the stations that sent or relayed it; time is like '2026-12-04 18:15Z'."""
    if isinstance(data, str):
        data = data.encode('utf-8', errors='replace')
    data = data.replace(b'\r\n', b'\n')
    form_line = re.search(rb'^<(?!flmsg>)[a-z0-9_]+>\s*$', data, re.MULTILINE)
    head = data[:form_line.start()] if form_line else data
    result = {'from': [], 'edited': []}
    for m in _FIELD_RE.finditer(head):
        name = m.group(1).decode('ascii', errors='replace')
        if name not in ('hdr_fm', 'hdr_ed') or m.group(2) is None:
            continue
        text = head[m.end():m.end() + int(m.group(2))].decode('utf-8', errors='replace')
        entries = []
        for line in text.splitlines():
            parts = line.split()
            if parts:
                entries.append((parts[0], _stamp(parts[1]) if len(parts) > 1 else ''))
        result['from' if name == 'hdr_fm' else 'edited'] = entries
    return result


def blank_summary(fields, header):
    """From / Subject / DTG for a plain FLMsg blank message (.b2s): the first station
    that sent it, the message's first line, and when it was sent (or last edited)."""
    sent = header['from'] or header['edited']
    sender, when = sent[0] if sent else ('', '')
    subject = fields.get(':sub:', '').strip()
    if not subject:
        message = fields.get(':mg:', '')
        subject = next((line.strip() for line in message.splitlines() if line.strip()), '')
    subject = re.sub(r'\s+', ' ', subject)
    if len(subject) > 90:
        subject = subject[:89].rstrip() + '\u2026'
    return {'from': sender, 'subject': subject, 'dtg': when}


TICKED, NOT_TICKED = '\u2612', '\u2610'     # ☒ and ☐


def is_ticked(fields, tag):
    """True if tick box `tag` is ticked, whichever way FLMsg saved it."""
    return tag in getattr(fields, 'ticks', ()) or fields.get(tag, '').strip().upper() in ('1', 'T', 'X', 'YES')


class RawHTML(str):
    """A value that is already HTML (e.g. the CSV table), so it isn't escaped."""


def _wrap(text, width=69, indent=0):
    """Wrap each line at `width` characters, like FLMsg's MARS layouts (later lines of
    a wrapped line indented by `indent` spaces)."""
    out = []
    for line in text.rstrip().split('\n'):
        out += textwrap.wrap(line, width, subsequent_indent=' ' * indent,
                             break_long_words=True, break_on_hyphens=False) or ['']
    return '\n'.join(out)


def _csv_table(text):
    """FLMsg shows a CSV message as a table."""
    rows = [r for r in csv.reader(io.StringIO(text.strip('\n'))) if r]
    if not rows:
        return RawHTML('')
    ncols = max(len(r) for r in rows)
    body = ''.join('<tr>' + ''.join(f'<td>{html_lib.escape(c.replace(chr(9), "     "), quote=False)}</td>'
                                    for c in r + [''] * (ncols - len(r))) + '</tr>' for r in rows)
    return RawHTML(f'<table border="1" cellpadding="4" cellspacing="0"><tbody>{body}</tbody></table>')


def _compose(key, values, as_html):
    """Forms where FLMsg builds part of the page from several fields."""
    if key == 'mars_msg':
        de, serno, prec = values.get(':de:', ''), values.get(':serno:', ''), values.get(':pre:', '')
        if de:      # 'DE <station> <serial, 4 digits>' on the line above the precedence
            values[':pre:'] = f"DE {de} {serno.zfill(4) if serno else ''}".rstrip() + '\n' + prec
        if values.get(':info:'):
            values[':to:'] = values.get(':to:', '') + '\nINFO ' + values[':info:']
    if key in ('mars_msg', 'mars_army'):
        text = _wrap(values.get(':text:', ''))
        if values.get(':subj:'):
            text = _wrap('SUBJ: ' + values[':subj:'], 69, 6) + '\n' + text
        values[':text:'] = text
    if key == 'csvform' and as_html:
        values[':mg:'] = _csv_table(values.get(':mg:', ''))
    return values


def _display_values(key, fields, as_html=False):
    """Field values as FLMsg shows them (precedence names, ticked boxes, and the
    pieces FLMsg puts together for some forms)."""
    info = FORMS.get(key, {})
    values = dict(fields)
    prec = info.get('prec')
    if prec and prec[0] in values:
        try:
            values[prec[0]] = prec[1][int(values[prec[0]])]
        except (ValueError, IndexError):
            pass
    ticked, not_ticked = info.get('ticked', TICKED), info.get('not_ticked', NOT_TICKED)
    for tag in set(getattr(fields, 'ticks', ())) | set(info.get('tick_tags', ())):
        values[tag] = ticked if is_ticked(fields, tag) else not_ticked
    return _compose(key, values, as_html)


def precedence(key, fields):
    """The precedence for forms that have one, e.g. 'PRIORITY' ('' otherwise)."""
    info = FORMS.get(key, {})
    if 'prec' in info:
        return _display_values(key, fields).get(info['prec'][0], info['prec'][1][0])
    if 'prec_text' in info:
        return fields.get(info['prec_text'], '').strip().upper()
    if 'urgent_ticks' in info:
        return 'HIGH' if any(is_ticked(fields, t) for t in info['urgent_ticks']) else ''
    return ''


def label_is_urgent(key, prec):
    """True when precedence `prec` (from precedence()) means a priority message."""
    info = FORMS.get(key, {})
    prec = (prec or '').upper()
    if 'prec' in info:
        return prec in info.get('urgent', set())
    if 'prec_text' in info:
        # MARS: R = Routine; P, O (Immediate), Z (Flash) and the like are urgent
        return bool(prec) and not prec.startswith('R')
    return prec == 'HIGH'


def is_urgent(key, fields):
    """True for messages that should be shown as priority in the list."""
    return label_is_urgent(key, precedence(key, fields))


def summary(key, fields):
    """From / Subject / DTG for the message list."""
    info = FORMS.get(key, {})
    values = _display_values(key, fields)

    def first(tags):
        for tag in tags:
            text = re.sub(r'\s+', ' ', values.get(tag, '')).strip()
            if text:
                return text
        return ''
    dtg = first(info.get('dtg', []))
    time = first(info.get('time', []))
    if dtg and time and time not in dtg:
        dtg = f'{dtg} {time}'
    subject = first(info.get('subject', []))
    if len(subject) > 90:
        subject = subject[:89].rstrip() + '\u2026'
    return {'from': first(info.get('from', [])), 'subject': subject, 'dtg': dtg}


def _template(key, kind):
    path = TEMPLATE_DIR / f'{key}.{kind}'
    return path.read_text(encoding='utf-8') if path.exists() else ''


_PLACEHOLDER = re.compile(r':[A-Za-z0-9_\[\]]+(?: [A-Za-z0-9_\[\]]+)?:')


def _fill(template, values, as_html, tick_tags=()):
    """Put each value in place of its :tag: (in one pass, so a value that happens
    to contain something like ':to:' is never replaced again). Fields that weren't
    filled in are left blank, like FLMsg does. Tick boxes that FLMsg's layout draws
    between bars or brackets (|x| or [x]) lose the bars, since they get a real box."""
    if not template:
        return ''
    for tag in tick_tags:
        template = re.sub(r'[|\[]\s*' + re.escape(tag) + r'\s*[|\]]', tag, template)

    def value_for(m):
        tag = m.group(0)
        if tag == ':TITLE:':
            return tag
        text = values.get(tag, '')
        if as_html and not isinstance(text, RawHTML):
            text = html_lib.escape(text, quote=False).replace('\n', '<br>')
        return text
    return _PLACEHOLDER.sub(value_for, template)


def _extra_fields(key, fields):
    """Fields in the message that the FLMsg layout doesn't show (so nothing is lost)."""
    used = set(_PLACEHOLDER.findall(_template(key, 'html'))) | set(FORMS.get(key, {}).get('merged', ()))
    return [(tag, value) for tag, value in _display_values(key, fields).items()
            if tag not in used and value.strip()]


def _template_for(key, kind, fields):
    """The form's layout, with FLMsg's own small changes for this message."""
    template = _template(key, kind)
    if key == 'mars_army' and not fields.get(':info:', '').strip():
        template = re.sub(r'^INFO :info:[ \t]*\n', '', template, flags=re.MULTILINE)   # FLMsg drops it
    return template


def form_html(key, fields, title=''):
    """The full FLMsg-style HTML page for a message (for View Form / Save HTML)."""
    page = _fill(_template_for(key, 'html', fields), _display_values(key, fields, True), True,
                 FORMS.get(key, {}).get('tick_tags', ()))
    extra = _extra_fields(key, fields)
    if extra:
        labels = FORMS.get(key, {}).get('labels', {})
        rows = ''.join(f'<tr><td valign="top"><b>{html_lib.escape(labels.get(t, t.strip(":")))}</b></td>'
                       f'<td>{html_lib.escape(v, quote=False).replace(chr(10), "<br>")}</td></tr>'
                       for t, v in extra)
        block = f'<p><b>Other fields in this message</b></p><table border="1" cellpadding="3" cellspacing="0">{rows}</table>'
        page = re.sub(r'(</body>)', block + r'\1', page, count=1, flags=re.IGNORECASE) \
            if re.search(r'</body>', page, re.IGNORECASE) else page + block
    return page.replace(':TITLE:', html_lib.escape(title))


def _fix_overlong_rows(body):
    """Some FLMsg layouts have a row whose cells span more columns than the rest of the
    table (ICS 309 and Net Log: 10 + 20 in a 20-column table). A browser hides this, but
    the viewer adds the extra columns as thin empty stripes. Shorten such rows' last cell
    so every row spans the same number of columns as most rows do."""
    span = re.compile(r'colspan\s*=\s*"?(\d+)"?', re.IGNORECASE)

    def fix_table(tm):
        table = tm.group(0)
        if re.search(r'<table\b', table[6:], re.IGNORECASE):
            return table            # nested tables: leave alone
        rows = re.findall(r'<tr\b.*?(?=<tr\b|</table>)', table, re.IGNORECASE | re.DOTALL)

        def width(row):
            cells = re.findall(r'<t[dh]\b[^>]*>', row, re.IGNORECASE)
            return sum(int(span.search(c).group(1)) if span.search(c) else 1 for c in cells), cells
        totals = [width(r)[0] for r in rows]
        if not totals:
            return table
        usual = max(set(totals), key=totals.count)
        for row, total in zip(rows, totals):
            if total <= usual:
                continue
            cells = width(row)[1]
            last = cells[-1]
            m = span.search(last)
            if not m or int(m.group(1)) - (total - usual) < 1:
                continue
            new_last = span.sub(f'colspan={int(m.group(1)) - (total - usual)}', last, count=1)
            fixed = row[::-1].replace(last[::-1], new_last[::-1], 1)[::-1]
            table = table.replace(row, fixed, 1)
        return table
    return re.sub(r'<table\b.*?</table>', fix_table, body, flags=re.IGNORECASE | re.DOTALL)


def form_body(key, fields):
    """The form for the message pane: FLMsg's layout without the page wrapper, sized to
    fit the pane, and without FLMsg's own colours so it follows the app theme."""
    body = form_html(key, fields)
    # Keep only the content (some FLMsg templates have no <body> tag at all)
    body = re.sub(r'<!DOCTYPE[^>]*>|</?html[^>]*>|</?head[^>]*>|</?body[^>]*>|<meta[^>]*>',
                  '', body, flags=re.IGNORECASE)
    body = re.sub(r'<title>.*?</title>', '', body, flags=re.IGNORECASE | re.DOTALL)
    # Fixed sizes in pixels: FLMsg's 1000px widths would make the pane scroll sideways,
    # and tall empty rows waste space. Percentages are left alone.
    fixed = r'("\d+(?:px)?"|\'\d+(?:px)?\'|\d+(?:px)?(?=[\s>]))'
    body = re.sub(r'\sheight\s*=\s*' + fixed, '', body, flags=re.IGNORECASE)

    def page_width(m):     # only page-wide tables (500px or more) become 100%
        return 'width="100%"' if int(re.sub(r'\D', '', m.group(1))) >= 500 else m.group(0)
    body = re.sub(r'width\s*=\s*' + fixed, page_width, body, flags=re.IGNORECASE)

    def page_style_width(m):   # same for widths in a style: only page-wide ones (as px, in, cm)
        size, unit = float(m.group(1)), m.group(2).lower()
        page_wide = {'px': 500, 'in': 6, 'cm': 15}[unit]
        return 'width:100%' if size >= page_wide else m.group(0)
    body = re.sub(r'width\s*:\s*(\d+(?:\.\d+)?)\s*(px|in|cm)', page_style_width, body, flags=re.IGNORECASE)
    # Qt's viewer ignores a width given only in a style (style="WIDTH: 100%", as in the
    # Radiogram), which squeezed the form to a narrow strip: copy it to a width attribute
    def style_width(m):
        tag = m.group(0)
        width = re.search(r'width\s*:\s*(\d+%)', tag, re.IGNORECASE)
        if not width or re.search(r'\swidth\s*=', tag, re.IGNORECASE):
            return tag
        return tag[:-1] + f' width="{width.group(1)}">'
    body = re.sub(r'<(?:table|td|th)\b[^>]*>', style_width, body, flags=re.IGNORECASE)
    # Column widths in pixels (HICS 203: 302 + 165 + 153 + 287) are wider than the pane
    # with its padding, which adds a sideways scroll bar: turn them into percentages
    def colgroup_percent(m):
        group = m.group(0)
        widths = [int(w) for w in re.findall(r'<col\b[^>]*\swidth\s*=\s*"?(\d+)"?(?![\d%])', group, re.IGNORECASE)]
        total = sum(widths)
        if not total:
            return group
        return re.sub(r'(<col\b[^>]*\swidth\s*=\s*)"?(\d+)"?(?![\d%])',
                      lambda c: f'{c.group(1)}"{int(c.group(2)) * 100 // total}%"', group, flags=re.IGNORECASE)
    body = re.sub(r'<colgroup\b.*?</colgroup>', colgroup_percent, body, flags=re.IGNORECASE | re.DOTALL)
    body = _fix_overlong_rows(body)
    # Column percentages that add up to a little over 100% (ICS 205A, 206, 216, HICS 213)
    # gave a 1-2 pixel sideways scroll bar: let full-width tables use 99%
    body = re.sub(r'(<table\b[^>]*\swidth\s*=\s*)"?100%"?', r'\1"99%"', body, flags=re.IGNORECASE)
    # Forms whose cell lines are drawn by style classes (which the viewer can't show):
    # give their tables ordinary grid lines instead
    if FORMS.get(key, {}).get('grid_lines'):
        body = re.sub(r'(<table\b[^>]*?)\sborder\s*=\s*"?0"?', r'\1 border="1"', body, flags=re.IGNORECASE)
        body = re.sub(r'<table\b(?![^>]*\sborder\s*=)', '<table border="1"', body, flags=re.IGNORECASE)
        body = re.sub(r'(<table\b[^>]*?)\scellpadding\s*=\s*"?0"?', r'\1 cellpadding="3"', body, flags=re.IGNORECASE)
    # Text FLMsg hides by colouring it white (a template version mark in Severe Weather)
    # would show once colours are dropped, so remove it first
    body = re.sub(r'<span[^>]*color\s*:\s*(?:white|#fff(?:fff)?)\b[^>]*>.*?</span>', '', body,
                  flags=re.IGNORECASE | re.DOTALL)
    # Colours: drop FLMsg's backgrounds and text colours (they clash with Dark theme)
    body = re.sub(r'\s(?:bgcolor|color)\s*=\s*("[^"]*"|\'[^\']*\'|[^\s>]+)', '', body, flags=re.IGNORECASE)
    body = re.sub(r'(?<![-\w])(?:background(?:-color)?|color)\s*:\s*[^;"}]+;?', '', body, flags=re.IGNORECASE)
    return body


def form_text(key, fields):
    """The form as plain text, using FLMsg's text layout."""
    return _fill(_template_for(key, 'txt', fields), _display_values(key, fields), False,
                 FORMS.get(key, {}).get('tick_tags', ()))
