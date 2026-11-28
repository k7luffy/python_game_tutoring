"""Autosave: the student's code, one file for each mission and level.

Every mission keeps its own editor file, so a route written on level 2 never
appears on level 3.  The files are written to a small JSON document after
each edit, so a closed lid, a crash or the end of the lesson never loses a
student's work.

By default the file lives in ``saves/code.json`` beside the game.  Set the
``PYTHON_MAZE_SAVE`` environment variable to keep it somewhere else: the
tests point it at a temporary folder, and a school that shares one game
folder between classes can give each class a folder of its own.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

SAVE_ENV = "PYTHON_MAZE_SAVE"
SAVE_VERSION = 1

CREATE = "mission_1_create"
BOSS = "mission_3_boss"


def maze_key(level_number: int) -> str:
    """The key for one maze level, numbered from 1."""
    return f"maze_level_{level_number}"


def file_keys(level_count: int) -> list[str]:
    """Every editor file, in lesson order."""
    return [CREATE, *(maze_key(number) for number in range(1, level_count + 1)), BOSS]


def file_label(key: str) -> str:
    """The name shown above the editor, for example ``maze_level_2.py``."""
    return f"{key}.py"


def _writable(folder: Path) -> bool:
    """True when a file can really be created in ``folder``."""
    try:
        folder.mkdir(parents=True, exist_ok=True)
        probe = folder / ".write-test"
        probe.write_text("", encoding="utf-8")
        probe.unlink()
    except OSError:
        return False
    return True


def default_directory() -> Path:
    """``saves/`` beside the game, or the user's own folder if that is read-only.

    A game copied into Program Files (or inside a read-only network share)
    still saves: the code then goes to the student's home folder instead.
    """
    root = Path(__file__).resolve().parents[2]
    beside_game = root / "saves"
    if _writable(beside_game):
        return beside_game
    return Path.home() / ".python_maze_adventure" / "saves"


class SaveStore:
    """Reads and writes the autosave file and never raises on disk trouble."""

    def __init__(self, directory: Path | str | None = None) -> None:
        if directory is None:
            directory = os.environ.get(SAVE_ENV) or default_directory()
        self.directory = Path(directory)
        self.path = self.directory / "code.json"
        self.error = ""

    def load(self) -> dict[str, str]:
        """Every saved file, or an empty dict when there is nothing to load."""
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        if not isinstance(data, dict) or data.get("version") != SAVE_VERSION:
            return {}
        files = data.get("files")
        if not isinstance(files, dict):
            return {}
        return {
            key: text
            for key, text in files.items()
            if isinstance(key, str) and isinstance(text, str)
        }

    def save(self, files: dict[str, str]) -> bool:
        """Write every file atomically; True when the disk accepted it."""
        payload = {
            "version": SAVE_VERSION,
            "saved_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "files": {key: text for key, text in files.items() if isinstance(text, str)},
        }
        try:
            self.directory.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_name(self.path.name + ".tmp")
            temporary.write_text(
                json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            os.replace(temporary, self.path)
        except OSError as exc:  # a read-only folder must never stop the lesson
            self.error = str(exc)
            return False
        self.error = ""
        return True
