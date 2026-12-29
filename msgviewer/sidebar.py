"""The sidebar down the left side of the main window: the application icon, a local
and a UTC clock, an arrow that hides or shows the sidebar, and desktop-style buttons
(an icon with a short name under it)."""
import os

from PyQt5.QtCore import Qt, QTimer, QDateTime, QLocale, QPoint, QPointF, QRectF, QSize
from PyQt5.QtGui import QPixmap, QIcon, QColor, QPainter, QPainterPath, QPen
from PyQt5.QtWidgets import (QFrame, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QToolButton,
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


def _broom(p, fg, bg):
    p.translate(32, 32)
    p.rotate(35)
    p.setPen(QPen(fg, 5, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(0, -21), QPointF(0, 0))
    head = QPainterPath()
    head.moveTo(-7, -1)
    head.lineTo(7, -1)
    head.lineTo(13, 19)
    head.lineTo(-13, 19)
    head.closeSubpath()
    p.fillPath(head, fg)
    p.setPen(QPen(bg, 2))
    p.drawLine(QPointF(-9, 5), QPointF(9, 5))
    for x in (-5, 0, 5):
        p.drawLine(QPointF(x, 10), QPointF(x * 1.6, 19))


def _download(p, fg, bg):
    p.setPen(QPen(fg, 6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawLine(QPointF(32, 15), QPointF(32, 36))
    p.drawPolyline(QPointF(22, 28), QPointF(32, 38), QPointF(42, 28))
    p.drawPolyline(QPointF(17, 41), QPointF(17, 49), QPointF(47, 49), QPointF(47, 41))


ICONS = {'folders': _folder, 'themes': _palette, 'settings': _gear,
         'cleanup': _broom, 'update': _download}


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
    def __init__(self, hidden=False, on_hidden_changed=None, parent=None):
        super().__init__(parent)
        c = AppTheme.COLORS
        self._on_hidden_changed = on_hidden_changed
        self.setObjectName("sidebar")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(3, 6, 3, 6)
        layout.setSpacing(2)

        # Everything that the arrow hides
        self.top = QWidget()
        top = QVBoxLayout(self.top)
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(2)
        self.icon_label = QLabel()
        self.icon_label.setAlignment(Qt.AlignCenter)
        ratio = self.devicePixelRatioF()
        pixmap = QPixmap(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'app_icon.png'))
        if not pixmap.isNull():
            pixmap = pixmap.scaled(int(APP_ICON_SIZE * ratio), int(APP_ICON_SIZE * ratio),
                                   Qt.KeepAspectRatio, Qt.SmoothTransformation)
            pixmap.setDevicePixelRatio(ratio)
            self.icon_label.setPixmap(pixmap)
        top.addWidget(self.icon_label)

        # Local time in the computer's own format; UTC always 24-hour, smaller and dimmer
        base = self.font().pointSizeF()
        base = base if base > 0 else 10.0
        self.local_clock = self._clock_label(base * 1.25, c['fg'], bold=True)
        self.local_clock.setToolTip("Local time")
        self.utc_clock = self._clock_label(base * 0.9, c['muted'], bold=False)
        self.utc_clock.setToolTip("UTC (24-hour)")
        top.addWidget(self.local_clock)
        top.addWidget(self.utc_clock)
        layout.addWidget(self.top)

        self.arrow_button = QToolButton()
        self.arrow_button.setCursor(Qt.PointingHandCursor)
        self.arrow_button.setStyleSheet(f"""
            QToolButton {{ background: transparent; color: {c['fg']}; border: 1px solid {c['border']};
                           border-radius: 4px; padding: 0 6px; }}
            QToolButton:hover {{ border: 1px solid {c['primary']}; background: {c['toggle_hover']}; }}
        """)
        self.arrow_button.clicked.connect(lambda _checked=False: self.set_hidden(not self.hidden))
        arrow_row = QHBoxLayout()
        arrow_row.addWidget(self.arrow_button, 0, Qt.AlignHCenter)
        layout.addLayout(arrow_row)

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
        self.hidden = hidden
        self._apply_hidden()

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

    def set_hidden(self, hidden):
        self.hidden = hidden
        self._apply_hidden()
        if self._on_hidden_changed:
            self._on_hidden_changed(hidden)

    def _apply_hidden(self):
        """Hidden: only a narrow strip with the arrow is left."""
        self.top.setVisible(not self.hidden)
        self.buttons.setVisible(not self.hidden)
        self.arrow_button.setText("▶" if self.hidden else "◀")
        self.arrow_button.setToolTip("Show the sidebar" if self.hidden else "Hide the sidebar")
        self.layout().setContentsMargins(1 if self.hidden else 3, 6, 1 if self.hidden else 3, 6)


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
        self.move(button.mapToGlobal(QPoint(button.width() + 6, 0)))
        self.show()


class SettingsPopout(Popout):
    """The Settings button's panel: Clean Up Notes, and Update (which opens its own panel)."""

    def __init__(self, clean_up, show_update, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(8)
        self.clean_up_button = icon_button(
            'cleanup', "Clean Up", "Clean up notes: set aside notes whose message can't be found",
            lambda: (self.close(), clean_up()))
        self.update_button = icon_button(
            'update', "Update ▸", "Check for a new version of MsgViewer",
            lambda: show_update(self))
        layout.addWidget(self.clean_up_button)
        layout.addWidget(self.update_button)


class UpdatePopout(Popout):
    """Opens beside Update in the Settings panel: check now, and whether to check at startup."""

    def __init__(self, button_style, check_now, check_at_startup, set_check_at_startup, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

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
