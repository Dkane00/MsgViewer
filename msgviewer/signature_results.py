# Copyright (c) 2026 David Kane W6MZT
# Co-authored by Claude Opus 5.5 (Anthropic)
#
# Licensed under the GNU General Public License v3.0.
"""Remembers the result of each signature check, so the message list can show it.

A signed message is blue in the list until its signature is checked (by selecting it).
After that it is one of:
  'good'    the signature matches
  'bad'     the signature doesn't match: the message was changed after it was signed
  'unsure'  it can't be confirmed: no public key for the sender, an expired or revoked
            key, or a signature that can't be read

Stored in signature_results.json next to settings.json. A result is only used while the
message file is unchanged (same size and time), so a file edited later goes back to
"not checked". An 'unsure' result is also forgotten when the GnuPG keys change, since the
missing key may have been added.
"""
import json
import os
from pathlib import Path

RESULTS = ('good', 'bad', 'unsure')


def result_for_list(result):
    """Turn a SignatureResult (pgp_utils.py) into 'good', 'bad' or 'unsure', or '' when
    the check itself didn't work (no GnuPG, for example)."""
    if result is None or result.status == 'error':
        return ''
    if result.status == 'bad':
        return 'bad'
    if result.status == 'valid' and not result.notes:   # notes = expired or revoked
        return 'good'
    return 'unsure'


def _keys_stamp():
    """A number that changes when keys are added to or removed from GnuPG."""
    homes = [os.environ.get('GNUPGHOME'), os.path.join(os.path.expanduser('~'), '.gnupg')]
    if os.environ.get('APPDATA'):
        homes.append(os.path.join(os.environ['APPDATA'], 'gnupg'))
    newest = 0
    for home in filter(None, homes):
        for name in ('pubring.kbx', 'pubring.gpg', os.path.join('public-keys.d', 'pubring.db')):
            try:
                newest = max(newest, os.stat(os.path.join(home, name)).st_mtime_ns)
            except OSError:
                pass
    return newest


class SignatureResults:
    def __init__(self, path):
        self.path = Path(path)
        self.results = {}     # message path: [result, file time, file size, keys stamp]
        try:
            with open(self.path, 'r', encoding='utf-8') as f:
                saved = json.load(f)
            self.results = {p: r for p, r in saved.items()
                            if isinstance(r, list) and len(r) == 4 and r[0] in RESULTS and Path(p).exists()}
        except FileNotFoundError:
            pass
        except (OSError, ValueError, AttributeError) as e:
            print(f"Could not read {self.path}: {e}; starting fresh")

    def get(self, file_path):
        """'good', 'bad', 'unsure', or '' if the message hasn't been checked as it is now."""
        saved = self.results.get(file_path)
        if not saved:
            return ''
        result, file_time, size, keys = saved
        try:
            stat = os.stat(file_path)
        except OSError:
            return ''
        if (stat.st_mtime_ns, stat.st_size) != (file_time, size):
            return ''
        if result == 'unsure' and keys != _keys_stamp():
            return ''
        return result

    def record(self, file_path, result):
        """Remember a SignatureResult for a message."""
        word = result_for_list(result)
        try:
            stat = os.stat(file_path)
        except OSError:
            return
        new = [word, stat.st_mtime_ns, stat.st_size, _keys_stamp()] if word else None
        if new == self.results.get(file_path):
            return
        if new:
            self.results[file_path] = new
        else:
            self.results.pop(file_path, None)
        self.save()

    def save(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.path, 'w', encoding='utf-8') as f:
                json.dump(self.results, f, indent=1)
        except OSError as e:
            print(f"Could not save {self.path}: {e}")
