"""The quick filter row under Refresh and Filters: an on/off button for AmRRON, MAGNET,
MCForms and Winlink, each with a pull-down of its form types as tick boxes."""
from PyQt5.QtCore import Qt, QPoint, pyqtSignal
from PyQt5.QtWidgets import QApplication, QCheckBox, QHBoxLayout, QPushButton, QVBoxLayout

from app_theme import AppTheme
from form_types import FILTER_GROUPS, FILTER_TOOLTIPS
from sidebar import Popout

# (button text, the section of the Filters window whose form types it turns on)
ITEMS = [
    ('AmRRON', 'AmRRON / Custom'),
    ('MAGNET', 'MAGNET'),
    ('MCForms', 'MCForms (JS8Call)'),
    ('Winlink', 'Winlink (Pat)'),
]

# What the folder scan is given when buttons are on but nothing is ticked: it matches no
# message. (An empty list would mean "no form filter" and show everything.)
NO_FORMS = ['(nothing ticked)']


def form_names(item):
    """The form types listed under an item. Read each time: Winlink's follow Pat's folders."""
    section = dict(ITEMS)[item]
    return list(dict(FILTER_GROUPS)[section])


class QuickFilters(QHBoxLayout):
    """The row. It remembers which buttons are on and which boxes are unticked (so a form
    type that appears later starts ticked); the main window saves state() and reloads."""

    # ('toggle', item, on) or ('tick', item, form name, ticked). The window decides whether
    # to go ahead (an unsaved note can cancel it) and then calls apply().
    change_requested = pyqtSignal(tuple)

    def __init__(self):
        super().__init__()
        self.setSpacing(8)
        self.on = set()
        self.unticked = set()
        self.popup = None
        self.buttons = {}
        self.arrows = {}
        for item, _section in ITEMS:
            pair = QHBoxLayout()
            pair.setSpacing(0)
            button = QPushButton()
            button.setCheckable(True)
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(lambda on, i=item: self.change_requested.emit(('toggle', i, on)))
            arrow = QPushButton("▼")
            arrow.setCursor(Qt.PointingHandCursor)
            arrow.setToolTip(f"Choose which {item} form types are shown")
            arrow.clicked.connect(lambda _checked=False, i=item: self.open_list(i))
            pair.addWidget(button, 1)
            pair.addWidget(arrow)
            self.addLayout(pair, 1)
            self.buttons[item] = button
            self.arrows[item] = arrow
        self.refresh()

    # ------------------------------------------------------------------ state
    def restore(self, saved):
        saved = saved if isinstance(saved, dict) else {}
        self.on = {i for i in saved.get('on', []) if i in self.buttons}
        self.unticked = set(saved.get('unticked', []))
        self.refresh()

    def state(self):
        return {'on': [i for i, _ in ITEMS if i in self.on], 'unticked': sorted(self.unticked)}

    def apply(self, change):
        if change[0] == 'toggle':
            _, item, on = change
            self.on.add(item) if on else self.on.discard(item)
        else:
            _, _item, name, ticked = change
            self.unticked.discard(name) if ticked else self.unticked.add(name)
        self.refresh()

    def turn_all_off(self):
        self.on.clear()
        self.refresh()

    def ticked(self, item):
        return [n for n in form_names(item) if n not in self.unticked]

    def form_filter(self, panel_forms):
        """The form types to show, given those ticked in the Filters window: what's ticked
        there plus what the buttons that are on add. (Date, tags etc. still narrow it.)"""
        if not self.on:
            return panel_forms
        forms = set(panel_forms)
        for item in self.on:
            forms.update(self.ticked(item))
        return sorted(forms) or NO_FORMS

    def summary(self):
        """'MAGNET, Winlink (2 of 5 types)' for the Filters button's tooltip."""
        parts = []
        for item, _ in ITEMS:
            if item in self.on:
                n, total = len(self.ticked(item)), len(form_names(item))
                parts.append(item if n == total else f"{item} ({n} of {total} types)")
        return ", ".join(parts)

    # ------------------------------------------------------------------ look
    def refresh(self):
        """On: filled amber (as 'Filters: ON') with a tick. Off: a plain outline."""
        c = AppTheme.COLORS
        for item, button in self.buttons.items():
            on = item in self.on
            if on:
                bg, hover = c['filter_on'], c['filter_on_hover']
                fg, edge = AppTheme.readable_text_on(c['filter_on']), c['border']
                hover_fg = fg
            else:
                bg, hover, fg, edge = c['background'], c['primary_hover'], c['fg'], c['border']
                hover_fg = c['button_fg']
            style = (f"QPushButton {{ background-color: {bg}; color: {fg}; font-weight: bold;"
                     f" border: 2px solid {edge}; padding: 3px 4px; }}"
                     f"QPushButton:hover {{ background-color: {hover}; color: {hover_fg}; }}")
            button.setChecked(on)
            button.setText(("✔ " if on else "") + item)
            button.setStyleSheet(style + "QPushButton { min-width: 60px;"
                                 " border-top-right-radius: 0; border-bottom-right-radius: 0; }")
            button.setToolTip(f"{item} filter is ON: click to turn it off" if on
                              else f"{item} filter is off: click to show {item} messages")
            self.arrows[item].setStyleSheet(
                style + "QPushButton { min-width: 18px; max-width: 18px; font-size: 8pt;"
                " border-left-width: 1px; border-top-left-radius: 0;"
                " border-bottom-left-radius: 0; }")
            self.arrows[item].setFixedHeight(button.sizeHint().height())
            button.setFixedHeight(button.sizeHint().height())

    # ------------------------------------------------------------------ pull-down
    def open_list(self, item):
        """The item's form types with tick boxes, under its button. It stays open while
        ticking and closes on a click elsewhere."""
        button, arrow = self.buttons[item], self.arrows[item]
        popup = Popout(button.window())
        layout = QVBoxLayout(popup)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(5)
        popup.boxes = {}
        for name in form_names(item):
            box = QCheckBox(name.replace('&', '&&'))
            box.setChecked(name not in self.unticked)
            box.setToolTip(FILTER_TOOLTIPS.get(name, ''))
            box.toggled.connect(
                lambda ticked, n=name: self.change_requested.emit(('tick', item, n, ticked)))
            layout.addWidget(box)
            popup.boxes[name] = box
        popup.destroyed.connect(lambda _=None: setattr(self, 'popup', None))
        popup.adjustSize()
        popup.setMinimumWidth(button.width() + arrow.width())
        popup.adjustSize()
        place = button.mapToGlobal(QPoint(0, button.height() + 2))
        screen = QApplication.screenAt(button.mapToGlobal(button.rect().center()))
        if screen:      # near the right edge: move left so the whole list shows
            area = screen.availableGeometry()
            place.setX(max(area.left(), min(place.x(), area.right() - popup.width())))
        popup.move(place)
        self.popup = popup
        popup.show()
