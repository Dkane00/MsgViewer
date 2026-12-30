<img src="msgviewer/app_icon.png" alt="MsgViewer icon" width="128" align="right">

# MsgViewer

MsgViewer gathers the radio messages you receive from several programs into one
easy-to-read window. It highlights messages that need attention (priority,
StatReps, signed messages), shows each form the way its own program lays it out,
checks and makes PGP signatures, and lets you add your own notes and tags.

MsgViewer was called **FLMsgViewer** until December 2026, when it only showed
FLMsg and FLAMP messages.

![MsgViewer main window: the sidebar, the message list with priority and signed messages, and an open message with its note](docs/main-window.png)

*The main window, showing made-up example messages.*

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
**Folders** in the sidebar. Programs you don't use can simply be left off.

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

## License

MsgViewer is free software under the **GNU General Public License, version 3**
(GPL-3.0), with Rich Whittington (KD9DSS) as the original creator. See [LICENSE](LICENSE).

## Installing

### Linux (Debian, Ubuntu, Mint, Raspberry Pi OS, Fedora, Arch, openSUSE)

Open a terminal and paste this one line:

```bash
curl -fsSL https://raw.githubusercontent.com/Dkane00/MsgViewer/main/install.sh | bash
```

It asks for your password if Python 3, PyQt5 or GnuPG need installing, then puts
MsgViewer in your applications menu (Ham Radio), on your desktop, and makes a
`msgviewer` command.

Prefer to look before you run? Download the **Source code (zip or tar.gz)** from the
[latest release](https://github.com/Dkane00/MsgViewer/releases/latest), unpack it, and
in that folder run:

```bash
bash install.sh
```

### Windows 10 and 11

Open **PowerShell** (Start menu, type PowerShell) and paste this one line:

```powershell
irm https://raw.githubusercontent.com/Dkane00/MsgViewer/main/install.ps1 | iex
```

It installs Python if you don't have it, sets MsgViewer up with its own copy of PyQt5,
adds Start menu and desktop shortcuts, and offers to install Gpg4win (needed only for
PGP signatures).

Or download the **Source code (zip)** from the
[latest release](https://github.com/Dkane00/MsgViewer/releases/latest), unpack it, and
double-click **install-windows.bat**.

### Updating from version 4.0.1 or older

Versions before 4.1.0 can't update themselves, so do this once:

1. Download the **Source code** (zip on Windows, tar.gz or zip on Linux) from the
   [latest release](https://github.com/Dkane00/MsgViewer/releases/latest) and unpack it.
2. Copy **everything inside** the unpacked `MsgViewer-4.x.x` folder into the folder
   that holds your current MsgViewer (the one with the `msgviewer` folder or
   `msgviewer.py` in it). Choose **Replace** / **Yes to all** when asked.
3. In that folder, run the installer: on Linux open a terminal there and run
   `bash install.sh`; on Windows double-click **install-windows.bat**.

The installer sets up the new version, moves your notes, tags and saved HTML pages to
the settings folder, and adds new menu and desktop shortcuts. Your old folder is then
no longer used: start MsgViewer from the new shortcut, and delete the old folder (and
any shortcuts you made to it) once you're happy. From then on MsgViewer updates itself.

### Updating (4.1.0 and newer)

MsgViewer checks for a new version once a day (turn this off under **Settings ▸ Update** in the sidebar,
or check any time with **Settings ▸ Update ▸ Check for Updates**). Click **Update Now** and it
updates itself and restarts. Running the installer again also updates it. Your settings,
notes and tags are kept: they are stored in your settings folder
(`~/.config/msgviewer`, or `AppData\Roaming\MsgViewer` on Windows), not with the program.

### Removing

Linux:

```bash
curl -fsSL https://raw.githubusercontent.com/Dkane00/MsgViewer/main/install.sh | bash -s -- --uninstall
```

Windows: in PowerShell, in the unpacked download's folder, run
`powershell -ExecutionPolicy Bypass -File install.ps1 -Uninstall`.

Your settings, notes and tags are left in place.

### Running without installing

You need Python 3.8 or newer and PyQt5 (GnuPG only for PGP signatures). In the
`msgviewer` folder run `python3 msgviewer.py` (`python msgviewer.py` on Windows). A copy
run this way can't update itself; Check for Updates opens the download page instead.

FLMsg, FLAMP, JS8Call and Pat are only needed for the messages they receive;
MsgViewer looks in their usual folders.

## Upgrading from FLMsgViewer

MsgViewer is the same program under a new name, so your old setup carries over.
The first time MsgViewer starts, it:

- copies your **settings** (message folders, theme, window layout, which messages
  you have opened) from the old FLMsgViewer settings folder;
- copies your **notes and tags** from the old program folder (`flmsgviewer3_8_Share`
  or similar, looked for in your home, Documents, Downloads and Desktop folders) into
  the settings folder;
- moves the **Save to HTML** folder to `Documents/MsgViewer Saved HTML` if it was the
  old program folder's `Saved_HTML`, and copies any pages saved there.

The status bar says what was copied. Nothing in the old folders is changed or
deleted, so they stay as a backup; delete them yourself once you're happy.

Your old **desktop and menu shortcuts** still point at the old folder and the old
file name (`flmsgviewer.py`): delete them, since the installer makes new ones.

## User manual

See [docs/MsgViewer-User-Manual.pdf](docs/MsgViewer-User-Manual.pdf).
KD9DSS's original README is [FLMsgViewer-README.pdf](FLMsgViewer-README.pdf).
