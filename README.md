# Escape Room Game

An AI-narrated, text-based escape room game built with Python, Streamlit, ChromaDB, and the OpenAI SDK.

A deterministic Python game engine (`game_engine.py`) manages puzzle state, answer validation, turn limits, inventory, and progression, while a RAG layer (`vector_store.py`) retrieves only unlocked room details for an AI Game Master (`llm.py`) to narrate in character.

## Features

- **Deterministic Game Engine**: Answer checking, puzzle prerequisites (`REQUIRES`), turn tracking, inventory rewards, 3-level hints, and win/loss conditions are enforced in Python—never delegated to the LLM.
- **Spoiler-Safe RAG**: Puzzle descriptions, hints, and reactions are indexed in an in-memory ChromaDB collection (with an automatic built-in TF-IDF `SimpleStore` fallback if ChromaDB is unavailable). Solutions are never stored in the vector database.
- **AI Game Master**: Uses any OpenAI-compatible chat completions endpoint to narrate exploration, puzzle solves, wrong attempts, and hints in character, with graceful fallback to raw room text if no API key is configured.
- **Interactive Streamlit UI (`app.py`)**: Chat-based gameplay with quick actions, stage progress header, sidebar inventory/hint/restart controls, visual effects (including victory and "lights out" defeat animations), and an integrated audio engine (music, ambience, and SFX toggles).
- **Terminal CLI (`cli.py`)**: Lightweight command-line interface for playing or testing rooms directly in the terminal.
- **Custom Room Support (`.txt`, `.md`, `.pdf`)**: Load custom escape rooms written in a simple label-based template format, including PDFs parsed via `pypdf`.

## Project Structure

```text
Escape-Room-Game/
├── app.py                  # Streamlit web application
├── cli.py                  # Terminal CLI runner
├── engine_adapter.py       # Adapter connecting Streamlit UI to the backend
├── engine_stub.py          # Stub engine for UI testing
├── game_engine.py          # Core game logic, state, and answer validation
├── llm.py                  # AI Game Master narrator (OpenAI-compatible)
├── room_loader.py          # Parser and validator for .txt / .md / .pdf rooms
├── vector_store.py         # ChromaDB RAG layer with TF-IDF fallback
├── requirements.txt        # Python dependencies
├── .env.example            # Example environment variables
├── rooms/                    # One file per room (see "Rooms and difficulty" below)
│   ├── professors_study.txt  # Easy
│   ├── grandmothers_attic.txt  # Easy
│   ├── captains_cabin.txt    # Medium
│   ├── alchemists_laboratory.txt  # Medium
│   ├── clockmakers_workshop.txt   # Hard
│   └── pharaohs_tomb.txt     # Hard
├── ui/
│   ├── audio.py            # Audio engine controls and playback
│   ├── components.py       # Sidebar, header, messages, and FX components
│   ├── icons.py            # UI icons
│   └── styles.py           # Custom CSS styling
└── assets/
    ├── favicon.png
    └── study_bg.jpg
```

## Setup

### 1. Create and activate a virtual environment

```bash
python -m venv .venv
```

- **Windows (PowerShell):**
  ```powershell
  .venv\Scripts\Activate.ps1
  ```
- **macOS / Linux:**
  ```bash
  source .venv/bin/activate
  ```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Copy `.env.example` to `.env` and fill in your credentials:

```env
OPENAI_API_KEY=your_key_here
# Optional: custom OpenAI-compatible endpoint
# OPENAI_BASE_URL=https://example.edu/v1
# Optional: defaults to gpt-4o-mini
# MODEL_NAME=gpt-4o-mini
```

Optional backend settings supported by `engine_adapter.py`:

- `ROOM_FILE` (optional): Path to a room file. If set, the app skips the room picker and starts in that room.
- `MAX_TURNS` (optional): Give every room this many turns. Leave it out to use each room's difficulty (see below).

> **Note:** If `OPENAI_API_KEY` is omitted or an API request fails, the app still runs and falls back to displaying the room text directly.

## Running the Game

### Streamlit Web App

```bash
streamlit run app.py
```

### Terminal CLI

Play the default room (`rooms/professors_study.txt`, 25 turns):

```bash
python cli.py
```

Or specify a custom room file (`.txt`, `.md`, or `.pdf`):

```bash
python cli.py path/to/your_room.pdf
```

## Rooms and difficulty

The app opens on a room picker. Finish a room (win or lose) and press **Choose another room** to play a different one; rooms you have escaped get an ESCAPED stamp with your stars.

| Difficulty | Turns | Hints |
|------------|-------|-------|
| Easy       | 25    | Free |
| Medium     | 20    | Free |
| Hard       | 16    | Each hint burns 1 extra turn |

Each room file sets its own `DIFFICULTY:` (Easy, Medium or Hard) and `THEME:` (study, ship, attic, lab, workshop or tomb) right under `ROOM NAME:`. Any `.txt`, `.md` or `.pdf` room file dropped into `rooms/` appears in the picker automatically (a room without `DIFFICULTY:` counts as Medium). A room can have at most 6 puzzles.

## Creating Custom Rooms

Rooms can be written in `.txt`, `.md`, or `.pdf` format using the template labels parsed by `room_loader.py`. Any text above `ROOM NAME:` is ignored.

```text
ROOM NAME: Your Room Name

INTRO: Opening description shown when the game starts.

PUZZLE ID: p1
TITLE: Puzzle Title
DESCRIPTION: What the player sees when inspecting this puzzle.
SOLUTION: answer1 | answer2
REQUIRES: none
REWARD: Item Name
SUCCESS: Narration when the puzzle is solved.
HINT 1: Subtle nudge.
HINT 2: Stronger clue.
HINT 3: Direct hint/answer.
WRONG: Reaction when the player enters an incorrect attempt.

PUZZLE ID: p2
TITLE: Final Puzzle
DESCRIPTION: Description of the final puzzle.
SOLUTION: final answer
REQUIRES: p1
FINAL: yes
REWARD: Exit Key
SUCCESS: Narration upon escaping the room.
HINT 1: Subtle nudge.
HINT 2: Stronger clue.
HINT 3: Direct hint/answer.
WRONG: Reaction for a wrong attempt.
```

### Template Rules

- Required room fields: `ROOM NAME`, `INTRO`, and at least one `PUZZLE ID`.
- Required per-puzzle fields: `DESCRIPTION`, `SOLUTION`, `SUCCESS`, `HINT 1`, `HINT 2`, and `HINT 3`.
- Multiple accepted answers in `SOLUTION` are separated by `|`.
- `REQUIRES` accepts `none` or a comma-separated list of prerequisite `PUZZLE ID`s.
- Mark the escaping puzzle with `FINAL: yes`.
