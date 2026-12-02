"""Working out what kind of form a message file holds.

file_processor.py (the folder scan) and flmsgviewer.py (the message display) both use
detect_form_type(), so a file always gets the same form type in the list and in the
display.
"""
import re
from pathlib import Path

# AmRRON custom forms, matched on the form file name inside the message
# (e.g. "CUSTOM_FORM,amrron_statrep_V5.1.html"). Any 5.x version is accepted.
CUSTOM_FORMS = [
    ('blank_form_v5.', 'AmRRON Blank'),
    ('sitrep_v5.', 'SitRep'),
    ('statrep_v5.', 'StatRep'),
    ('spotrep_v5.', 'SpotRep'),
]

# Other flmsg forms, by file extension
EXTENSION_FORMS = {
    '.b2s': 'B2s Blank',
    '.213': 'ICS 213 Form',
    '.k2s': 'K2s Form',
    '.25a': 'ICS 25a Form',
    '.309': 'ICS 309 Form',
    '.w2s': 'W2s Form',
    '.s2s': 'S2s Form',
    '.html': 'HTML Form',
}

# Precedence codes. The SpotRep uses the military letters O (Immediate) and Z (Flash).
PRECEDENCE = {
    'R': 'Routine',
    'P': 'Priority',
    'I': 'Immediate',
    'F': 'Flash',
    'O': 'Immediate',
    'Z': 'Flash',
}

# Forms whose L03 field is a precedence (so non-Routine ones are shown as priority)
FORMS_WITH_PRECEDENCE = ['AmRRON Blank', 'B2s Blank', 'SitRep', 'SpotRep']


def detect_form_type(content, file_path):
    """Return the form type name for a message, e.g. 'StatRep' or 'ICS 213 Form'."""
    suffix = Path(file_path).suffix.lower()
    if suffix == '.b2s':
        return 'B2s Blank'
    lowered = (content or '').lower()
    for marker, form_type in CUSTOM_FORMS:
        if marker in lowered:
            return form_type
    return EXTENSION_FORMS.get(suffix, 'Unknown')


def precedence_label(content):
    """'Routine', 'Priority', 'Immediate' or 'Flash' from the form's L03 line
    (Routine when there isn't one)."""
    match = re.search(r'^L03\s*,\s*([A-Za-z])\s*$', content or '', re.MULTILINE)
    code = match.group(1).upper() if match else 'R'
    return PRECEDENCE.get(code, 'Routine')
