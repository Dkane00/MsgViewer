#!/usr/bin/env python3
"""Copy FLMsg's built-in form layouts (HTML and plain-text templates) out of the
FLMsg source code into flmsgviewer3_8_Share/flmsg_forms/.

FLMsg is by David Freese, W1HKJ, and is GPL-3.0-or-later, the same licence as
FLMsgViewer, so its templates can be reused here (with credit).

Usage:  python3 tools/extract_flmsg_forms.py /path/to/flmsg-4.0.24.02
Run it again after a new FLMsg version to pick up changed forms.
"""
import json
import re
import sys
from pathlib import Path

# key: (form name, header tag in the file, file extensions, source file, html var, text var)
FORMS = {
    'ics203':     ('ICS 203 Organization Assignment List', 'ics203', ['.203'], 'ics/ics203_templates.cxx', 'ics203_html_template', 'ics203_text_template'),
    'ics205':     ('ICS 205 Radio Communications Plan', 'ics205', ['.205'], 'ics/ics205_templates.cxx', 'ics205_html_template', 'ics205_text_template'),
    'ics205a':    ('ICS 205A Communications List', 'ics205a', ['.25a'], 'ics/ics205a_templates.cxx', 'ics205a_html_template', 'ics205a_text_template'),
    'ics206':     ('ICS 206 Medical Plan', 'ics206', ['.206'], 'ics/ics206_templates.cxx', 'ics206_html_template', 'ics206_text_template'),
    'ics213':     ('ICS 213 General Message', 'ics213', ['.213'], 'ics/ics213_templates.cxx', 'ics213_html_template', 'ics213_text_template'),
    'ics214':     ('ICS 214 Activity Log', 'ics214', ['.214'], 'ics/ics214_templates.cxx', 'ics214_html_template', 'ics214_text_template'),
    'ics216':     ('ICS 216 Radio Requirements Worksheet', 'ics216', ['.216'], 'ics/ics216_templates.cxx', 'ics216_html_template', 'ics216_text_template'),
    'ics309':     ('ICS 309 Communications Log', 'ics309', ['.309'], 'ics/ics309_templates.cxx', 'ics309_html_template', 'ics309_text_template'),
    'hics203':    ('HICS 203 Organization Assignment List', 'hics203', ['.h203'], 'hics/hics203_templates.cxx', 'hics203_html_template', 'hics203_text_template'),
    'hics206':    ('HICS 206 Staff Medical Plan', 'hics206', ['.h206'], 'hics/hics206_templates.cxx', 'hics206_html_template', 'hics206_text_template'),
    'hics213':    ('HICS 213 Incident Message Form', 'hics213', ['.h213'], 'hics/hics213_templates.cxx', 'hics213_html_template', 'hics213_text_template'),
    'hics214':    ('HICS 214 Operational Log', 'hics214', ['.h214'], 'hics/hics214_templates.cxx', 'hics214_html_template', 'hics214_text_template'),
    'radiogram':  ('Radiogram (ARRL NTS)', 'radiogram', ['.m2s'], 'radiogram/radiogram_templates.cxx', 'rg_html_template', 'rg_txt_template'),
    'iaru':       ('IARU Message', 'iaru', ['.i2s'], 'iaru/iaru_templates.cxx', 'iaru_html_template', 'iaru_txt_template'),
    'netlog':     ('Net Log (ICS 309 style)', 'netlog', ['.fnet'], 'ham_forms/netlog_templates.cxx', 'netlog_html_template', 'netlog_text_template'),
    'plaintext':  ('Plaintext Message', 'plaintext', ['.p2s'], 'plaintext/plaintext_templates.cxx', 'pt_html_template', 'pt_txt_template'),
    'csvform':    ('CSV Spreadsheet', 'csvform', ['.c2s'], 'csv/csv_templates.cxx', 'csv_html_template', 'csv_txt_template'),
    'mars_daily': ('MARS Daily Report', 'mars_daily', ['.mds'], 'mars/mars_templates.cxx', 'mars_daily_html_template', 'mars_daily_text_template'),
    'mars_ineei': ('MARS IN/EEI Report', 'mars_ineei', ['.mis'], 'mars/mars_templates.cxx', 'mars_ineei_html_template', 'mars_ineei_text_template'),
    'mars_net':   ('MARS Net Report', 'mars_net', ['.mns'], 'mars/mars_templates.cxx', 'mars_net_html_template', 'mars_net_text_template'),
    'mars_army':  ('MARS Army Message', 'mars_army', ['.nas'], 'mars/mars_templates.cxx', 'mars_army_html_template', 'mars_army_text_template'),
    'mars_msg':   ('MARS Message', 'mars_msg', ['.msg'], 'mars/mars_templates.cxx', 'mars_msg_html_template', 'mars_msg_text_template'),
    'nhc_wx':     ('Hurricane Report (NHC)', 'nhc_wx', ['.w2s'], 'wx/hurricane_template.cxx', 'wxhc_html_template', 'wxhc_text_template'),
    'severe_wx':  ('Severe Weather Report', 'severe_wx', ['.s2s'], 'wx/severe_wx_template.cxx', 'severe_wx_html_template', 'severe_wx_text_template'),
    'storm_wx':   ('Storm Report', 'storm_wx', ['.fstm2s'], 'wx/storm_report_template.cxx', 'storm_html_template', 'storm_text_template'),
    'cap105':     ('CAP 105 Radio Message', 'cap105', ['.c105f'], 'cap/cap_templates.cxx', 'cap105_html_template', 'cap105_txt_template'),
    'cap110':     ('CAP 110 Communications Log', 'cap110', ['.c110f'], 'cap/cap_templates.cxx', 'cap110_html_template', 'cap110_text_template'),
    'f126':       ('RAFAC F126 Radio Message', 'f126', ['.f126f'], 'cap/rafac_templates.cxx', 'f126_html_template', 'f126_txt_template'),
}

ESCAPES = {'n': '\n', 't': '\t', '"': '"', '\\': '\\', "'": "'", 'r': '\r', '0': ''}


def c_string(source, name):
    """The value of `const char name[] = "..." "...";` with C escapes decoded."""
    start = re.search(r'const\s+char\s+' + re.escape(name) + r'\s*\[\s*\]\s*=', source)
    if not start:
        raise KeyError(name)
    i = start.end()
    out = []
    in_str = False
    while i < len(source):
        ch = source[i]
        if not in_str:
            if ch == '"':
                in_str = True
            elif ch == ';':
                break
            i += 1
            continue
        if ch == '\\':
            nxt = source[i + 1]
            if nxt == '\n':            # line continuation inside the string
                i += 2
                continue
            out.append(ESCAPES.get(nxt, nxt))
            i += 2
            continue
        if ch == '"':
            in_str = False
            i += 1
            continue
        out.append(ch)
        i += 1
    return ''.join(out)


def main():
    flmsg = Path(sys.argv[1]) / 'src'
    out_dir = Path(__file__).resolve().parent.parent / 'flmsgviewer3_8_Share' / 'flmsg_forms'
    out_dir.mkdir(exist_ok=True)
    version = (Path(sys.argv[1]) / 'configure.ac').read_text(errors='replace')
    m = re.search(r'FLMSG_(?:MAJOR|VERSION).*?\[(\d+)\]', version)
    index = {}
    for key, (name, header, exts, src, html_var, text_var) in FORMS.items():
        source = (flmsg / src).read_text(encoding='utf-8', errors='replace')
        html = c_string(source, html_var)
        text = c_string(source, text_var)
        (out_dir / f'{key}.html').write_text(html, encoding='utf-8')
        (out_dir / f'{key}.txt').write_text(text, encoding='utf-8')
        tags = sorted(set(re.findall(r':[A-Za-z0-9_\[\]]+:', html + text)) - {':TITLE:'})
        index[key] = {'name': name, 'header': header, 'extensions': exts, 'tags': len(tags)}
        print(f'{key:11} {len(html):6} html  {len(text):5} text  {len(tags):4} fields')
    (out_dir / 'README.md').write_text(
        "# FLMsg form templates\n\n"
        "These HTML and plain-text form layouts are copied unchanged from FLMsg\n"
        "(`src/*/*_templates.cxx`) by `tools/extract_flmsg_forms.py`.\n\n"
        "FLMsg is Copyright (C) David Freese, W1HKJ, and others, and is free software\n"
        "under the GNU General Public License version 3 or later, the same licence\n"
        "as FLMsgViewer. Each `:tag:` in a template is replaced with that field's\n"
        "value from the message file, the same way FLMsg makes its own HTML view.\n",
        encoding='utf-8')


if __name__ == '__main__':
    main()
