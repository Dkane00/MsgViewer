# pgp_utils.py
# Built-in PGP signature checking and signing for MsgViewer (formerly FLMsgViewer), using GnuPG (gpg)
# directly so Kleopatra is no longer required.
#
# Original idea and first version by KD9DSS (FLMsgViewer 3.9.2), written at the
# request of a user who signs messages with tools other than Kleopatra.
# Reworked by W6MZT: reads gpg's machine-readable status output (works in any
# language), follows the app theme, runs on Python 3.8+, and finds GnuPG in its
# usual places on Windows and macOS.

import os
import shutil
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTextEdit, QPushButton, QApplication,
    QLabel, QGroupBox
)
from PyQt5.QtCore import Qt

from app_theme import AppTheme


# Where GnuPG is usually installed when it isn't on the PATH (programs started
# from a menu on Windows and macOS often don't see the PATH a terminal has).
_GPG_PLACES = [
    r"C:\Program Files (x86)\GnuPG\bin\gpg.exe",      # Gpg4win (comes with Kleopatra)
    r"C:\Program Files\GnuPG\bin\gpg.exe",
    "/usr/local/bin/gpg",                             # GPG Suite / Homebrew (Intel Mac)
    "/opt/homebrew/bin/gpg",                          # Homebrew (Apple silicon Mac)
    "/usr/local/MacGPG2/bin/gpg2",                    # GPG Suite
]

# OpenPGP algorithm numbers -> names (shown in the signature details)
_KEY_ALGOS = {'1': 'RSA', '2': 'RSA', '3': 'RSA', '16': 'ElGamal', '17': 'DSA',
              '18': 'ECDH', '19': 'ECDSA', '22': 'EdDSA (Ed25519)'}
_HASH_ALGOS = {'1': 'MD5', '2': 'SHA-1', '3': 'RIPEMD-160', '8': 'SHA-256',
               '9': 'SHA-384', '10': 'SHA-512', '11': 'SHA-224'}


class SignatureResult:
    """What gpg found when it checked a file.

    status is one of:
      'valid'    good signature, message unchanged
      'bad'      signature does not match: the message was changed after signing
      'no_key'   signed, but the sender's public key isn't in your keyring
      'unsigned' no signature in the file
      'error'    gpg missing or failed
    """

    def __init__(self, status, summary, signer='', fingerprint='', signed_at='',
                 algorithm='', trusted=None, notes=None, output=''):
        self.status = status
        self.summary = summary
        self.signer = signer
        self.fingerprint = fingerprint
        self.signed_at = signed_at
        self.algorithm = algorithm
        self.trusted = trusted          # True / False, or None if not known
        self.notes = notes or []        # extra warnings (expired key, revoked key...)
        self.output = output            # gpg's own text, for the details box


class PGPUtils:
    @staticmethod
    def find_gpg():
        """Full path of gpg, or None if GnuPG isn't installed."""
        for name in ('gpg', 'gpg2'):
            path = shutil.which(name)
            if path:
                return path
        for path in _GPG_PLACES:
            if os.path.isfile(path):
                return path
        return None

    @staticmethod
    def _run(args, timeout):
        """Run gpg and return (exit code, stdout, stderr). Messages in English, no
        console window flashing up on Windows."""
        env = dict(os.environ, LC_ALL='C', LANGUAGE='C')
        extra = {}
        if os.name == 'nt':
            extra['creationflags'] = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
        result = subprocess.run(args, capture_output=True, text=True, encoding='utf-8',
                                errors='replace', timeout=timeout, env=env, **extra)
        return result.returncode, result.stdout, result.stderr

    @staticmethod
    def file_has_pgp_signature(file_path):
        """True if the file contains a PGP signature block."""
        try:
            return "-----BEGIN PGP SIGNATURE-----" in Path(file_path).read_text(
                encoding='utf-8', errors='ignore')
        except OSError:
            return False

    @staticmethod
    def verify_signature(file_path):
        """Check a clear-signed file. Returns a SignatureResult. For a Winlink message
        (.b2f) the signature is in the message text, so only the text is checked."""
        file_path = Path(file_path)
        if not PGPUtils.file_has_pgp_signature(file_path):
            return SignatureResult('unsigned', "Not signed")
        if file_path.suffix.lower() == '.b2f':
            import winlink
            with tempfile.TemporaryDirectory() as tmp:
                body = Path(tmp) / 'message.txt'
                body.write_text(winlink.read_file(file_path).body, encoding='utf-8')
                return PGPUtils._verify_plain(body)
        return PGPUtils._verify_plain(file_path)

    @staticmethod
    def _verify_plain(file_path):
        gpg = PGPUtils.find_gpg()
        if not gpg:
            return SignatureResult('error', "GnuPG (gpg) not found: can't check the signature")
        try:
            # --status-fd 1 puts gpg's machine-readable lines on stdout; the
            # human-readable text goes to stderr.
            _, status_text, human_text = PGPUtils._run(
                [gpg, '--batch', '--status-fd', '1', '--verify', str(file_path)], timeout=20)
        except subprocess.TimeoutExpired:
            return SignatureResult('error', "Signature check took too long (gpg did not answer)")
        except OSError as e:
            return SignatureResult('error', f"Couldn't run gpg: {e}")

        status = {}
        for line in status_text.splitlines():
            if line.startswith('[GNUPG:] '):
                parts = line[9:].split(' ')
                status.setdefault(parts[0], parts[1:])

        def signer_from(key):
            return ' '.join(status[key][1:]) if key in status else ''

        notes = []
        if 'EXPKEYSIG' in status:
            notes.append("The signing key has expired.")
        if 'REVKEYSIG' in status:
            notes.append("The signing key has been REVOKED by its owner.")
        if 'EXPSIG' in status:
            notes.append("The signature itself has expired.")

        fingerprint = signed_at = algorithm = ''
        if 'VALIDSIG' in status:
            v = status['VALIDSIG']
            fingerprint = v[0]
            try:
                signed_at = datetime.fromtimestamp(int(v[2])).strftime('%Y-%m-%d %H:%M:%S')
            except (ValueError, IndexError):
                signed_at = v[1] if len(v) > 1 else ''
            if len(v) > 7:
                algorithm = f"{_KEY_ALGOS.get(v[6], 'algorithm ' + v[6])} + {_HASH_ALGOS.get(v[7], 'hash ' + v[7])}"

        trusted = None
        if any(k in status for k in ('TRUST_FULLY', 'TRUST_ULTIMATE')):
            trusted = True
        elif any(k in status for k in ('TRUST_UNDEFINED', 'TRUST_NEVER', 'TRUST_MARGINAL')):
            trusted = False

        if 'BADSIG' in status:
            return SignatureResult('bad', "BAD SIGNATURE: the message was changed after it was signed",
                                   signer=signer_from('BADSIG'), notes=notes, output=human_text)
        good_key = next((k for k in ('GOODSIG', 'EXPKEYSIG', 'REVKEYSIG', 'EXPSIG') if k in status), None)
        if good_key and 'VALIDSIG' in status:
            signer = signer_from(good_key)
            summary = f"Valid signature from {signer}" if signer else "Valid signature"
            return SignatureResult('valid', summary, signer=signer, fingerprint=fingerprint,
                                   signed_at=signed_at, algorithm=algorithm, trusted=trusted,
                                   notes=notes, output=human_text)
        if 'NO_PUBKEY' in status or 'ERRSIG' in status:
            key_id = (status.get('NO_PUBKEY') or status.get('ERRSIG') or [''])[0]
            return SignatureResult('no_key', "Signed, but you don't have the sender's public key",
                                   fingerprint=key_id, output=human_text)
        if 'NODATA' in status:
            return SignatureResult('unsigned', "Not signed (no readable signature)", output=human_text)
        return SignatureResult('error', "Couldn't check the signature", output=human_text)

    @staticmethod
    def get_private_keys():
        """Your keys that can sign: a list of (fingerprint, "Name <email>").
        Expired, revoked and disabled keys are left out. Empty if none."""
        gpg = PGPUtils.find_gpg()
        if not gpg:
            return []
        try:
            _, out, _ = PGPUtils._run([gpg, '--batch', '--list-secret-keys', '--with-colons'], timeout=20)
        except (subprocess.TimeoutExpired, OSError):
            return []
        keys = []
        current = None      # [fingerprint, user, usable]
        want_fpr = False
        for line in out.splitlines():
            f = line.split(':')
            if f[0] == 'sec':
                if current and current[0] and current[2]:
                    keys.append((current[0], current[1] or f"Key {current[0][-16:]}"))
                validity = f[1] if len(f) > 1 else ''
                caps = f[11] if len(f) > 11 else 'S'
                usable = validity not in ('e', 'r', 'd', 'i') and 'S' in caps.upper()
                current = ['', '', usable]
                want_fpr = True
            elif f[0] == 'fpr' and current is not None and want_fpr:
                current[0] = f[9] if len(f) > 9 else ''
                want_fpr = False
            elif f[0] == 'ssb':
                want_fpr = False
            elif f[0] == 'uid' and current is not None and not current[1] and len(f) > 9:
                current[1] = f[9]
        if current and current[0] and current[2]:
            keys.append((current[0], current[1] or f"Key {current[0][-16:]}"))
        return keys

    @staticmethod
    def sign_file(input_path, output_path, key_id=None):
        """Clear-sign input_path into output_path (the original is not changed).
        Returns (success, message). gpg asks for the key's passphrase itself
        if it has one."""
        gpg = PGPUtils.find_gpg()
        if not gpg:
            return False, "GnuPG (gpg) not found"
        input_path, output_path = Path(input_path), Path(output_path)
        if input_path.resolve() == output_path.resolve():
            return False, "Save the signed copy under a different name than the original"
        if input_path.suffix.lower() == '.b2f':
            return PGPUtils._sign_winlink(input_path, output_path, key_id)
        cmd = [gpg, '--batch', '--yes', '--clearsign']
        if key_id:
            cmd += ['--local-user', key_id]
        cmd += ['--output', str(output_path), str(input_path)]
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            code, _, err = PGPUtils._run(cmd, timeout=120)  # time to type a passphrase
        except subprocess.TimeoutExpired:
            return False, "Signing took too long (was a passphrase prompt left open?)"
        except OSError as e:
            return False, f"Couldn't sign: {e}"
        if code == 0:
            return True, f"Signed copy saved: {output_path.name}"
        low = err.lower()
        if 'no secret key' in low or 'no default secret key' in low:
            return False, "That key can't be used to sign (no secret key)"
        if 'bad passphrase' in low or 'cancel' in low:
            return False, "Signing cancelled or wrong passphrase"
        if 'permission denied' in low:
            return False, f"Not allowed to write {output_path}"
        if 'unsafe permissions' in low:
            return False, "GnuPG says its folder has unsafe permissions (Linux/Mac: chmod 700 ~/.gnupg)"
        last = err.strip().splitlines()[-1] if err.strip() else "unknown error"
        return False, f"Signing failed: {last}"


    @staticmethod
    def _sign_winlink(input_path, output_path, key_id):
        """Sign a Winlink message's text and save the whole message, still a Winlink
        (.b2f) message with its attachments, as output_path."""
        import winlink
        data = input_path.read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            plain, signed = Path(tmp) / 'message.txt', Path(tmp) / 'message.asc'
            plain.write_text(winlink.read_message(data).body, encoding='utf-8')
            ok, message = PGPUtils.sign_file(plain, signed, key_id)
            if not ok:
                return ok, message
            body = signed.read_text(encoding='utf-8')
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_bytes(winlink.with_new_body(data, body))
        except (OSError, ValueError) as e:
            return False, f"Couldn't save the signed copy: {e}"
        return True, f"Signed copy saved: {output_path.name}"


class SignatureViewer(QDialog):
    """Shows whether the selected message's signature is valid, and who signed it."""

    def __init__(self, file_path, parent=None, result=None, open_in_kleopatra=None):
        super().__init__(parent)
        self.setWindowTitle("Message Signature")
        self.setMinimumSize(560, 460)
        c = AppTheme.COLORS
        result = result or PGPUtils.verify_signature(file_path)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        banners = {
            'valid': ("VALID: message is authentic and unchanged", c['saved']),
            'bad': ("TAMPERED: do not trust this message", c['error']),
            'no_key': ("UNVERIFIED: sender's public key not found", c['unsaved']),
            'unsigned': ("NOT SIGNED", c['muted']),
            'error': ("COULDN'T CHECK", c['error']),
        }
        text, color = banners.get(result.status, banners['error'])
        banner = QLabel(text)
        banner.setAlignment(Qt.AlignCenter)
        banner.setWordWrap(True)
        banner.setStyleSheet(f"""
            font-size: 15pt; font-weight: bold; padding: 12px; border-radius: 6px;
            color: {color}; border: 3px solid {color};
            background-color: {AppTheme.mix(c['content_bg'], color, 0.12)};
        """)
        layout.addWidget(banner)

        lines = [f"File: {Path(file_path).name}", "", f"Result: {result.summary}"]
        if result.signer:
            lines.append(f"Signed by: {result.signer}")
        if result.signed_at:
            lines.append(f"Signed at: {result.signed_at}")
        if result.fingerprint:
            label = "Key fingerprint" if len(result.fingerprint) > 16 else "Key ID"
            lines.append(f"{label}: {result.fingerprint}")
        if result.algorithm:
            lines.append(f"Algorithm: {result.algorithm}")
        if result.status == 'valid' and result.trusted is False:
            lines.append("")
            lines.append("Note: the signature is good, but you haven't marked this key as "
                         "trusted (certified) in your keyring. Make sure it really belongs "
                         "to the sender.")
        if result.status == 'no_key':
            lines.append("")
            lines.append("Import the sender's public key (for example with Kleopatra or "
                         "'gpg --import'), then check again.")
        for note in result.notes:
            lines.append(f"Warning: {note}")
        if result.output.strip():
            lines += ["", "GnuPG said:", result.output.strip()]

        box = QGroupBox("Details")
        box_layout = QVBoxLayout(box)
        details = QTextEdit()
        details.setReadOnly(True)
        details.setPlainText("\n".join(lines))
        details.setStyleSheet(f"""
            font-family: monospace; font-size: 10pt;
            background-color: {c['content_bg']}; color: {c['fg']};
            border: 1px solid {c['border']};
        """)
        box_layout.addWidget(details)
        layout.addWidget(box, 1)

        def button(text):
            if parent is not None and hasattr(parent, 'create_styled_button'):
                return parent.create_styled_button(text, c['primary'])
            return QPushButton(text)

        buttons = QHBoxLayout()
        if open_in_kleopatra:
            kleo = button("Open in Kleopatra")
            kleo.setToolTip("Check this message in Kleopatra as well")
            kleo.clicked.connect(open_in_kleopatra)
            buttons.addWidget(kleo)
        buttons.addStretch()
        copy_btn = button("Copy")
        copy_btn.setToolTip("Copy the result and details")
        copy_btn.clicked.connect(lambda: QApplication.clipboard().setText(
            text + "\n\n" + details.toPlainText()))
        close_btn = button("Close")
        close_btn.setDefault(True)
        close_btn.clicked.connect(self.accept)
        buttons.addWidget(copy_btn)
        buttons.addWidget(close_btn)
        layout.addLayout(buttons)
