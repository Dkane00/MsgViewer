"""Made-up sample messages for the manual's screenshots (no real traffic), and a
throwaway PGP keyring with made-up keys so the signature screenshots are real."""
import os, sys, datetime, json, subprocess
M = sys.argv[1]; D = M + "/demo"
ICS = D + "/ICS/messages"; RX = D + "/FLAMP/rx"
for p in (ICS, RX + "/2026_11_28", RX + "/2026_12_01"):
    os.makedirs(p, exist_ok=True)

def custom(form, fields, stamp_call, signed=False):
    body = "\n".join(f"{k},{v}" for k, v in fields)
    text = (f"<flmsg>4.0.24.02\n:hdr_fm:21 \n{stamp_call} 20260112120000\n:hdr_ed:21 \n{stamp_call} 20260112115500\n"
            f"<customform>\n:mg:{len(body) + 40} CUSTOM_FORM,{form}\n{body}\n")
    if signed:
        text = sign(text, signed)
    return text


# PGP: a throwaway demo keyring (made-up keys, never your own) in the manual's folder.
# "home" = the viewer's keyring; "other" = a stranger whose public key you don't have.
GNUPG = {"home": M + "/gnupg", "other": M + "/gnupg-other"}

def gpg(which, *args, data=None):
    os.makedirs(GNUPG[which], mode=0o700, exist_ok=True)
    return subprocess.run(["gpg", "--batch", "--quiet", "--homedir", GNUPG[which], *args],
                          input=data, capture_output=True, text=True, check=True).stdout

if not os.path.exists(GNUPG["home"] + "/pubring.kbx"):
    for which, uid in (("home", "N0CALL Example Net Control <n0call@example.invalid>"),
                       ("home", "N1CALL Example Operator <n1call@example.invalid>"),
                       ("other", "N7STRANGER Example <stranger@example.invalid>")):
        gpg(which, "--passphrase", "", "--quick-gen-key", uid, "ed25519", "sign", "never")

def sign(text, who):
    """Clear-sign text. who: 'N0CALL' (valid), 'tampered' (changed after signing),
    'stranger' (signed with a key the viewer doesn't have)."""
    keyring, user = ("other", "N7STRANGER") if who == "stranger" else ("home", "N0CALL")
    signed = gpg(keyring, "--clearsign", "--local-user", user, data=text)
    if who == "tampered":
        signed = signed.replace("Nothing significant", "Nothing unusual")
    return signed

def write(path, text, when):
    with open(path, "w", newline="\n") as f:
        f.write(text)
    t = datetime.datetime(*when).timestamp()
    os.utime(path, (t, t))

B = "amrron_blank_Form_V5.00.html"; SIT = "amrron_sitrep_V5.00.html"
STAT = "amrron_statrep_V5.1.html"; SPOT = "amrron_spotrep_V5.00.html"
write(RX + "/2026_12_01/EXAMPLE-NATL-RR-261201-1700Z-BRIEF-sig.k2s", custom(B, [
    ("L01", "All Stations"), ("L02", "EXAMPLE Net Control"), ("L03", "R"), ("L04", "BRIEF-261201-1700Z"),
    ("L05", "EXAMPLE Weekly Brief 1 December 2026"),
    ("L06", "EXAMPLE TRAFFIC - FOR THE USER MANUAL ONLY\\n\\nWeather: quiet across the region this week.\\n\\nNets: the regular 80 m net meets Sunday at 2000 local; a 2 m simplex drill follows.\\n\\nReminder: check your backup power before winter.\\n//EOM//")],
    "N0CALL", signed="N0CALL"), (2026, 12, 1, 17, 22))
write(RX + "/2026_11_28/EXAMPLE-NATL-RR-261124-1700Z-BRIEF-sig.k2s", custom(B, [
    ("L01", "All Stations"), ("L02", "EXAMPLE Net Control"), ("L03", "R"), ("L04", "BRIEF-261124-1700Z"),
    ("L05", "EXAMPLE Weekly Brief 24 November 2026"), ("L06", "EXAMPLE TRAFFIC.\\nNothing significant to report.\\n//EOM//")],
    "N0CALL", signed="tampered"), (2026, 11, 28, 9, 5))
write(ICS + "/N1CALL-261130-1900Z-NETCHECK.k2s", custom(B, [
    ("L01", "QST"), ("L02", "N1CALL"), ("L03", "R"), ("L04", "261130-1900Z"), ("L05", "Sunday net check-in reminder"),
    ("L06", "EXAMPLE: Sunday net at 2000 local on the usual frequency.\\nAll stations welcome; check in with callsign and location.")],
    "N1CALL", signed="stranger"), (2026, 11, 30, 19, 12))
write(ICS + "/N2CALL-261202-1415Z-ROADCLOSED.k2s", custom(B, [
    ("L01", "QST"), ("L02", "N2CALL"), ("L03", "P"), ("L04", "261202-1415Z"), ("L05", "Bridge closed on County Road 7"),
    ("L06", "EXAMPLE: County Road 7 bridge closed both directions after flooding.\\nDetour via State Hwy 12 adds about 20 minutes.")],
    "N2CALL"), (2026, 12, 2, 14, 21))
write(ICS + "/N3CALL-261202-0930Z-SIT.k2s", custom(SIT, [
    ("L01", "QST"), ("L02", "N3CALL"), ("L03", "I"), ("L04", "OH"), ("L05", "EN80ab"), ("L06", "L"),
    ("L07", "261202-0930Z"), ("L08", "261203"), ("L09", "N"),
    ("L10", "EXAMPLE TRAINING SITREP\\n\\nPower outage affecting the north side of town since 0800 local.\\nUtility crews on scene; no estimate for restoration.")],
    "N3CALL"), (2026, 12, 2, 9, 41))
write(ICS + "/N4CALL-261129-1600Z-SIT.k2s", custom(SIT, [
    ("L01", "QST"), ("L02", "N4CALL"), ("L03", "R"), ("L04", "OH"), ("L05", "EN81cd"), ("L06", "R"),
    ("L07", "261129-1600Z"), ("L08", "261130"), ("L09", "R"),
    ("L10", "EXAMPLE TRAINING SITREP\\n\\nRegional water advisory has been lifted.")],
    "N4CALL"), (2026, 11, 29, 16, 20))
write(ICS + "/N5CALL-261201-2000Z-STAT.k2s", custom(STAT, [
    ("L01a", "QST"), ("L01b", "N5CALL"), ("L02", "C"), ("L03", "261201-2000Z"), ("L04", "OH"), ("L05", "EN70ef"),
    ("L18", "EXAMPLE TRAINING STATREP\\n\\nIce storm overnight; scattered power and internet outages. Roads slick."),
    ("L06", "Y"), ("L07", "R"), ("L08", ""), ("L09", ""), ("L10", ""), ("L11", "Y"), ("L12", "R"),
    ("L13", ""), ("L14", ""), ("L15", ""), ("L16", ""), ("L17", "")], "N5CALL"), (2026, 12, 1, 20, 9))
write(ICS + "/N6CALL-261127-1800Z-STAT.k2s", custom(STAT, [
    ("L01a", "QST"), ("L01b", "N6CALL"), ("L02", "N"), ("L03", "261127-1800Z"), ("L04", "OH"), ("L05", "EN71gh"),
    ("L18", "EXAMPLE TRAINING STATREP\\n\\nAll normal in the county.")] +
    [(f"L{n:02d}", "") for n in range(6, 18)], "N6CALL"), (2026, 11, 27, 18, 15))
write(ICS + "/N7CALL-261126-1200Z-SPOT.k2s", custom(SPOT, [
    ("L01", "QST"), ("L02", "N7CALL"), ("L03", "R"), ("L04", "20261126-1200Z"), ("L05", "2 vehicles"),
    ("L06", "EXAMPLE: utility trucks staging at the fairgrounds"), ("L07", "County fairgrounds, east lot"),
    ("L08", "Electric co-op crews"), ("L09", "20261126 1145 local"), ("L10", "Bucket truck, pole trailer"),
    ("L11", "EXAMPLE TRAINING SPOTREP\\n\\nCrews appear to be pre-positioning ahead of the forecast storm.")],
    "N7CALL"), (2026, 11, 26, 12, 30))
# FLMsg built-in forms, saved exactly the way FLMsg saves them
def fld(tag, value):
    """One FLMsg field: ':tag:<length> value' (the length counts bytes), or ':tag: T' for a tick."""
    if value is True:
        return f":{tag}: T\n"
    return f":{tag}:{len(value.encode())} {value}\n"

def flmsg(form, fields, call, when):
    """when = (y, m, d, h, mi): FLMsg writes its header times as YYYYDDMMhhmmss (UTC)."""
    y, mo, d, h, mi = when
    stamp = f"\n{call} {y:04d}{d:02d}{mo:02d}{h:02d}{mi:02d}00"
    return ("<flmsg>4.0.24.02\n" + fld("hdr_fm", stamp) + fld("hdr_ed", stamp) + f"<{form}>\n" +
            "".join(fld(t, v) for t, v in fields))

write(ICS + "/N8CALL-261125-EXERCISE.b2s", flmsg("blankform", [
    ("mg", "EXAMPLE: sign up for the December exercise by replying to this message.\n"
           "Include your callsign and the bands you can cover.")], "N8CALL", (2026, 11, 25, 15, 0)),
      (2026, 11, 25, 15, 10))
write(ICS + "/N2CALL-261202-1530Z-ICS213.213", flmsg("ics213", [
    ("inc", "EXAMPLE County Road 7 flooding"), ("to", "EOC Logistics"), ("p1", "Logistics Chief"),
    ("fm", "N2CALL"), ("p2", "Field Observer"), ("sb", "Sandbags needed at the bridge"),
    ("d1", "2026-12-02"), ("t1", "1530"),
    ("mg", "EXAMPLE TRAINING MESSAGE\nWater is 1 ft below the bridge deck and rising.\n"
           "Request 200 sandbags and 4 volunteers at the north approach by 1800."),
    ("s1", "N2CALL"), ("p3", "Field Observer")], "N2CALL", (2026, 12, 2, 15, 30)),
      (2026, 12, 2, 15, 35))
write(ICS + "/N3CALL-261202-1100Z-RADIOGRAM.m2s", flmsg("radiogram", [
    ("nbr", "12"), ("prec", "2"), ("hx", ""), ("sta", "N3CALL"), ("ck", "11"), ("org", "Columbus OH"),
    ("t1", "1100Z"), ("d1", "DEC 2"), ("to", "Red Cross Shelter Manager\nCounty High School\nAnytown OH"),
    ("tel", "555 0100"),
    ("msg", "EXAMPLE X SHELTER NEEDS 50 COTS AND BLANKETS X PLEASE CONFIRM DELIVERY TIME"),
    ("sig", "N3CALL")], "N3CALL", (2026, 12, 2, 11, 0)),
      (2026, 12, 2, 11, 5))

# Waiting in the wings: "arrives" while the viewer is open (auto-refresh screenshot)
os.makedirs(M + "/incoming", exist_ok=True)
write(M + "/incoming/N9CALL-261203-0815Z-ROADOPEN.k2s", custom(B, [
    ("L01", "QST"), ("L02", "N9CALL"), ("L03", "R"), ("L04", "261203-0815Z"), ("L05", "County Road 7 bridge reopened"),
    ("L06", "EXAMPLE: the County Road 7 bridge reopened at 0800 local.")], "N9CALL"), (2026, 12, 3, 8, 15))

# A note with text + tags, and tags
notes = M + "/app/MyNotesAnnotations"; os.makedirs(notes, exist_ok=True)
json.dump(["Exercise", "Follow-up", "Weather"], open(notes + "/tags.json", "w"))
open(notes + "/N2CALL-261202-1415Z-ROADCLOSED_note.txt", "w").write("Check the detour before Sunday's net.\n[Tags: Follow-up]")
open(notes + "/N8CALL-261125-EXERCISE_note.txt", "w").write("\n[Tags: Exercise]")
# A note whose message has since been deleted (for the Clean Up Notes screenshot)
open(notes + "/N9OLD-261101-0900Z-OLDNEWS_note.txt", "w").write("Old exercise notes.")

# Settings for the manual's copy of the viewer (its own HOME)
home = M + "/home/.config/flmsgviewer"; os.makedirs(home, exist_ok=True)
json.dump({"directories": [ICS, RX], "html_save_directory": M + "/app/Saved_HTML", "theme": "Light"},
          open(home + "/settings.json", "w"), indent=2)
print("demo ready:", sum(len(f) for _, _, f in os.walk(D)), "messages")
