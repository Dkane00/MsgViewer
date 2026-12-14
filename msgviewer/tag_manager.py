import os
import json
import re
from pathlib import Path

class TagManager:
    def __init__(self, notes_dir):
        self.notes_dir = notes_dir
        self.tags_file = os.path.join(notes_dir, "tags.json")
        self._ensure_tags_file()

    def _ensure_tags_file(self):
        """Create tags.json if it doesn't exist, ensuring parent directory exists."""
        os.makedirs(os.path.dirname(self.tags_file), exist_ok=True)
        if not os.path.exists(self.tags_file):
            with open(self.tags_file, "w") as f:
                json.dump([], f)

    def get_tags(self):
        """Return list of all tags, handling malformed files."""
        try:
            with open(self.tags_file, "r") as f:
                tags = json.load(f)
            if not isinstance(tags, list):
                print(f"Warning: tags.json malformed, resetting to empty list")
                tags = []
                with open(self.tags_file, "w") as f:
                    json.dump(tags, f)
            return tags
        except (json.JSONDecodeError, IOError) as e:
            print(f"Error reading tags.json: {e}, resetting to empty list")
            with open(self.tags_file, "w") as f:
                json.dump([], f)
            return []

    def create_tag(self, tag_name):
        """Add a new tag if it doesn't exist."""
        if not tag_name or tag_name.strip() == "":
            return False
        tags = self.get_tags()
        if tag_name in tags:
            return False
        tags.append(tag_name)
        with open(self.tags_file, "w") as f:
            json.dump(tags, f)
        return True

    def edit_tag(self, old_tag, new_tag):
        """Rename a tag and update all note files."""
        if not new_tag or new_tag.strip() == "" or old_tag == new_tag:
            return False
        tags = self.get_tags()
        if old_tag not in tags or new_tag in tags:
            return False
        # Update tags.json
        tags[tags.index(old_tag)] = new_tag
        with open(self.tags_file, "w") as f:
            json.dump(tags, f)
        # Update note files
        for note_file in Path(self.notes_dir).glob("*_note.txt"):
            with open(note_file, "r", encoding="utf-8") as f:
                content = f.read()
            # Find and replace tag in [Tags: ...]
            tag_section = re.search(r"\[Tags:.*?\]", content)
            if tag_section:
                tags_str = tag_section.group(0)
                tags_list = [t.strip() for t in tags_str[6:-1].split(",") if t.strip()]
                if old_tag in tags_list:
                    tags_list = [new_tag if t == old_tag else t for t in tags_list]
                    new_tags_str = f"[Tags: {', '.join(tags_list)}]"
                    content = content.replace(tags_str, new_tags_str)
                    with open(note_file, "w", encoding="utf-8") as f:
                        f.write(content)
        return True

    def delete_tag(self, tag_name):
        """Remove a tag and update all note files."""
        tags = self.get_tags()
        if tag_name not in tags:
            return False
        tags.remove(tag_name)
        with open(self.tags_file, "w") as f:
            json.dump(tags, f)
        # Update note files
        for note_file in Path(self.notes_dir).glob("*_note.txt"):
            with open(note_file, "r", encoding="utf-8") as f:
                content = f.read()
            tag_section = re.search(r"\[Tags:.*?\]", content)
            if tag_section:
                tags_str = tag_section.group(0)
                tags_list = [t.strip() for t in tags_str[6:-1].split(",") if t.strip()]
                if tag_name in tags_list:
                    tags_list = [t for t in tags_list if t != tag_name]
                    if tags_list:
                        new_tags_str = f"[Tags: {', '.join(tags_list)}]"
                        content = content.replace(tags_str, new_tags_str)
                    else:
                        content = content.replace(tags_str, "")
                    with open(note_file, "w", encoding="utf-8") as f:
                        f.write(content)
        return True

    def get_files_with_tag(self, tag_name):
        """Return list of files with notes containing the tag."""
        files = []
        for note_file in Path(self.notes_dir).glob("*_note.txt"):
            with open(note_file, "r", encoding="utf-8") as f:
                content = f.read()
            tag_section = re.search(r"\[Tags:.*?\]", content)
            if tag_section:
                tags_list = [t.strip() for t in tag_section.group(0)[6:-1].split(",") if t.strip()]
                if tag_name in tags_list:
                    files.append(note_file.stem[:-5])  # Remove '_note'
        return files

    def update_note_tags(self, filename, tags):
        """Update tags for a note file."""
        note_file = Path(self.notes_dir) / f"{filename}_note.txt"
        if note_file.exists():
            with open(note_file, "r", encoding="utf-8") as f:
                content = f.read()
            # Remove existing tag section
            content = re.sub(r"\[Tags:.*?\]", "", content).rstrip()
            # Add new tag section if tags exist
            if tags:
                content += f"\n[Tags: {', '.join(tags)}]"
            with open(note_file, "w", encoding="utf-8") as f:
                f.write(content)
        else:
            # Create new note file with tags
            if tags:
                with open(note_file, "w", encoding="utf-8") as f:
                    f.write(f"[Tags: {', '.join(tags)}]")

    def save_tags(self, new_tags):
        """Save new tags to tags.json, merging with existing tags and removing duplicates."""
        if not new_tags:
            return
        tags = self.get_tags()
        updated_tags = sorted(set(tags + new_tags))
        try:
            with open(self.tags_file, "w", encoding="utf-8") as f:
                json.dump(updated_tags, f, indent=2)
        except Exception as e:
            print(f"Error saving tags: {e}")
            raise