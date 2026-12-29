"""The sidebar down the left side of the main window: the application icon, a local
and a UTC clock, and the buttons that used to be in the Settings menu."""
import os

from PyQt5.QtCore import Qt, QTimer, QDateTime, QLocale, QPoint
from PyQt5.QtGui import QPixmap, QFont, QFontMetrics
from PyQt5.QtWidgets import QFrame, QVBoxLayout, QLabel, QPushButton, QCheckBox

from app_theme import AppTheme

ICON_SIZE = 72


class Sidebar(QFrame):
    def __init__(self, button_style, parent=None):
        super().__init__(parent)
        c = AppTheme.COLORS
        self._button_style = button_style
        self.setObjectName("sidebar")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 8, 6, 8)
        layout.setSpacing(6)

        self.icon_label = QLabel()
        self.icon_label.setAlignment(Qt.AlignCenter)
        ratio = self.devicePixelRatioF()
        pixmap = QPixmap(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'app_icon.png'))
        if not pixmap.isNull():
            pixmap = pixmap.scaled(int(ICON_SIZE * ratio), int(ICON_SIZE * ratio),
                                   Qt.KeepAspectRatio, Qt.SmoothTransformation)
            pixmap.setDevicePixelRatio(ratio)
            self.icon_label.setPixmap(pixmap)
        layout.addWidget(self.icon_label)

        # Local time in the computer's own format; UTC always 24-hour, smaller and dimmer
        base = self.font().pointSizeF()
        base = base if base > 0 else 10.0
        self.local_clock = self._clock_label(base * 1.5, c['fg'], bold=True)
        self.local_clock.setToolTip("Local time")
        self.utc_clock = self._clock_label(base * 1.1, c['muted'], bold=False)
        self.utc_clock.setToolTip("UTC (24-hour)")
        layout.addWidget(self.local_clock)
        layout.addWidget(self.utc_clock)
        layout.addSpacing(8)

        self._buttons_layout = QVBoxLayout()
        self._buttons_layout.setSpacing(4)
        layout.addLayout(self._buttons_layout)
        layout.addStretch()

        # (style rules name their widgets, so the window's border rule doesn't spread here)
        self.setStyleSheet(
            f"QFrame#sidebar {{ border: 1px solid {c['border']}; border-radius: 4px; }}"
            "QLabel { border: none; }")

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

    def add_button(self, text, tooltip, slot):
        button = QPushButton(text)
        button.setStyleSheet(self._button_style)
        button.setToolTip(tooltip)
        button.clicked.connect(lambda _checked=False: slot())
        self._buttons_layout.addWidget(button)
        self._fit_width()
        return button

    def _fit_width(self):
        """Wide enough for the longest button name in bold."""
        font = QFont(self.font())
        font.setBold(True)
        metrics = QFontMetrics(font)
        widths = [metrics.horizontalAdvance(b.text()) for b in self.findChildren(QPushButton)]
        self.setFixedWidth(max(max(widths, default=0) + 44, ICON_SIZE + 40))


class UpdatePopout(QFrame):
    """The small panel that opens beside the Update button."""

    def __init__(self, button_style, check_now, check_at_startup, set_check_at_startup, parent=None):
        super().__init__(parent, Qt.Popup)
        c = AppTheme.COLORS
        self.setObjectName("updatePopout")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        self.check_button = QPushButton("Check for Updates")
        self.check_button.setStyleSheet(button_style)
        self.check_button.clicked.connect(lambda _checked=False: (self.close(), check_now()))
        layout.addWidget(self.check_button)

        self.auto_checkbox = QCheckBox("Check for updates at startup")
        self.auto_checkbox.setChecked(check_at_startup)
        self.auto_checkbox.setToolTip("Once a day, ask GitHub whether a new MsgViewer is out")
        self.auto_checkbox.toggled.connect(set_check_at_startup)
        layout.addWidget(self.auto_checkbox)

        self.setStyleSheet(
            AppTheme.get_stylesheet()
            + f"QFrame#updatePopout {{ background-color: {c['background']}; "
              f"border: 2px solid {c['border']}; }}")

    def show_beside(self, button):
        self.adjustSize()
        self.move(button.mapToGlobal(QPoint(button.width() + 6, 0)))
        self.show()
