"""Build the FLMsgViewer user manual PDF from the screenshots, using Qt only.
Usage: build_manual.py <shots dir> <output.pdf>"""
import sys, os, re
from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import (QTextDocument, QPdfWriter, QPainter, QPageSize, QPageLayout, QImage,
                         QFont, QColor, QPen, QTextCursor)
from PyQt5.QtCore import QUrl, QSizeF, QRectF, QMarginsF, Qt

SHOTS, OUT = sys.argv[1], sys.argv[2]
app = QApplication(sys.argv)

GREEN = "#006600"
DPI = 96                       # layout in 96-dpi "pixels"; pictures keep full resolution
PAGE_W, PAGE_H = 8.5 * DPI, 11 * DPI
MARGIN_X, MARGIN_TOP, MARGIN_BOTTOM = 0.75 * DPI, 0.7 * DPI, 0.8 * DPI
BODY_W, BODY_H = PAGE_W - 2 * MARGIN_X, PAGE_H - MARGIN_TOP - MARGIN_BOTTOM


def img(name, width=None, caption=None):
    """Picture at most the page width (or `width` px), with an optional caption."""
    path = os.path.join(SHOTS, name + ".png")
    q = QImage(path)
    w = min(width or q.width(), BODY_W)
    html = f'<p align="center"><img src="{name}" width="{int(w)}"></p>'
    if caption:
        html += f'<p class="caption" align="center">{caption}</p>'
    return html


def tip(text, label="Tip"):
    return (f'<table width="100%" cellpadding="8" style="background-color:#EEF6EE; border: 1px solid {GREEN};">'
            f'<tr><td><b>{label}:</b> {text}</td></tr></table><p></p>')


SECTIONS = []   # (anchor, title) in order, for the contents page


def h1(title, new_page=True):
    anchor = "sec%d" % (len(SECTIONS) + 1)
    SECTIONS.append((anchor, title))
    brk = ' style="page-break-before: always;"' if new_page else ' style="margin-top: 22px;"'
    return f'<h1{brk}><a name="{anchor}"></a>{len(SECTIONS)}. {title}</h1>'


# ---------------------------------------------------------------------------- content
body = []
body.append(h1("About FLMsgViewer"))
body.append("""
<p>FLMsgViewer shows the messages you receive with <b>FLMsg</b> and <b>FLAMP</b> in one easy-to-read
window. It was created by <b>KD9DSS</b> so that, after time away from the radio, you can quickly see
what came in and which messages need attention.</p>
<p>With FLMsgViewer you can:</p>
<ul>
<li>see every received message in a sortable, searchable list;</li>
<li>spot priority messages (red), PGP-signed messages (blue) and new messages (bold) at a glance;</li>
<li>read AmRRON Blank forms, SitReps, StatReps and SpotReps laid out neatly, with StatRep status colours;</li>
<li>read <b>every form built into FLMsg</b> (ICS, HICS, Radiogram, IARU, MARS, weather reports, CAP and more)
laid out the way FLMsg shows it;</li>
<li>add your own notes and tags to messages, and filter the list by form type, date, tags and more;</li>
<li>view a message in your web browser or save it as an HTML file;</li>
<li>check a message's PGP signature, and sign messages yourself, without needing Kleopatra;</li>
<li>have the list update by itself when new messages arrive.</li>
</ul>
<p>This manual covers FLMsgViewer 3.9.2 by KD9DSS with the updates by W6MZT. Screenshots use made-up
example messages (callsigns such as N1CALL are placeholders). Your own window will show your messages and
may look slightly different depending on your computer and the theme you choose.</p>
""")

body.append(h1("Installing and starting the viewer"))
body.append("""
<h2>What you need</h2>
<ul>
<li><b>Python 3.8 or newer</b> and <b>PyQt5</b> (the window toolkit the viewer uses).</li>
<li>FLMsg and/or FLAMP, already set up and saving received messages.</li>
<li>Optional: <b>GnuPG</b>, to check and make PGP signatures (section 7). It is already installed on most
Linux systems. <b>Kleopatra</b> is an optional, friendlier window for managing your keys.</li>
</ul>
<h2>Linux (Mint, Ubuntu, Debian, Raspberry Pi OS)</h2>
<ol>
<li>Install Python, PyQt5, GnuPG and (optionally) Kleopatra from a terminal:<br>
<code>sudo apt install python3 python3-pyqt5 gnupg kleopatra</code></li>
<li>Copy the <code>flmsgviewer3_8_Share</code> folder to your computer, for example into
<code>~/flmsg-viewer/</code>.</li>
<li>Start the viewer from that folder:<br>
<code>cd ~/flmsg-viewer/flmsgviewer3_8_Share</code><br>
<code>python3 flmsgviewer.py</code></li>
</ol>
<p>If your copy came with the <code>install-mint22</code> installer and <code>run_flmsgviewer.sh</code>
launcher, you can run the installer once instead. It installs what is needed and adds a
<b>Flmsg Viewer</b> icon to your desktop and menu.</p>
<h2>Windows</h2>
<ol>
<li>Install Python from python.org (tick <b>Add Python to PATH</b> during installation).</li>
<li>Open a Command Prompt and install PyQt5: <code>pip install PyQt5</code></li>
<li>Copy the <code>flmsgviewer3_8_Share</code> folder to your computer, open a Command Prompt in it, and run:
<code>python flmsgviewer.py</code></li>
<li>Optional, for PGP signatures: install <b>Gpg4win</b> from gpg4win.org. It includes GnuPG and
Kleopatra.</li>
</ol>
<h2>Mac</h2>
<p>Install Python and PyQt5 as on Windows (<code>pip3 install PyQt5</code>). For PGP signatures, install
<b>GPG Suite</b> or GnuPG from Homebrew.</p>
""")
body.append(tip("Leave the viewer running alongside FLMsg and FLAMP. New messages appear in its list by "
                "themselves (see section 11)."))

body.append(h1("First-time setup"))
body.append("""
<p>The first time you start the viewer, it opens the <b>Settings</b> window and asks you to add the folders
where your messages are saved. You can come back to this window at any time with the <b>Settings</b> button
at the top left of the main window.</p>
""")
body.append(img("settings_first_run", 420, "The Settings window on first start, before any folders are added."))
body.append("""
<h2>1. Add your message folders</h2>
<p>Click <b>Add</b> and choose each folder that holds received messages. The usual folders are:</p>
<table width="100%" cellpadding="5" border="1" style="border-collapse: collapse;">
<tr style="background-color:#E8F5E8;"><th align="left">Program</th><th align="left">Linux / Raspberry Pi</th><th align="left">Windows (usually)</th></tr>
<tr><td>FLMsg</td><td><code>~/.nbems/ICS/messages</code></td><td><code>C:\\Users\\you\\NBEMS.files\\ICS\\messages</code></td></tr>
<tr><td>FLAMP</td><td><code>~/.nbems/FLAMP/rx</code></td><td><code>C:\\Users\\you\\NBEMS.files\\FLAMP\\rx</code></td></tr>
</table>
<p>The <code>.nbems</code> folder is hidden on Linux; in the folder picker press <b>Ctrl+H</b> to show hidden
folders. Folders inside the ones you add are included too, so FLAMP's dated sub-folders (one per day) are all
read.</p>
<p>To take a folder off the list, select it and click <b>Remove</b>; <b>Clear</b> removes them all.</p>
""")
body.append(img("settings", 420, "Settings with both folders added."))
body.append("""
<h2>2. The other settings</h2>
<ul>
<li><b>Refresh the list automatically when new messages arrive</b>: leave this ticked so new messages show
up by themselves (section 11).</li>
<li><b>HTML Save Directory</b>: where <b>Save to HTML</b> puts its files. Click <b>Change</b> to pick another
folder. The default is a <code>Saved_HTML</code> folder inside the viewer's folder.</li>
<li><b>Appearance - Theme</b>: Auto, Light, Dark or Custom (section 13).</li>
<li><b>Clean Up Notes</b>: tidies away notes whose messages have been deleted (section 14).</li>
</ul>
<h2>3. Apply</h2>
<p>Click <b>Apply</b>. The viewer reads your folders and fills the message list.</p>
""")

body.append(h1("The main window"))
body.append(img("main_callouts", None, "The main window. The numbers match the list below."))
body.append("""
<ol>
<li><b>Settings, Refresh, Filters</b>: Settings opens the window from section 3. Refresh re-reads your
folders. Filters narrows the list (section 10).</li>
<li><b>Search box</b> and message count: type to show only matching messages.</li>
<li><b>Message list</b>: one row per message. Click a row to read it.</li>
<li><b>Legend</b>: what the colours, icons and bold text in the list mean.</li>
<li><b>Message buttons</b>: View Signature, Sign, View Form and Save to HTML for the selected message.</li>
<li><b>Message view</b>: the selected message, laid out by form type.</li>
<li><b>Tags and note bar</b>: show or hide the tags and the note, and save or delete the note.</li>
<li><b>Note box</b>: your own note on this message.</li>
<li><b>Status bar</b>: short messages on the left; on the right, whether auto-refresh is on and when the
list last updated.</li>
</ol>
<p>The green bars between the areas are <b>dividers</b>: drag them up or down to give the list or the message
more room. The viewer remembers its window size, divider positions and column layout for next time.</p>
""")

body.append(h1("The message list"))
body.append(img("message_list", None, "The message list with its legend."))
body.append("""
<h2>Columns</h2>
<table width="100%" cellpadding="5" border="1" style="border-collapse: collapse;">
<tr style="background-color:#E8F5E8;"><th align="left">Column</th><th align="left">Shows</th></tr>
<tr><td>Received</td><td>When the message file was saved on your computer.</td></tr>
<tr><td>From</td><td>The sender, from inside the message.</td></tr>
<tr><td>Subject</td><td>The subject. For SitReps and StatReps (which have no subject) it shows the state,
grid square and the start of the narrative. For SpotReps it shows the activity and location.</td></tr>
<tr><td>DTG</td><td>The date-time group written by the sender.</td></tr>
<tr><td>Prec / Pin</td><td>Precedence (for example Routine, Priority, Immediate, Flash, or a Radiogram's
Welfare and Emergency), or for a StatRep its map-pin colour.</td></tr>
<tr><td>Form Type</td><td>AmRRON Blank, SitRep, StatRep, SpotRep, B2s Blank, ICS 213, Radiogram, and so on
(section 6 lists them all).</td></tr>
<tr><td>Filename</td><td>The message's file name.</td></tr>
</table>
<h2>Colours, icons and bold</h2>
<ul>
<li><font color="#D00000"><b>Red</b></font> with a red <b>!</b> icon: priority or critical. That means
precedence above Routine (a Radiogram marked Priority or Emergency, a MARS message that isn't Routine, a
HICS 213 marked High, and so on), or a StatRep whose map pin isn't Green.</li>
<li><font color="#0000D0"><b>Blue</b></font>: the message carries a PGP signature.</li>
<li>Blue <b>tick</b> icon: you have written a note on this message.</li>
<li><b>Bold</b>: a new message you haven't opened yet (section 11).</li>
</ul>
<h2>Sorting and arranging columns</h2>
<ul>
<li><b>Sort</b>: click a column heading; click it again to sort the other way. Newest first is the default.</li>
<li><b>Move a column</b>: drag its heading left or right.</li>
<li><b>Change a width</b>: drag the edge between two headings.</li>
<li><b>Reset</b>: right-click any heading and choose <b>Reset Columns</b>.</li>
</ul>
<h2>Searching</h2>
<p>Type in the search box above the list. Only rows containing that text (in any column, upper or lower case)
stay visible, and the count shows how many match. Clear the box (or click its small x) to see everything
again.</p>
""")
body.append(img("search", None, "Searching for \"bridge\" leaves one matching message."))

body.append(h1("Reading messages"))
body.append("""
<p>Click a message in the list to show it in the message view. The viewer lays out these forms neatly:</p>
<ul>
<li><b>AmRRON Blank</b> (5.00), <b>SitRep</b> (5.00), <b>StatRep</b> (5.00 and 5.1) and <b>SpotRep</b>
(5.00);</li>
<li>FLMsg's own <b>blank</b> messages (<code>.b2s</code>);</li>
<li><b>every form built into FLMsg</b>, shown with FLMsg's own layout (below);</li>
<li>other custom forms (<code>.k2s</code>) and HTML forms are shown as a list of their fields.</li>
</ul>
<p>StatRep statuses are coloured <font color="#00A000"><b>Green</b></font>,
<font color="#C8A000"><b>Yellow</b></font> or <font color="#D00000"><b>Red</b></font>, and a precedence above
Routine is shown in red.</p>
""")
body.append(img("form_statrep", None, "A StatRep with coloured statuses."))
body.append(img("form_spotrep", None, "A SpotRep (SALUTE report)."))
body.append("""
<h2>FLMsg's built-in forms</h2>
<p>Every form that comes with FLMsg is shown laid out the way FLMsg itself shows it, so an ICS-213 looks
like an ICS-213 and a Radiogram looks like a Radiogram. In the viewer the form follows your Light or Dark
theme; <b>View Form</b> and <b>Save to HTML</b> show the full form with your note and tags.</p>
<table width="100%" cellpadding="5" border="1" style="border-collapse: collapse;">
<tr style="background-color:#E8F5E8;"><th align="left">Group</th><th align="left">Forms (file ending)</th></tr>
<tr><td>ICS</td><td>203, 205, 205A (<code>.25a</code>), 206, 213, 214, 216, 309</td></tr>
<tr><td>HICS (hospital)</td><td>203, 206, 213, 214 (<code>.H203</code> and so on)</td></tr>
<tr><td>Ham</td><td>Radiogram (<code>.m2s</code>), IARU Message (<code>.i2s</code>), Net Log
(<code>.Fnet</code>), Plaintext (<code>.p2s</code>), CSV (<code>.c2s</code>)</td></tr>
<tr><td>MARS</td><td>Daily (<code>.mds</code>), IN/EEI (<code>.mis</code>), Net (<code>.mns</code>), Army
(<code>.nas</code>), Message (<code>.msg</code>)</td></tr>
<tr><td>Weather</td><td>Hurricane Report (<code>.w2s</code>), Severe Weather (<code>.s2s</code>), Storm
Report (<code>.fstm2s</code>)</td></tr>
<tr><td>CAP / RAFAC</td><td>CAP 105 (<code>.c105F</code>), CAP 110 (<code>.c110F</code>), RAFAC F126
(<code>.f126F</code>)</td></tr>
</table>
<p></p>
""")
body.append(img("form_ics213", None, "An ICS-213 General Message."))
body.append(img("form_radiogram", None, "A Radiogram. Its Priority precedence also makes it red in the list."))
body.append("""
<p>If a message holds a field that FLMsg's layout doesn't show, the viewer lists it underneath under
<b>Other fields in this message</b>, so nothing is ever hidden.</p>
<h2>FLMsg blank messages</h2>
<p>A plain FLMsg blank message (<code>.b2s</code>) has just one message box. The viewer shows who sent it
and when (the time FLMsg recorded, in UTC, marked Z), any stations that relayed it, and the message. In the
list its Subject is the first line of the message.</p>
""")
body.append(img("form_b2s", None, "A plain FLMsg blank message."))
body.append("""
<h2>The message buttons</h2>
""")
body.append(img("message_buttons", None))
body.append("""
<ul>
<li><b>View Signature</b>: for messages with a PGP signature (blue in the list). Its colour shows the
result of the signature check, and clicking it shows the details (section 7).</li>
<li><b>Sign</b>: saves a signed copy of an unsigned message (section 7).</li>
<li><b>View Form</b>: opens the message in your web browser, with your note and tags underneath. This is
handy for printing.</li>
<li><b>Save to HTML</b>: saves the same page as an HTML file in your HTML save folder (section 3), named after
the message, e.g. <code>N2CALL-261202-1415Z-ROADCLOSED.k2s.html</code>. These files are a lasting record of
a message, its note and its tags.</li>
</ul>
""")
body.append(img("view_form", 560, "View Form opens the message in your browser (always in light colours, so it prints well)."))
body.append(img("view_ics213", 480, "View Form for an ICS-213: FLMsg's full form layout."))
body.append("""
<h2>Copying and exporting</h2>
<p>Right-click inside the message view for:</p>
<ul>
<li><b>Copy Selected Text</b>: copies the text you highlighted.</li>
<li><b>Copy All Text</b>: copies the whole message.</li>
<li><b>Export</b>: saves a copy of the original message file wherever you choose.</li>
</ul>
""")

body.append(h1("PGP signatures"))
body.append("""
<p>A PGP signature proves who sent a message and that nobody changed it on the way. The viewer checks
signatures itself, using <b>GnuPG</b> (the program that does PGP signing on Linux, Windows and Mac).
Kleopatra is no longer needed, but it still works alongside the viewer.</p>
<p>The checking and signing features were first written by <b>KD9DSS</b> for FLMsgViewer 3.9.2, at the
request of a user who signs messages with tools other than Kleopatra.</p>
<h2>Checking a signature</h2>
<p>When you click a signed message (blue in the list), the viewer checks its signature straight away. The
result shows in the status bar, and the <b>View Signature</b> button changes colour:</p>
<table width="100%" cellpadding="5" border="1" style="border-collapse: collapse;">
<tr style="background-color:#E8F5E8;"><th align="left" width="30%">Button</th><th align="left">Means</th></tr>
<tr><td><font color="#009900"><b>Green</b></font> (normal)</td><td>The signature is valid: the message
is from the key's owner and hasn't been changed.</td></tr>
<tr><td><font color="#D08000"><b>Amber</b></font></td><td>The message is signed, but you don't have the
sender's public key, so it can't be checked yet.</td></tr>
<tr><td><font color="#D00000"><b>Flashing red</b></font></td><td>The message was <b>changed after it
was signed</b>. Don't trust it.</td></tr>
<tr><td>Grey (greyed out)</td><td>The message isn't signed.</td></tr>
</table>
<p></p>
""")
body.append(img("message_buttons", None, "A valid signature: View Signature in normal green."))
body.append(img("sig_button_unverified", None, "Amber: signed, but the sender's public key isn't on your computer."))
body.append(img("sig_button_tampered", None, "Red (flashing): the message was changed after it was signed."))
body.append("""
<p>Click <b>View Signature</b> for the details: who signed it, when, the key's fingerprint and the type of
key. <b>Copy</b> copies the result, and <b>Open in Kleopatra</b> (shown if Kleopatra is installed) checks
the message in Kleopatra as well.</p>
""")
body.append(img("sig_valid", 400, "A valid signature."))
body.append(img("sig_tampered", 400, "A message that was changed after signing."))
body.append(img("sig_unverified", 400, "The sender's public key is missing."))
body.append("""
<h2>Getting the sender's public key</h2>
<p>To check a sender's signatures you need their <b>public key</b> on your computer. Get it from the sender
or your group, then import it, either in <b>Kleopatra</b> (File, Import) or from a terminal:
<code>gpg --import their-key.asc</code>. Click the message again to re-check it.</p>
<p>If the details say the key isn't <b>certified</b>, the signature is still valid, but you haven't yet
marked that key as trusted. Make sure the key really belongs to the sender (for example by comparing its
fingerprint with them), then certify it in Kleopatra.</p>
<h2>Signing a message</h2>
<p>To sign a message you need your own PGP key, which you can create in Kleopatra (File, New OpenPGP Key
Pair) or with <code>gpg --full-generate-key</code>.</p>
<ol>
<li>Select the unsigned message. (<b>Sign</b> is greyed out for messages that are already signed.)</li>
<li>Click <b>Sign</b>. If you have more than one key, choose which one to sign with.</li>
<li>Choose where to save the signed copy. It is named after the original with <code>-sig</code> added, for
example <code>N2CALL-261202-1415Z-ROADCLOSED-sig.k2s</code>. The original message isn't changed.</li>
<li>If your key has a passphrase, GnuPG asks for it.</li>
</ol>
""")
body.append(img("sign_choose_key", 470, "Choosing which key to sign with."))
body.append("""
<p>The viewer remembers the folder and key you used last. If you save the signed copy in one of your
message folders, it appears in the list (in blue) straight away.</p>
""")
body.append(tip("If GnuPG isn't installed, the status bar says so when the viewer starts, View Signature "
                "falls back to opening Kleopatra (if you have it), and Sign stays greyed out."))

body.append(h1("Notes"))
body.append("""
<p>A note is your own text attached to a message, for example "Check the detour before Sunday's net".
Notes are kept on your computer only; they are never sent anywhere.</p>
<h2>Writing a note</h2>
<ol>
<li>Select the message in the list.</li>
<li>If the note box is hidden, click <b>Show Note</b>.</li>
<li>Type in the note box. The status next to the buttons changes to <b>Note - unsaved changes</b>.</li>
<li>Click <b>Save Note</b> (or press <b>Ctrl+S</b>). The status changes to <b>Note - saved</b> and the message
gets a tick icon in the list.</li>
</ol>
""")
body.append(img("note_unsaved", None, "Typing a note: the status shows there are unsaved changes."))
body.append(img("note_saved", None, "After saving: \"Note - saved\"."))
body.append("""
<h2>Deleting a note</h2>
<p>Click <b>Delete Note</b> and confirm. Only the note text is deleted; the message's tags are kept.
Saving an empty note does the same.</p>
<h2>Switching messages with an unsaved note</h2>
<p>If you click another message before saving, the viewer asks what to do:</p>
""")
body.append(img("unsaved_prompt", 380))
body.append("""
<ul>
<li><b>Save</b>: saves the note, then moves to the other message.</li>
<li><b>Discard Changes</b>: throws away what you typed (the saved note, if any, is kept).</li>
<li><b>Cancel</b>: stays on the current message so you can keep writing.</li>
</ul>
<h2>Hiding the note</h2>
<p>Click <b>Hide Note</b> to fold the note box away so the message gets the room. A slim bar stays at the
bottom showing whether the message has a note. Click <b>Show Note</b> to bring it back at the same size. The
viewer remembers whether you left it shown or hidden.</p>
""")
body.append(img("note_hidden", None, "The note hidden: only the slim bar remains."))

body.append(h1("Tags"))
body.append("""
<p>Tags are short labels, such as <i>Exercise</i>, <i>Weather</i> or <i>Follow-up</i>, that you can attach to
messages and then use to filter the list (section 10). A message can have several tags.</p>
<h2>Tagging a message</h2>
<ol>
<li>Select the message.</li>
<li>Click the <b>Tags</b> button (left end of the bar under the message) to show the tag boxes.</li>
<li>Tick a tag to add it, or untick it to remove it. <b>Tags save straight away</b>; there is no need to
click Save.</li>
</ol>
""")
body.append(img("tags_open", None, "The tag boxes shown above the note."))
body.append("""
<p>The <b>Tags</b> button tells you at a glance whether the selected message has tags: it is dim when there
are none, and brighter with a count, such as <b>Tags (1)</b>, when there are some.</p>
""")
body.append(img("tags_button_dim", None, "No tags on this message."))
body.append(img("tags_button_bright", None, "This message has one tag."))
body.append("""
<h2>Creating, renaming and deleting tags</h2>
<p>Tags are managed from the Filters window: click <b>Filters</b>, then <b>Manage Tags</b>.</p>
<ul>
<li><b>Create</b>: type a name in the box and click Create.</li>
<li><b>Edit</b>: tick one tag, type the new name, and click Edit. Messages with that tag are updated.</li>
<li><b>Delete</b>: tick the tags to remove and click Delete. They are also taken off every message.</li>
</ul>
""")
body.append(img("manage_tags", 330, "The Manage Tags window."))

body.append(h1("Filters"))
body.append("""
<p>Filters narrow the list to the messages you're interested in, such as "only priority messages from the
last 7 days". Click <b>Filters</b> to open the Filters window, make your choices, and click <b>Apply</b>.</p>
""")
body.append(img("filters_example", 330, "The Filters window, set to show priority messages from the last 7 days."))
body.append("""
<p>All the sections work together: a message must pass every section you have set to be shown.</p>
<h2>Form Type</h2>
<p>Tick the form types to show. They are grouped (AmRRON / Custom, ICS, HICS, Ham, MARS, Weather, CAP /
RAFAC) in a box you can scroll. <b>All</b> ticks them all and <b>None</b> clears them; either way, every
message is shown (no form filter).</p>
<h2>Show Only</h2>
<ul>
<li><b>Sig Files (PGP signed)</b>: only signed messages (blue in the list).</li>
<li><b>Priority Files</b>: only priority/critical messages (red in the list).</li>
<li><b>Has Note</b>: only messages you've written a note on. Tags alone don't count.</li>
</ul>
<h2>Date Range (date received)</h2>
<p>Choose a range from the drop-down: Last 24 Hours, Last 3 Days, Last 7 Days, Last 30 Days or
<b>Custom range</b>. Choosing a range ticks <b>Filter by date</b> for you; untick it to turn the date filter
off without losing your choice. For a custom range, set the <b>From</b> and <b>To</b> dates; both days are
included in full. The date used is when the message was received on your computer.</p>
""")
body.append(img("filters_form_types", 330, "The form types, in groups."))
body.append(img("filters_custom_date", 330, "A custom range from 28 November to 2 December."))
body.append("""
<h2>Tags</h2>
<p>Tick one or more tags to show only messages with <b>any</b> of the ticked tags. <b>All</b> and <b>None</b>
tick or clear every tag, and <b>Manage Tags</b> opens the window from section 9.</p>
<h2>When filters are on</h2>
<p>While any filter is active, the Filters button turns amber and reads <b>Filters: ON</b>. Hover over it to
see which filters are set. A <b>Clear Filters</b> button appears next to it; click it to show everything
again. In the Filters window, <b>Clear All</b> resets every section.</p>
""")
body.append(img("filters_on", None, "Filters: ON, showing only the three priority messages."))
body.append(tip("Filters reset when you close the viewer, so a forgotten filter can never hide new traffic "
                "the next time you start it."))

body.append(h1("New messages and automatic refresh"))
body.append("""
<p>While the viewer is open it watches your message folders. When FLMsg or FLAMP saves a new message, the
list updates by itself within a few seconds. It doesn't interrupt you: the message you're reading, your
note (even unsaved typing), your place in the list and your sort order all stay as they were.</p>
<p>New messages are shown in <b>bold</b> until you click them. The count above the list says how many are
new, and the status bar names the newest one.</p>
""")
body.append(img("new_message_list", None, "A new message (bold, at the top) and \"(1 new)\" in the count."))
body.append(img("new_message_status", None, "The status bar announcing the new message."))
body.append("""
<ul>
<li>Opening a message (clicking it) removes its bold. Messages you haven't opened stay bold, even after you
close and reopen the viewer.</li>
<li>The first time you use this version, every message already in your folders counts as already read.</li>
<li>The right-hand end of the status bar shows <b>Auto-refresh on</b> and when the list last updated.</li>
<li>To turn automatic refresh off, untick it in <b>Settings</b>. The <b>Refresh</b> button (or <b>Ctrl+R</b>)
always re-reads the folders by hand.</li>
</ul>
""")
body.append(tip("If your messages are on a network or shared folder, the computer may not report new files "
                "there. Use Refresh in that case."))

body.append(h1("The status bar"))
body.append("""
<p>The bar along the bottom of the window shows short messages. An icon tells you what kind each one is:</p>
""")
body.append(img("status_kinds", None, "From top: information, new message, warning, error."))
body.append("""
<table width="100%" cellpadding="5" border="1" style="border-collapse: collapse;">
<tr style="background-color:#E8F5E8;"><th align="left">Kind</th><th align="left">Looks like</th><th align="left">Stays for</th></tr>
<tr><td>Information</td><td>plain text, e.g. "Note saved"</td><td>5 seconds</td></tr>
<tr><td>New message</td><td>blue tick icon</td><td>15 seconds</td></tr>
<tr><td>Warning</td><td>amber warning sign</td><td>30 seconds</td></tr>
<tr><td>Error</td><td>red icon and red text</td><td>until the next message</td></tr>
</table>
<p>If a message is too long to fit, hover over it to read all of it. Right-click the status bar and choose
<b>Copy Status Message</b> to copy it, for example to include in a problem report.</p>
""")

body.append(h1("Themes and colours"))
body.append("""
<p>Choose the look in <b>Settings</b>, under <b>Appearance - Theme</b>. A change takes effect after the viewer
restarts; it offers to restart for you.</p>
<ul>
<li><b>Light</b>: the original green-and-white look (used in most of this manual).</li>
<li><b>Dark</b>: dark backgrounds with light text; red, blue and status colours are brightened so they stay
clear.</li>
<li><b>Auto</b>: follows your computer's light/dark setting.</li>
<li><b>Custom</b>: your own colours (below).</li>
</ul>
""")
body.append(img("theme_dark", None, "The Dark theme."))
body.append("""
<h2>Custom theme</h2>
<p>Choose <b>Custom</b> and click <b>Customize...</b>. Pick whether to start from Light or Dark, then choose
your <b>main colour</b> (which replaces the green) and, if you like, the window background, panel and list
background, text-box background and text colour. The preview shows the result straight away. <b>Default</b>
puts a single colour back, and <b>Reset All</b> clears them all.</p>
<p>Every shade of your main colour is worked out for you, such as button hover, borders, the dimmed and
bright Tags button and the dividers. Button text switches to black on light colours so it stays readable.</p>
""")
body.append(img("custom_theme", 520, "The Custom Theme window with a blue main colour."))
body.append(img("theme_customblue", None, "The viewer with that blue Custom theme."))
body.append(tip("Colours that carry a meaning never change, in any theme: red for priority, blue for signed "
                "messages, the StatRep Green/Yellow/Red statuses, warnings, saved/unsaved, the amber "
                "\"Filters: ON\" and the red Delete button.", "Note"))

body.append(h1("Cleaning up notes"))
body.append("""
<p>If you delete old messages from your FLMsg or FLAMP folders, their notes stay behind. <b>Clean Up Notes</b>
finds these "orphaned" notes and moves them out of the way.</p>
<ol>
<li>Click <b>Settings</b>, then <b>Clean Up Notes</b>.</li>
<li>The viewer first reminds you to add every folder that holds messages (including archive folders), so
that notes for messages kept elsewhere aren't treated as orphaned. Click Yes to add a folder, or No to carry
on.</li>
<li>Select the notes to move (or <b>Select All</b>) and click <b>Move Selected to Orphaned_Notes</b>.</li>
</ol>
""")
body.append(img("orphaned_notes", 520, "One orphaned note found."))
body.append("""
<p>Moved notes go to the <code>MyNotesAnnotations/Orphaned_Notes</code> folder; nothing is deleted. To get a
note back, move its file back into <code>MyNotesAnnotations</code>.</p>
""")

body.append(h1("Where your information is kept"))
body.append("""
<table width="100%" cellpadding="5" border="1" style="border-collapse: collapse;">
<tr style="background-color:#E8F5E8;"><th align="left">What</th><th align="left">Where</th></tr>
<tr><td>Your notes and tags</td><td><code>MyNotesAnnotations</code> folder inside the viewer's folder: one
<code>..._note.txt</code> file per message, plus <code>tags.json</code> (the list of tags)</td></tr>
<tr><td>Settings (folders, theme, window layout)</td><td><code>settings.json</code> in
<code>~/.config/flmsgviewer</code> on Linux, or <code>AppData\\Roaming\\FlmsgViewer</code> in your user
folder on Windows</td></tr>
<tr><td>Which messages you've opened</td><td><code>seen_messages.json</code>, next to
<code>settings.json</code></td></tr>
<tr><td>Saved HTML pages</td><td>your HTML save folder (default <code>Saved_HTML</code> in the viewer's
folder)</td></tr>
</table>
<p>FLMsgViewer only reads your message folders; it never changes or deletes your messages.</p>
""")
body.append(tip("To back up your notes and tags, copy the MyNotesAnnotations folder."))

body.append(h1("Keyboard shortcuts", new_page=False))
body.append("""
<table width="70%" cellpadding="5" border="1" style="border-collapse: collapse;">
<tr style="background-color:#E8F5E8;"><th align="left">Keys</th><th align="left">Does</th></tr>
<tr><td><b>Up / Down</b> (in the list)</td><td>Move to the previous / next message</td></tr>
<tr><td><b>Ctrl+R</b></td><td>Refresh the list</td></tr>
<tr><td><b>Ctrl+S</b></td><td>Save the note</td></tr>
</table>
""")

body.append(h1("Troubleshooting", new_page=False))
body.append("""
<table width="100%" cellpadding="6" border="1" style="border-collapse: collapse;">
<tr style="background-color:#E8F5E8;"><th align="left" width="35%">Problem</th><th align="left">What to try</th></tr>
<tr><td>The list is empty</td><td>Check the folders in <b>Settings</b>. Make sure you added the folders FLMsg
and FLAMP actually save into (section 3), and that no filter is on (no amber <b>Filters: ON</b>).</td></tr>
<tr><td>New messages don't appear by themselves</td><td>Check that <b>Auto-refresh on</b> shows at the bottom
right. If it says off, turn it on in Settings. Folders on a network drive may not report new files; click
<b>Refresh</b>.</td></tr>
<tr><td>View Signature is greyed out</td><td>The message has no PGP signature (it isn't blue in the
list).</td></tr>
<tr><td>View Signature is amber</td><td>You don't have the sender's public key. Import it (section 7) and
click the message again.</td></tr>
<tr><td>Sign is greyed out</td><td>The message is already signed, or GnuPG isn't installed (section 2).</td></tr>
<tr><td>"No PGP key that can sign was found"</td><td>Create or import your own key first, for example in
Kleopatra (section 7).</td></tr>
<tr><td>A message shows as a plain list of fields</td><td>It is a custom or HTML form the viewer doesn't
lay out specially (section 6). All its information is still shown.</td></tr>
<tr><td>The theme didn't change</td><td>Themes apply after a restart. Close and reopen the viewer.</td></tr>
<tr><td>The viewer won't start</td><td>Run it from a terminal to see the error. It needs Python 3.8 or newer
and PyQt5 (section 2).</td></tr>
</table>
""")

body.append(h1("Credits", new_page=False))
body.append("""
<p><b>FLMsgViewer</b> was created by <b>KD9DSS</b>, who also wrote the first version of the built-in PGP
signature checking and signing (3.9.2).</p>
<p>The user-interface updates, the FLMsg built-in forms and the other changes described in this manual were
made by <b>W6MZT</b> with the help of Claude Code (Anthropic).</p>
<p>The built-in form layouts come from <b>FLMsg</b> by David Freese, <b>W1HKJ</b>, and others.</p>
<p>FLMsgViewer is free software under the <b>GNU General Public License, version 3</b> (GPL-3.0); see the
<code>LICENSE</code> file. See <code>CHANGELOG.md</code> for a summary of what changed and
<code>CREDITS.md</code> for details.</p>
""")

# ---------------------------------------------------------------------------- document
STYLE = f"""
body {{ font-family: 'DejaVu Sans', Arial, sans-serif; font-size: 10.5pt; color: #1A1A1A; }}
h1 {{ font-size: 19pt; color: {GREEN}; margin-top: 0px; margin-bottom: 10px; }}
h2 {{ font-size: 13pt; color: #1A1A1A; margin-top: 14px; margin-bottom: 4px; }}
p {{ margin-top: 4px; margin-bottom: 6px; }}
li {{ margin-bottom: 3px; }}
code {{ font-family: 'DejaVu Sans Mono', monospace; font-size: 9.5pt; color: #333333; }}
.caption {{ font-size: 9pt; color: #555555; margin-top: 0px; margin-bottom: 12px; }}
th {{ font-weight: bold; }}
"""


def cover():
    return f"""
<p style="margin-top: 90px;" align="center"><span style="font-size: 30pt; font-weight: bold; color: {GREEN};">FLMsgViewer</span></p>
<p align="center"><span style="font-size: 18pt;">User Manual</span></p>
<p align="center"><span style="font-size: 11pt; color: #555555;">Version 3.9.2 by KD9DSS, with updates by W6MZT</span></p>
<p></p>
{img('main_window', 600)}
<p align="center" style="margin-top: 30px;"><span style="font-size: 10pt; color: #555555;">December 2026</span></p>
"""


def contents(pages):
    rows = "".join(
        f'<tr><td>{i}.&nbsp;&nbsp;<a href="#{a}">{t}</a></td><td align="right">{pages.get(a, "")}</td></tr>'
        for i, (a, t) in enumerate(SECTIONS, 1))
    return (f'<h1 style="page-break-before: always;">Contents</h1>'
            f'<table width="100%" cellpadding="4">{rows}</table>')


def make_doc(pages):
    doc = QTextDocument()
    doc.setDefaultStyleSheet(STYLE)
    font = QFont("DejaVu Sans"); font.setPointSizeF(10.5); doc.setDefaultFont(font)
    for name in os.listdir(SHOTS):
        if name.endswith(".png"):
            doc.addResource(QTextDocument.ImageResource, QUrl(name[:-4]), QImage(os.path.join(SHOTS, name)))
    html = "".join(body)
    def bulletise(m):
        inner = m.group(1).replace("<li>", "<li>&bull;&nbsp;&nbsp;")
        return '<ul style="list-style-type: none; margin-left: 10px;">' + inner + "</ul>"
    html = re.sub(r"<ul>(.*?)</ul>", bulletise, html, flags=re.S)
    doc.setHtml("<html><body>" + cover() + contents(pages) + html + "</body></html>")
    return doc


def section_pages(doc):
    """Page number of each section heading (the cover is page 1)."""
    layout = doc.documentLayout()
    pages = {}
    block = doc.begin()
    while block.isValid():
        it = block.begin()
        while not it.atEnd():
            frag = it.fragment()
            if frag.isValid() and frag.charFormat().isAnchor():
                for name in frag.charFormat().anchorNames():
                    if name.startswith("sec"):
                        # where the heading's first line actually lands (after any push to
                        # the next page), not where its block starts
                        top = layout.blockBoundingRect(block).top()
                        if block.layout() is not None and block.layout().lineCount():
                            top += block.layout().lineAt(0).y()
                        pages[name] = int(top // BODY_H) + 1
            it += 1
        block = block.next()
    return pages


writer = QPdfWriter(OUT)
writer.setResolution(DPI)
writer.setPageLayout(QPageLayout(QPageSize(QPageSize.Letter), QPageLayout.Portrait, QMarginsF(0, 0, 0, 0)))
writer.setTitle("FLMsgViewer User Manual")
writer.setCreator("FLMsgViewer manual builder")

# Pass 1 lays out the document to find each section's page; pass 2 fills in the contents page.
doc = make_doc({})
doc.documentLayout().setPaintDevice(writer)
doc.setPageSize(QSizeF(BODY_W, BODY_H))
pages = section_pages(doc)
doc = make_doc(pages)
doc.documentLayout().setPaintDevice(writer)
doc.setPageSize(QSizeF(BODY_W, BODY_H))
assert section_pages(doc) == pages, "contents page changed the page numbers"

painter = QPainter(writer)
total = doc.pageCount()
for page in range(total):
    if page:
        writer.newPage()
    painter.save()
    painter.translate(MARGIN_X, MARGIN_TOP - page * BODY_H)
    doc.drawContents(painter, QRectF(0, page * BODY_H, BODY_W, BODY_H))
    painter.restore()
    if page:  # footer on every page except the cover
        painter.setPen(QPen(QColor("#9E9E9E")))
        painter.drawLine(int(MARGIN_X), int(PAGE_H - MARGIN_BOTTOM + 14), int(PAGE_W - MARGIN_X), int(PAGE_H - MARGIN_BOTTOM + 14))
        f = QFont("DejaVu Sans"); f.setPointSizeF(8.5); painter.setFont(f)
        painter.setPen(QPen(QColor("#555555")))
        painter.drawText(QRectF(MARGIN_X, PAGE_H - MARGIN_BOTTOM + 18, BODY_W, 20), Qt.AlignLeft,
                         "FLMsgViewer User Manual")
        painter.drawText(QRectF(MARGIN_X, PAGE_H - MARGIN_BOTTOM + 18, BODY_W, 20), Qt.AlignRight,
                         f"Page {page + 1} of {total}")
painter.end()
print("pages:", total, "| sections:", pages)
