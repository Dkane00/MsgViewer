# Copyright (c) 2026 David Kane W6MZT
# Co-authored by Claude Opus 5.5 (Anthropic)
#
# Licensed under the GNU General Public License v3.0.
"""Winlink messages received by Pat (getpat.io), and the Winlink Standard Forms.

Pat keeps each message as one file in its mailbox folder:
    <Pat data folder>/mailbox/<CALLSIGN>/in/<MID>.b2f       (received)
    <Pat data folder>/mailbox/<CALLSIGN>/archive/<MID>.b2f  (archived)
The data folder is ~/.local/share/pat on Linux, %LOCALAPPDATA%\\pat on Windows and
~/Library/Application Support/pat on macOS.

A .b2f file is a Winlink (B2F) message: header lines ("Subject: ..."), a blank line, the
body (its length is in the "Body:" header), then each attachment ("File: <size> <name>"
headers), each followed by CR LF.

A Winlink form message is an ordinary message whose body is already readable text, plus
an XML attachment (RMS_Express_Form_*.xml) holding the form's answers and the name of
the form's "viewer" page (<display_form>). Pat shows the form by putting the answers into
that viewer page from its Standard_Forms folder, where every {var name} becomes the answer
called "name". MsgViewer does the same for View Form. The forms are read from Pat's
folder, not copied into MsgViewer: they belong to the Winlink Development Team, and this
way every form Pat has (and every update Pat downloads) works.
"""
import html
import os
import re
import xml.etree.ElementTree as ET
from pathlib import Path

B2F_EXTENSION = '.b2f'
EMAIL = 'Winlink Email'
OTHER_FORMS = 'Winlink: Other forms'
RECEIVED_FOLDERS = ('in', 'archive')

# Winlink Express marks precedence in the subject: //WL2K R/ (Routine), P/ (Priority),
# O/ (Immediate) and Z/ (Flash)
SUBJECT_PRECEDENCE = {'R': 'Routine', 'P': 'Priority', 'O': 'Immediate', 'Z': 'Flash'}


# ---------------------------------------------------------------------------- where Pat keeps things
def pat_data_dir():
    """Pat's data folder for this computer (it may not exist)."""
    if os.name == 'nt':
        base = os.environ.get('LOCALAPPDATA') or str(Path.home() / 'AppData' / 'Local')
        return Path(base) / 'pat'
    if os.uname().sysname == 'Darwin':
        return Path.home() / 'Library' / 'Application Support' / 'pat'
    base = os.environ.get('XDG_DATA_HOME') or str(Path.home() / '.local' / 'share')
    return Path(base) / 'pat'


# Folders chosen in Folder Settings; None means Pat's usual place (see configure())
_chosen = {'mailbox': None, 'forms': None}


def configure(mailbox=None, forms=None):
    """Use the Pat mailbox and forms folders picked in Folder Settings. None (or empty)
    means Pat's usual place."""
    _chosen['mailbox'] = Path(mailbox) if mailbox else None
    _chosen['forms'] = Path(forms) if forms else None


def default_mailbox_dir():
    return pat_data_dir() / 'mailbox'


def default_forms_dir():
    return pat_data_dir() / 'Standard_Forms'


def mailbox_dir():
    return _chosen['mailbox'] or default_mailbox_dir()


def forms_dir():
    return _chosen['forms'] or default_forms_dir()


def received_folders():
    """Every folder that holds received messages: in/ and archive/ for each callsign.
    The mailbox folder may also be picked one level down (a callsign's folder) or be an
    in/ or archive/ folder itself."""
    root = mailbox_dir()
    if not root.is_dir():
        return []
    if root.name.lower() in RECEIVED_FOLDERS:
        return [root]
    # in/ and archive/ right here (a callsign's folder, or the old Pat layout, which can
    # sit empty next to the callsign folders), then those of each callsign folder
    found = [root / name for name in RECEIVED_FOLDERS if (root / name).is_dir()]
    skip = set(RECEIVED_FOLDERS) | {'out', 'sent'}
    for box in sorted(p for p in root.iterdir() if p.is_dir() and p.name.lower() not in skip):
        for name in RECEIVED_FOLDERS:
            folder = box / name
            if folder.is_dir():
                found.append(folder)
    return found


def is_b2f(path):
    return Path(path).suffix.lower() == B2F_EXTENSION


# ---------------------------------------------------------------------------- reading a message
class Message:
    """One Winlink message: headers, body text and attachments."""

    def __init__(self, headers, body, files):
        self.headers = headers          # list of (name, value), in file order
        self.body = body                # text
        self.files = files              # list of (name, bytes)

    def header(self, name, default=''):
        for key, value in self.headers:
            if key.lower() == name.lower():
                return value
        return default

    def all(self, name):
        return [v for k, v in self.headers if k.lower() == name.lower()]

    def form_xml(self):
        """The form's XML attachment (bytes), or None for a plain email."""
        for name, data in self.files:
            if name.lower().endswith('.xml') and b'RMS_Express_Form' in data[:2000]:
                return data
        return None

    def other_files(self):
        xml_data = self.form_xml()
        return [(n, d) for n, d in self.files if d is not xml_data]


def _decode(data, charset):
    for enc in ('utf-8', charset or 'iso-8859-1', 'iso-8859-1'):
        try:
            return data.decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
    return data.decode('iso-8859-1', errors='replace')


def read_message(data):
    """Parse a .b2f file's bytes into a Message."""
    head, sep, rest = data.partition(b'\r\n\r\n')
    if not sep:
        head, sep, rest = data.partition(b'\n\n')
    headers = []
    for line in head.decode('iso-8859-1').splitlines():
        if ':' in line:
            key, value = line.split(':', 1)
            headers.append((key.strip(), value.strip()))
    msg = Message(headers, '', [])
    charset = ''
    match = re.search(r'charset=([\w.-]+)', msg.header('Content-Type'), re.I)
    if match:
        charset = match.group(1)
    try:
        body_len = int(msg.header('Body', '0') or 0)
    except ValueError:
        body_len = len(rest)
    msg.body = _decode(rest[:body_len], charset).replace('\r\n', '\n').replace('\r', '\n')
    pos = body_len
    for value in msg.all('File'):
        size, _, name = value.partition(' ')
        try:
            size = int(size)
        except ValueError:
            break
        if rest[pos:pos + 2] == b'\r\n':
            pos += 2
        msg.files.append((name.strip(), rest[pos:pos + size]))
        pos += size
    return msg


def read_file(path):
    return read_message(Path(path).read_bytes())


def with_new_body(data, body_text):
    """A copy of a .b2f message (bytes) with its body replaced by body_text: the headers
    and attachments are kept, the Body: length is updated. Used to save a signed copy."""
    sep = b'\r\n\r\n'
    head, found, rest = data.partition(sep)
    if not found:
        raise ValueError("not a Winlink message (no end of headers)")
    old_len = 0
    lines = head.split(b'\r\n')
    for line in lines:
        if line.lower().startswith(b'body:'):
            try:
                old_len = int(line.split(b':', 1)[1].strip() or 0)
            except ValueError:
                pass
    try:
        new_body = body_text.replace('\r\n', '\n').replace('\n', '\r\n').encode('iso-8859-1')
        charset = None
    except UnicodeEncodeError:
        new_body = body_text.replace('\r\n', '\n').replace('\n', '\r\n').encode('utf-8')
        charset = b'Content-Type: text/plain; charset=UTF-8'
    out = []
    for line in lines:
        key = line.split(b':', 1)[0].strip().lower()
        if key == b'body':
            line = b'Body: %d' % len(new_body)
        elif key == b'content-type' and charset:
            line, charset = charset, None
        out.append(line)
    if charset:
        out.append(charset)
    return b'\r\n'.join(out) + sep + new_body + rest[old_len:]


def read_form(xml_data):
    """(parameters, variables) from a form's XML attachment; variables keep their order."""
    params, variables = {}, []
    try:
        root = ET.fromstring(xml_data.lstrip(b'\xef\xbb\xbf'))
    except ET.ParseError:
        return params, variables
    for child in root:
        if child.tag == 'form_parameters':
            params = {n.tag: (n.text or '').strip() for n in child}
        elif child.tag == 'variables':
            variables = [(n.tag, n.text or '') for n in child]
    return params, variables


# ---------------------------------------------------------------------------- the Standard Forms
class Form:
    """A Winlink form found in Pat's Standard_Forms folder."""

    def __init__(self, name, category, viewer_path):
        self.name = name              # e.g. "ICS213 General Message"
        self.category = category      # e.g. "ICS USA Forms" (the top folder)
        self.viewer_path = viewer_path


_catalog_cache = {}


def catalog():
    """Viewer file name (lower case) -> Form, for every form in Pat's forms folder."""
    root = forms_dir()
    try:
        stamp = (str(root), root.stat().st_mtime, (root / 'Standard_Forms_Version.dat').stat().st_mtime)
    except OSError:
        stamp = (str(root), None, None)
    if _catalog_cache.get('stamp') == stamp:
        return _catalog_cache['forms']
    forms, html_files = {}, {}
    if root.is_dir():
        for path in root.rglob('*'):
            if path.suffix.lower() in ('.html', '.htm'):
                html_files.setdefault(path.name.lower(), path)
        for path in sorted(root.rglob('*')):
            if path.suffix.lower() not in ('.txt', '.0'):
                continue
            try:
                text = path.read_text(encoding='utf-8-sig', errors='replace')
            except OSError:
                continue
            match = re.search(r'^Form:\s*(.+)$', text, re.MULTILINE | re.IGNORECASE)
            if not match:
                continue
            names = [n.strip() for n in match.group(1).split(',')]
            viewer = names[1] if len(names) > 1 and names[1] else names[0]
            viewer_path = html_files.get(viewer.lower()) or html_files.get(viewer.lower() + '.html')
            if not viewer_path:
                continue
            rel = path.relative_to(root)
            category = rel.parts[0] if len(rel.parts) > 1 else 'Other'
            forms.setdefault(viewer_path.name.lower(), Form(path.stem, category, viewer_path))
        # A viewer named in a message but not in any template still shows (its folder's name)
        for name, path in html_files.items():
            if 'viewer' in name and name not in forms:
                rel = path.relative_to(root)
                category = rel.parts[0] if len(rel.parts) > 1 else 'Other'
                forms[name] = Form(re.sub(r'[_ ]?viewer$', '', path.stem, flags=re.I), category, path)
    _catalog_cache.update(stamp=stamp, forms=forms)
    return forms


def find_form(display_form):
    if not display_form:
        return None
    name = Path(display_form.replace('\\', '/')).name.lower()
    forms = catalog()
    return forms.get(name) or forms.get(name + '.html')


def categories():
    """The forms folder's top-level folders that hold forms, sorted."""
    return sorted({f.category for f in catalog().values()})


def filter_name(category):
    return f"Winlink: {category}"


def filter_names():
    """The Winlink names in the Filters window."""
    return [EMAIL] + [filter_name(c) for c in categories()] + [OTHER_FORMS]


# ---------------------------------------------------------------------------- list information
def _sender(msg):
    sender = msg.header('From')
    return sender[5:] if sender.upper().startswith('SMTP:') else sender


def precedence(msg):
    """'Routine', 'Priority', 'Immediate' or 'Flash'."""
    for name in ('X-Wl2kprecedence', 'X-Marsprecedence'):
        value = msg.header(name).strip().title()
        if value in ('Routine', 'Priority', 'Immediate', 'Flash'):
            return value
    match = re.match(r'\s*//\s*WL2K\s+([RPOZ])\s*/', msg.header('Subject'), re.I)
    return SUBJECT_PRECEDENCE[match.group(1).upper()] if match else 'Routine'


def is_urgent(prec_label):
    return prec_label in ('Priority', 'Immediate', 'Flash')


def form_of(msg):
    """The Form for a form message, None if it isn't one or the form isn't installed."""
    xml_data = msg.form_xml()
    if xml_data is None:
        return None
    params, _ = read_form(xml_data)
    return find_form(params.get('display_form', ''))


def form_type(path):
    """The Filters name for a .b2f file: Winlink Email, or Winlink: <forms folder>."""
    try:
        msg = read_file(path)
    except OSError:
        return EMAIL
    if msg.form_xml() is None:
        return EMAIL
    form = form_of(msg)
    return filter_name(form.category) if form else OTHER_FORMS


def _date(msg):
    """Winlink dates are UTC, written 2026/12/01 16:38."""
    value = msg.header('Date')
    match = re.match(r'(\d{4})/(\d\d)/(\d\d)\s+(\d\d):(\d\d)', value)
    return f"{match.group(1)}-{match.group(2)}-{match.group(3)} {match.group(4)}:{match.group(5)}Z" if match else value


def _form_label(msg):
    xml_data = msg.form_xml()
    if xml_data is None:
        return 'Winlink Email'
    form = form_of(msg)
    if form:
        return f"Winlink: {form.name}"
    params, _ = read_form(xml_data)
    name = re.sub(r'[_ ]?viewer$', '', Path(params.get('display_form', 'form')).stem, flags=re.I)
    return f"Winlink: {name.replace('_', ' ')}"


def summary(path):
    """From / Subject / DTG for the message list, plus the Form Type column text."""
    msg = read_file(path)
    # The //WL2K P/ precedence marker shows in the Prec / Pin column instead
    subject = re.sub(r'^\s*//\s*WL2K\s+[RPOZ]\s*/\s*', '', msg.header('Subject'), flags=re.I)
    return {'from': _sender(msg), 'subject': subject, 'dtg': _date(msg),
            'form': _form_label(msg)}


def title(path):
    msg = read_file(path)
    form = form_of(msg)
    if form:
        return f"Winlink {form.name}"
    return 'Winlink Form' if msg.form_xml() is not None else 'Winlink Email'


# ---------------------------------------------------------------------------- the message view
def _esc(text):
    return html.escape(text or '').replace('\n', '<br>')


def _size(n):
    return f"{n} bytes" if n < 1024 else f"{n / 1024:.1f} KB"


def message_body(path, colors):
    """HTML for the message pane: the details, the text, any attachments, and for a form
    message the form's answers."""
    msg = read_file(path)
    c = colors
    prec = precedence(msg)
    rows = [('From', _sender(msg)), ('To', ', '.join(msg.all('To'))),
            ('Cc', ', '.join(msg.all('Cc'))), ('Date', _date(msg)),
            ('Subject', msg.header('Subject'))]
    if prec != 'Routine':
        rows.append(('Precedence', f"<span style='color:{c['status_red']}; font-weight:bold;'>{prec}</span>"))
    if msg.header('Mbo'):
        rows.append(('Mailbox', msg.header('Mbo')))
    rows.append(('Message ID', msg.header('Mid')))
    out = ["<table cellspacing='0' cellpadding='2'>"]
    for label, value in rows:
        if value:
            shown = value if label == 'Precedence' else _esc(value)
            out.append(f"<tr><td><b>{label}:</b></td><td>{shown}</td></tr>")
    out.append("</table><br>")
    out.append(f"<pre style='font-family: monospace; white-space: pre-wrap;'>{html.escape(msg.body.rstrip())}</pre>")

    xml_data = msg.form_xml()
    others = msg.other_files()
    if others:
        out.append("<p><b>Attachments:</b></p><ul>")
        for name, data in others:
            out.append(f"<li>{_esc(name)} ({_size(len(data))})</li>")
        out.append("</ul>")
    if xml_data is not None:
        params, variables = read_form(xml_data)
        form = find_form(params.get('display_form', ''))
        heading = f"Form: {form.name}" if form else "Form"
        out.append(f"<p style='color:{c['accent']}; font-weight:bold; font-size: 13pt;'>{_esc(heading)}</p>")
        if form:
            out.append(f"<p>Click <b>View Form</b> to see it laid out by the Winlink form "
                       f"({_esc(form.category)}).</p>")
        else:
            out.append(f"<p style='color:{c['status_red']};'>Pat's forms folder doesn't have this form's viewer "
                       f"({_esc(params.get('display_form', '?'))}), so only its answers can be shown. "
                       f"Updating the forms in Pat (Forms, Update) may add it.</p>")
        out.append("<table cellspacing='0' cellpadding='2'>")
        for name, value in variables:
            if value.strip():
                out.append(f"<tr><td valign='top' style='color:{c['status_gray']};'>{_esc(name)}</td>"
                           f"<td>{_esc(value.strip())}</td></tr>")
        out.append("</table>")
    return ''.join(out)


def filled_viewer(path, extra_html=''):
    """The form's Winlink viewer page with the message's answers filled in (for View Form),
    or None when it isn't a form message or Pat doesn't have the viewer. extra_html (the
    note and tags) goes at the end of the page."""
    msg = read_file(path)
    xml_data = msg.form_xml()
    if xml_data is None:
        return None
    params, variables = read_form(xml_data)
    form = find_form(params.get('display_form', ''))
    if not form:
        return None
    page = form.viewer_path.read_bytes().lstrip(b'\xef\xbb\xbf').decode('utf-8', errors='replace')
    tags = {
        'FormFolder': form.viewer_path.parent.as_uri(),
        'MsgSender': _sender(msg),
        'MsgFrom': _sender(msg),
        'MsgTo': ', '.join(msg.all('To')),
        'MsgCc': ', '.join(msg.all('Cc')),
        'MsgSubject': msg.header('Subject'),
        'MsgP2P': '',
        'MsgIsReply': 'False',
        'MsgIsForward': 'False',
        'MsgIsAcknowledgement': 'False',
    }
    for key, value in tags.items():
        page = re.sub(r'\{\s*' + key + r'\s*\}', lambda m, v=value: v, page, flags=re.I)
    answers = {key.lower(): value for key, value in tags.items() if key != 'FormFolder'}
    answers.update({name.lower(): value for name, value in variables})

    def var(m):
        return answers.get(m.group(1).lower(), '')
    page = re.sub(r'\{\s*var\s+([\w-]+)\s*\}', var, page, flags=re.I)
    if extra_html:
        if re.search(r'</body>', page, re.I):
            page = re.sub(r'</body>', lambda m: extra_html + '</body>', page, count=1, flags=re.I)
        else:
            page += extra_html
    return page
