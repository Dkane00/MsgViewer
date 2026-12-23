<img src="msgviewer/app_icon.png" alt="MsgViewer icon" width="128" align="right">

# MsgViewer

MsgViewer gathers the radio messages you receive from several programs into one
easy-to-read window. It highlights messages that need attention (priority,
StatReps, signed messages), shows each form the way its own program lays it out,
checks and makes PGP signatures, and lets you add your own notes and tags.

MsgViewer was called **FLMsgViewer** until December 2026, when it only showed
FLMsg and FLAMP messages.

## What it shows

- **FLMsg and FLAMP messages**: every form built into FLMsg (ICS, HICS, Radiogram,
  Red Cross, MARS, weather and more), plain FLMsg messages, and the AmRRON custom
  forms (SitRep, StatRep, SpotRep, Blank).
- **MAGNET custom forms**: General, SitRep and StatRep, read from FLMsg's custom
  forms folder.
- **MCForms heard by JS8Call**: read from JS8Call's message logs (`DIRECTED.TXT`),
  using 34 built-in form files (JS8Spotter and SitRepNet forms).
- **Winlink messages received by Pat**: plain Winlink email and messages that use
  Winlink's Standard Forms. MsgViewer only reads Pat's mailbox and never changes it.
  View Form opens Winlink's own form page, filled in, using the forms Pat has
  already downloaded.

Each source can be turned on or off, and its folders chosen, in
**Settings ▸ Folder Settings**. Programs you don't use can simply be left off.

## Main features

- **Highlighting**: priority messages and StatReps with a Yellow or Red status are
  shown in red; signed messages show whether the signature is good, bad or can't be
  checked; new messages are bold until opened.
- **PGP signatures**: check and sign FLMsg, FLAMP and Winlink messages with GnuPG
  (Kleopatra optional).
- **Notes and tags** on any message.
- **Search and Filters**: by form type (in folding sections), tag, date, signed,
  priority, or has a note.
- **View Form / Save to HTML**: the full form layout in your browser, with your
  note and tags underneath.
- **Themes**: Light, Dark, Auto (follows your computer), 10 more built-in themes,
  and your own made in the Theme Manager.
- **Automatic refresh** when a new message arrives.

## Credits

- **Original program: FLMsgViewer by Rich Whittington (KD9DSS)**, who created it and wrote the
  first version of the built-in PGP signature checking.
- User-interface updates, bug fixes, all of FLMsg's built-in forms, MAGNET forms,
  MCForms and Winlink messages by **W6MZT**.
- The built-in form layouts come from **FLMsg** by David Freese, **W1HKJ**, and others.
- The MCForm form files come from **JS8Map Spotter** by MJ Jordan (**KW3KW**): the
  JS8Spotter forms by **KF7MIX** and the SitRepNet forms by **KN4AM** and others.
- Winlink's Standard Forms belong to the Winlink Development Team; MsgViewer uses
  the copy Pat downloads and does not include them.

Full credits are in [CREDITS.md](CREDITS.md), and what changed is in
[CHANGELOG.md](CHANGELOG.md).

## Licence

MsgViewer is free software under the **GNU General Public License, version 3**
(GPL-3.0), with Rich Whittington (KD9DSS) as the original creator. See [LICENSE](LICENSE).

## Running it

You need Python 3.8 or newer and PyQt5. GnuPG (`gpg`) is needed only for
checking and signing PGP signatures. FLMsg, FLAMP, JS8Call and Pat are only needed
for the messages they receive; MsgViewer looks in their usual folders.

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
