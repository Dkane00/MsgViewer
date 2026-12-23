import re
from app_theme import AppTheme

class Parser:
    @staticmethod
    def parse_blank_form_content(content):
        field_titles = {
            'L01': 'To',
            'L02': 'From',
            'L03': 'Prec',
            'L04': 'DTG',
            'L05': 'Subject',
            'L06': 'Message'
        }
        prec_mapping = {
            'R': 'Routine',
            'P': 'Priority',
            'I': 'Immediate',
            'F': 'Flash'
        }
        parsed_dict = Parser.parse_form_fields(content, field_titles, {'Prec': prec_mapping})
        # Replace literal \n and \n\n with <br> in Message field
        if 'Message' in parsed_dict:
            parsed_dict['Message'] = parsed_dict['Message'].replace('\\n\\n', '<br><br>').replace('\\n', '<br>')
        return Parser.format_fields_in_two_columns(parsed_dict, 'Message')

    @staticmethod
    def parse_sitrep_content(content):
        field_titles = {
            'L01': 'To',
            'L02': 'From',
            'L03': 'Prec',
            'L04': 'State',
            'L05': 'Grid',
            'L06': 'Scope',
            'L07': 'DTG',
            'L08': 'Expires',
            'L09': 'Status',
            'L10': 'Narrative'
        }
        mappings = {
            'Prec': {
                'R': 'Routine',
                'P': 'Priority',
                'I': 'Immediate',
                'F': 'Flash'
            },
            'Scope': {
                'L': 'Local',
                'R': 'Regional',
                'N': 'National',
                'U': 'Unknown'
            },
            'Status': {
                'N': 'New',
                'O': 'On Going',
                'R': 'Resolved',
                'U': 'Unknown'
            }
        }
        parsed_dict = Parser.parse_form_fields(content, field_titles, mappings)
        # Replace literal \n and \n\n with <br> in Narrative field
        if 'Narrative' in parsed_dict:
            parsed_dict['Narrative'] = parsed_dict['Narrative'].replace('\\n\\n', '<br><br>').replace('\\n', '<br>')
        return Parser.format_fields_in_two_columns(parsed_dict, 'Narrative')

    @staticmethod
    def parse_statrep_content(content, statrep_fields):
        field_titles = {
            'L01a': 'To',
            'L01b': 'From',
            'L02': 'Scope',
            'L03': 'DTG',
            'L04': 'State',
            'L05': 'Grid',
            'L06': 'Map Pin',
            'L07': 'Power',
            'L08': 'Pub Water',
            'L09': 'Medical',
            'L10': 'Ovr Air Comms',
            'L11': 'Travl Cndtns',
            'L12': 'Internet',
            'L13': 'Fuel',
            'L14': 'Food',
            'L15': 'Criminal Act',
            'L16': 'Civil',
            'L17': 'Political',
            'L18': 'Remarks or Narrative'
        }
        status_mapping = {
            'G': 'Green',
            'Y': 'Yellow',
            'R': 'Red',
            'U': 'Unknown'
        }
        mappings = {
            'Scope': {
                'L': 'My Location',     # StatRep 5.00 only
                'C': 'My Community',
                'N': 'My County',
                'R': 'My Region',
                'O': 'Other Location'
            },
            'Map Pin': status_mapping,
            'Power': status_mapping,
            'Pub Water': status_mapping,
            'Medical': status_mapping,
            'Ovr Air Comms': status_mapping,
            'Travl Cndtns': status_mapping,
            'Internet': status_mapping,
            'Fuel': status_mapping,
            'Food': status_mapping,
            'Criminal Act': status_mapping,
            'Civil': status_mapping,
            'Political': status_mapping
        }
        parsed_dict = Parser.parse_form_fields(content, field_titles, mappings)
        if not parsed_dict.get("Scope", "").strip():
            parsed_dict["Scope"] = "My Location"
        for field in statrep_fields:
            if not parsed_dict.get(field, "").strip():
                parsed_dict[field] = "Green"
        # Replace literal \n and \n\n with <br> in Remarks, like Message and Narrative above
        if 'Remarks or Narrative' in parsed_dict:
            parsed_dict['Remarks or Narrative'] = parsed_dict['Remarks or Narrative'].replace('\\n\\n', '<br><br>').replace('\\n', '<br>')
        print(f"Passing statrep_fields to format: {statrep_fields}")
        return Parser.format_fields_in_two_columns(parsed_dict, 'Remarks or Narrative', statrep_fields)

    @staticmethod
    def parse_spotrep_content(content):
        """AmRRON SpotRep 5.00 (a SALUTE-style spot report)."""
        field_titles = {
            'L01': 'To',
            'L02': 'From',
            'L03': 'Prec',
            'L04': 'DTG',
            'L05': 'Size',
            'L06': 'Activity',
            'L07': 'Location',
            'L08': 'Unit',
            'L09': 'Time',
            'L10': 'Equipment',
            'L11': 'Narrative/Comments'
        }
        prec_mapping = {
            'R': 'Routine',
            'P': 'Priority',
            'O': 'Immediate',
            'Z': 'Flash'
        }
        parsed_dict = Parser.parse_form_fields(content, field_titles, {'Prec': prec_mapping})
        # Replace literal \n and \n\n with <br> in the long text fields
        for field in ('Activity', 'Location', 'Equipment', 'Narrative/Comments'):
            if field in parsed_dict:
                parsed_dict[field] = parsed_dict[field].replace('\\n\\n', '<br><br>').replace('\\n', '<br>')
        return Parser.format_fields_in_two_columns(parsed_dict, 'Narrative/Comments')

    # ---------------------------------------------------------------- MAGNET custom forms
    # Their drop-down lists save the whole chosen text (e.g. "Priority"), so most values
    # need no mapping. A few saved values are short forms or have spelling slips in the
    # form itself; these show them as the form's list does.
    MAGNET_REGIONS = {'ALL': 'All Regions', 'A': 'All Regions'}

    @staticmethod
    def _magnet_text(parsed, *fields):
        """Literal \\n in long text fields -> real line breaks."""
        for field in fields:
            if field in parsed:
                parsed[field] = parsed[field].replace('\\n', '<br>')

    @staticmethod
    def parse_magnet_general_content(content):
        """MAGNET General Use Form (magnet_general_v1.x.html)."""
        field_titles = {
            'L01': 'DTG / Msg ID',
            'L02': 'To',
            'L03': 'From',
            'L04': 'Region',
            'L05': 'Subject',
            'L06': 'Message',
        }
        parsed = Parser.parse_form_fields(content, field_titles, {'Region': Parser.MAGNET_REGIONS})
        Parser._magnet_text(parsed, 'Message')
        return Parser.format_fields_in_two_columns(parsed, 'Message')

    @staticmethod
    def parse_magnet_sitrep_content(content):
        """MAGNET Situation Report (magnet_sitrep_v1.x.html)."""
        field_titles = {
            'L01': 'To',
            'L02': 'From',
            'L03': 'Prec',
            'L14': 'DTG / Msg ID',
            'L04': 'Incident Status',
            'L05': 'Category',
            'L06': 'News Source',
            'L07': 'Source Trust / Confidence',
            'L08': 'Impacted Region',
            'L12': 'Affected Area Size',
            'L09': 'State',
            'L10': 'Country',
            'L11': 'Grid',
            'L13': 'Narrative',
        }
        trust = {}
        for saved_word, shown in (('Trusted', 'Trusted'), ('Questionale', 'Questionable'),
                                  ('Questionable', 'Questionable'), ('Unkown', 'Unknown'),
                                  ('Unknown', 'Unknown')):
            for level in ('High', 'Medium', 'Low'):
                trust[f'{saved_word} {level}'] = f'{shown} / {level}'
        mappings = {
            'News Source': {'Natl News': "Nat'l News", 'Inter News': "Internat'l News",
                            'HUMINT': 'Human'},
            'Source Trust / Confidence': trust,
            'Impacted Region': Parser.MAGNET_REGIONS,
            'Category': {'Military': 'Military Conflict', 'Climate': 'Climate / Environment',
                         'Health': 'Health / Wellness', 'Supply': 'Supply Chain'},
        }
        parsed = Parser.parse_form_fields(content, field_titles, mappings)
        Parser._magnet_text(parsed, 'Narrative')
        return Parser.format_fields_in_two_columns(parsed, 'Narrative')

    # MAGNET StatRep status answers, by how good they are (first, second, third choice)
    MAGNET_STATUS_LEVELS = {
        'Local Status': ('Green / Stable', 'Yellow / Limited Disruption', 'Red / Major Disruption'),
        'Grid Power': ('Present', 'Unstable / Sporadic', 'Outage / Lost'),
        'Comms / Internet': ('Normal', 'Limited / Unreliable', 'Down / Out'),
        'Mobility / Transport': ('Clear', 'Restricted', 'Blocked'),
        'Resources / Supplies': ('Adequate', 'Limited', 'Critical'),
    }

    @staticmethod
    def parse_magnet_statrep_content(content):
        """MAGNET Station Status Report (magnet_statrep_v1.x.html). The five status
        answers are colored green / yellow / red like the AmRRON StatRep's."""
        field_titles = {
            'L01': 'DTG',
            'L02': 'To',
            'L03': 'From',
            'L04': 'Location',
            'L05': 'Station Type',
            'L06': 'Station Power',
            'L07': 'Local Status',
            'L08': 'Grid Power',
            'L09': 'Comms / Internet',
            'L10': 'Mobility / Transport',
            'L11': 'Resources / Supplies',
            'L12': 'Narrative',
        }
        parsed = Parser.parse_form_fields(content, field_titles)
        classes = ('status-green', 'status-orange', 'status-red')
        for field, levels in Parser.MAGNET_STATUS_LEVELS.items():
            value = parsed.get(field, '')
            if value in levels:
                parsed[field] = f"<span class='{classes[levels.index(value)]}'>{value}</span>"
        Parser._magnet_text(parsed, 'Narrative')
        return Parser.format_fields_in_two_columns(parsed, 'Narrative')

    @staticmethod
    def parse_b2s_form_content(data):
        """A plain FLMsg blank message (.b2s): one message box. data is the file's
        bytes (or text). Fields are read by their saved length, so FLMsg's length
        numbers don't show and the message stays whole."""
        import html as html_lib
        import flmsg_forms
        fields = flmsg_forms.read_fields(data)
        header = flmsg_forms.read_header(data)
        sent = header['from'] or header['edited']
        parsed = {}
        if sent:
            parsed['From'] = sent[0][0]
            parsed['DTG'] = sent[0][1]
            if len(header['from']) > 1:
                parsed['Relayed by'] = ', '.join(call for call, _ in header['from'][1:])
        # Only some blank messages carry these (FLMsg's own blank form doesn't)
        if fields.get(':prec:', '').strip():
            prec = fields[':prec:'].strip()
            parsed['Prec'] = {'R': 'Routine', 'P': 'Priority', 'I': 'Immediate',
                              'F': 'Flash'}.get(prec.upper(), prec)
        if fields.get(':sub:', '').strip():
            parsed['Subject'] = fields[':sub:'].strip()
        parsed = {k: html_lib.escape(v, quote=False) for k, v in parsed.items() if v}
        parsed['Message'] = html_lib.escape(fields.get(':mg:', '').rstrip('\n'), quote=False)
        return Parser.format_b2s_fields_in_two_columns(parsed, 'Message')

    @staticmethod
    def parse_form_fields(content, field_mapping, value_mappings=None):
        parsed = {title: '' for title in field_mapping.values()}
        lines = content.splitlines()
        for line in lines:
            for key, title in field_mapping.items():
                if line.startswith(key):
                    value = line[len(key):].strip().strip(',')
                    # Show <, > and & as typed (otherwise they're read as formatting and vanish)
                    value = value.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                    if value_mappings and title in value_mappings:
                        original = value
                        value = value_mappings[title].get(value, value)
                        if value == original:
                            print(f"No mapping found for {original} in {title}")
                    parsed[title] = value
                    break
        return parsed

    @staticmethod
    def format_fields_in_two_columns(parsed_dict, last_field, statrep_fields=None):
        c = AppTheme.COLORS
        html = f"""
        <style>
            .field-table {{ width: 100%; border-collapse: collapse; color: {c['fg']}; }}
            .field-cell {{ width: 50%; padding: 2px; vertical-align: top; white-space: nowrap; }}
            .label {{ font-weight: bold; color: {c['fg']}; }}
            .priority {{ color: {c['status_red']}; font-weight: bold; }}
            .status-green {{ color: {c['status_green']}; font-weight: bold; }}
            .status-orange {{ color: {c['status_orange']}; font-weight: bold; }}
            .status-red {{ color: {c['status_red']}; font-weight: bold; }}
            .status-gray {{ color: {c['status_gray']}; font-weight: bold; }}
        </style>
        <table class="field-table" width="100%">
        """
        items = list(parsed_dict.items())
        last_index = len(items) - 1
        for i in range(0, last_index, 2):
            html += "<tr>"
            html += Parser._render_field_cell(items[i], statrep_fields)
            html += Parser._render_field_cell(items[i+1], statrep_fields) if i+1 < last_index else "<td></td>"
            html += "</tr>"
        html += "<tr><td colspan='2' style='height:10px;'></td></tr>"
        title, value = items[last_index]
        html += "<tr><td colspan='2'>"
        html += f"<div style='display: block; width: 100%; font-weight: bold;'>{title}:</div>"
        html += f"<div style='display: block; width: 100%; white-space: pre-wrap; word-wrap: break-word;'>{value}</div>"
        html += "</td></tr></table>"
        return html

    @staticmethod
    def format_b2s_fields_in_two_columns(parsed_dict, last_field):
        c = AppTheme.COLORS
        html = f"""
        <style>
            .field-table {{ width: 100%; border-collapse: collapse; color: {c['fg']}; }}
            .field-cell {{ width: 50%; padding: 6px; vertical-align: top; }}
            .label {{ font-weight: bold; color: {c['text']}; min-width: 80px; display: inline-block; }}
            .priority {{ color: {c['status_red']}; font-weight: bold; }}
            .section-header {{
                font-size: 14pt;
                font-weight: bold;
                color: {c['accent']};
                margin: 10px 0 5px;
                border-bottom: 1px solid {c['row_line']};
                padding-bottom: 4px;
            }}
            .message-box {{
                background-color: {c['message_bg']};
                color: {c['fg']};
                padding: 10px;
                border-left: 4px solid {c['accent']};
                margin-top: 10px;
                white-space: pre-wrap;
                word-wrap: break-word;
            }}
        </style>
        <div class="section-header">Message Details</div>
        <table class="field-table" width="100%">
        """
        items = list(parsed_dict.items())
        last_index = len(items) - 1
        for i in range(0, last_index, 2):
            html += "<tr>"
            html += Parser._render_b2s_field_cell(items[i])
            html += Parser._render_b2s_field_cell(items[i+1]) if i+1 < last_index else "<td></td>"
            html += "</tr>"
        html += "</table>"
        if last_field in parsed_dict and parsed_dict[last_field]:
            html += f"<div class='message-box'><strong>Message:</strong>\n{parsed_dict[last_field]}</div>"
        return html

    @staticmethod
    def _render_field_cell(item, statrep_fields=None):
        title, value = item
        cell_content = Parser._render_field_cell_content(title, value, statrep_fields)
        # Half the width each, so a long value wraps instead of running into the next column
        return f"<td width='50%' style='padding-right: 12px;'>{cell_content}</td>"

    @staticmethod
    def _render_b2s_field_cell(item):
        title, value = item
        cell_content = Parser._render_b2s_field_cell_content(title, value)
        # Half the width each, so a long value wraps instead of running into the next column
        return f"<td width='50%' style='padding-right: 12px;'>{cell_content}</td>"

    @staticmethod
    def _render_field_cell_content(title, value, statrep_fields=None):
        display_value = value if value.strip() != "" else "Unknown"
        print(f"Rendering field: {title}, value: {display_value}")
        if title == 'Prec' and display_value not in ("Routine", "Unknown"):
            print(f"Applying priority class for {title}: {display_value}")
            return f"<span class='label priority'>{title}:</span> <span class='priority'>{display_value}</span>"
        elif statrep_fields and title in statrep_fields:
            first_char = display_value[0].upper() if display_value else ""
            print(f"Checking statrep field {title}, first_char: {first_char}")
            if first_char == "G":
                return f"<span class='label'>{title}:</span> <span class='status-green'>{display_value}</span>"
            elif first_char == "Y":
                return f"<span class='label'>{title}:</span> <span class='status-orange'>{display_value}</span>"
            elif first_char == "R":
                return f"<span class='label'>{title}:</span> <span class='status-red'>{display_value}</span>"
            elif first_char == "U":
                return f"<span class='label'>{title}:</span> <span class='status-gray'>{display_value}</span>"
            else:
                return f"<span class='label'>{title}:</span> {display_value}"
        else:
            return f"<span class='label'>{title}:</span> {display_value}"

    @staticmethod
    def _render_b2s_field_cell_content(title, value):
        display_value = value if value.strip() != "" else "Unknown"
        if title == 'Prec' and display_value not in ("Routine", "Unknown"):
            return f"<span class='label priority'>{title}:</span> <span class='priority'>{display_value}</span>"
        else:
            return f"<span class='label'>{title}:</span> {display_value}"

    @staticmethod
    def parse_unknown_content(content, form_type):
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
                .field-table { width: 100%; font-size: 12pt; line-height: 1.2; }
                .field-row { border-bottom: 1px solid %s; margin: 0; }
                .field-cell { padding: 2px; vertical-align: top; }
                .label { font-weight: bold; color: %s; min-width: 80px; }
                .value { color: %s; margin-left: 5px; }
                .long-text { white-space: pre-wrap; word-wrap: break-word; padding: 2px 0; margin-top: 4px; }
            </style>
            <table class="field-table">
            """ % (AppTheme.COLORS['row_line'], AppTheme.COLORS['text'], AppTheme.COLORS['text'])
            for i in range(len(parsed_fields)):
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
            html += "</table>"
            return html
        except Exception as e:
            return """
            <div style="font-size: 12pt; line-height: 1.5; color: %s;">
                <p>Error parsing content: %s</p>
                <p>%s</p>
            </div>
            """ % (AppTheme.COLORS['text'], str(e), content.replace('<', '&lt;').replace('>', '&gt;'))