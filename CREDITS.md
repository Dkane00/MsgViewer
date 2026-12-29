# Credits

**MsgViewer** was called **FLMsgViewer** until December 2026. It is the same
program under a new name; **Rich Whittington (KD9DSS)** is its original creator.

## Original program

**FLMsgViewer 3.8.0 by Rich Whittington (KD9DSS)**: the original program, its
design, and the README (`FLMsgViewer-README.pdf`). FLMsgViewer shows messages received with
FLMsg and FLAMP, highlights ones that need attention, and lets you add notes
and tags.

## Licence

MsgViewer (formerly FLMsgViewer) is free software, released under the **GNU General Public License,
version 3** (GPL-3.0). The full text is in `LICENSE`.

Rich Whittington (KD9DSS), the original creator, agreed to this licence by email
with W6MZT in December 2026, with KD9DSS named as the original creator.

Copyright (C) 2025-2026 Rich Whittington (KD9DSS) (original program)
Copyright (C) 2026 W6MZT (changes listed below)

This program is distributed in the hope that it will be useful, but WITHOUT ANY
WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A
PARTICULAR PURPOSE. See the GNU General Public License for more details.

## FLMsg form layouts

The built-in form layouts in `msgviewer/flmsg_forms/` are copied from
**FLMsg** by David Freese, **W1HKJ**, and others (FLMsg 4.0.24), which is free
software under the GNU General Public License version 3 or later. They are copied by
`tools/extract_flmsg_forms.py` and filled in the same way FLMsg fills them.

## MCForm form files

The MCForm form files in `msgviewer/mcform_files/` are the ones that ship with
**JS8Map Spotter 1.76** by MJ Jordan, **KW3KW** (GPL-3.0): the default
**JS8Spotter** MCForms by **KF7MIX** (kf7mix.com) and the **SitRepNet** forms by
**KN4AM** (SitRepNet.com) and others. Each file keeps its makers' notes.

## Fonts

The message list is shown in **DejaVu Sans** (`msgviewer/fonts/`), copyright Bitstream,
Inc. (Bitstream Vera) with DejaVu's changes in the public domain. Its license is in
`msgviewer/fonts/LICENSE-DejaVu.txt`.

## Changes in this version

User-interface updates and bug fixes by **W6MZT**, made with the help of
Claude Code (Anthropic). Details of each change are in the git history.

### Bug fixes (branch `main`)

- "Copy All Text" crash; `<`, `>` and `&` in messages shown as typed.
- List columns no longer white-on-white with a dark desktop theme.
- ICS 213/25a/309, K2s, W2s, S2s and HTML forms display (they always
  showed "Error parsing content"); fields no longer repeated.
- StatRep remarks show line breaks instead of a literal `\n`.
- AmRRON StatRep 5.00 and SpotRep 5.00 forms are recognised and displayed
  (SpotRep O/Z precedence included); one shared form-type check.
- Two-column form fields no longer run into each other.
- Custom date range: the "To" date is used, today-to-today works, and a
  backwards range is reported.

### User-interface updates (branch `ui-updates`)

- Resizable layout: message list and message view share a draggable divider;
  window size and layout are remembered.
- Message list columns (Received, From, Subject, DTG, Prec / Pin, Form Type,
  Filename) with sorting, search, column reordering and reset.
- Note panel under the message (show/hide), plain Save/Delete Note buttons,
  and an unsaved-changes prompt; no flashing buttons.
- Tags separate from notes: they save as soon as they're ticked, and have a
  show/hide section with a Tags button that brightens when tags are applied.
- Light, Dark, Auto (follows the computer) and your own themes, made in the
  Theme Manager (live preview, import/export; table, header, message and
  important-text colors can all be set).
- Settings menu: Folder Settings, Theme Manager, Automatic Folder Checking.
- Color legend under the list; round check icon.
- Filters window: All/None buttons for form types and tags, a "Show Only"
  section (signed, priority, has note), and a date switch with a drop-down.
- Automatic list refresh when FLMsg/FLAMP save a new message; new messages
  shown in bold until opened.
- Quieter status bar with info/new/warning/error messages and an
  auto-refresh indicator.
- Fixes found along the way: the Kleopatra path being erased from
  settings, a freeze when refreshing during a folder scan, and the list
  becoming double-spaced after some sorts.

### PGP signatures without Kleopatra (branch `pgp-signing`)

- Idea and first version by **KD9DSS** (FLMsgViewer 3.9.2), requested by a
  user who signs with tools other than Kleopatra: signatures are checked
  with GnuPG directly, the View Signature button shows the result, and a
  Sign button saves a signed copy of a message.
- Merged into this version by W6MZT: works in any language and on Python
  before 3.12, follows the app theme, shows the real key algorithm, finds
  GnuPG on Windows and macOS, and keeps Kleopatra as an option.

New files added for these changes: `form_types.py`, `seen_messages.py`, `signature_results.py`,
`theme_manager.py`, `pgp_utils.py` (from KD9DSS), `flmsg_forms.py` and
`flmsg_forms/` (layouts from FLMsg), `tools/extract_flmsg_forms.py`.
