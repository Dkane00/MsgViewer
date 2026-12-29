"""The sidebar down the left side of the main window: the application icon, a local
and a UTC clock, and desktop-style buttons (an icon with a short name under it)."""
import os

from PyQt5.QtCore import Qt, QTimer, QDir, QDateTime, QLocale, QPoint, QPointF, QRectF, QSize
from PyQt5.QtGui import QPixmap, QIcon, QColor, QPainter, QPainterPath, QPen
from PyQt5.QtWidgets import (QApplication, QFrame, QWidget, QVBoxLayout, QLabel, QToolButton,
                             QPushButton, QCheckBox)

from app_theme import AppTheme

APP_ICON_SIZE = 56
ICON_SIZE = 40


# ---------------------------------------------------------------------- button icons
# Drawn here, in the theme's button colors, so they match every theme.

def _folder(p, fg, bg):
    path = QPainterPath()
    path.addRoundedRect(QRectF(14, 22, 36, 24), 3, 3)
    tab = QPainterPath()
    tab.addRoundedRect(QRectF(14, 16, 17, 12), 3, 3)
    p.fillPath(path.united(tab), fg)
    p.setPen(QPen(bg, 2.5))
    p.drawLine(QPointF(14, 28), QPointF(50, 28))


def _palette(p, fg, bg):
    p.setBrush(fg)
    p.setPen(Qt.NoPen)
    p.drawEllipse(QRectF(12, 14, 40, 36))
    p.setBrush(bg)
    p.drawEllipse(QRectF(37, 35, 11, 10))              # thumb hole
    for x, y in ((21, 27), (30, 20), (41, 23), (23, 39)):
        p.drawEllipse(QPointF(x, y), 3.6, 3.6)         # paint


def _gear(p, fg, bg):
    p.translate(32, 32)
    for i in range(8):
        tooth = QPainterPath()
        tooth.addRoundedRect(QRectF(-4.5, -21, 9, 10), 2, 2)
        p.save()
        p.rotate(i * 45)
        p.fillPath(tooth, fg)
        p.restore()
    p.setPen(Qt.NoPen)
    p.setBrush(fg)
    p.drawEllipse(QPointF(0, 0), 15, 15)
    p.setBrush(bg)
    p.drawEllipse(QPointF(0, 0), 6.5, 6.5)


def _help(p, fg, bg):
    p.setPen(QPen(fg, 6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    mark = QPainterPath()
    mark.moveTo(22, 24)
    mark.cubicTo(22, 11, 43, 11, 43, 24)
    mark.cubicTo(43, 32, 32, 30, 32, 40)
    p.strokePath(mark, p.pen())
    p.drawPoint(QPointF(32, 50))


def _about(p, fg, bg):
    p.setPen(QPen(fg, 7, Qt.SolidLine, Qt.RoundCap))
    p.drawPoint(QPointF(32, 17))
    p.drawLine(QPointF(32, 29), QPointF(32, 47))


ICONS = {'folders': _folder, 'themes': _palette, 'settings': _gear,
         'help': _help, 'about': _about}


def make_icon(name):
    """A rounded tile with the drawing on it, like a small desktop icon."""
    c = AppTheme.COLORS
    bg, fg = QColor(c['primary']), QColor(c['button_fg'])
    size = 128      # drawn large, scaled down by Qt (stays sharp on high-DPI screens)
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    p = QPainter(pixmap)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(size / 64, size / 64)
    p.setPen(QPen(QColor(c['border']), 3))
    p.setBrush(bg)
    p.drawRoundedRect(QRectF(3, 3, 58, 58), 12, 12)
    p.setPen(Qt.NoPen)
    ICONS[name](p, fg, bg)
    p.end()
    return QIcon(pixmap)


def icon_button(name, text, tooltip, slot):
    """A desktop-style button: the icon, with its short name under it."""
    c = AppTheme.COLORS
    button = QToolButton()
    button.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
    button.setIcon(make_icon(name))
    button.setIconSize(QSize(ICON_SIZE, ICON_SIZE))
    button.setText(text)
    button.setToolTip(tooltip)
    button.setCursor(Qt.PointingHandCursor)
    button.setStyleSheet(f"""
        QToolButton {{ background: transparent; color: {c['fg']}; font-weight: bold;
                       border: 1px solid transparent; border-radius: 6px; padding: 3px 2px; }}
        QToolButton:hover {{ border: 1px solid {c['primary']}; }}
    """)
    button.clicked.connect(lambda _checked=False: slot())
    return button


class Sidebar(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        c = AppTheme.COLORS
        self.setObjectName("sidebar")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(3, 6, 3, 6)
        layout.setSpacing(2)

        self.icon_label = QLabel()
        self.icon_label.setAlignment(Qt.AlignCenter)
        ratio = self.devicePixelRatioF()
        pixmap = QPixmap(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'app_icon.png'))
        if not pixmap.isNull():
            pixmap = pixmap.scaled(int(APP_ICON_SIZE * ratio), int(APP_ICON_SIZE * ratio),
                                   Qt.KeepAspectRatio, Qt.SmoothTransformation)
            pixmap.setDevicePixelRatio(ratio)
            self.icon_label.setPixmap(pixmap)
        layout.addWidget(self.icon_label)

        # Local time in the computer's own format; UTC always 24-hour, smaller and dimmer
        base = self.font().pointSizeF()
        base = base if base > 0 else 10.0
        self.local_clock = self._clock_label(base * 1.25, c['fg'], bold=True)
        self.local_clock.setToolTip("Local time")
        # halfway between the normal and the muted text colors: easy to read, still dimmer
        self.utc_clock = self._clock_label(base, AppTheme.mix(c['fg'], c['muted'], 0.5), bold=False)
        self.utc_clock.setToolTip("UTC (24-hour)")
        layout.addWidget(self.local_clock)
        layout.addWidget(self.utc_clock)

        self.buttons = QWidget()
        self._buttons_layout = QVBoxLayout(self.buttons)
        self._buttons_layout.setContentsMargins(0, 6, 0, 0)
        self._buttons_layout.setSpacing(4)
        layout.addWidget(self.buttons)
        layout.addStretch()

        # (style rules name their widgets, so the window's border rule doesn't spread here)
        self.setStyleSheet(
            f"QFrame#sidebar {{ border: 1px solid {c['border']}; border-radius: 4px; }}"
            "QWidget, QLabel { border: none; }")

        self._clock_timer = QTimer(self)
        self._clock_timer.timeout.connect(self.update_clocks)
        self._clock_timer.start(1000)
        self.update_clocks()

    def _clock_label(self, size, color, bold):
        label = QLabel()
        label.setAlignment(Qt.AlignCenter)
        weight = "bold" if bold else "normal"
        label.setStyleSheet(f"color: {color}; font-size: {size:.1f}pt; font-weight: {weight}; border: none;")
        return label

    def update_clocks(self, now=None):
        now = now or QDateTime.currentDateTime()
        self.local_clock.setText(QLocale.system().toString(now.time(), QLocale.ShortFormat))
        self.utc_clock.setText(now.toUTC().toString("HH:mm") + " UTC")

    def add_button(self, icon, text, tooltip, slot):
        button = icon_button(icon, text, tooltip, slot)
        self._buttons_layout.addWidget(button, 0, Qt.AlignHCenter)
        self._fit_buttons()
        return button

    def _fit_buttons(self):
        """All the buttons as wide as the widest, so they line up."""
        buttons = self.buttons.findChildren(QToolButton)
        width = max(b.sizeHint().width() for b in buttons)
        for b in buttons:
            b.setMinimumWidth(width)


class Popout(QFrame):
    """A small panel that opens beside a button, and closes on a click elsewhere."""

    def __init__(self, parent=None):
        super().__init__(parent, Qt.Popup)
        c = AppTheme.COLORS
        self.setObjectName("popout")
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setStyleSheet(
            AppTheme.get_stylesheet()
            + f"QFrame#popout {{ background-color: {c['background']}; "
              f"border: 2px solid {c['border']}; }}")

    def show_beside(self, button):
        self.adjustSize()
        place = button.mapToGlobal(QPoint(button.width() + 6, 0))
        screen = QApplication.screenAt(button.mapToGlobal(button.rect().center()))
        if screen:      # a button near the bottom: move up so the whole panel shows
            area = screen.availableGeometry()
            place.setY(max(area.top(), min(place.y(), area.bottom() - self.height())))
        self.move(place)
        self.show()


class SettingsPopout(Popout):
    """The Settings button's panel: a list with Notes & Tags and Update, which each open
    their own panel."""

    def __init__(self, button_style, show_notes, show_update, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)

        def add(text, tooltip, slot):
            button = QPushButton(text)
            button.setStyleSheet(button_style + "QPushButton { text-align: left; padding: 3px 10px; }")
            button.setToolTip(tooltip)
            button.clicked.connect(lambda _checked=False: slot())
            layout.addWidget(button)
            return button

        self.notes_button = add(
            "Notes && Tags  \u25B8", "Where your notes and tags are kept, and Clean Up Notes",
            lambda: show_notes(self))
        self.update_button = add(
            "Update  \u25B8", "Check for a new version of MsgViewer",
            lambda: show_update(self))


class NotesPopout(Popout):
    """Opens beside Notes & Tags: the folder they are kept in, a button that opens it,
    and Clean Up Notes."""

    def __init__(self, folder, button_style, open_folder, clean_up, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        title = QLabel("Notes and tags are kept in:")
        title.setStyleSheet(f"color: {AppTheme.COLORS['fg']}; font-weight: bold;")
        layout.addWidget(title)
        # The whole path, with this system's slashes; it can be selected and copied
        self.path_label = QLabel(QDir.toNativeSeparators(folder))
        self.path_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.path_label.setStyleSheet(f"color: {AppTheme.COLORS['fg']};")
        layout.addWidget(self.path_label)

        def add(text, slot):
            button = QPushButton(text)
            button.setStyleSheet(button_style)

            def clicked():
                self.close()
                if parent is not None:
                    parent.close()      # the Settings panel too
                slot()
            button.clicked.connect(lambda _checked=False: clicked())
            layout.addWidget(button)
            return button

        self.open_button = add("Open Notes Folder", open_folder)
        self.clean_up_button = add("Clean Up Notes", clean_up)


class HelpPopout(Popout):
    """Opens beside Help: the user manual."""

    def __init__(self, button_style, open_manual, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        self.manual_button = QPushButton("Open User Manual (PDF)")
        self.manual_button.setStyleSheet(button_style)
        self.manual_button.clicked.connect(lambda _checked=False: (self.close(), open_manual()))
        layout.addWidget(self.manual_button)


class AboutPopout(Popout):
    """Opens beside About: what MsgViewer is, the version in use, and its GitHub page."""

    TEXT = ("MsgViewer gathers the radio messages you receive (FLMsg, FLAMP, MCForms "
            "and Winlink) into one window.\n\n"
            "Created by KD9DSS as FLMsgViewer; updated and renamed MsgViewer by W6MZT "
            "when its functionality was expanded. Free software under the GPL-3.0 license.")

    def __init__(self, version, button_style, open_github, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)
        self.version_label = QLabel(f"MsgViewer {version}")
        self.version_label.setStyleSheet(f"color: {AppTheme.COLORS['fg']}; font-weight: bold;")
        layout.addWidget(self.version_label)
        text = QLabel(self.TEXT)
        text.setWordWrap(True)
        text.setFixedWidth(text.fontMetrics().averageCharWidth() * 44)
        text.setStyleSheet(f"color: {AppTheme.COLORS['fg']};")
        text.setMinimumHeight(text.heightForWidth(text.width()))
        layout.addWidget(text)
        self.github_button = QPushButton("Open GitHub in Web Browser")
        self.github_button.setStyleSheet(button_style)
        self.github_button.clicked.connect(lambda _checked=False: (self.close(), open_github()))
        layout.addWidget(self.github_button)


class UpdatePopout(Popout):
    """Opens beside Update in the Settings panel: the version in use and when updates were
    last checked, check now, and whether to check at startup."""

    def __init__(self, version, last_check, button_style, check_now, check_at_startup,
                 set_check_at_startup, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        # last_check: time of the last check that reached GitHub (seconds), or 0 for none yet
        when = (QLocale.system().toString(QDateTime.fromSecsSinceEpoch(int(last_check)),
                                          QLocale.ShortFormat) if last_check else "never")
        self.version_label = QLabel(f"MsgViewer {version}")
        self.version_label.setStyleSheet(f"color: {AppTheme.COLORS['fg']}; font-weight: bold;")
        self.last_check_label = QLabel(f"Last checked: {when}")
        self.last_check_label.setStyleSheet(f"color: {AppTheme.COLORS['muted']};")
        info = QVBoxLayout()
        info.setSpacing(2)
        info.addWidget(self.version_label)
        info.addWidget(self.last_check_label)
        layout.addLayout(info)

        self.check_button = QPushButton("Check for Updates")
        self.check_button.setStyleSheet(button_style)

        def check():
            self.close()
            if parent is not None:
                parent.close()          # the Settings panel too
            check_now()
        self.check_button.clicked.connect(lambda _checked=False: check())
        layout.addWidget(self.check_button)

        self.auto_checkbox = QCheckBox("Check for updates at startup")
        self.auto_checkbox.setChecked(check_at_startup)
        self.auto_checkbox.setToolTip("Once a day, ask GitHub whether a new MsgViewer is out")
        self.auto_checkbox.toggled.connect(set_check_at_startup)
        layout.addWidget(self.auto_checkbox)
