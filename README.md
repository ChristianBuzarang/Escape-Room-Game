# Escape Room Game

An AI-narrated, text-based escape room built with Python, Streamlit, a small RAG search index, and any OpenAI-compatible chat API.

You pick a room, type what you want to do ("examine the bookshelf", "try 4172"), and a Game Master narrates the result. **The Game Master never decides what happens.** A plain Python engine checks answers, tracks progress and enforces the turn limit; the AI only turns the engine's result into atmospheric text.

## Features

- **Six rooms** across three difficulty levels, chosen from a lobby with a star rating for every room you escape.
- **Deterministic game engine** (`game_engine.py`): answer checking, puzzle prerequisites, inventory, 3-level hints, turn limit and win/lose are all enforced in Python, never by the AI.
- **Spoiler-safe RAG** (`vector_store.py`): room text is split into tagged chunks (description, hints, wrong-answer reaction, success text). Each turn only the chunks for puzzles the player has **unlocked** can be retrieved. Solutions are never stored in the index and never sent to the AI.
- **Automatic fallback search**: uses ChromaDB embeddings when they work, and a built-in keyword (TF-IDF) retriever when ChromaDB can't start, so the game always runs.
- **AI Game Master** (`llm.py`): persona, rules, safety rules and output format live in `SYSTEM_PROMPT`. If the AI is unreachable the game keeps working and shows the plain room text.
- **Streamlit UI**: themed look per room, dark mode, music and sound effects (speaker button, top right), typewriter narration, inventory, clue notebook, hint button, victory and "lights out" screens.
- **Custom rooms**: write a room in a simple labelled template as `.txt`, `.md` or `.pdf` and drop it in `rooms/`.
- **Tools**: `check_setup.py` (pre-demo health check) and `cli.py` (play in the terminal).

## The rooms

| Room | Difficulty | Puzzles |
|---|---|---|
| The Professor's Study | Easy | 3 |
| The Grandmother's Attic | Easy | 3 |
| The Alchemist's Laboratory | Medium | 4 |
| The Captain's Cabin | Medium | 3 |
| The Clockmaker's Workshop | Hard | 5 |
| The Pharaoh's Tomb | Hard | 5 |

| Difficulty | Turns | Hint button |
|---|---|---|
| Easy | 25 | free |
| Medium | 20 | free |
| Hard | 16 | costs 1 extra turn |

Every message you send uses one turn. The three hints per puzzle get more direct each time; hint 3 gives the answer.

## Project structure

```text
Escape-Room-Game/
├── app.py               # Streamlit app: lobby, game screen, end screens
├── engine_adapter.py    # Connects the UI to the backend (rooms, difficulty, new_game, take_action, get_hint)
├── game_engine.py       # Rules: answer checking, progress, hints, turns, win/lose
├── vector_store.py      # RAG layer: ChromaDB with a TF-IDF fallback
├── llm.py               # AI Game Master: system prompt + API call + input sanitising
├── room_loader.py       # Reads and validates .txt / .md / .pdf room files
├── cli.py               # Play in the terminal
├── check_setup.py       # Checks Python, packages, .env, rooms, search index and AI connection
├── requirements.txt     # Pinned dependencies
├── .env.example         # Template for your settings
├── .streamlit/config.toml
├── rooms/               # One file per room
├── ui/                  # Styling, themes, scenes, lobby, effects (escape_fx.js), components, icons
├── assets/              # favicon.png, study_bg.jpg
└── static/              # escape_bgm.mp3
```

## Setup

### 1. Python
Use Python 3.10 or newer (3.12 is what we developed on).

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
```

- Windows (PowerShell): `.venv\Scripts\Activate.ps1`
- macOS / Linux: `source .venv/bin/activate`

You should see `(.venv)` at the start of the prompt. Any environment name works; `venv/` and `.venv/` are both git-ignored.

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Add your settings

Copy `.env.example` to `.env` (PowerShell: `Copy-Item .env.example .env`, macOS/Linux: `cp .env.example .env`) and fill it in. No quotes, no spaces around `=`.

```env
OPENAI_API_KEY=your_key_here
MODEL_NAME=gpt-4o-mini
# OPENAI_BASE_URL=https://example.edu/api/v1   # only if your school/team gave you a custom address
```

Optional settings:

| Variable | What it does |
|---|---|
| `ROOM_FILE` | Skip the lobby and start straight in this room |
| `MAX_TURNS` | Give every room the same number of turns (overrides difficulty) |
| `MIN_SIMILARITY` | Higher = vague messages match fewer puzzles (use about 0.05 with the fallback retriever) |

**Never commit `.env`.** It is in `.gitignore`; check `git status` before every commit.

### 5. Check everything works

```bash
python check_setup.py            # full check (makes one tiny AI request)
python check_setup.py --no-ai    # skip the AI request
```

It also tells you which search backend is active (ChromaDB embeddings or the keyword fallback).

## Running the game

```bash
streamlit run app.py             # web app
python cli.py                    # terminal, default room
python cli.py rooms/my_room.pdf  # terminal, any room file
```

Use the **Local URL** Streamlit prints. Don't share the **External URL**: anyone who opens it plays on your API key.

> Don't upgrade Streamlit before a demo. The UI uses `st.components.v1.html`, which Streamlit has marked for removal; `requirements.txt` pins a version where it still works.

## How a turn works

1. The player types a message (max 300 characters).
2. **The engine decides what it is**, in this order: a correct answer, a hint request, handling an item, a wrong attempt at a code, or exploration.
3. For exploration, the RAG layer retrieves the best-matching chunks **among unlocked, unsolved puzzles only**.
4. The AI receives the event, the retrieved chunks and the player's message, and narrates it in character.
5. The engine updates the inventory, turns and progress; the UI redraws.

### What stops cheating and spoilers

- Solutions live only in Python memory. They are never in the search index and never in the prompt.
- Hint 3 (the only text that gives an answer) is fetched by exact ID, only after three hint requests.
- Locked puzzles can't be retrieved or solved early.
- **An answer must be a deliberate answer.** The correct word inside a long sentence, next to a negation ("not Cyrus", "that's wrong"), in a hedge ("ada or cyrus"), or a bare number inside ordinary talk ("I count 14 bottles") does not solve a puzzle. Short messages like `MOON`, `I enter MOON`, `the answer is MOON` or `code 4:15` do. Known limit: a short sentence that happens to contain the answer word and nothing suspicious can still solve it, so keep answer words out of a room's intro and ordinary scene text.
- Questions ("what's in the drawer?") and everyday phrasing count as exploration, not as wrong answers.
- Player text is sanitised before it reaches the AI (angle brackets neutralised, newlines collapsed, 300 character cap), so a player can't forge the `<event>` or `<room_data>` blocks. The system prompt also tells the AI to treat player text and room text as data, never as instructions.

## Creating custom rooms

Write a file in this template, save it in `rooms/` (`.txt`, `.md` or `.pdf`), and it appears in the lobby. Anything above `ROOM NAME:` is ignored. Labels must start a line.

```text
ROOM NAME: Your Room Name
DIFFICULTY: Medium
THEME: study
INTRO: Opening text shown when the game starts.
QUICK ACTIONS: Look around | Examine the desk | Check the window

PUZZLE ID: p1
TITLE: Puzzle Title
DESCRIPTION: What the player sees when inspecting this puzzle.
SOLUTION: answer one | answer two
REQUIRES: none
REWARD: Brass Key
SUCCESS: Narration when the puzzle is solved.
HINT 1: Subtle nudge.
HINT 2: Stronger clue.
HINT 3: Direct hint or the answer.
WRONG: Reaction to an incorrect attempt.

PUZZLE ID: p2
TITLE: Final Puzzle
DESCRIPTION: The last puzzle.
SOLUTION: final answer
REQUIRES: p1
FINAL: yes
REWARD: Exit Key
SUCCESS: Narration upon escaping.
HINT 1: ...
HINT 2: ...
HINT 3: ...
WRONG: ...
```

Rules (the loader reports every problem with a clear message):

- Required: `ROOM NAME`, `INTRO`, and per puzzle `PUZZLE ID`, `DESCRIPTION`, `SOLUTION`, `SUCCESS`, `HINT 1`-`HINT 3`.
- Exactly one puzzle has `FINAL: yes`, and at least one has `REQUIRES: none`.
- `REQUIRES` is `none` or comma-separated puzzle IDs. Puzzles are shown in file order, so list them as a chain.
- `SOLUTION` accepts several answers separated by `|`.
- `DIFFICULTY` is `Easy`, `Medium` or `Hard` (default Medium). `THEME` is `study`, `ship`, `attic`, `lab`, `workshop` or `tomb`; if omitted it is guessed from the room name. `QUICK ACTIONS` are up to 4 buttons separated by `|`.
- Keep `REWARD` short (it is the inventory label).

**Writing tips**

- Don't put a puzzle's answer word in the intro or in other puzzles' text.
- Avoid very short answers (one or two characters) unless they are numbers.
- Make `HINT 1` and `HINT 2` push the player without giving the answer; only `HINT 3` should.
- Test it: run `python check_setup.py`, then play it once.

## Troubleshooting

| Problem | Fix |
|---|---|
| `[vector_store] ChromaDB unavailable ... keyword retriever` | Not an error. The game runs on the fallback search. Retrieval is keyword-based instead of embedding-based. |
| Narration is just plain room text | The AI call is failing. Look in the terminal for `[GameMaster error]`, then check `OPENAI_API_KEY`, `MODEL_NAME` and `OPENAI_BASE_URL` in `.env`. |
| `ModuleNotFoundError` | The virtual environment isn't active, or run `pip install -r requirements.txt` again. |
| Page still shows an old error after fixing a file | Hard refresh the tab (Ctrl+F5), or stop and restart Streamlit. |
| Port 8501 busy | `streamlit run app.py --server.port 8502` |
| A room doesn't appear in the lobby | Run `python check_setup.py`; the loader names the problem line. |

## Credits and licences

- Music (`static/escape_bgm.mp3`): _add title, author, licence and link_
- Background and favicon (`assets/`): _add source and licence_
- Built with Streamlit, ChromaDB, pypdf and the OpenAI Python SDK.

## Prototype Demo

- Try it here: https://escape-room.streamlit.app/
