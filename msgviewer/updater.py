# Copyright (c) 2026 David Kane W6MZT
# Co-authored by Claude Opus 5.5 (Anthropic)
#
# Licensed under the GNU General Public License v3.0.
"""Checking GitHub for a newer MsgViewer, and updating a copy put there by the installer.

The installers (install.sh / install.ps1) put MsgViewer in <root>/app and leave a marker
file there. Only such a copy updates itself: a copy someone runs from a git checkout or
their own folder is never overwritten, they just get told a new version is out.

An update downloads the release's source zip from GitHub, unpacks it to <root>/app.new,
then swaps folders: app -> app.old, app.new -> app. Notes, tags and settings are not in
the program folder (they live in the settings folder), so nothing of the user's is lost.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.request
import zipfile
from pathlib import Path

from PyQt5.QtCore import QObject, pyqtSignal

REPO = "Dkane00/MsgViewer"
LATEST_API = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASES_PAGE = f"https://github.com/{REPO}/releases/latest"
MARKER = ".installed-by-installer"
SKIP = {".git", "__pycache__", "venv", "MyNotesAnnotations", "Saved_HTML", "temp_form.html"}

USER_AGENT = "MsgViewer"   # set to "MsgViewer/<version>" by msgviewer.py

APP_DIR = Path(__file__).resolve().parent.parent      # the folder holding msgviewer/
ROOT = APP_DIR.parent                                  # holds app/ (and venv/ on Windows)


def version_tuple(text):
    """'v4.1.0' -> (4, 1, 0). Anything that isn't a number counts as 0."""
    parts = []
    for p in str(text).lstrip("vV").split("."):
        digits = "".join(ch for ch in p if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


def is_newer(latest, current):
    return version_tuple(latest) > version_tuple(current)


def can_self_update():
    """True when this copy was put here by the installer (so it may be replaced)."""
    return (APP_DIR / MARKER).is_file() and APP_DIR.name == "app"


def clean_up_old_copy():
    """Remove app.old left by an update (Windows may not let it go until the restart)."""
    old = ROOT / "app.old"
    if can_self_update() and old.is_dir():
        shutil.rmtree(old, ignore_errors=True)


def _get(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT,
                                               "Accept": "application/vnd.github+json"})
    return urllib.request.urlopen(req, timeout=timeout)


def fetch_latest():
    """Ask GitHub for the latest release: {'tag', 'name', 'notes', 'url'}."""
    with _get(LATEST_API) as r:
        data = json.loads(r.read().decode("utf-8"))
    return {"tag": data["tag_name"], "name": data.get("name") or data["tag_name"],
            "notes": data.get("body") or "", "url": data.get("html_url") or RELEASES_PAGE}


def install_release(tag):
    """Download release `tag` and swap it in. Returns a list of notes for the user.

    Raises an exception (with a readable message) if anything goes wrong; the running
    copy is left as it was in that case.
    """
    notes = []
    with tempfile.TemporaryDirectory(prefix="msgviewer-update-") as tmp:
        tmp = Path(tmp)
        zip_path = tmp / "msgviewer.zip"
        with _get(f"https://github.com/{REPO}/archive/refs/tags/{tag}.zip", timeout=60) as r, \
                open(zip_path, "wb") as f:
            shutil.copyfileobj(r, f)
        with zipfile.ZipFile(zip_path) as z:
            z.extractall(tmp / "src")
        tops = [d for d in (tmp / "src").iterdir() if d.is_dir()]
        if len(tops) != 1 or not (tops[0] / "msgviewer" / "msgviewer.py").is_file():
            raise RuntimeError("The download doesn't look like MsgViewer.")
        src = tops[0]

        new = ROOT / "app.new"
        old = ROOT / "app.old"
        shutil.rmtree(new, ignore_errors=True)
        shutil.rmtree(old, ignore_errors=True)
        shutil.copytree(src, new, ignore=lambda d, names: [n for n in names if n in SKIP])
        (new / MARKER).write_text(tag.lstrip("vV") + "\n", encoding="utf-8")

    old_req = _read(APP_DIR / "requirements.txt")
    new_req = _read(ROOT / "app.new" / "requirements.txt")

    os.chdir(ROOT)   # Windows won't rename a folder that is the current folder
    try:
        os.rename(APP_DIR, old)
    except OSError as e:
        shutil.rmtree(ROOT / "app.new", ignore_errors=True)
        raise RuntimeError(f"Couldn't replace the program folder ({e}). Close MsgViewer and run "
                           "the installer again to update.")
    try:
        os.rename(ROOT / "app.new", APP_DIR)
    except OSError as e:
        os.rename(old, APP_DIR)   # put the running copy back
        raise RuntimeError(f"Couldn't put the new version in place ({e}).")
    shutil.rmtree(old, ignore_errors=True)   # if Windows refuses, removed at the next start

    if new_req and new_req != old_req:
        if os.name == "nt" and (ROOT / "venv").is_dir():
            py = Path(sys.executable).with_name("python.exe")
            subprocess.run([str(py), "-m", "pip", "install", "-q", "-r", str(APP_DIR / "requirements.txt")],
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        else:
            notes.append("This version needs new Python packages: if it doesn't start, run the "
                         "installer again (it installs them).")
    return notes


def _read(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError:
        return ""


class Worker(QObject):
    """Runs one slow job (check or install) in a thread; the result arrives as a signal
    in the window's thread: finished(result) or failed(message)."""
    finished = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, job, *args):
        super().__init__()
        self._job, self._args = job, args

    def start(self):
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        try:
            self.finished.emit(self._job(*self._args))
        except Exception as e:   # network down, GitHub refused, disk full...
            self.failed.emit(str(e) or e.__class__.__name__)
