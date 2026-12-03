"""Reads a room file (PDF / TXT / MD) written in the room template
and turns it into Python objects. Also validates the template so a badly
written room fails loudly instead of breaking mid-game."""

import io
import re
from dataclasses import dataclass, field
from pathlib import Path

from pypdf import PdfReader

LABELS = [
    "ROOM NAME", "DIFFICULTY", "THEME", "INTRO", "QUICK ACTIONS", "PUZZLE ID", "TITLE", "DESCRIPTION", "SOLUTION",
    "REQUIRES", "REWARD", "SUCCESS", "HINT 1", "HINT 2", "HINT 3",
    "WRONG", "FINAL",
]
# \s+ instead of a plain space so "HINT  1" (extra spaces from PDFs) still works
_LABEL_RE = re.compile(
    r"^[ \t]*(" + "|".join(l.replace(" ", r"\s+") for l in LABELS) + r")[ \t]*:",
    re.IGNORECASE | re.MULTILINE,
)


class RoomFormatError(ValueError):
    pass


DIFFICULTIES = ("Easy", "Medium", "Hard")
DEFAULT_DIFFICULTY = "Medium"  # used by rooms that do not have a DIFFICULTY line (e.g. uploaded ones)


@dataclass
class Puzzle:
    id: str
    title: str = ""
    description: str = ""
    solutions: list = field(default_factory=list)
    requires: list = field(default_factory=list)
    reward: str = ""
    success: str = ""
    hints: list = field(default_factory=lambda: ["", "", ""])
    wrong: str = ""
    final: bool = False


@dataclass
class Room:
    name: str = ""
    difficulty: str = DEFAULT_DIFFICULTY  # Easy | Medium | Hard
    theme: str = ""                       # optional look + sound pack, e.g. "ship" (see ui/themes.py)
    intro: str = ""
    quick_actions: list = field(default_factory=list)  # buttons shown at the start of a game
    puzzles: list = field(default_factory=list)

    def get(self, puzzle_id):
        for p in self.puzzles:
            if p.id == puzzle_id:
                return p
        raise KeyError(puzzle_id)


def extract_text(source, filename=None):
    """source can be a file path or a file-like object (e.g. Streamlit's uploader)."""
    if hasattr(source, "read"):
        name = (filename or getattr(source, "name", "") or "").lower()
        data = source.read()
        if name.endswith(".pdf"):
            return _pdf_to_text(io.BytesIO(data))
        return data.decode("utf-8", errors="ignore")
    path = Path(source)
    if path.suffix.lower() == ".pdf":
        return _pdf_to_text(str(path))
    return path.read_text(encoding="utf-8")


def _pdf_to_text(file_or_path):
    reader = PdfReader(file_or_path)
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def parse_room(text):
    matches = list(_LABEL_RE.finditer(text))
    if not matches:
        raise RoomFormatError("No template labels found. Is this the right file?")

    # Ignore any instructions/notes written above the first ROOM NAME label
    for idx, m in enumerate(matches):
        if re.sub(r"\s+", " ", m.group(1)).upper() == "ROOM NAME":
            matches = matches[idx:]
            break

    room = Room()
    current = None
    for i, m in enumerate(matches):
        label = re.sub(r"\s+", " ", m.group(1)).upper()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        value = " ".join(text[m.end():end].split())

        if label == "ROOM NAME":
            room.name = value
        elif label == "DIFFICULTY":
            room.difficulty = value.strip().title() if value.strip() else DEFAULT_DIFFICULTY
        elif label == "THEME":
            room.theme = value.strip().lower()
        elif label == "INTRO":
            room.intro = value
        elif label == "QUICK ACTIONS":
            room.quick_actions = [a.strip() for a in value.split("|") if a.strip()][:4]
        elif label == "PUZZLE ID":
            current = Puzzle(id=value)
            room.puzzles.append(current)
        elif current is None:
            raise RoomFormatError(f"'{label}' appears before any PUZZLE ID.")
        elif label == "TITLE":
            current.title = value
        elif label == "DESCRIPTION":
            current.description = value
        elif label == "SOLUTION":
            current.solutions = [s.strip() for s in value.split("|") if s.strip()]
        elif label == "REQUIRES":
            current.requires = [] if value.lower() in ("", "none") else [
                r.strip() for r in value.split(",") if r.strip()
            ]
        elif label == "REWARD":
            current.reward = value
        elif label == "SUCCESS":
            current.success = value
        elif label in ("HINT 1", "HINT 2", "HINT 3"):
            current.hints[int(label[-1]) - 1] = value
        elif label == "WRONG":
            current.wrong = value
        elif label == "FINAL":
            current.final = value.lower() in ("yes", "true", "y")

    _validate(room)
    return room


def _validate(room):
    errors = []
    if not room.name:
        errors.append("Missing ROOM NAME.")
    if not room.intro:
        errors.append("Missing INTRO.")
    if room.difficulty not in DIFFICULTIES:
        errors.append(f"DIFFICULTY must be one of {', '.join(DIFFICULTIES)} (got '{room.difficulty}').")
    if len(room.puzzles) > 6:
        errors.append("A room can have at most 6 puzzles (the progress header only has six slots).")
    if not room.puzzles:
        errors.append("No puzzles found.")

    ids = [p.id for p in room.puzzles]
    if len(ids) != len(set(ids)):
        errors.append("Duplicate PUZZLE ID values.")

    for p in room.puzzles:
        if not p.description:
            errors.append(f"{p.id}: missing DESCRIPTION.")
        if not p.solutions:
            errors.append(f"{p.id}: missing SOLUTION.")
        if not p.success:
            errors.append(f"{p.id}: missing SUCCESS.")
        if not all(p.hints):
            errors.append(f"{p.id}: needs HINT 1, HINT 2 and HINT 3.")
        for r in p.requires:
            if r not in ids:
                errors.append(f"{p.id}: REQUIRES unknown puzzle '{r}'.")

    if room.puzzles:
        if not any(not p.requires for p in room.puzzles):
            errors.append("At least one puzzle must have REQUIRES: none.")
        if sum(p.final for p in room.puzzles) != 1:
            errors.append("Exactly one puzzle must have FINAL: yes.")

    if errors:
        raise RoomFormatError("Room file problems:\n- " + "\n- ".join(errors))


def load_room(source, filename=None):
    return parse_room(extract_text(source, filename))



def room_key(text):
    """Stable short id for a room's text (used to cache its search index)."""
    import hashlib
    return hashlib.sha1(text.encode("utf-8", errors="ignore")).hexdigest()[:16]


TEMPLATE_TEXT = """ESCAPE ROOM TEMPLATE (anything above the first label is ignored)
Rules: every puzzle starts with "PUZZLE ID:". Labels must be at the start of a line.
SOLUTION can list several accepted answers separated by "|".
REQUIRES lists puzzle IDs that must be solved first, or "none".
Add the line "FINAL: yes" inside the one puzzle that lets the player escape.
QUICK ACTIONS (optional) are up to 4 buttons shown at the start, separated by "|".
DIFFICULTY (optional) is Easy, Medium or Hard (default Medium). It sets the number of turns and hint cost.
You can write this in Word/Google Docs and export it as a PDF.

ROOM NAME: My Room Name

DIFFICULTY: Medium

INTRO: Describe how the player ends up locked in and what they can see.

QUICK ACTIONS: Look around | Examine the desk | Check the window

PUZZLE ID: p1
TITLE: First Puzzle
DESCRIPTION: What the player sees and can interact with for this puzzle.
SOLUTION: answer one | answer two
REQUIRES: none
REWARD: Some Item
SUCCESS: What happens when the player solves it.
HINT 1: A gentle nudge.
HINT 2: A stronger hint.
HINT 3: The full answer.
WRONG: What happens when the player tries a wrong answer.

PUZZLE ID: p2
TITLE: Final Puzzle
DESCRIPTION: The last lock between the player and freedom.
SOLUTION: the final answer
REQUIRES: p1
FINAL: yes
REWARD: Exit Key
SUCCESS: The door swings open!
HINT 1: A gentle nudge.
HINT 2: A stronger hint.
HINT 3: The full answer.
WRONG: The lock stays shut.
"""
