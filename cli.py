"""Play the escape room in the terminal. Use this to test the backend
before the Streamlit UI is ready.

Run:  python cli.py
      python cli.py rooms/another_room.pdf
"""

import sys

from dotenv import load_dotenv

from game_engine import GameEngine
from llm import GameMaster
from room_loader import load_room
from vector_store import build_store

load_dotenv()


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "rooms/professors_study.txt"

    room = load_room(path)
    store = build_store(room)
    engine = GameEngine(room, store, max_turns=25)
    gm = GameMaster()

    print(f"\n=== {room.name} ===\n")
    print(gm.respond(engine.start(), "(game start)"))

    while engine.status == "playing":
        s = engine.snapshot()
        print(f"\n[Turns left: {s['turns_left']} | Solved: {s['solved']}/{s['total_puzzles']} "
              f"| Inventory: {', '.join(s['inventory']) or 'empty'}]")
        text = input("> ").strip()
        if text.lower() in ("quit", "exit"):
            break
        if not text:
            continue
        result = engine.handle_message(text)
        print("\n" + gm.respond(result, text))

    print("\nThanks for playing!")


if __name__ == "__main__":
    main()
