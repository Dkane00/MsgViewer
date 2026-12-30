"""Working out what kind of form a message file holds.

file_processor.py (the folder scan) and msgviewer.py (the message display) both use
detect_form_type(), so a file always gets the same form type in the list and in the
display.
"""
import re
from pathlib import Path

import flmsg_forms
import mcforms
import winlink
import wrap_files

# AmRRON custom forms, matched on the form file name inside the message
# (e.g. "CUSTOM_FORM,amrron_statrep_V5.1.html"). Any 5.x version is accepted.
CUSTOM_FORMS = [
    # MAGNET custom forms (e.g. "CUSTOM_FORM,magnet_sitrep_v1.1.2.html"); any 1.x version
    ('magnet_general_v1.', 'MAGNET General'),
    ('magnet_sitrep_v1.', 'MAGNET SitRep'),
    ('magnet_statrep_v1.', 'MAGNET StatRep'),
    ('blank_form_v5.', 'AmRRON Blank'),
    ('sitrep_v5.', 'SitRep'),
    ('statrep_v5.', 'StatRep'),
    ('spotrep_v5.', 'SpotRep'),
]

# Other files, by extension (FLMsg's built-in forms are in flmsg_forms.py)
EXTENSION_FORMS = {
    '.b2s': 'B2s Blank',
    '.k2s': 'K2s Form',      # a custom form that isn't one of the AmRRON ones above
    '.html': 'HTML Form',
}

# The form types offered in the Filters window, in groups, in the order shown there
FILTER_GROUPS = [
    ('AmRRON / Custom', ['SitRep', 'StatRep', 'SpotRep', 'AmRRON Blank', 'B2s Blank',
                         'K2s Form', 'HTML Form']),
    ('MAGNET', ['MAGNET General', 'MAGNET SitRep', 'MAGNET StatRep']),
    ('ICS', ['ICS 203', 'ICS 205', 'ICS 205A', 'ICS 206', 'ICS 213', 'ICS 214',
             'ICS 216', 'ICS 309']),
    ('HICS', ['HICS 203', 'HICS 206', 'HICS 213', 'HICS 214']),
    ('Ham', ['Radiogram', 'IARU Message', 'Net Log', 'Plaintext', 'CSV']),
    ('MARS', ['MARS Daily', 'MARS IN/EEI', 'MARS Net', 'MARS Army', 'MARS Message']),
    ('Weather', ['Hurricane Report', 'Severe Weather', 'Storm Report']),
    ('CAP / RAFAC', ['CAP 105', 'CAP 110', 'RAFAC F126']),
    ('MCForms (JS8Spotter)', mcforms.FILTER_NAMES),
    # From the folders of Pat's Standard_Forms, so it follows Pat's form updates
    ('Winlink (Pat)', winlink.filter_names()),
]
FILTER_FORM_TYPES = [name for _, names in FILTER_GROUPS for name in names]


def refresh_winlink_filters():
    """Rebuild the Winlink (Pat) names after the Pat forms folder changes. The lists are
    changed in place, so modules that imported them see the new names."""
    for i, (group, _) in enumerate(FILTER_GROUPS):
        if group == 'Winlink (Pat)':
            FILTER_GROUPS[i] = (group, winlink.filter_names())
    FILTER_FORM_TYPES[:] = [name for _, names in FILTER_GROUPS for name in names]
    for name in winlink.filter_names():
        FILTER_TOOLTIPS.setdefault(name, 'Winlink form messages using the forms in Pat\'s "'
                                   + name.split(': ', 1)[-1] + '" folder')

# Hover text for form types whose name doesn't say enough
FILTER_TOOLTIPS = dict(mcforms.FILTER_TOOLTIPS)
FILTER_TOOLTIPS.update({
    'MAGNET General': 'MAGNET General Use Form (FLMsg custom form)',
    'MAGNET SitRep': 'MAGNET Situation Report (FLMsg custom form)',
    'MAGNET StatRep': 'MAGNET Station Status Report (FLMsg custom form)',
    winlink.EMAIL: 'Winlink messages received by Pat that aren\'t forms',
    winlink.OTHER_FORMS: 'Winlink form messages whose form isn\'t in Pat\'s forms folder',
})
for _name in winlink.filter_names():
    FILTER_TOOLTIPS.setdefault(_name, 'Winlink form messages using the forms in Pat\'s "'
                               + _name.split(': ', 1)[-1] + '" folder')

# Every file extension the folder scan reads
MESSAGE_EXTENSIONS = tuple(sorted(set(EXTENSION_FORMS) | set(flmsg_forms.FILE_EXTENSIONS)
                                 | {mcforms.MCF_EXTENSION, winlink.B2F_EXTENSION,
                                    wrap_files.WRAP_EXTENSION}))


def is_every_form_type(selected):
    """True when every form type is ticked: that means no form filter at all,
    so even messages whose type can't be worked out ('Unknown') still show."""
    return set(FILTER_FORM_TYPES) <= set(selected or [])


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
FORMS_WITH_PRECEDENCE = ['AmRRON Blank', 'B2s Blank', 'SitRep', 'SpotRep', 'MAGNET SitRep']

# Forms with an overall green/yellow/red status (shown in the Prec / Pin column);
# anything but green makes the message critical (red in the list)
STATUS_FORMS = {'StatRep': 'Pin', 'MAGNET StatRep': 'Status'}


def is_status_alert(form_type, status):
    return form_type in STATUS_FORMS and status not in ('Green', 'G', '')


def detect_form_type(content, file_path):
    """Return the form type name for a message, e.g. 'StatRep' or 'ICS 213'."""
    suffix = Path(file_path).suffix.lower()
    if suffix == '.b2s':
        return 'B2s Blank'
    if suffix == mcforms.MCF_EXTENSION:      # an MCForm read from JS8Call's log
        return mcforms.form_type(content)
    if suffix == winlink.B2F_EXTENSION:      # a Winlink message received by Pat
        return winlink.form_type(file_path)
    key = flmsg_forms.form_key(content)      # FLMsg built-in form, by its form line
    if key:
        return flmsg_forms.FORMS[key]['name']
    lowered = (content or '').lower()
    for marker, form_type in CUSTOM_FORMS:
        if marker in lowered:
            return form_type
    key = flmsg_forms.form_key(content, file_path)
    if key:
        return flmsg_forms.FORMS[key]['name']
    return EXTENSION_FORMS.get(suffix, 'Unknown')


def is_mcform(form_type):
    return form_type in mcforms.FILTER_NAMES


def is_winlink(form_type):
    return form_type == winlink.EMAIL or (form_type or '').startswith('Winlink: ')


def flmsg_key(form_type):
    """'ics213' for 'ICS 213' and so on; None for forms that aren't FLMsg built-ins."""
    return flmsg_forms.NAME_TO_KEY.get(form_type)


def is_priority(form_type, prec_label):
    """True when a message should be shown red (priority / critical) because of its
    precedence. (A StatRep's map pin is checked separately.)"""
    if form_type in FORMS_WITH_PRECEDENCE:
        return prec_label not in ('Routine', 'R', '')
    if is_winlink(form_type):
        return winlink.is_urgent(prec_label)
    key = flmsg_key(form_type)
    if key and prec_label:
        return flmsg_forms.label_is_urgent(key, prec_label)
    return False


def precedence_label(content):
    """'Routine', 'Priority', 'Immediate' or 'Flash' from the form's L03 line
    (Routine when there isn't one)."""
    match = re.search(r'^L03\s*,\s*([A-Za-z]+)\s*$', content or '', re.MULTILINE)
    code = match.group(1) if match else 'R'
    if code.title() in ('Routine', 'Priority', 'Immediate', 'Flash'):
        return code.title()       # MAGNET SitRep saves the whole word
    return PRECEDENCE.get(code.upper(), 'Routine')
