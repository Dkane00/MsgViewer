"""Take the user-manual screenshots from the manual's own copy of the viewer.
Run from manual/app with HOME=manual/home.  Usage: shoot.py <manual dir> <theme> <which>"""
import sys, os, shutil, webbrowser
sys.path.insert(0, os.getcwd())
from PyQt5.QtWidgets import QApplication, QMessageBox, QPushButton, QDialog
from PyQt5.QtCore import QTimer, Qt, QDate, QRect, QPoint
from PyQt5.QtGui import QPainter, QColor, QFont, QPen, QImage, QTextCursor
from PyQt5.QtTest import QTest

M, THEME, WHICH = sys.argv[1], sys.argv[2], sys.argv[3]
OUT = M + "/shots"
app = QApplication(sys.argv)
from app_theme import AppTheme
custom = {'base': 'Light', 'accent': '#1E6FD9'} if THEME == 'CustomBlue' else None
AppTheme.apply(app, 'Custom' if custom else THEME, custom)
import flmsgviewer
from manage_tags_dialog import ManageTagsDialog
from custom_theme_dialog import CustomThemeDialog

opened = []
webbrowser.open = lambda url, *a, **k: opened.append(url)
QMessageBox.exec_ = lambda self: QMessageBox.Ok   # "saved" boxes etc. close themselves

w = flmsgviewer.FileViewerApp()
w.resize(1100, 820); w.move(0, 0); w.show()
t = w.file_treeview


def pump(n=3):
    for _ in range(n):
        app.processEvents()


def save(img, name):
    img.save(f"{OUT}/{name}.png"); print("shot", name, img.width(), "x", img.height())


def grab(widget, name):
    pump(); save(widget.grab().toImage(), name)


def region(widgets, name, pad=6):
    """Screenshot of the part of the window covering the given widgets."""
    pump()
    full = w.grab().toImage()
    rect = None
    for wd in widgets:
        r = QRect(wd.mapTo(w, QPoint(0, 0)), wd.size())
        rect = r if rect is None else rect.united(r)
    rect = rect.adjusted(-pad, -pad, pad, pad).intersected(full.rect())
    save(full.copy(rect), name)


def callouts(img, points):
    """Numbered circles on an overview screenshot."""
    p = QPainter(img); p.setRenderHint(QPainter.Antialiasing)
    font = QFont(); font.setBold(True); font.setPointSize(12); p.setFont(font)
    for n, (x, y) in enumerate(points, 1):
        p.setPen(QPen(QColor('white'), 2)); p.setBrush(QColor('#D32F2F'))
        p.drawEllipse(QPoint(x, y), 15, 15)
        p.drawText(QRect(x - 15, y - 15, 30, 30), Qt.AlignCenter, str(n))
    p.end(); return img


def row(name):
    return next(t.topLevelItem(i) for i in range(t.topLevelItemCount()) if t.topLevelItem(i).text(w.COL_FILE) == name)


def select(name):
    it = row(name); t.setCurrentItem(it); t.scrollToItem(it); pump()


def at(widget, dx=0.5, dy=0.5):
    p = widget.mapTo(w, QPoint(int(widget.width() * dx), int(widget.height() * dy)))
    return p.x(), p.y()


def dialog_from_filters(setup, name, crop=None):
    d = flmsgviewer.FilterDialog(w.tag_manager, w); setup(d); d.show(); pump()
    img = d.grab().toImage()
    if crop:
        img = img.copy(crop(d))
    save(img, name); d.close()


def main_tour():
    w.set_note_panel_open(True); w.set_tags_section_open(False)
    w.content_splitter.setSizes([420, 150]); w.splitter.setSizes([300, 470])
    t.sortByColumn(w.COL_RECEIVED, Qt.DescendingOrder)
    select('N5CALL-261201-2000Z-STAT.k2s')
    w.set_status("Note saved", 'info')
    img = w.grab().toImage()
    save(img.copy(), "main_window")
    def right_of(widget, gap=22, dy=0.5):
        p = widget.mapTo(w, QPoint(widget.width(), int(widget.height() * dy))); return p.x() + gap, p.y()
    def left_of(widget, gap=22, dy=0.5):
        p = widget.mapTo(w, QPoint(0, int(widget.height() * dy))); return p.x() - gap, p.y()
    legend_end = w.legend_label.mapTo(w, QPoint(w.legend_label.sizeHint().width() + 22, w.legend_label.height() // 2))
    save(callouts(img, [at(w.directories_button, 0.9), at(w.search_box, 0.96), at(t, 0.975, 0.06),
                        (legend_end.x(), legend_end.y()), at(w.verify_sig_button, 0.06),
                        at(w.text_content, 0.95, 0.3), right_of(w.note_status_label, -30),
                        at(w.note_text, 0.96, 0.5), left_of(w.refresh_state_label)]), "main_callouts")

    # Message list close-up, search
    region([w.search_box, t, w.legend_label], "message_list")
    w.search_box.setText("bridge"); pump()
    region([w.search_box, w.list_count_label, t], "search")
    w.search_box.clear(); pump()

    # Reading different forms
    for name, shot in (('EXAMPLE-NATL-RR-261201-1700Z-BRIEF-sig.k2s', 'form_blank'),
                       ('N3CALL-261202-0930Z-SIT.k2s', 'form_sitrep'),
                       ('N5CALL-261201-2000Z-STAT.k2s', 'form_statrep'),
                       ('N7CALL-261126-1200Z-SPOT.k2s', 'form_spotrep')):
        select(name); region([w.text_content], shot)
    # FLMsg built-in forms and a plain blank message (note hidden, so more of the form shows)
    w.set_note_panel_open(False)
    for name, shot in (('N2CALL-261202-1530Z-ICS213.213', 'form_ics213'),
                       ('N3CALL-261202-1100Z-RADIOGRAM.m2s', 'form_radiogram'),
                       ('N8CALL-261125-EXERCISE.b2s', 'form_b2s')):
        select(name); region([w.text_content], shot)
    w.set_note_panel_open(True)
    select('N2CALL-261202-1530Z-ICS213.213'); w.view_form_in_browser(); pump()
    shutil.copy(M + "/app/temp_form.html", M + "/app/temp_ics213.html")

    # PGP signatures: valid, tampered, sender's key missing; the details window for each
    sig_windows = []
    def grab_sig(self):
        self.resize(560, 470); self.show(); pump(); sig_windows.append(self.grab().toImage()); return 1
    flmsgviewer.SignatureViewer.exec_ = grab_sig
    select('EXAMPLE-NATL-RR-261201-1700Z-BRIEF-sig.k2s')
    region([w.verify_sig_button, w.sign_button, w.view_form_button, w.save_html_button], "message_buttons")
    w.verify_signature(); save(sig_windows[-1], "sig_valid")
    select('EXAMPLE-NATL-RR-261124-1700Z-BRIEF-sig.k2s')
    w.sig_flash_timer.stop()
    if not w.sig_flash_on:
        w._flash_sig_button()
    region([w.verify_sig_button, w.sign_button], "sig_button_tampered")
    w.verify_signature(); save(sig_windows[-1], "sig_tampered")
    select('N1CALL-261130-1900Z-NETCHECK.k2s')
    region([w.verify_sig_button, w.sign_button], "sig_button_unverified")
    w.verify_signature(); save(sig_windows[-1], "sig_unverified")
    select('N2CALL-261202-1415Z-ROADCLOSED.k2s')
    region([w.verify_sig_button, w.sign_button], "sig_button_unsigned")
    # Sign: the key chooser (two demo keys) - grabbed, then cancelled
    real_exec = QDialog.exec_
    def grab_picker(self):
        if self.windowTitle() == "Choose Signing Key":
            self.show(); pump(); save(self.grab().toImage(), "sign_choose_key"); return QDialog.Rejected
        return real_exec(self)
    QDialog.exec_ = grab_picker
    w.sign_current_message()
    QDialog.exec_ = real_exec

    # View Form (opened in the browser) and Save to HTML
    select('EXAMPLE-NATL-RR-261201-1700Z-BRIEF-sig.k2s')
    w.view_form_in_browser(); pump()
    print("view form file:", opened[-1] if opened else None)

    # Notes
    select('N2CALL-261202-1415Z-ROADCLOSED.k2s')
    w.content_splitter.setSizes([260, 260]); pump()
    region([w.note_widget], "note_saved")
    w.note_text.moveCursor(QTextCursor.End)
    QTest.keyClicks(w.note_text, " Also tell N4CALL."); pump()
    region([w.note_widget], "note_unsaved")
    box = []
    def show_box(self):
        self.show(); pump(); box.append(self.grab().toImage()); return None
    QMessageBox.exec_ = show_box
    w.check_unsaved_note(); save(box[0], "unsaved_prompt")
    QMessageBox.exec_ = lambda self: QMessageBox.Ok
    w.load_note(); pump()
    w.set_note_panel_open(False); pump()
    region([w.text_content, w.note_widget], "note_hidden")
    w.set_note_panel_open(True)

    # Tags
    w.set_tags_section_open(True); pump()
    region([w.note_widget], "tags_open")
    select('N4CALL-261129-1600Z-SIT.k2s'); w.set_tags_section_open(False); w.set_note_panel_open(False); pump()
    region([w.tags_toggle_button, w.note_toggle_button, w.note_status_label], "tags_button_dim")
    select('N2CALL-261202-1415Z-ROADCLOSED.k2s'); pump()
    region([w.tags_toggle_button, w.note_toggle_button, w.note_status_label], "tags_button_bright")
    w.set_note_panel_open(True)
    m = ManageTagsDialog(w.tag_manager, w); m.show(); pump(); grab(m, "manage_tags"); m.close()

    # Filters
    dialog_from_filters(lambda d: None, "filters_window")
    dialog_from_filters(lambda d: d.resize(d.width(), 1150), "filters_form_types",
                        crop=lambda d: QRect(d.form_checkboxes['SitRep'].parentWidget().parentWidget()
                                             .parentWidget().parentWidget().mapTo(d, QPoint(0, 0)),
                                             d.form_checkboxes['SitRep'].parentWidget().parentWidget()
                                             .parentWidget().parentWidget().size()).adjusted(-4, -4, 4, 4))
    def busy(d):
        d.highlight_checkbox.setChecked(True)
        d.date_combo.setCurrentText('Last 7 Days'); d.date_combo.activated.emit(2)
    dialog_from_filters(busy, "filters_example")
    def custom_range(d):
        d.date_combo.setCurrentText('Custom range'); d.date_combo.activated.emit(4)
        d.from_date.setDate(QDate(2026, 11, 28)); d.to_date.setDate(QDate(2026, 12, 2))
    dialog_from_filters(custom_range, "filters_custom_date",
                        crop=lambda d: QRect(d.date_combo.parentWidget().mapTo(d, QPoint(0, 0)),
                                             d.date_combo.parentWidget().size()).adjusted(-4, -4, 4, 4))
    w.show_only_highlighted = True; w._update_filter_button(); w.reload_directory()
    QTimer.singleShot(2500, after_filter)


def after_filter():
    region([w.directories_button, w.filter_button, w.clear_filters_button, t], "filters_on")
    w.clear_filters()
    QTimer.singleShot(2500, arrival)


def arrival():
    select('N5CALL-261201-2000Z-STAT.k2s')
    shutil.copy(M + "/incoming/N9CALL-261203-0815Z-ROADOPEN.k2s", M + "/demo/ICS/messages/")
    QTimer.singleShot(5000, after_arrival)


def after_arrival():
    t.sortByColumn(w.COL_RECEIVED, Qt.DescendingOrder); t.scrollToTop(); pump()
    full = w.grab().toImage()
    top = t.mapTo(w, QPoint(0, 0)); list_rect = QRect(top, t.size())
    sb = QRect(w.statusBar.mapTo(w, QPoint(0, 0)), w.statusBar.size())
    count = QRect(w.list_count_label.mapTo(w, QPoint(0, 0)), w.list_count_label.size())
    save(full.copy(list_rect.united(count).adjusted(-6, -6, 6, 6)), "new_message_list")
    save(full.copy(sb), "new_message_status")
    os.remove(M + "/demo/ICS/messages/N9CALL-261203-0815Z-ROADOPEN.k2s")
    # Status bar kinds
    shots = []
    for level, text in [('info', "Tag 'Weather' added"), ('new', "New message: County Road 7 bridge reopened"),
                        ('warning', "Signed, but you don't have the sender's public key"),
                        ('error', "Couldn't save note: permission denied")]:
        w.set_status(text, level); pump(); shots.append(w.statusBar.grab().toImage())
    img = QImage(shots[0].width(), sum(s.height() for s in shots) + 9, QImage.Format_ARGB32); img.fill(QColor('#9E9E9E'))
    p = QPainter(img); y = 0
    for s in shots:
        p.drawImage(0, y, s); y += s.height() + 3
    p.end(); save(img, "status_kinds")
    # Settings, custom theme, orphaned notes, first run
    nice_html = "/home/user/flmsg-viewer/flmsgviewer3_8_Share/Saved_HTML"
    d = flmsgviewer.DirectoriesDialog(w.load_settings(), w)
    for i, text in enumerate(["/home/user/.nbems/ICS/messages", "/home/user/.nbems/FLAMP/rx"]):
        d.file_list.item(i).setText(text)   # show the usual paths, not the manual's scratch folders
    d.html_path.setText(nice_html)
    d.show(); pump(); grab(d, "settings"); d.close()
    d = flmsgviewer.DirectoriesDialog({'directories': [], 'html_save_directory': nice_html}, w)
    d.show(); pump(); grab(d, "settings_first_run"); d.close()
    c = CustomThemeDialog({'base': 'Light', 'accent': '#1E6FD9'}, w); c.show(); pump(); grab(c, "custom_theme"); c.close()
    o = flmsgviewer.OrphanedNotesDialog(w.notes_dir, w.selected_directories, w); o.show(); pump()
    o.notes_list.item(0).setSelected(True); pump(); grab(o, "orphaned_notes"); o.close()
    app.quit()


def theme_only():
    w.set_note_panel_open(True); w.set_tags_section_open(True)
    w.content_splitter.setSizes([400, 170]); w.splitter.setSizes([300, 470])
    t.sortByColumn(w.COL_RECEIVED, Qt.DescendingOrder)
    select('N2CALL-261202-1415Z-ROADCLOSED.k2s'); w.set_status("Note saved", 'info')
    grab(w, f"theme_{THEME.lower()}"); app.quit()


QTimer.singleShot(2500, main_tour if WHICH == 'tour' else theme_only)
app.exec_()
