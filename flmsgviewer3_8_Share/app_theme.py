import os
import subprocess
import sys


class AppTheme:
    """Colours for the whole app.

    There are two colour sets, LIGHT (the app's original look) and DARK. At start-up
    flmsgviewer.py calls AppTheme.apply() once, which picks the set (Auto follows the
    operating system), puts it in AppTheme.COLORS and gives Qt a matching palette.
    Every widget reads its colours from AppTheme.COLORS, so changing theme needs a restart.
    """

    LIGHT = {
        'primary': '#009900',          # green buttons
        'button_fg': '#FFFFFF',        # text on the green buttons
        'primary_hover': '#33CC33',
        'primary_border': '#006600',
        'success': '#7DA87B',
        'warning': '#D4A344',
        'danger': '#B94E48',           # Delete Note button
        'danger_hover': '#D1605A',
        'flash_red': '#FF0000',
        'background': '#F0F4F8',       # window background
        'text': '#2C3E50',             # headings / labels
        'fg': '#000000',               # normal text
        'muted': '#555555',            # hints, "none yet"
        'highlight': '#FFF3CD',        # behind tick-boxes
        'border': '#006600',
        'content_bg': '#FFFFFF',       # message, note and search boxes
        'label_bg': '#009900',
        'container_bg': '#FFFFFF',     # panels and the message list
        'selection': '#2D7DD2',
        'selection_fg': '#FFFFFF',
        'priority': '#FF0000',         # list rows: priority / critical
        'signed': '#0000FF',           # list rows: PGP signed
        'error': '#CC0000',            # status bar errors
        'warning_text': '#800000',
        'unsaved': '#CC6600',
        'saved': '#006600',
        'statusbar_bg': '#D6E4FF',
        'statusbar_border': '#CCCCCC',
        'splitter': '#9CC79C',
        'splitter_hover': '#33CC33',
        'toggle_bg': '#E8F5E8',        # Show/Hide Note button
        'toggle_hover': '#C8E6C8',
        'tag_on': '#3DBE3D',           # Tags button when the message has tags (brighter green)
        'tag_on_hover': '#5CD65C',
        'tag_on_fg': '#000000',
        'disabled_bg': '#CCCCCC',
        'disabled_fg': '#666666',
        'row_line': '#E0E0E0',
        'status_green': '#00CC00',     # StatRep status colours
        'status_orange': '#FFCC00',
        'status_red': '#FF0000',
        'status_gray': '#808080',
        'accent': '#16A085',           # B2s headings
        'message_bg': '#F8F9F9',
        'filter_on': '#FFB300',
        'filter_on_hover': '#FFCA28',
    }

    DARK = dict(LIGHT, **{
        'primary': '#1E7E1E',
        'primary_hover': '#2E9E2E',
        'primary_border': '#3E8E3E',
        'danger': '#A8433E',
        'danger_hover': '#C0554F',
        'background': '#202124',
        'text': '#E6E6E6',
        'fg': '#E6E6E6',
        'muted': '#A0A0A0',
        'highlight': '#3A3524',
        'border': '#3E8E3E',
        'content_bg': '#1B1B1B',
        'label_bg': '#1E7E1E',
        'container_bg': '#2A2A2A',
        'selection': '#2D6BB0',
        'priority': '#FF6B6B',
        'signed': '#6CB4FF',
        'error': '#FF6B6B',
        'warning_text': '#FF8A80',
        'unsaved': '#FFB74D',
        'saved': '#81C784',
        'statusbar_bg': '#2A3447',
        'statusbar_border': '#444444',
        'splitter': '#3E6B3E',
        'splitter_hover': '#4CAF50',
        'toggle_bg': '#2F4F2F',
        'toggle_hover': '#3B6B3B',
        'tag_on': '#2E9E2E',
        'tag_on_hover': '#3DB83D',
        'tag_on_fg': '#FFFFFF',
        'disabled_bg': '#4A4A4A',
        'disabled_fg': '#9A9A9A',
        'row_line': '#3A3A3A',
        'status_green': '#4CD964',
        'status_orange': '#FFD54F',
        'status_red': '#FF6B6B',
        'status_gray': '#A0A0A0',
        'accent': '#48C9B0',
        'message_bg': '#262626',
    })

    COLORS = dict(LIGHT)
    THEMES = ['Auto', 'Light', 'Dark', 'Custom']

    # Custom theme: what the user may change. Empty string = use the base theme's colour.
    # Colours that carry a meaning (priority red, signed blue, StatRep statuses, errors,
    # saved/unsaved, Filters ON, Delete) are deliberately not in this list.
    CUSTOM_DEFAULT = {
        'base': 'Light',      # 'Light' or 'Dark' starting point
        'accent': '',         # main colour: replaces the green
        'background': '',     # window background
        'panel': '',          # panels and the message list
        'textbox': '',        # message, note and search boxes
        'text': '',           # normal text
    }
    current = 'Light'   # the theme actually in use ('Light' or 'Dark')

    # ------------------------------------------------------------------ choosing
    @staticmethod
    def system_prefers_dark(app=None):
        """Best guess at whether the operating system is in dark mode."""
        try:
            if sys.platform.startswith('win'):
                import winreg
                key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                     r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
                return winreg.QueryValueEx(key, "AppsUseLightTheme")[0] == 0
            if sys.platform == 'darwin':
                out = subprocess.run(['defaults', 'read', '-g', 'AppleInterfaceStyle'],
                                     capture_output=True, text=True, timeout=2)
                return 'dark' in out.stdout.lower()
            # Linux: the desktop's light/dark preference (Mint/Cinnamon uses org.x.apps.portal,
            # GNOME and most others use org.gnome.desktop.interface)
            for schema in ('org.x.apps.portal', 'org.gnome.desktop.interface'):
                out = subprocess.run(['gsettings', 'get', schema, 'color-scheme'],
                                     capture_output=True, text=True, timeout=2)
                value = out.stdout.strip().strip("'")
                if value == 'prefer-dark':
                    return True
                if value == 'prefer-light':
                    return False
        except Exception:
            pass
        # Fall back to the colours Qt was given by the desktop theme
        if app is not None:
            from PyQt5.QtGui import QPalette
            return app.palette().color(QPalette.Window).lightness() < 128
        return False

    # ------------------------------------------------------------------ colour maths
    @staticmethod
    def _rgb(hex_colour):
        h = hex_colour.lstrip('#')
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

    @staticmethod
    def _hex(rgb):
        return '#%02X%02X%02X' % tuple(max(0, min(255, round(v))) for v in rgb)

    @staticmethod
    def mix(a, b, amount_of_b):
        """Blend two colours: 0 = all a, 1 = all b."""
        ra, rb = AppTheme._rgb(a), AppTheme._rgb(b)
        return AppTheme._hex([x + (y - x) * amount_of_b for x, y in zip(ra, rb)])

    @staticmethod
    def lighten(colour, amount):
        """Move a colour towards white (amount > 0) or black (amount < 0), 0..1."""
        return AppTheme.mix(colour, '#FFFFFF' if amount > 0 else '#000000', abs(amount))

    @staticmethod
    def luminance(colour):
        def channel(v):
            v /= 255
            return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
        r, g, b = (channel(v) for v in AppTheme._rgb(colour))
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    @staticmethod
    def readable_text_on(colour):
        """White text on darker and medium colours (like the original green buttons),
        black text on light ones such as yellow."""
        return '#FFFFFF' if AppTheme.luminance(colour) < 0.4 else '#000000'

    @staticmethod
    def custom_colours(custom):
        """Build a full colour set from the Custom settings: a Light/Dark base, the user's
        main colour (every shade of it worked out the same way the green ones are), and
        optional background/text colours. Meaning colours always come from the base."""
        settings = dict(AppTheme.CUSTOM_DEFAULT, **(custom or {}))
        dark = settings['base'] == 'Dark'
        base = AppTheme.DARK if dark else AppTheme.LIGHT
        c = dict(base)
        for key, setting in (('background', 'background'), ('container_bg', 'panel'),
                             ('content_bg', 'textbox')):
            if settings.get(setting):
                c[key] = settings[setting]
        if settings.get('text'):
            c['fg'] = c['text'] = settings['text']
        if any(settings.get(k) for k in ('textbox', 'text')):
            c['muted'] = AppTheme.mix(c['fg'], c['content_bg'], 0.4)
            c['row_line'] = AppTheme.mix(c['content_bg'], c['fg'], 0.15)
            c['message_bg'] = AppTheme.mix(c['content_bg'], c['fg'], 0.05)

        accent = settings.get('accent') or base['primary']
        bg = c['background']
        c['primary'] = c['label_bg'] = accent
        c['button_fg'] = AppTheme.readable_text_on(accent)
        if dark:
            c['primary_hover'] = AppTheme.lighten(accent, 0.15)
            c['border'] = c['primary_border'] = AppTheme.lighten(accent, 0.2)
            c['toggle_bg'] = AppTheme.mix(accent, bg, 0.6)          # dimmed button
            c['toggle_hover'] = AppTheme.mix(accent, bg, 0.45)
            c['splitter'] = AppTheme.mix(accent, bg, 0.4)
            c['tag_on'] = AppTheme.lighten(accent, 0.12)            # brighter button
            c['tag_on_hover'] = AppTheme.lighten(accent, 0.25)
        else:
            c['primary_hover'] = AppTheme.lighten(accent, 0.2)
            c['border'] = c['primary_border'] = AppTheme.lighten(accent, -0.33)
            c['toggle_bg'] = AppTheme.mix(accent, '#FFFFFF', 0.9)
            c['toggle_hover'] = AppTheme.mix(accent, '#FFFFFF', 0.78)
            c['splitter'] = AppTheme.mix(accent, '#FFFFFF', 0.55)
            c['tag_on'] = AppTheme.lighten(accent, 0.25)
            c['tag_on_hover'] = AppTheme.lighten(accent, 0.38)
        c['splitter_hover'] = c['primary_hover']
        c['tag_on_fg'] = AppTheme.readable_text_on(c['tag_on'])
        return c

    @staticmethod
    def apply(app, theme='Auto', custom=None):
        """Pick the colour set for 'Auto', 'Light', 'Dark' or 'Custom' and style the whole
        app with it. Must be called before any window is created."""
        from PyQt5.QtWidgets import QStyleFactory
        if theme not in AppTheme.THEMES:
            theme = 'Auto'
        AppTheme.COLORS.clear()
        if theme == 'Custom':
            dark = dict(AppTheme.CUSTOM_DEFAULT, **(custom or {}))['base'] == 'Dark'
            AppTheme.COLORS.update(AppTheme.custom_colours(custom))
        else:
            dark = AppTheme.system_prefers_dark(app) if theme == 'Auto' else theme == 'Dark'
            AppTheme.COLORS.update(AppTheme.DARK if dark else AppTheme.LIGHT)
        AppTheme.current = 'Dark' if dark else 'Light'
        # Fusion looks the same on Linux, Windows, macOS and the Pi, and follows our palette
        # fully, instead of mixing in pieces of the desktop's own theme.
        if 'Fusion' in QStyleFactory.keys():
            app.setStyle('Fusion')
        app.setPalette(AppTheme.palette())
        return AppTheme.current

    @staticmethod
    def palette():
        from PyQt5.QtGui import QPalette, QColor
        c = AppTheme.COLORS
        p = QPalette()
        roles = {
            QPalette.Window: c['background'],
            QPalette.WindowText: c['fg'],
            QPalette.Base: c['content_bg'],
            QPalette.AlternateBase: c['container_bg'],
            QPalette.Text: c['fg'],
            QPalette.Button: c['container_bg'],
            QPalette.ButtonText: c['fg'],
            QPalette.BrightText: '#FFFFFF',
            QPalette.Highlight: c['selection'],
            QPalette.HighlightedText: c['selection_fg'],
            QPalette.ToolTipBase: c['content_bg'],
            QPalette.ToolTipText: c['fg'],
            QPalette.Link: c['signed'],
        }
        for role, colour in roles.items():
            p.setColor(role, QColor(colour))
        if hasattr(QPalette, 'PlaceholderText'):  # Qt 5.12+
            p.setColor(QPalette.PlaceholderText, QColor(c['muted']))
        for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
            p.setColor(QPalette.Disabled, role, QColor(c['disabled_fg']))
        return p

    class use_light:
        """with AppTheme.use_light(): ...  -- temporarily use the light colours
        (for HTML that is saved or opened in a browser, which should always print well)."""
        def __enter__(self):
            self.saved = dict(AppTheme.COLORS)
            AppTheme.COLORS.clear()
            AppTheme.COLORS.update(AppTheme.LIGHT)

        def __exit__(self, *exc):
            AppTheme.COLORS.clear()
            AppTheme.COLORS.update(self.saved)
            return False

    @staticmethod
    def _dark_checkbox_rules():
        """Fusion outlines empty tick-boxes slightly darker than the background, which can't
        be seen on a dark background, so in Dark give them a light outline and our own tick."""
        if AppTheme.current != 'Dark':
            return ''
        c = AppTheme.COLORS
        tick = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'check.png').replace('\\', '/')
        return f"""
        QCheckBox::indicator {{
            width: 14px; height: 14px;
            border: 1px solid {c['muted']}; border-radius: 3px;
            background-color: {c['content_bg']};
        }}
        QCheckBox::indicator:hover {{ border-color: {c['fg']}; }}
        QCheckBox::indicator:checked {{ image: url({tick}); border: none; background: transparent; }}
        QCheckBox::indicator:disabled {{ border-color: {c['disabled_bg']}; }}
        """

    # ------------------------------------------------------------------ stylesheet
    @staticmethod
    def get_stylesheet():
        c = AppTheme.COLORS
        return f"""
        QMainWindow {{
            background-color: {c['background']};
        }}
        QPushButton {{
            background-color: {c['primary']};
            color: {c['button_fg']};
            font-weight: bold;
            border: 3px solid {c['border']};
            padding: 2px 8px;
            min-width: 60px;
        }}
        QPushButton:hover {{
            background-color: {c['primary_hover']};
        }}
        QPushButton[style="danger"] {{
            background-color: {c['danger']};
            color: white;
            font-weight: bold;
            border: 3px solid {c['border']};
            padding: 2px 8px;
            min-width: 60px;
        }}
        QPushButton[style="danger"]:hover {{
            background-color: {c['danger_hover']};
        }}
        QPushButton:disabled, QPushButton[style="danger"]:disabled {{
            background-color: {c['disabled_bg']};
            color: {c['disabled_fg']};
        }}
        QCheckBox {{
            background-color: {c['highlight']};
            color: {c['fg']};
            padding: 2px;
        }}
        {AppTheme._dark_checkbox_rules()}
        QGroupBox {{
            border: 1px solid {c['border']};
            border-radius: 4px;
            margin-top: 8px;
            padding: 5px;
            color: {c['fg']};
        }}
        QGroupBox::title {{
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 3px 0 3px;
        }}
        """
