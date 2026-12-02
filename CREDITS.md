# Credits

## Original program

**FLMsgViewer 3.8.0 by KD9DSS**: the original program, its design, and the
README (`FLMsgViewer-README.pdf`). FLMsgViewer shows messages received with
FLMsg and FLAMP, highlights ones that need attention, and lets you add notes
and tags.

## Licence

The original FLMsgViewer release does not include a licence, so all rights in
the original program remain with KD9DSS. The changes listed below were made for
personal use and are offered back to KD9DSS. Please ask KD9DSS before
redistributing this program or a modified copy of it.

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
- Light, Dark, Auto (follows the computer) and Custom themes; colours that
  carry a meaning (priority red, signed blue, StatRep statuses) stay fixed.
- Colour legend under the list; round check icon.
- Filters window: All/None buttons for form types and tags, a "Show Only"
  section (signed, priority, has note), and a date switch with a drop-down.
- Automatic list refresh when FLMsg/FLAMP save a new message; new messages
  shown in bold until opened.
- Quieter status bar with info/new/warning/error messages and an
  auto-refresh indicator.
- Fixes found along the way: the Kleopatra path being erased from
  settings, a freeze when refreshing during a folder scan, and the list
  becoming double-spaced after some sorts.

New files added for these changes: `form_types.py`, `seen_messages.py`,
`custom_theme_dialog.py`.
