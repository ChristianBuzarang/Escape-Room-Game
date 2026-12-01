"""Game logic. Everything that must be reliable (answer checking, progress,
hints used, turns, win/lose) happens here in Python, NOT in the AI.
The AI only narrates what this engine tells it happened.

UI hookup: create one GameEngine per player session (store it in st.session_state)
and call engine.start() / engine.handle_message(text). Read engine.snapshot()
to draw the inventory, progress bar, hints used, etc.
"""

import re

import vector_store
from vector_store import get_chunk, search_descriptions

HINT_RE = re.compile(r"\b(hint|clue|stuck|help|nudge)\b")
ATTEMPT_RE = re.compile(r"\b(try|tried|enter|input|code|answer|password|combination|guess)\b")


def normalize(text):
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


class GameEngine:
    def __init__(self, room, store, max_turns=25):
        self.room = room
        self.store = store
        self.max_turns = max_turns
        self.turns_left = max_turns
        self.solved = []          # puzzle IDs, in order solved
        self.hints_used = {}      # puzzle_id -> 0..3
        self.focus = None         # puzzle the player is currently working on
        self.status = "playing"   # playing | won | lost

    # ---------- state helpers ----------
    def available(self):
        """Puzzles that are unlocked but not yet solved."""
        return [
            p.id for p in self.room.puzzles
            if p.id not in self.solved and all(r in self.solved for r in p.requires)
        ]

    def inventory(self):
        return [self.room.get(pid).reward for pid in self.solved if self.room.get(pid).reward]

    def snapshot(self):
        """Safe-to-display state (contains no solutions)."""
        return {
            "room": self.room.name,
            "status": self.status,
            "turns_left": self.turns_left,
            "max_turns": self.max_turns,
            "inventory": self.inventory(),
            "solved": len(self.solved),
            "total_puzzles": len(self.room.puzzles),
            "hints_used": sum(self.hints_used.values()),
        }

    def _result(self, event, chunks):
        return {"event": event, "chunks": chunks, "state": self.snapshot()}

    def _target(self, text, available, prefer_focus):
        if prefer_focus and self.focus in available:
            return self.focus
        hits = search_descriptions(self.store, text, available, n=1)
        if hits:
            return hits[0]["puzzle_id"]
        if self.focus in available:
            return self.focus
        return available[0] if available else None

    # ---------- public API ----------
    def start(self):
        chunks = [{"label": "ROOM INTRO", "text": self.room.intro}]
        for pid in self.available():
            chunks.append({"label": "SCENE", "text": get_chunk(self.store, pid, "description")})
        self.focus = self.available()[0] if self.available() else None
        return self._result("start", chunks)

    def handle_message(self, text):
        if self.status != "playing":
            return self._result("game_over", [])

        self.turns_left -= 1
        norm = normalize(text)
        available = self.available()

        # 1) Is the player entering a correct solution? (checked in code, not by the AI)
        for pid in available:
            p = self.room.get(pid)
            if any(f" {normalize(s)} " in f" {norm} " for s in p.solutions):
                return self._finish_turn(self._solve(p))

        # 2) Hint request
        if HINT_RE.search(norm):
            return self._finish_turn(self._hint(text, available))

        # 3) Wrong attempt at a code/answer
        if ATTEMPT_RE.search(norm):
            return self._finish_turn(self._wrong(text, available))

        # 4) Normal exploration: RAG retrieves only what is relevant AND unlocked
        hits = search_descriptions(self.store, text, available, n=2)
        if hits:
            self.focus = hits[0]["puzzle_id"]
        chunks = [{"label": "SCENE", "text": h["text"]} for h in hits]
        return self._finish_turn(self._result("explore", chunks))

    # ---------- event handlers ----------
    def _solve(self, puzzle):
        self.solved.append(puzzle.id)
        chunks = [{"label": "SUCCESS", "text": get_chunk(self.store, puzzle.id, "success")}]
        if puzzle.reward:
            chunks.append({"label": "PLAYER GAINED", "text": puzzle.reward})

        if puzzle.final:
            self.status = "won"
            return self._result("game_won", chunks)

        for pid in self.available():
            if puzzle.id in self.room.get(pid).requires:  # newly unlocked
                chunks.append({"label": "NEWLY UNLOCKED SCENE",
                               "text": get_chunk(self.store, pid, "description")})
                self.focus = pid
        return self._result("puzzle_solved", chunks)

    def _hint(self, text, available):
        return self._hint_for(self._target(text, available, prefer_focus=True))

    def _hint_for(self, pid):
        if pid is None:
            return self._result("explore", [])
        level = min(self.hints_used.get(pid, 0) + 1, 3)
        self.hints_used[pid] = level
        self.focus = pid
        chunk = get_chunk(self.store, pid, "hint", level)
        result = self._result("hint", [{"label": f"HINT LEVEL {level} OF 3", "text": chunk}])
        result["hint_level"] = level
        return result

    def request_hint(self):
        """For a UI hint button: free (costs no turn), about the puzzle the player is on."""
        if self.status != "playing":
            return self._result("game_over", [])
        available = self.available()
        pid = self.focus if self.focus in available else (available[0] if available else None)
        return self._hint_for(pid)

    def current_puzzle_id(self):
        available = self.available()
        return self.focus if self.focus in available else (available[0] if available else None)

    def _wrong(self, text, available):
        pid = self._target(text, available, prefer_focus=False)
        if pid is None:
            return self._result("explore", [])
        self.focus = pid
        chunk = get_chunk(self.store, pid, "wrong") or "Nothing happens."
        return self._result("wrong_attempt", [{"label": "RESULT", "text": chunk}])

    def _finish_turn(self, result):
        if self.status == "playing" and self.turns_left <= 0:
            self.status = "lost"
            return self._result("game_lost", [])
        result["state"] = self.snapshot()
        return result
