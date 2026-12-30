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


MESSAGE_LIST_FONT = 'DejaVu Sans'   # shipped in fonts/, so it's the same on every system
_bundled_fonts_loaded = False


def use_message_list_font(tree):
    """Show a message list (rows and headings) in the bundled font, at the system's size.
    If the font files can't be loaded, Qt uses an installed copy or the system font."""
    global _bundled_fonts_loaded
    from PyQt5.QtGui import QFontDatabase
    if not _bundled_fonts_loaded:
        folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts')
        for name in ('DejaVuSans.ttf', 'DejaVuSans-Bold.ttf'):
            QFontDatabase.addApplicationFont(os.path.join(folder, name))
        _bundled_fonts_loaded = True
    font = tree.font()
    font.setFamily(MESSAGE_LIST_FONT)
    tree.setFont(font)
    tree.header().setFont(font)   # a styled heading doesn't follow by itself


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
        'signed': '#0000FF',           # list rows: PGP signed, not checked yet
        'sig_good': '#008A00',         # list rows: signature checked and good
        'sig_bad': '#CC0000',          # list rows: signature doesn't match (and its X mark)
        'sig_unsure': '#946C00',       # list rows: can't be confirmed (no public key...)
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
        'status_green': '#008A00',     # StatRep status colors (dark enough to read on white;
        'status_orange': '#946C00',    #   were #00CC00 and #FFCC00 before 2026-12-14)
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
        'sig_good': '#4CD964',
        'sig_bad': '#FF6B6B',
        'sig_unsure': '#FFD54F',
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

    # Custom theme: what the user may change. Empty string = use the base theme's color.
    # Colors with a fixed meaning (StatRep Green, Yellow and Red, errors,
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
        'signed': '',         # PGP signed rows, not checked yet (blue)
        'sig_good': '',       # signature checked: good (green)
        'sig_bad': '',        # doesn't match (red, with an X mark)
        'sig_unsure': '',     # can't be confirmed, e.g. no public key (amber)
    }
    # user theme setting -> the color it sets in a full color set
    CUSTOM_TO_COLOR = {
        'table_bg': 'table_bg', 'table_text': 'table_fg', 'header_bg': 'header_bg',
        'header_text': 'header_fg', 'message_bg': 'view_bg', 'message_text': 'view_fg',
        'priority': 'priority', 'signed': 'signed', 'sig_good': 'sig_good',
        'sig_bad': 'sig_bad', 'sig_unsure': 'sig_unsure',
    }
    # Ready-made themes, built from the same settings a user theme has. Every pair of
    # colors in them was checked for contrast (at least 4.5 to 1).
    PRESETS = {
        'Ocean': {'base': 'Light',
            'accent': '#1565C0',
            'background': '#E8F1FA',
            'panel': '#F5F9FD',
            'textbox': '#FFFFFF',
            'text': '#0D1B2A',
            'table_bg': '#FFFFFF',
            'table_text': '#0D1B2A',
            'header_bg': '#D0E3F5',
            'header_text': '#0D2E52',
            'message_bg': '#FFFFFF',
            'message_text': '#0D1B2A',
            'priority': '#C62828',
            'signed': '#0050B3',
            'sig_good': '#2E7D32',
            'sig_unsure': '#8A6500',
            'sig_bad': '#C62828',
        },
        'Desert Sand': {'base': 'Light',
            'accent': '#8D5524',
            'background': '#F4ECDD',
            'panel': '#FAF5EC',
            'textbox': '#FFFDF8',
            'text': '#3B2A1A',
            'table_bg': '#FFFDF8',
            'table_text': '#3B2A1A',
            'header_bg': '#E6D5B8',
            'header_text': '#3B2A1A',
            'message_bg': '#FFFDF8',
            'message_text': '#2B1D10',
            'priority': '#B71C1C',
            'signed': '#1A4FA0',
            'sig_good': '#2E7D32',
            'sig_unsure': '#8A6500',
            'sig_bad': '#B71C1C',
        },
        'Mint': {'base': 'Light',
            'accent': '#00796B',
            'background': '#E6F4F1',
            'panel': '#F4FBF9',
            'textbox': '#FFFFFF',
            'text': '#12322D',
            'table_bg': '#FFFFFF',
            'table_text': '#12322D',
            'header_bg': '#C8E8E1',
            'header_text': '#0B3B34',
            'message_bg': '#FBFFFE',
            'message_text': '#12322D',
            'priority': '#C62828',
            'signed': '#1E4FB5',
            'sig_good': '#2E7D32',
            'sig_unsure': '#8A6A00',
            'sig_bad': '#C62828',
        },
        'Lavender': {'base': 'Light',
            'accent': '#6A4C93',
            'background': '#F1EDF7',
            'panel': '#F9F7FC',
            'textbox': '#FFFFFF',
            'text': '#2A2140',
            'table_bg': '#FFFFFF',
            'table_text': '#2A2140',
            'header_bg': '#E0D7EE',
            'header_text': '#2A2140',
            'message_bg': '#FFFFFF',
            'message_text': '#2A2140',
            'priority': '#C62828',
            'signed': '#1F4FB0',
            'sig_good': '#2E7D32',
            'sig_unsure': '#8A6500',
            'sig_bad': '#C62828',
        },
        'High Contrast Light': {'base': 'Light',
            'accent': '#1A1A1A',
            'background': '#FFFFFF',
            'panel': '#FFFFFF',
            'textbox': '#FFFFFF',
            'text': '#000000',
            'table_bg': '#FFFFFF',
            'table_text': '#000000',
            'header_bg': '#000000',
            'header_text': '#FFFFFF',
            'message_bg': '#FFFFFF',
            'message_text': '#000000',
            'priority': '#B00000',
            'signed': '#0000CC',
            'sig_good': '#006400',
            'sig_unsure': '#7A5C00',
            'sig_bad': '#B00000',
        },
        'Midnight Blue': {'base': 'Dark',
            'accent': '#2D66C0',
            'background': '#0F1724',
            'panel': '#16213A',
            'textbox': '#0B1220',
            'text': '#DCE6F2',
            'table_bg': '#111B2E',
            'table_text': '#DCE6F2',
            'header_bg': '#1F3A66',
            'header_text': '#FFFFFF',
            'message_bg': '#0B1220',
            'message_text': '#DCE6F2',
            'priority': '#FF6B6B',
            'signed': '#7FC4FF',
            'sig_good': '#5BD67A',
            'sig_unsure': '#FFD54F',
            'sig_bad': '#FF6B6B',
        },
        'Charcoal Amber': {'base': 'Dark',
            'accent': '#A35F00',
            'background': '#1C1C1C',
            'panel': '#262626',
            'textbox': '#141414',
            'text': '#F0E6D2',
            'table_bg': '#202020',
            'table_text': '#F0E6D2',
            'header_bg': '#3A2E1A',
            'header_text': '#FFC870',
            'message_bg': '#141414',
            'message_text': '#F0E6D2',
            'priority': '#FF7070',
            'signed': '#7DB8FF',
            'sig_good': '#66D17A',
            'sig_unsure': '#FFD24D',
            'sig_bad': '#FF7070',
        },
        'Forest Night': {'base': 'Dark',
            'accent': '#2E7D4F',
            'background': '#121A14',
            'panel': '#1A251D',
            'textbox': '#0E140F',
            'text': '#D8E8DA',
            'table_bg': '#16201A',
            'table_text': '#D8E8DA',
            'header_bg': '#24402E',
            'header_text': '#E8F5EA',
            'message_bg': '#0E140F',
            'message_text': '#D8E8DA',
            'priority': '#FF7A7A',
            'signed': '#80BFFF',
            'sig_good': '#6EE08A',
            'sig_unsure': '#FFD95A',
            'sig_bad': '#FF7A7A',
        },
        'Night Red': {'base': 'Dark',
            'accent': '#8B1A1A',
            'background': '#0A0000',
            'panel': '#140303',
            'textbox': '#070000',
            'text': '#E05A5A',
            'table_bg': '#0E0101',
            'table_text': '#E05A5A',
            'header_bg': '#3A0A0A',
            'header_text': '#FF8080',
            'message_bg': '#070000',
            'message_text': '#E05A5A',
            'priority': '#FFB000',
            'signed': '#F0A0FF',
            'sig_good': '#4CAF50',
            'sig_unsure': '#E0B000',
            'sig_bad': '#FF5A5A',
        },
        'High Contrast Dark': {'base': 'Dark',
            'accent': '#FFD400',
            'background': '#000000',
            'panel': '#000000',
            'textbox': '#000000',
            'text': '#FFFFFF',
            'table_bg': '#000000',
            'table_text': '#FFFFFF',
            'header_bg': '#FFFFFF',
            'header_text': '#000000',
            'message_bg': '#000000',
            'message_text': '#FFFFFF',
            'priority': '#FF5050',
            'signed': '#66CCFF',
            'sig_good': '#00FF66',
            'sig_unsure': '#FFE600',
            'sig_bad': '#FF5050',
        },
    }
    LIGHT_PRESETS = ['Ocean', 'Desert Sand', 'Mint', 'Lavender', 'High Contrast Light']
    DARK_PRESETS = ['Midnight Blue', 'Charcoal Amber', 'Forest Night', 'Night Red', 'High Contrast Dark']
    # shown in the Theme Manager, can't be changed (only copied, or edited into a new theme)
    BUILT_IN = ['Auto', 'Light'] + LIGHT_PRESETS + ['Dark'] + DARK_PRESETS

    # Readability. Each text color is checked against the backgrounds it is drawn on.
    # Minimums are the WCAG ones: 4.5 to 1 for normal text, 3 to 1 for the bold
    # important text (priority and signature colors).
    MIN_CONTRAST = 3.0          # important text
    MIN_TEXT_CONTRAST = 4.5     # normal text
    # (setting, the settings it falls back to when not set, color key, label,
    #  [backgrounds it is drawn on], minimum contrast, important?)
    CHECKS = [
        ('priority', (), 'priority', "Priority / critical text", ['table', 'panel', 'message'], 3.0, True),
        ('signed', (), 'signed', "PGP signed text", ['table', 'panel'], 3.0, True),
        ('sig_good', (), 'sig_good', "Good signature text", ['table', 'panel'], 3.0, True),
        ('sig_bad', (), 'sig_bad', "Bad signature text", ['table', 'panel'], 3.0, True),
        ('sig_unsure', (), 'sig_unsure', "Unconfirmed signature text", ['table', 'panel'], 3.0, True),
        ('text', (), 'fg', "Main window text", ['window', 'panel', 'boxes'], 4.5, False),
        ('table_text', ('text',), 'table_fg', "Table text", ['table'], 4.5, False),
        ('header_text', ('text',), 'header_fg', "Table header text", ['header'], 4.5, False),
        ('message_text', ('text',), 'view_fg', "Viewed message text", ['message'], 4.5, False),
    ]
    IMPORTANT = [(c[0], c[2], c[3], c[4]) for c in CHECKS if c[6]]
    BACKGROUNDS = {   # name: (color key, label, the settings that set it)
        'window': ('background', "the main window background", ('background',)),
        'panel': ('container_bg', "the panel background", ('panel',)),
        'boxes': ('content_bg', "the note and search box background", ('textbox',)),
        'table': ('table_bg', "the table background", ('table_bg', 'panel')),
        'header': ('header_bg', "the table header background", ('header_bg', 'panel')),
        'message': ('view_bg', "the viewed message background", ('message_bg', 'textbox')),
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
    def x_icon(color):
        """A bold X in the given color: marks a bad signature in the message list."""
        from PyQt5.QtCore import Qt, QPointF
        from PyQt5.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
        pixmap = QPixmap(56, 56)     # drawn large, shown at 14 x 14
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor(color), 11, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(QPointF(10, 10), QPointF(46, 46))
        painter.drawLine(QPointF(46, 10), QPointF(10, 46))
        painter.end()
        # The same X when the row is selected (Qt would tint it otherwise)
        icon = QIcon(pixmap)
        icon.addPixmap(pixmap, QIcon.Selected)
        return icon

    @staticmethod
    def caution_icon():
        """A yellow caution triangle: marks a message whose checksum failed."""
        from PyQt5.QtCore import Qt, QPointF
        from PyQt5.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QPolygonF
        pixmap = QPixmap(56, 56)     # drawn large, shown at 14 x 14
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor('#7A5A00'), 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.setBrush(QColor('#FFCC00'))
        painter.drawPolygon(QPolygonF([QPointF(28, 3), QPointF(54, 51), QPointF(2, 51)]))
        painter.setPen(QPen(QColor('#000000'), 7, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(QPointF(28, 20), QPointF(28, 33))
        painter.drawPoint(QPointF(28, 43))
        painter.end()
        icon = QIcon(pixmap)
        icon.addPixmap(pixmap, QIcon.Selected)   # stays yellow on a selected row
        return icon

    @staticmethod
    def with_check_icon(icon_file, color):
        """An icon file with a checkmark in the given color to the right of it: marks a
        priority message whose signature is good. Wider than tall (32 x 14)."""
        from PyQt5.QtCore import Qt, QPointF, QRect
        from PyQt5.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QPolygonF
        pixmap = QPixmap(128, 56)    # drawn large, shown at 32 x 14
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        painter.drawPixmap(QRect(0, 0, 56, 56), QPixmap(icon_file))
        painter.setPen(QPen(QColor(color), 11, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.drawPolyline(QPolygonF([QPointF(76, 30), QPointF(90, 45), QPointF(119, 11)]))
        painter.end()
        icon = QIcon(pixmap)
        icon.addPixmap(pixmap, QIcon.Selected)
        return icon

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
        # StatRep colors can't be chosen, so keep them readable on any message background
        for key in ('status_green', 'status_orange', 'status_red'):
            c[key] = AppTheme.readable_shade(c[key], c['view_bg'], AppTheme.MIN_CONTRAST)
        return c

    @staticmethod
    def readable_shade(color, background, minimum):
        """The color itself if it can be read on the background, or else the nearest lighter
        or darker shade of it that can."""
        for step in range(21):
            for end in ('#000000', '#FFFFFF'):
                shade = AppTheme.mix(color, end, step / 20)
                if AppTheme.contrast(shade, background) >= minimum:
                    return shade
        return AppTheme.readable_text_on(background)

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
        app.setStyleSheet(AppTheme.scrollbar_stylesheet())
        return AppTheme.current

    @staticmethod
    def scrollbar_stylesheet():
        """A scroll bar handle that stands out from its track in every theme. Set on the
        whole app. Widget style sheets must name their widget (QTextEdit { ... }), or
        their padding lands on the scroll bar too and squeezes the handle away."""
        c = AppTheme.COLORS
        handle = AppTheme.mix(c['content_bg'], c['fg'], 0.45)
        hover = AppTheme.mix(c['content_bg'], c['fg'], 0.65)
        return f"""
            QScrollBar::handle {{ background-color: {handle}; border-radius: 3px; }}
            QScrollBar::handle:hover {{ background-color: {hover}; }}
            QScrollBar::handle:vertical {{ min-height: 30px; }}
            QScrollBar::handle:horizontal {{ min-width: 30px; }}
        """

    # ------------------------------------------------------------------ named themes
    @staticmethod
    def settings_for(name):
        """The theme settings (as a user theme stores them) for a built-in theme."""
        if name in AppTheme.PRESETS:
            return dict(AppTheme.CUSTOM_DEFAULT, **AppTheme.PRESETS[name])
        return dict(AppTheme.CUSTOM_DEFAULT, base=AppTheme.colors_for(name)[1])

    @staticmethod
    def contrast(a, b):
        """WCAG contrast ratio of two colors, from 1 (same) to 21 (black on white)."""
        la, lb = AppTheme.luminance(a), AppTheme.luminance(b)
        return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)

    @staticmethod
    def readability_problems(settings, only=None):
        """Text that would be hard to read in a theme (settings as a user theme stores them).
        A pair is only judged when the theme sets the text color or the background itself,
        so colors a theme doesn't touch are left as they are.
        only: judge just the text colors this setting changes (all their backgrounds).
        Returns a list of dicts: setting, label, color, bg_label, bg_color, ratio, minimum,
        important (True for priority/signed/StatRep text: those must be fixed; normal text
        only gets a warning)."""
        settings = dict(AppTheme.CUSTOM_DEFAULT, **(settings or {}))
        c = AppTheme.custom_colors(settings)
        problems = []
        for setting, fallbacks, key, label, backgrounds, minimum, important in AppTheme.CHECKS:
            own = settings.get(setting)
            text_set = bool(own) or any(settings.get(f) for f in fallbacks)
            if only and not (only == setting or (only in fallbacks and not own)):
                continue
            for bg in backgrounds:
                bg_key, bg_label, bg_settings = AppTheme.BACKGROUNDS[bg]
                if not (only or text_set or any(settings.get(x) for x in bg_settings)):
                    continue
                ratio = AppTheme.contrast(c[key], c[bg_key])
                if ratio < minimum:
                    problems.append(dict(setting=setting, label=label, color=c[key], bg_label=bg_label,
                                         bg_color=c[bg_key], ratio=ratio, minimum=minimum,
                                         important=important))
        return problems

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
        if name in AppTheme.PRESETS:
            return 'Custom', AppTheme.PRESETS[name]
        return (name if name in AppTheme.BUILT_IN else 'Auto'), None

    @staticmethod
    def colors_for(theme, custom=None, app=None):
        """The full color set for a theme, without changing the one in use. Returns
        (colors, 'Light' or 'Dark')."""
        if theme in AppTheme.PRESETS:
            theme, custom = 'Custom', AppTheme.PRESETS[theme]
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
        QCheckBox::indicator:indeterminate {{ border: 1px solid {c['fg']}; background-color: {c['muted']}; }}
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
