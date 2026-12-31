# Changelog

**Current version: 4.2.0**

4.2.0 adds status colors to MCForm answers: green for working, yellow for partly
working, red for not working or destroyed, gray for unknown (the "MCForm status colors"
section at the end of this file).

4.1.1 fixes the scroll bars in the message view and the note box, which had no visible
handle. The handle now shows how far down you are, and stands out in every theme.

4.1.0 added easy installing and updating (installers for Linux and Windows, Check for
Updates with one-click updating, notes kept outside the program folder), a sidebar in
place of the Settings menu, quick filter buttons, and listing of damaged messages (the
sections from "Easy installing and updating" to the end of this file).

4.0.1 added MCForms from JS8Call, the MAGNET custom forms, Winlink messages from Pat,
folding sections in Filters, and Winlink signatures with settable MCForm and Winlink
folders (the sections from "MCForms from JS8Call" to "Winlink signatures").

A summary of what changed in MsgViewer (formerly FLMsgViewer) compared with the
original **FLMsgViewer 3.8.0 by Rich Whittington (KD9DSS)**, plus the signature features from KD9DSS's 3.9.2.
MsgViewer is licensed under the GPL-3.0 (see `LICENSE`); for credits, see `CREDITS.md`.
For full details of each change, see the git history.

---

## Bug fixes

These were made on the `main` branch, so they also apply without the user-interface
changes.

- **Copy All Text** (right-click on a message) no longer crashes.
- **Text is shown as it was typed.** `<`, `>` and `&` in a message used to be read as
  formatting, so some text disappeared. It now shows correctly in every form.
- **Every form type displays.** ICS 213, ICS 25a, ICS 309, K2s, W2s, S2s and HTML forms
  always showed "Error parsing content". They now display properly, with no repeated
  fields.
- **List columns readable with a dark desktop theme.** The Form Type and Date columns
  used to come out white-on-white.
- **StatRep remarks** show real line breaks instead of a literal `\n`.
- **More AmRRON forms supported.**
  - StatRep 5.00 is recognised as well as 5.1.
  - SpotRep 5.00 is new. It is fully displayed, and its "Immediate" and "Flash"
    precedence are highlighted as priority.
- **Two-column form layout.** Long values no longer run into the next column.
- **Custom date filter.** The "To" date is now used, "today to today" works, and a
  backwards range gives a warning.
- **Runs on older Python versions** (before 3.12), such as on a Raspberry Pi or an older
  Linux Mint.
- **Clean Up Notes** no longer treats every note on a `.k2s` message as orphaned (it
  ignored `.k2s` files when checking which messages still exist).

## User-interface changes

These were made on the `ui-updates` branch, which also includes all the bug fixes.

### Main window
- **Resizable layout.** The message list and the message view share a divider you can
  drag. The window size and layout are remembered between sessions.
- **More useful message list.** The list now has Received, From, Subject, DTG,
  Prec / Pin, Form Type and Filename columns.
  - Click a heading to sort.
  - Drag a heading to reorder.
  - Right-click a heading to reset.
- **Search box** above the list, with a message count.
- **Color legend** under the list explains red (priority), blue (PGP signed), the note
  tick and bold (new).
- **Light, Dark, Auto and Custom themes.**
  - Auto follows your computer's setting.
  - Custom lets you pick your own main color and backgrounds.
  - StatRep Green, Yellow and Red inside a message, and error colors, never
    change.

### Notes and tags
- **Notes stay in view.** The note sits under the message instead of replacing it, and
  can be shown or hidden.
- **Note buttons.** Plain **Save Note** and **Delete Note** buttons, with a steady
  status line. Nothing flashes any more.
- **Unsaved notes protected.** Switching messages with an unsaved note asks Save /
  Discard / Cancel.
- **Tags separate from notes.** Tags save as soon as they're ticked.
  - They have their own show/hide section.
  - The Tags button is brighter when a message has tags.

### Filters
- **No flashing.** The Filters button shows a steady **Filters: ON** while a filter is
  active, with a **Clear Filters** button next to it.
- **Form types:** **All** and **None** buttons.
- **New "Show Only" section** with switches for Sig Files (PGP signed), Priority Files
  and Has Note.
- **Simpler date filter:** an on/off switch with a drop-down of ranges, including a
  custom range.
- **Tags:** **All** and **None** buttons.

### New messages
- **Automatic refresh.** The list updates by itself when FLMsg or FLAMP saves a new
  message.
- **New messages in bold** until you open them, with a "new" count.

### Status bar
- **Quieter look**, with clear info, new-message, warning and error messages.
  - Warnings stay for 30 seconds.
  - Errors stay until the next message.
- **Auto-refresh indicator** at the right-hand end.

### Other fixes made along the way
- The Kleopatra path no longer gets erased when settings are saved.
- Refreshing during a folder scan no longer freezes the program.
- The message list no longer becomes double-spaced after some sorts.
- The Clean Up Notes buttons are no longer cut off.
- The Tags section no longer shows scroll arrows for a single row of tags.

## PGP signatures without Kleopatra

Made on the `pgp-signing` branch. Based on KD9DSS's FLMsgViewer 3.9.2, which added
this at the request of a user who signs messages with tools other than Kleopatra.

- **Built-in signature check.** Signatures are checked with GnuPG (`gpg`), so
  Kleopatra is no longer needed. The check runs when you select a signed message and
  the result shows in the status bar.
- **View Signature button** (was Verify Sig):
  - Green: the signature is valid.
  - Amber: signed, but you don't have the sender's public key.
  - Flashing red: the message was changed after it was signed. Don't trust it.
  - Greyed out: the message isn't signed.
  - Click it for the details: who signed, when, the key fingerprint and algorithm,
    and whether you have marked the key as trusted.
- **The message list shows the result too.** A signed message is blue until you select it,
  which checks its signature. Then its row turns:
  - Green: the signature is good.
  - Red with an X at the start of the line: the message was changed after it was signed.
  - Amber: it can't be confirmed (no public key for the sender, or the key expired or was
    revoked).
  - Priority messages keep their red text and warning icon. A good signature adds a green
    checkmark next to the icon; a bad one replaces the icon with the red X.
  - Results are remembered after a restart. A message goes back to blue if its file
    changes, and an amber one also when you add a key.
- **Sign button.** Saves a signed copy of the selected message (named
  `name-sig.k2s` by default; the original isn't changed). If you have more than one
  key, you pick which one. The folder and key you used last are remembered.
- **Kleopatra still works.** If it's installed, the signature window has an **Open in
  Kleopatra** button. If GnuPG can't be found, View Signature uses Kleopatra as before.
  Kleopatra no longer freezes the viewer while it is open.
- **Finds GnuPG** on the PATH, and in the usual Gpg4win (Windows) and GPG Suite /
  Homebrew (macOS) folders.
- **Licence.** FLMsgViewer is now GPL-3.0, with Rich Whittington (KD9DSS) as the original creator.

## All of FLMsg's built-in forms

Made on the `all-forms` branch.

- **28 more form types.** Every form built into FLMsg 4.0.24 now shows properly:
  ICS 203, 205, 205A, 206, 213, 214, 216 and 309; HICS 203, 206, 213 and 214;
  Radiogram, IARU Message, Net Log, Plaintext and CSV; MARS Daily, IN/EEI, Net, Army and
  Message; Hurricane, Severe Weather and Storm Reports; CAP 105, CAP 110 and RAFAC F126.
- **They look like FLMsg's own forms.** The layouts are FLMsg's own (copied from its
  source code, which is also GPL-3), filled in the same way FLMsg fills them. In the
  app they follow the Light/Dark theme; View Form and Save to HTML show the full form
  with your note and tags.
- **Fields read exactly.** Each value is read by the length FLMsg saved, so multi-line
  messages stay whole and nothing runs into the next field. Fields the FLMsg layout
  doesn't show are listed under "Other fields in this message", so nothing is lost.
- **List columns.** From, Subject and DTG are filled in for every form.
- **Priority in red.** Radiogram Priority/Emergency, IARU Priority/Emergency, CAP 105 and
  RAFAC F126 Priority/Immediate/Flash, MARS messages that aren't Routine, and HICS 213
  "High" priority show in red, with the precedence in the Prec column.
- **Filters window** lists the form types in groups (AmRRON / Custom, ICS, HICS, Ham,
  MARS, Weather, CAP / RAFAC) in a scrolling box that fits a small screen.
- **Tick boxes show as real boxes** (☒ ticked, ☐ not ticked) in the Severe Weather, Storm
  and Hurricane Reports and in HICS 213. FLMsg saves them in several ways (`1`, `T`, or left
  out when unticked) and its layouts draw them between bars, which showed as `|1|` and `||`.
  A hidden FLMsg version number at the bottom of the Severe Weather form no longer shows.
- **MARS Message and MARS Army** are laid out the way FLMsg does it: `DE <station> <serial>`
  above the precedence, an `INFO` line under TO (left out when there is none), and a
  `SUBJ:` line at the top of the text, wrapped at 69 characters.
- **CSV messages** show as a table, as in FLMsg, instead of raw comma-separated text.
- **Radiogram SVC box** is listed as "SVC (service message): YES" when ticked, not `svc T`.
- **Forms no longer squeezed into a narrow strip.** Some FLMsg layouts give their width only
  in a style the viewer ignored. The Radiogram was the worst; the HICS 203, weather reports
  and CSV are also wider now.
- **HICS 203 is readable.** Its cell widths are given in inches, and the viewer had turned
  each one into a full-page width, so all but one column were squeezed to a letter wide.
  Only page-wide widths are widened now, column widths become percentages so there is no
  sideways scroll bar, and the form gets grid lines (FLMsg draws them in a way the viewer
  can't show).
- **ICS 309 and Net Log** no longer show a band of thin empty columns down the right side.
  One row of each layout claims more columns than the form has; the viewer now trims it.
- **CAP 110** gets grid lines in its communications log (FLMsg draws them in a way the
  viewer can't show).
- **No stray sideways scroll bar** on ICS 205A, ICS 206, ICS 216 and HICS 213 (their
  column widths add up to slightly more than the page).
- **Plain FLMsg blank messages (`.b2s`) display cleanly.** FLMsg's hidden length
  numbers no longer show, From is the sending station's call sign and DTG the time
  FLMsg recorded (UTC), relaying stations are listed, and the empty Prec/Subject lines
  are gone (they're still shown when a message has them). In the list, Subject is the
  message's first line, and a signed blank message now shows blue.
- Files with an FLMsg extension that aren't FLMsg messages (for example an Outlook
  `.msg` e-mail) are left out of the list.
- The old "ICS 213 Form", "ICS 25a Form", "ICS 309 Form", "W2s Form" and "S2s Form"
  types are now "ICS 213", "ICS 205A", "ICS 309", "Hurricane Report" and
  "Severe Weather".

## Settings menu and Theme Manager

- **The Settings button opens a menu**:
  - **Folder Settings…**: the FLMsg/FLAMP message folders (Add / Remove / Clear) and
    the HTML save folder, with Apply and Cancel.
  - **Theme Manager…** (below).
  - **Automatic Folder Checking**: a tick item that turns folder watching on or off
    straight away.
  - **Clean Up Notes…**: moved here from the old Settings window; it explains what it
    does and asks before starting.
- **Theme Manager window** (replaces the old Custom Theme window):
  - Theme list on the left: the built-in Auto, Light and Dark, then your own themes,
    with New, Copy, Rename, Delete, Import… and Export… (`.mvtheme` files, checked on
    import).
  - A live preview of the main window on the right that redraws as soon as a color
    changes.
  - Colors in four tabs: **Main** (main color, main window background and text, panels,
    note and search boxes), **Message List** (table and table header, background and
    text), **Message** (viewed message background and text) and **Important Text**
    (priority, and signed messages: not checked, good, bad, can't be confirmed). Items with both colors show
    Background then Text on one line; every color has a Default button.
  - Ten more built-in themes: five light (Ocean, Desert Sand, Mint, Lavender, High
    Contrast Light) and five dark (Midnight Blue, Charcoal Amber, Forest Night, Night Red
    for night use, High Contrast Dark). Every color pair in them has a contrast of at
    least 4.5 to 1.
  - **Readability check for important text**: a priority or signature color that
    would be hard to read (contrast under 3 to 1) on the backgrounds it is drawn on can't be picked, and the window explains why. If a background
    change makes important text hard to read, a warning shows under the colors and Apply
    waits until it's fixed.
  - **Normal text is checked too** (main window, table, table header and viewed message
    text, against 4.5 to 1), but only as a warning: a hard-to-read color shows a popup
    with **Apply Anyway** and **Cancel**, and Apply Anyway uses it.
  - StatRep Green, Yellow and Red can't be changed (they only show inside an opened
    message). On an unusual message background they get lighter or darker by themselves
    so they stay readable.
- The Light theme's StatRep **Green** and **Yellow** are darker (#008A00 and #946C00), so
  they can be read on white; the old #00CC00 and #FFCC00 were 2.2 and 1.5 to 1.
  - Built-in themes can be edited as a draft; on Apply, the changes are saved as a new
    theme with a name you choose, and the built-in theme stays as it was.
  - Apply offers a restart when the look changes.
  - An old Custom theme carries over as "My Theme".
- The legend under the list says "Priority / critical" and "PGP signed" (no color
  names, since those colors can now be changed).
- Separator lines show in menus.

## Renamed to MsgViewer

Made on the `msgviewer-rename` branch (December 2026).

- **New name.** FLMsgViewer is now **MsgViewer**. KD9DSS is still credited as the
  original creator, in the window title, `CREDITS.md` and the user manual, and the
  licence (GPL-3.0) is unchanged.
- **New file names.** The program folder `flmsgviewer3_8_Share` is now `msgviewer`,
  and `flmsgviewer.py` is now `msgviewer.py`. Start it with `python3 msgviewer.py`.
- **Settings carry over.** Settings now live in `~/.config/msgviewer` (Linux) or
  `AppData\Roaming\MsgViewer` (Windows). The first time MsgViewer starts, it copies
  your old FLMsgViewer settings there; the old folder is left as a backup. Notes and
  tags stay in the `MyNotesAnnotations` folder next to the program.
- **Notes, tags and saved HTML carry over.** On first start MsgViewer copies the notes and
  tags (`MyNotesAnnotations`) from the old FLMsgViewer program folder, and moves the Save
  to HTML folder (copying any saved pages) if it was the old folder's `Saved_HTML`. The
  old folder is found from the saved settings, or next to the new one; it is left
  unchanged as a backup. The status bar says what was copied. Old desktop/menu shortcuts
  still need replacing (see the README).
- **User manual** renamed to `docs/MsgViewer-User-Manual.pdf`.
- **New icon**: an open envelope with a wire-frame eye (`app_icon.svg`, with a
  256-pixel `app_icon.png` made from it).

## MCForms from JS8Call

- **MCForms are shown.** MCForms (the JS8Call "micro forms" such as `F!104`, from
  JS8Spotter and SitRepNet) are read from JS8Call's own log of directed messages
  (`DIRECTED.TXT`), so forms heard while MsgViewer was closed show too. Every JS8Call
  log on the computer is read (a JS8Call started with `--rig-name` keeps its own).
- Each form found is saved once as a small `.mcf` file in `~/.config/msgviewer/mcform_messages`
  (Windows: `AppData\Roaming\MsgViewer\mcform_messages`), so MCForms get notes, tags, the
  "new" marking and the date filter like any other message. Its date is when it was heard.
- **The message view** matches each answer to its question, grouped by the form's
  sections, then the typed-in fields (grid, state, ...), the comment, and the text as
  received. Answers that aren't a choice on the form, or missing answers, are shown in red.
- In the list: From = the sender, Subject = form number, form name and comment,
  DTG = when the sender filled the form in (their own clock time, not UTC),
  Form Type = e.g. "MCForm F!702A".
- 34 form files are built in (see `CREDITS.md`). A form MsgViewer doesn't know still
  shows its answer codes and fields; to add or update a form, put its `.txt` form file
  in `~/.config/msgviewer/mcforms`.
- **Filters** has a new "MCForms (JS8Call)" group: 100s, 300s, 500s, 700s and Other.
- **Folder Settings** has an "MCForms (JS8Call)" box: a tick box to turn MCForms on or
  off, the JS8Call logs being read, and the folder for extra form files.
- With automatic folder checking on, a new MCForm appears a moment after JS8Call
  logs it. Forms already in the log the first time aren't marked new.
- Sign is turned off for MCForms.

## MAGNET custom forms

- **The three MAGNET FLMsg custom forms are shown**: General Use Form, Situation Report
  (SitRep) and Station Status Report (StatRep) — `magnet_general_v1.x.html`,
  `magnet_sitrep_v1.x.html` and `magnet_statrep_v1.x.html` in `~/.nbems/CUSTOM`. Any 1.x
  version is recognised.
- Each field is shown with its label. A few saved values are shown as the form's list
  shows them (e.g. "Inter News" as "Internat'l News", "Unkown Medium" as
  "Unknown / Medium").
- **MAGNET SitRep**: Priority, Immediate and Flash messages are shown as priority (red).
- **MAGNET StatRep**: the Prec / Pin column shows the Local Status ("Status: Yellow"); a
  Yellow or Red local status makes the message critical (red), like a non-green AmRRON
  StatRep map pin. In the message, the five status answers are colored green, yellow or
  red.
- In the list: From, Subject (General: subject; SitRep: category, state and grid, then the
  narrative; StatRep: location, then the narrative) and DTG are filled in.
- **Filters** has a new "MAGNET" group: MAGNET General, MAGNET SitRep, MAGNET StatRep.

## Winlink messages from Pat

- **Winlink messages received by Pat** (getpat.io) are shown in the list alongside FLMsg,
  FLAMP and MCForm messages. MsgViewer reads Pat's own mailbox folders (`in` and
  `archive` for each callsign, under `~/.local/share/pat/mailbox` on Linux,
  `%LOCALAPPDATA%\pat\mailbox` on Windows, `~/Library/Application Support/pat/mailbox`
  on macOS) and never changes them. New messages show up (in bold) as Pat downloads them.
- In the list: From, Subject, DTG (the Winlink date, UTC) and Prec / Pin (Routine,
  Priority, Immediate or Flash, from the message or its `//WL2K P/` subject marker).
  Priority, Immediate and Flash messages are shown as priority (red). Form Type shows
  "Winlink Email" or the form's name, e.g. "Winlink: ICS213 General Message".
- In the message: the details, the text, any attachments (by name and size), and for a
  form message every answer in the form.
- **All of Winlink's Standard Forms**: a form message's **View Form** opens the form's own
  Winlink viewer page, filled in from the message (as Pat does), with the note and tags
  underneath. The forms are read from Pat's `Standard_Forms` folder, not copied into
  MsgViewer, so every form Pat has, and every form update Pat downloads, works. A form
  Pat doesn't have still shows its answers.
- Filters gets a **Winlink (Pat)** group: Winlink Email, one box per folder of Pat's
  forms (ICS USA Forms, General Forms, ARC Forms and so on) and Other forms.
- Folder Settings gets a **Winlink (Pat)** box: an on/off tick box, the mailbox folders
  being read and the forms folder.
- The Winlink messages already in Pat's mailbox the first time aren't marked as new.
  Sign is turned off for Winlink messages.
- Filters: a form type name containing "&" (e.g. "NY & NJ State Forms") shows correctly.

## Filters: folding sections

- Each section of the form types in **Filters** (AmRRON / Custom, MAGNET, ICS ...
  Winlink) can be folded away: click its arrow or its name. Sections start folded,
  except one with only some of its form types ticked. **Expand All** and **Collapse
  All** open or fold every section.
- Each section has its own tick box: click it to tick everything in the section, or to
  untick it all when everything was already ticked. It shows half-filled when only some
  are ticked, and a count shows how many, e.g. "(2 of 8)".

## Winlink signatures, and choosing the MCForm and Winlink folders

- **Winlink messages can be checked and signed.** A Winlink message's PGP signature is in
  its text, so View Signature (and the list colors) check the message text. **Sign**
  saves a signed copy that is still a Winlink (.b2f) message, with its headers, form and
  attachments kept (checked with Pat's own message reader); Pat's own messages are never
  changed. The signature covers the message text only, not attachments or a form's XML.
- **Folder Settings is one page** with sections for Message Folders (now a smaller list, just
  big enough for the FLMsg and FLAMP folders, with its buttons beside it), HTML Save
  Folder, MCForms (JS8Call) and Winlink (Pat).
- **MCForms (JS8Call)**: the JS8Call logs to read can be chosen (Add, Remove, Default),
  and so can the folder for extra form files.
- **Winlink (Pat)**: Pat's mailbox folder and forms folder can be chosen. The mailbox
  folder can be Pat's mailbox, one callsign's folder, or an in/archive folder itself.
- Every folder starts where JS8Call and Pat keep things unless changed; **Default** puts
  it back, and a folder left at its default follows that place if it moves. Changing
  the forms folder updates the Winlink (Pat) section in Filters.

## Easy installing and updating

- **Installers.** Linux: one command (`curl ... install.sh | bash`), or `bash install.sh`
  in an unpacked download. It installs Python 3, PyQt5 and GnuPG with the system's
  package manager (apt, dnf, pacman or zypper) if they are missing, puts MsgViewer in
  `~/.local/share/msgviewer`, and adds a menu entry, a desktop icon and a `msgviewer`
  command. Windows: one PowerShell command (`irm ... install.ps1 | iex`), or double-click
  `install-windows.bat` in an unpacked download. It installs Python with winget if it is
  missing, gives MsgViewer its own Python with PyQt5 in `%LOCALAPPDATA%\MsgViewer`, adds
  Start menu and desktop shortcuts, and offers to install Gpg4win. Running either
  installer again updates MsgViewer; `--uninstall` (`-Uninstall` on Windows) removes it.
- **Check for Updates** (under **Settings ▸ Update**) asks GitHub for the newest release. A copy
  set up by an installer can update itself (**Update Now**): it downloads the new
  version, swaps it in and restarts. Other copies (e.g. a git checkout) are never
  changed; they offer the download page instead. **Skip This Version** stops the
  reminder for that version.
- **Check for updates at startup** (under **Settings ▸ Update**, on by default) checks at most once a
  day and says nothing unless there is a new version.
- **Notes and tags moved to the settings folder** (`~/.config/msgviewer/MyNotesAnnotations`,
  or `AppData\Roaming\MsgViewer\MyNotesAnnotations` on Windows), so updates can't lose
  them. The default **Save to HTML** folder is now `Documents/MsgViewer Saved HTML`.
  The first time 4.1.0 starts, it copies notes, tags and saved pages from the program
  folder (or from an old FLMsgViewer folder); the old copies are left as a backup.
- **Updating from 4.0.1 or older:** copy the new version's files into the old version's
  folder and run the installer there. It moves the notes, tags and saved HTML pages
  from that folder (whichever layout it has) to the settings folder, and says the old
  folder can be deleted. (`msgviewer.py --move-data-from FOLDER...` does the moving; the
  installers use it.)

## Sidebar

- A **sidebar** down the left side of the window replaces the **Settings** button and its
  menu. At the top are the application icon, the computer's local time and, smaller, the
  UTC time on a 24-hour clock.
- Its buttons are icons with a short name under them: **Folders** (Folder Settings),
  **Themes** (Theme Manager), **Settings**, **Help** and **About**.
- **Help** opens the user manual (PDF). **About** shows a short description, which says
  MsgViewer is the renamed FLMsgViewer, the version, and a button that opens MsgViewer's
  GitHub page in the web browser.
- **Settings** opens a list with **Notes & Tags** and **Update**.
  **Notes & Tags** shows the folder notes and tags are kept in, with **Open Notes Folder**
  and **Clean Up Notes**. **Update** opens a panel with **Check for Updates** and
  **Check for updates at startup**, and shows the version in use and when updates were
  last checked.
- The **Automatic folder checking** tick box moved into Folder Settings.

## Quick filters and new messages

- A **quick filter row** under Refresh and Filters has on/off buttons for AmRRON, MAGNET,
  MCForms and Winlink, each with a pull-down of tick boxes for its form types. A button
  that is on takes the theme's button color.
- The buttons and tick boxes are remembered after a restart. With several buttons on,
  messages matching any of them show, along with any form types ticked in Filters; the
  date, tag and "Show Only" filters still narrow the list.
- The new-message count beside the search box is now a **(New #)** button that lists only
  the new messages. A message you open there stays listed for 20 minutes. Clicking the
  button again or changing a filter turns it off.

## Message list, themes and other changes

- The message list uses **DejaVu Sans**, shipped with MsgViewer (`msgviewer/fonts/`, with
  its license) so it looks the same on every system. Saved column widths are widened to fit.
- The color legend under the list wraps onto a second line in a narrow window.
- The Theme Manager's theme list is easier to read: text is two points larger than the
  system font, rows have a little more room, and built-in themes are no longer in italics.
  Its preview no longer shows a Settings button.
- The MCForms group in Filters is now labelled **MCForms (JS8Spotter)**.
- The user manual covers all of the above, with new screenshots.

## Damaged messages

A wrapped message whose checksum fails is no longer invisible. MsgViewer also looks in
fldigi's `WRAP/recv` folder and lists those messages with a yellow caution triangle and a
warning above the text. A damaged message is left out when a good copy of it was received.
The files are only read, never changed.

The message list's symbols (priority, damaged, bad signature, has a note) have their own
narrow column, always at the far left, instead of widening the Received column.

## MCForm status colors

MCForm questions that ask how well something is working (water, power, phones, roads,
supplies and so on) now show their answer with a colored dot and colored text, using the
same colors as StatReps:

- **Green**: good, working normally
- **Yellow**: partly working, limited or degraded
- **Red**: mostly not working, or destroyed
- **Gray**: unknown or N/A

Each form numbers its answers its own way (on F!505 Area Assessment 3 is best and 0 is
worst; on F!301 1 is "fully functional" and 3 is "No"), so the good and bad answers are
listed per form in `mcforms.py`. Colors are used on F!104, F!301, F!303, F!304, F!306,
F!307 (air quality), F!309 (severity), F!500, F!505, F!506, F!701B and F!701C. Questions
that aren't a better-or-worse scale stay plain, and so does a form whose answer choices
differ from the built-in version (such as a newer form file the user added), so a
changed form is never colored wrong. The user manual has a new "Status colors" section.
