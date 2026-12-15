<img src="msgviewer/app_icon.png" alt="MsgViewer icon" width="128" align="right">

# MsgViewer

MsgViewer shows the messages you receive with **FLMsg** and **FLAMP** in one
easy-to-read window. It highlights messages that need attention (priority,
StatReps, signed messages), shows every FLMsg built-in form the way FLMsg lays
it out, checks and makes PGP signatures, and lets you add your own notes and tags.

MsgViewer was called **FLMsgViewer** until December 2026.

## Credits

- **Original program: FLMsgViewer by Rich Whittington (KD9DSS)**, who created it and wrote the
  first version of the built-in PGP signature checking.
- User-interface updates, bug fixes and all of FLMsg's built-in forms by **W6MZT**.
- The built-in form layouts come from **FLMsg** by David Freese, **W1HKJ**, and others.

Full credits are in [CREDITS.md](CREDITS.md), and what changed is in
[CHANGELOG.md](CHANGELOG.md).

## Licence

MsgViewer is free software under the **GNU General Public License, version 3**
(GPL-3.0), with Rich Whittington (KD9DSS) as the original creator. See [LICENSE](LICENSE).

## Running it

You need Python 3.8 or newer and PyQt5. GnuPG (`gpg`) is needed only for
checking and signing PGP signatures.

Linux (Debian, Ubuntu, Mint):

```bash
sudo apt install python3 python3-pyqt5 gnupg
cd msgviewer
python3 msgviewer.py
```

Windows: install Python, run `pip install PyQt5`, then in the `msgviewer`
folder run `python msgviewer.py`. Gpg4win provides GnuPG.

## Upgrading from FLMsgViewer

MsgViewer is the same program under a new name, so your old setup carries over.
The first time MsgViewer starts, it:

- copies your **settings** (message folders, theme, window layout, which messages
  you have opened) from the old FLMsgViewer settings folder;
- copies your **notes and tags** from the old program folder (`flmsgviewer3_8_Share`
  or similar) into the new `msgviewer` folder;
- moves the **Save to HTML** folder to `msgviewer/Saved_HTML` if it was the old
  program folder's `Saved_HTML`, and copies any pages saved there.

The status bar says what was copied. Nothing in the old folders is changed or
deleted, so they stay as a backup; delete them yourself once you're happy.

Not carried over: **desktop and menu shortcuts**. They still point at the old
folder and the old file name (`flmsgviewer.py`), so make new ones that run
`msgviewer.py` in the `msgviewer` folder.

## User manual

See [docs/MsgViewer-User-Manual.pdf](docs/MsgViewer-User-Manual.pdf).
KD9DSS's original README is [FLMsgViewer-README.pdf](FLMsgViewer-README.pdf).
