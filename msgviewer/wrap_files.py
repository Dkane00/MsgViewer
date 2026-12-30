"""Damaged messages from fldigi's wrap folder.

fldigi saves every wrapped message it hears as ~/.nbems/WRAP/recv/extract-*.wrap. When
the checksum doesn't match, FLMsg won't open it as a form, so it would otherwise never
be seen. MsgViewer lists those damaged ones (marked with a yellow caution triangle)
unless a good copy of the same message exists. The files are only read, never changed.
"""
import re
from collections import namedtuple
from pathlib import Path

WRAP_EXTENSION = '.wrap'

# name: the message's own file name (e.g. CALL-20261228-1153Z.k2s); data: its bytes
Wrapped = namedtuple('Wrapped', 'name data text damaged')

_NAME_TAG = re.compile(rb'\[WRAP:fn ([^\]\r\n]*)\]')
_CHECKSUM_TAG = re.compile(rb'\[WRAP:chksum ([0-9A-Fa-f]{4})\]')


def is_wrap(file_path):
    return str(file_path).lower().endswith(WRAP_EXTENSION)


def _checksum(data):
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc


def _checksum_matches(block, expected):
    """block runs from the [WRAP:fn] tag to the checksum tag. Line endings may have been
    changed on the way (Windows), so both kinds are tried."""
    unix = block.replace(b'\r\n', b'\n')
    return any(_checksum(b) == expected
               for b in (block, unix, unix.replace(b'\n', b'\r\n')))


def read(file_path):
    """The message inside a .wrap file. damaged is True when the checksum is wrong or
    missing (the transmission was cut off)."""
    raw = Path(file_path).read_bytes()
    name_tag = _NAME_TAG.search(raw)
    end = _CHECKSUM_TAG.search(raw)
    damaged = not (name_tag and end and
                   _checksum_matches(raw[name_tag.start():end.start()], int(end.group(1), 16)))
    if name_tag:
        start = name_tag.end()
        name = name_tag.group(1).decode('utf-8', errors='replace')
        name = name.replace('\\', '/').rsplit('/', 1)[-1].strip()
    else:
        start, name = 0, ''
    data = raw[start:end.start() if end else len(raw)]
    name = name or Path(file_path).name
    return Wrapped(name, data, data.decode('utf-8', errors='replace').replace('\r\n', '\n'),
                   damaged)


def recv_folders(directories):
    """fldigi's WRAP/recv folder for each NBEMS folder that the message folders are in,
    leaving out any that a message folder already covers."""
    chosen = [Path(d).resolve() for d in directories or []]
    found = []
    for directory in chosen:
        for folder in (directory, *directory.parents):
            if folder.name.lower() in ('.nbems', 'nbems.files'):
                recv = folder / 'WRAP' / 'recv'
                if (recv.is_dir() and recv not in found
                        and not any(c == recv or c in recv.parents for c in chosen)):
                    found.append(recv)
                break
    return found


def damaged_to_list(directories, extensions):
    """The .wrap files worth showing: damaged, with no good copy of the same message
    (by file name) in the folders, and only the latest of repeated damaged copies."""
    good = set()
    damaged = []
    for directory in directories:
        for path in Path(directory).rglob('*'):
            suffix = path.suffix.lower()
            try:
                if suffix == WRAP_EXTENSION:
                    message = read(path)
                    if message.damaged:
                        damaged.append((path.stat().st_mtime, path, message.name.lower()))
                    else:
                        good.add(message.name.lower())
                elif suffix in extensions:
                    good.add(path.name.lower())
            except OSError as e:
                print(f"Could not read {path}: {e}")
    latest = {name: path for _, path, name in sorted(damaged) if name not in good}
    return set(latest.values())
