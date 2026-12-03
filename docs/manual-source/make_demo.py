"""Made-up sample messages for the manual's screenshots (no real traffic)."""
import os, sys, datetime, json
M = sys.argv[1]; D = M + "/demo"
ICS = D + "/ICS/messages"; RX = D + "/FLAMP/rx"
for p in (ICS, RX + "/2026_11_28", RX + "/2026_12_01"):
    os.makedirs(p, exist_ok=True)

def custom(form, fields, stamp_call, signed=False):
    body = "\n".join(f"{k},{v}" for k, v in fields)
    text = (f"<flmsg>4.0.24.02\n:hdr_fm:21 \n{stamp_call} 20260112120000\n:hdr_ed:21 \n{stamp_call} 20260112115500\n"
            f"<customform>\n:mg:{len(body) + 40} CUSTOM_FORM,{form}\n{body}\n")
    if signed:
        text = ("-----BEGIN PGP SIGNED MESSAGE-----\nHash: SHA512\n\n" + text +
                "-----BEGIN PGP SIGNATURE-----\n\nEXAMPLEONLYnotarealsignatureEXAMPLEONLYnotarealsignature\n=XMPL\n-----END PGP SIGNATURE-----\n")
    return text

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
    "N0CALL", signed=True), (2026, 12, 1, 17, 22))
write(RX + "/2026_11_28/EXAMPLE-NATL-RR-261124-1700Z-BRIEF-sig.k2s", custom(B, [
    ("L01", "All Stations"), ("L02", "EXAMPLE Net Control"), ("L03", "R"), ("L04", "BRIEF-261124-1700Z"),
    ("L05", "EXAMPLE Weekly Brief 24 November 2026"), ("L06", "EXAMPLE TRAFFIC.\\nNothing significant to report.\\n//EOM//")],
    "N0CALL", signed=True), (2026, 11, 28, 9, 5))
write(ICS + "/N1CALL-261130-1900Z-NETCHECK.k2s", custom(B, [
    ("L01", "QST"), ("L02", "N1CALL"), ("L03", "R"), ("L04", "261130-1900Z"), ("L05", "Sunday net check-in reminder"),
    ("L06", "EXAMPLE: Sunday net at 2000 local on the usual frequency.\\nAll stations welcome; check in with callsign and location.")],
    "N1CALL"), (2026, 11, 30, 19, 12))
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
write(ICS + "/N8CALL-261125-EXERCISE.b2s",
      ":hdr_fm:21 N8CALL 20261125150000 :hdr_ed:21 N8CALL 20261125145500 :prec: R :sub: EXAMPLE exercise sign-up :mg: EXAMPLE: sign up for the December exercise by replying to this message.\nInclude your callsign and the bands you can cover.",
      (2026, 11, 25, 15, 10))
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

# Settings for the manual's copy of the viewer (its own HOME)
home = M + "/home/.config/flmsgviewer"; os.makedirs(home, exist_ok=True)
json.dump({"directories": [ICS, RX], "html_save_directory": M + "/app/Saved_HTML", "theme": "Light"},
          open(home + "/settings.json", "w"), indent=2)
print("demo ready:", sum(len(f) for _, _, f in os.walk(D)), "messages")
