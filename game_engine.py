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

# Words that mean "I need help". Edit these lists if testers phrase things differently.
HINT_RE = re.compile(
    r"\b(hints?|clues?|stuck|help|nudge|tips?|confused|no idea|give up|what now|"
    r"i m lost|i am lost|dont know|don t know|i have no clue)\b")
# Words that mean "I'm trying an answer", used to react to wrong attempts.
ATTEMPT_RE = re.compile(
    r"\b(try|tried|trying|enter|entered|input|type|typed|code|answer|password|passcode|passphrase|"
    r"combination|combo|guess|solution|unlock|dial|spell|spells|say|said|maybe|perhaps|"
    r"is it|its|pin|number|digits?|punch|set it to|turn it to)\b")
# "Look around"-style messages that should always describe the scene.
LOOK_RE = re.compile(
    r"\b(look|looks|looking|around|surroundings|where am i|what do i see|what s here|"
    r"examine room|search room|explore|describe)\b")
# Verbs for handling an item the player is carrying.
ITEM_VERB_RE = re.compile(r"\b(use|using|examine|inspect|look at|check|read|study|hold|try|apply|insert)\b")


def normalize(text):
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


class GameEngine:
    def __init__(self, room, store, max_turns=25, hint_cost=0, min_similarity=None):
        self.room = room
        self.store = store
        self.max_turns = max_turns
        self.hint_cost = hint_cost  # turns a hint-button press costs (0 = free)
        self.min_similarity = (vector_store.default_cutoff(store)
                               if min_similarity is None else min_similarity)
        self.wrong_count = 0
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
            "wrong_attempts": self.wrong_count,
            "turns_used": self.max_turns - self.turns_left,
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
        spelled_runs = self._spelled_runs(norm)  # "m o o n" / "4 1 5", even inside a sentence
        for pid in available:
            p = self.room.get(pid)
            for sol in p.solutions:
                ns = normalize(sol)
                if f" {ns} " in f" {norm} " or ns.replace(" ", "") in spelled_runs:
                    return self._finish_turn(self._solve(p))

        # 2) Hint request
        if HINT_RE.search(norm):
            return self._finish_turn(self._hint(text, available))

        # 3) Handling an item the player is carrying -> explore (with the item's story)
        items = self._held_items(norm)
        if items and ITEM_VERB_RE.search(norm) and not re.search(r"\d{2,}", norm):
            return self._finish_turn(self._explore(text, norm, available, items))

        # 4) Wrong attempt at a code/answer
        if ATTEMPT_RE.search(norm) or re.search(r"\d{2,}", norm) or re.search(r"[\"“”']", text):
            return self._finish_turn(self._wrong(text, available))

        # 5) Normal exploration
        return self._finish_turn(self._explore(text, norm, available, items))

    @staticmethod
    def _spelled_runs(norm):
        """Joins runs of 2+ single characters: 'it s 4 1 5' -> {'415'}."""
        runs, cur = set(), []
        for t in norm.split() + [""]:
            if len(t) == 1:
                cur.append(t)
                continue
            # every contiguous slice, so a stray "s" from "it's" can't hide "4 1 5"
            for i in range(len(cur)):
                for j in range(i + 2, len(cur) + 1):
                    runs.add("".join(cur[i:j]))
            cur = []
        return runs

    def _held_items(self, norm):
        """Chunks describing carried items the message mentions (full name, or its last word)."""
        out = []
        for pid in self.solved:
            p = self.room.get(pid)
            if not p.reward:
                continue
            name = normalize(p.reward)
            last = name.split()[-1] if name else ""
            if f" {name} " in f" {norm} " or (len(last) >= 3 and f" {last} " in f" {norm} "
                                                and ITEM_VERB_RE.search(norm)):
                out.append({"label": f"ITEM THE PLAYER IS HOLDING: {p.reward}",
                            "text": f"{p.reward} was found when: "
                                    f"{get_chunk(self.store, pid, 'success')}"})
        return out

    def _explore(self, text, norm, available, item_chunks):
        """RAG retrieves only what is relevant AND unlocked. A similarity cutoff stops
        vague messages ('hello', 'ok') from always pulling the nearest puzzle."""
        hits = search_descriptions(self.store, text, available, n=2, min_score=self.min_similarity)
        if not hits and LOOK_RE.search(norm):  # "look around" always describes the scene
            hits = search_descriptions(self.store, text, available, n=2)
        if hits:
            self.focus = hits[0]["puzzle_id"]
        chunks = item_chunks + [{"label": "SCENE", "text": h["text"]} for h in hits]
        return self._result("explore", chunks)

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
        result = self._hint_for(pid)
        if self.hint_cost and pid is not None:  # Hard mode: hints burn candle
            self.turns_left -= self.hint_cost
            return self._finish_turn(result)
        return result

    def current_puzzle_id(self):
        available = self.available()
        return self.focus if self.focus in available else (available[0] if available else None)

    def _wrong(self, text, available):
        pid = self._target(text, available, prefer_focus=False)
        if pid is None:
            return self._result("explore", [])
        self.focus = pid
        self.wrong_count += 1
        chunk = get_chunk(self.store, pid, "wrong") or "Nothing happens."
        return self._result("wrong_attempt", [{"label": "RESULT", "text": chunk}])

    def _finish_turn(self, result):
        if self.status == "playing" and self.turns_left <= 0:
            self.status = "lost"
            return self._result("game_lost", [])
        result["state"] = self.snapshot()
        return result


    # ---------- save / resume ----------
    def export_state(self):
        return {"solved": list(self.solved), "hints_used": dict(self.hints_used),
                "turns_left": self.turns_left, "max_turns": self.max_turns,
                "focus": self.focus, "status": self.status, "wrong_count": self.wrong_count}

    def restore_state(self, st):
        ids = {p.id for p in self.room.puzzles}
        solved = [x for x in st.get("solved", []) if x in ids]
        self.solved = solved
        self.hints_used = {k: int(v) for k, v in st.get("hints_used", {}).items() if k in ids}
        self.turns_left = int(st.get("turns_left", self.turns_left))
        self.focus = st.get("focus") if st.get("focus") in ids else self.focus
        self.status = st.get("status", "playing") if st.get("status") in ("playing", "won", "lost") else "playing"
        self.wrong_count = int(st.get("wrong_count", 0))
