import os
import subprocess
import sys


def complete(c):
    """Add the colors that, unless a theme sets them, copy another color: the message
    list (table) and its header follow the panels and the text, and the viewed message
    follows the text boxes and the text. Returns c."""
    c.setdefault('table_bg', c['container_bg'])
    c.setdefault('table_fg', c['fg'])
    c.setdefault('header_bg', c['container_bg'])
    c.setdefault('header_fg', c['fg'])
    c.setdefault('view_bg', c['content_bg'])
    c.setdefault('view_fg', c['fg'])
    return c


class AppTheme:
    """Colors for the whole app.

    There are two color sets, LIGHT (the app's original look) and DARK. At start-up
    msgviewer.py calls AppTheme.apply() once, which picks the set (Auto follows the
    operating system), puts it in AppTheme.COLORS and gives Qt a matching palette.
    Every widget reads its colors from AppTheme.COLORS, so changing theme needs a restart.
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
        'status_green': '#00CC00',     # StatRep status colors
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

    COLORS = complete(dict(LIGHT))
    THEMES = ['Auto', 'Light', 'Dark', 'Custom']   # what apply() accepts ('Custom' = a user theme)
    BUILT_IN = ['Auto', 'Light', 'Dark']           # shown in the Theme Manager, can't be changed

    # Custom theme: what the user may change. Empty string = use the base theme's color.
    # Colors that carry a meaning (priority red, signed blue, StatRep statuses, errors,
    # saved/unsaved, Filters ON, Delete) are deliberately not in this list.
    CUSTOM_DEFAULT = {
        'base': 'Light',      # 'Light' or 'Dark' starting point
        'accent': '',         # main color: replaces the green
        'background': '',     # main window background
        'panel': '',          # panels
        'textbox': '',        # note and search boxes (and the message, unless message_bg is set)
        'text': '',           # normal text
        'table_bg': '',       # message list (table) background
        'table_text': '',     # message list text (normal rows)
        'header_bg': '',      # message list column headings
        'header_text': '',
        'message_bg': '',     # the message being viewed
        'message_text': '',
        'priority': '',       # important text: priority rows (red)
        'signed': '',         # PGP signed rows (blue)
        'status_green': '',   # StatRep statuses
        'status_yellow': '',
        'status_red': '',
    }
    # user theme setting -> the color it sets in a full color set
    CUSTOM_TO_COLOR = {
        'table_bg': 'table_bg', 'table_text': 'table_fg', 'header_bg': 'header_bg',
        'header_text': 'header_fg', 'message_bg': 'view_bg', 'message_text': 'view_fg',
        'priority': 'priority', 'signed': 'signed', 'status_green': 'status_green',
        'status_yellow': 'status_orange', 'status_red': 'status_red',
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
        # Fall back to the colors Qt was given by the desktop theme
        if app is not None:
            from PyQt5.QtGui import QPalette
            return app.palette().color(QPalette.Window).lightness() < 128
        return False

    # ------------------------------------------------------------------ color maths
    @staticmethod
    def _rgb(hex_color):
        h = hex_color.lstrip('#')
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

    @staticmethod
    def _hex(rgb):
        return '#%02X%02X%02X' % tuple(max(0, min(255, round(v))) for v in rgb)

    @staticmethod
    def mix(a, b, amount_of_b):
        """Blend two colors: 0 = all a, 1 = all b."""
        ra, rb = AppTheme._rgb(a), AppTheme._rgb(b)
        return AppTheme._hex([x + (y - x) * amount_of_b for x, y in zip(ra, rb)])

    @staticmethod
    def lighten(color, amount):
        """Move a color towards white (amount > 0) or black (amount < 0), 0..1."""
        return AppTheme.mix(color, '#FFFFFF' if amount > 0 else '#000000', abs(amount))

    @staticmethod
    def luminance(color):
        def channel(v):
            v /= 255
            return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
        r, g, b = (channel(v) for v in AppTheme._rgb(color))
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    @staticmethod
    def readable_text_on(color):
        """White text on darker and medium colors (like the original green buttons),
        black text on light ones such as yellow."""
        return '#FFFFFF' if AppTheme.luminance(color) < 0.4 else '#000000'

    @staticmethod
    def custom_colors(custom):
        """Build a full color set from the Custom settings: a Light/Dark base, the user's
        main color (every shade of it worked out the same way the green ones are), and
        optional background/text colors. Meaning colors always come from the base."""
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
        complete(c)
        for setting, key in AppTheme.CUSTOM_TO_COLOR.items():
            if settings.get(setting):
                c[key] = settings[setting]
        return c

    @staticmethod
    def apply(app, theme='Auto', custom=None):
        """Pick the color set for 'Auto', 'Light', 'Dark' or 'Custom' and style the whole
        app with it. Must be called before any window is created."""
        from PyQt5.QtWidgets import QStyleFactory
        if theme not in AppTheme.THEMES:
            theme = 'Auto'
        AppTheme.COLORS.clear()
        if theme == 'Custom':
            dark = dict(AppTheme.CUSTOM_DEFAULT, **(custom or {}))['base'] == 'Dark'
            AppTheme.COLORS.update(AppTheme.custom_colors(custom))
        else:
            dark = AppTheme.system_prefers_dark(app) if theme == 'Auto' else theme == 'Dark'
            AppTheme.COLORS.update(complete(dict(AppTheme.DARK if dark else AppTheme.LIGHT)))
        AppTheme.current = 'Dark' if dark else 'Light'
        # Fusion looks the same on Linux, Windows, macOS and the Pi, and follows our palette
        # fully, instead of mixing in pieces of the desktop's own theme.
        if 'Fusion' in QStyleFactory.keys():
            app.setStyle('Fusion')
        app.setPalette(AppTheme.palette())
        return AppTheme.current

    # ------------------------------------------------------------------ named themes
    @staticmethod
    def resolve(settings):
        """Turn the saved settings into what apply() needs: ('Auto'|'Light'|'Dark', None) for a
        built-in theme, or ('Custom', colors) for one of the user's own themes. Settings from
        before the Theme Manager ('Custom' + custom_theme) still work."""
        name = settings.get('theme', 'Auto')
        user_themes = settings.get('user_themes') or {}
        if name in user_themes:
            return 'Custom', user_themes[name]
        if name == 'Custom':
            return 'Custom', settings.get('custom_theme', {})
        return (name if name in AppTheme.BUILT_IN else 'Auto'), None

    @staticmethod
    def colors_for(theme, custom=None, app=None):
        """The full color set for a theme, without changing the one in use. Returns
        (colors, 'Light' or 'Dark')."""
        if theme == 'Custom':
            dark = dict(AppTheme.CUSTOM_DEFAULT, **(custom or {}))['base'] == 'Dark'
            return AppTheme.custom_colors(custom), ('Dark' if dark else 'Light')
        dark = AppTheme.system_prefers_dark(app) if theme == 'Auto' else theme == 'Dark'
        return complete(dict(AppTheme.DARK if dark else AppTheme.LIGHT)), ('Dark' if dark else 'Light')

    @staticmethod
    def palette(c=None):
        """A Qt palette for a color set (default: the one in use)."""
        from PyQt5.QtGui import QPalette, QColor
        c = c or AppTheme.COLORS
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
        for role, color in roles.items():
            p.setColor(role, QColor(color))
        if hasattr(QPalette, 'PlaceholderText'):  # Qt 5.12+
            p.setColor(QPalette.PlaceholderText, QColor(c['muted']))
        for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
            p.setColor(QPalette.Disabled, role, QColor(c['disabled_fg']))
        return p

    class use_light:
        """with AppTheme.use_light(): ...  -- temporarily use the light colors
        (for HTML that is saved or opened in a browser, which should always print well)."""
        def __enter__(self):
            self.saved = dict(AppTheme.COLORS)
            AppTheme.COLORS.clear()
            AppTheme.COLORS.update(complete(dict(AppTheme.LIGHT)))

        def __exit__(self, *exc):
            AppTheme.COLORS.clear()
            AppTheme.COLORS.update(self.saved)
            return False

    class for_message_view:
        """with AppTheme.for_message_view(): ...  -- while building the HTML for the message
        pane, use the theme's message background and text colors as the normal ones."""
        def __enter__(self):
            self.saved = dict(AppTheme.COLORS)
            c = AppTheme.COLORS
            if (c['view_bg'], c['view_fg']) != (c['content_bg'], c['fg']):
                bg, fg = c['view_bg'], c['view_fg']
                c.update(content_bg=bg, fg=fg, text=fg,
                         muted=AppTheme.mix(fg, bg, 0.4),
                         row_line=AppTheme.mix(bg, fg, 0.15),
                         message_bg=AppTheme.mix(bg, fg, 0.05))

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
        QMenu::separator {{
            height: 1px;
            background: {c['muted']};
            margin: 4px 8px;
        }}
        QGroupBox::title {{
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 3px 0 3px;
        }}
        """
