import json
from pathlib import Path


class SeenMessages:
    """Remembers which messages have been opened, so new ones can be marked until clicked.

    Stored as a list of file paths in seen_messages.json next to settings.json. The very
    first time (no file yet), every message already in the folders counts as seen, so only
    messages that arrive after that are marked new.
    """

    def __init__(self, path):
        self.path = Path(path)
        self.paths = None  # None = no file yet (first run): nothing is "new" until seeded
        try:
            with open(self.path, 'r', encoding='utf-8') as f:
                saved = json.load(f)
            # Forget messages that have since been deleted or moved
            self.paths = {p for p in saved if Path(p).exists()}
        except FileNotFoundError:
            pass
        except (OSError, ValueError) as e:
            print(f"Could not read {self.path}: {e}; starting fresh")

    @property
    def needs_seeding(self):
        return self.paths is None

    def is_new(self, path):
        return self.paths is not None and path not in self.paths

    def mark_seen(self, path):
        if self.is_new(path):
            self.paths.add(path)
            self.save()

    def mark_all_seen(self, paths):
        self.paths = set(self.paths or set()) | set(paths)
        self.save()

    def save(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.path, 'w', encoding='utf-8') as f:
                json.dump(sorted(self.paths or []), f, indent=1)
        except OSError as e:
            print(f"Could not save {self.path}: {e}")
