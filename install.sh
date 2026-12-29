#!/usr/bin/env bash
# MsgViewer installer and updater for Linux.
#
# Install or update with one command:
#   curl -fsSL https://raw.githubusercontent.com/Dkane00/MsgViewer/main/install.sh | bash
# or, from an unpacked MsgViewer download:
#   bash install.sh
#
# Running it again updates MsgViewer. Your settings, notes and tags are kept: they live in
# ~/.config/msgviewer, not in the program folder.
#
# Options:
#   --version vX.Y.Z   install that release instead of the latest one
#   --uninstall        remove MsgViewer (keeps your settings, notes and tags)
#
# Copyright (c) 2026 David Kane W6MZT
# Co-authored by Claude Opus 5.5 (Anthropic)
#
# Licensed under the GNU General Public License v3.0.

set -euo pipefail

REPO="Dkane00/MsgViewer"
ROOT="$HOME/.local/share/msgviewer"     # MsgViewer lives in $ROOT/app
APP="$ROOT/app"
BIN="$HOME/.local/bin/msgviewer"
MENU_FILE="$HOME/.local/share/applications/msgviewer.desktop"
MARKER=".installed-by-installer"         # tells MsgViewer it may update itself

say()  { printf '\033[1m%s\033[0m\n' "$*"; }
warn() { printf '\033[33m%s\033[0m\n' "$*" >&2; }
die()  { printf '\033[31mError: %s\033[0m\n' "$*" >&2; exit 1; }

VERSION=""
UNINSTALL=0
while [ $# -gt 0 ]; do
  case "$1" in
    --version) VERSION="${2:-}"; shift 2 ;;
    --uninstall) UNINSTALL=1; shift ;;
    -h|--help) sed -n '2,16p' "$0" 2>/dev/null | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) die "unknown option: $1" ;;
  esac
done

desktop_dir() {
  local d
  d="$(xdg-user-dir DESKTOP 2>/dev/null || true)"
  [ -n "$d" ] && [ "$d" != "$HOME" ] || d="$HOME/Desktop"
  printf '%s' "$d"
}
DESKTOP_FILE="$(desktop_dir)/MsgViewer.desktop"

if [ "$UNINSTALL" = 1 ]; then
  say "Removing MsgViewer..."
  rm -rf "$APP" "$ROOT/app.new" "$ROOT/app.old"
  rmdir "$ROOT" 2>/dev/null || true
  rm -f "$BIN" "$MENU_FILE" "$DESKTOP_FILE"
  say "MsgViewer removed. Your settings, notes and tags are still in ~/.config/msgviewer."
  exit 0
fi

# ---------------------------------------------------------------- 1. What's needed
say "[1/4] Checking what MsgViewer needs (Python 3, PyQt5, GnuPG)..."
need_python=0
command -v python3 >/dev/null 2>&1 || need_python=1
if [ "$need_python" = 0 ] && ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 8))'; then
  die "MsgViewer needs Python 3.8 or newer (you have $(python3 --version 2>&1))."
fi
need_qt=0
if [ "$need_python" = 1 ] || ! python3 -c 'import PyQt5.QtWidgets' >/dev/null 2>&1; then need_qt=1; fi
need_gpg=0
command -v gpg >/dev/null 2>&1 || need_gpg=1
need_fetch=0
command -v curl >/dev/null 2>&1 || command -v wget >/dev/null 2>&1 || need_fetch=1

if [ $((need_python + need_qt + need_gpg + need_fetch)) -gt 0 ]; then
  if command -v apt-get >/dev/null 2>&1; then
    pkgs="python3 python3-pyqt5 gnupg curl"
    say "Installing: $pkgs (your password may be asked for)"
    sudo apt-get update -qq
    sudo apt-get install -y $pkgs
  elif command -v dnf >/dev/null 2>&1; then
    pkgs="python3 python3-qt5 gnupg2 curl"
    say "Installing: $pkgs (your password may be asked for)"
    sudo dnf install -y $pkgs
  elif command -v pacman >/dev/null 2>&1; then
    pkgs="python python-pyqt5 gnupg curl"
    say "Installing: $pkgs (your password may be asked for)"
    sudo pacman -S --needed --noconfirm $pkgs
  elif command -v zypper >/dev/null 2>&1; then
    pkgs="python3 python3-qt5 gpg2 curl"
    say "Installing: $pkgs (your password may be asked for)"
    sudo zypper install -y $pkgs
  else
    die "Please install Python 3, PyQt5 and GnuPG with your system's package manager, then run this again."
  fi
  python3 -c 'import PyQt5.QtWidgets' >/dev/null 2>&1 || die "PyQt5 still can't be found by python3."
else
  echo "Everything needed is already installed."
fi

fetch() {  # fetch URL FILE
  if command -v curl >/dev/null 2>&1; then curl -fsSL "$1" -o "$2"; else wget -qO "$2" "$1"; fi
}

# ---------------------------------------------------------------- 2. Get MsgViewer
say "[2/4] Getting MsgViewer..."
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
SRC=""
HERE=""
LOCAL=0      # 1 = installing the files next to this script (e.g. put over an old version)
if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then
  HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fi

if [ -z "$VERSION" ] && [ -n "$HERE" ] && [ -f "$HERE/msgviewer/msgviewer.py" ] && [ "$HERE" != "$APP" ]; then
  # Run from an unpacked download: install the copy that came with this script
  SRC="$HERE"
  LOCAL=1
  echo "Using the MsgViewer files next to this script ($SRC)."
else
  if [ -z "$VERSION" ]; then
    fetch "https://api.github.com/repos/$REPO/releases/latest" "$TMP/latest.json" \
      || die "couldn't reach GitHub to find the latest version. Check your internet connection."
    VERSION="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["tag_name"])' "$TMP/latest.json")"
  fi
  echo "Downloading MsgViewer $VERSION..."
  fetch "https://github.com/$REPO/archive/refs/tags/$VERSION.tar.gz" "$TMP/msgviewer.tar.gz" \
    || die "couldn't download MsgViewer $VERSION."
  mkdir "$TMP/src"
  tar -xzf "$TMP/msgviewer.tar.gz" -C "$TMP/src" --strip-components=1
  SRC="$TMP/src"
fi
[ -f "$SRC/msgviewer/msgviewer.py" ] || die "the download doesn't look like MsgViewer."
NEW_VERSION="$(sed -n 's/^APP_VERSION = "\(.*\)"/\1/p' "$SRC/msgviewer/msgviewer.py" | head -1)"

# ---------------------------------------------------------------- 3. Install it
OLD_VERSION=""
if [ -f "$APP/msgviewer/msgviewer.py" ]; then
  OLD_VERSION="$(sed -n 's/^APP_VERSION = "\(.*\)"/\1/p' "$APP/msgviewer/msgviewer.py" | head -1)"
fi
if pgrep -u "$USER" -f "$APP/msgviewer/msgviewer.py" >/dev/null 2>&1; then
  warn "MsgViewer is running. Close it before using the new version."
fi
say "[3/4] Installing MsgViewer $NEW_VERSION into $APP..."
mkdir -p "$ROOT"
rm -rf "$ROOT/app.new" "$ROOT/app.old"
mkdir "$ROOT/app.new"
# Only the program (not git folders, local helpers or the user's own files)
if [ -d "$SRC/.git" ] && command -v git >/dev/null 2>&1; then
  # A git checkout: copy the files git knows about (skips everything .gitignore lists)
  ( cd "$SRC" && git ls-files -co --exclude-standard -z \
      | xargs -0 -r sh -c 'for f; do [ -e "$f" ] && printf "%s\0" "$f"; done' sh \
      | tar --null -T - -cf - ) | tar -xf - -C "$ROOT/app.new"
else
  ( cd "$SRC" && tar --exclude='.git' --exclude='__pycache__' --exclude='venv' \
      --exclude='MyNotesAnnotations' --exclude='Saved_HTML' --exclude='temp_form.html' \
      -cf - . ) | tar -xf - -C "$ROOT/app.new"
fi
printf '%s\n' "$NEW_VERSION" > "$ROOT/app.new/$MARKER"

if [ -d "$APP" ]; then
  # An older version (4.0.x) kept notes in the program folder: keep a copy until the
  # new version has moved them to ~/.config/msgviewer
  if [ -d "$APP/msgviewer/MyNotesAnnotations" ]; then
    cp -a "$APP/msgviewer/MyNotesAnnotations" "$ROOT/app.new/msgviewer/" 2>/dev/null || true
  fi
  if [ -d "$APP/msgviewer/Saved_HTML" ]; then
    cp -a "$APP/msgviewer/Saved_HTML" "$ROOT/app.new/msgviewer/" 2>/dev/null || true
  fi
  mv "$APP" "$ROOT/app.old"
fi
mv "$ROOT/app.new" "$APP"
rm -rf "$ROOT/app.old"

# Put over an old version's folder? Bring its notes, tags and saved HTML pages across
# to the settings folder (~/.config/msgviewer), where updates can't touch them.
if [ "$LOCAL" = 1 ]; then
  echo "Looking for notes, tags and saved HTML pages in $SRC..."
  python3 "$APP/msgviewer/msgviewer.py" --move-data-from "$SRC/msgviewer" "$SRC" \
    || warn "Couldn't check $SRC for notes. They are still there; MsgViewer looks again when it starts."
fi

# ---------------------------------------------------------------- 4. Shortcuts
say "[4/4] Adding the menu entry, desktop icon and 'msgviewer' command..."
mkdir -p "$(dirname "$BIN")" "$(dirname "$MENU_FILE")"
cat > "$BIN" <<EOF
#!/bin/sh
# Starts MsgViewer (installed by install.sh)
exec python3 "$APP/msgviewer/msgviewer.py" "\$@"
EOF
chmod +x "$BIN"

write_desktop() {
  cat > "$1" <<EOF
[Desktop Entry]
Type=Application
Name=MsgViewer
GenericName=Radio Message Viewer
Comment=Read FLMsg, FLAMP, MCForm and Winlink messages in one window
Exec=$BIN
Icon=$APP/msgviewer/app_icon.png
Terminal=false
Categories=HamRadio;Network;Utility;
StartupWMClass=msgviewer.py
StartupNotify=true
EOF
  chmod +x "$1"
}
write_desktop "$MENU_FILE"
# The desktop icon is made on the first install only, so deleting it sticks
if [ -z "$OLD_VERSION" ] || [ -f "$DESKTOP_FILE" ]; then
  if [ -d "$(dirname "$DESKTOP_FILE")" ]; then
    write_desktop "$DESKTOP_FILE"
    command -v gio >/dev/null 2>&1 && gio set "$DESKTOP_FILE" metadata::trusted true 2>/dev/null || true
  fi
fi
command -v update-desktop-database >/dev/null 2>&1 \
  && update-desktop-database "$(dirname "$MENU_FILE")" >/dev/null 2>&1 || true

echo
if [ -n "$OLD_VERSION" ] && [ "$OLD_VERSION" != "$NEW_VERSION" ]; then
  say "MsgViewer updated from $OLD_VERSION to $NEW_VERSION."
elif [ -n "$OLD_VERSION" ]; then
  say "MsgViewer $NEW_VERSION reinstalled."
else
  say "MsgViewer $NEW_VERSION installed."
fi
echo "Start it from your applications menu (Ham Radio or Internet), the desktop icon,"
echo "or by typing: msgviewer"
case ":$PATH:" in
  *":$HOME/.local/bin:"*) ;;
  *) echo "(The 'msgviewer' command works after you log out and back in.)" ;;
esac
echo "Later updates: Settings ▸ Update in the sidebar in MsgViewer, or run this installer again."
if [ "$LOCAL" = 1 ] && [ "$SRC" != "$APP" ]; then
  echo
  echo "The folder you ran this from ($SRC) is no longer used:"
  echo "start MsgViewer from the menu or desktop icon. Once you're happy, you can delete"
  echo "that folder (your notes and tags are now in ~/.config/msgviewer)."
fi
