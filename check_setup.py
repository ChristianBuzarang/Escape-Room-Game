"""Run this on a new computer BEFORE the demo to catch setup problems early:

    python check_setup.py            (full check, makes one tiny AI request)
    python check_setup.py --no-ai    (skip the AI request)
"""

import importlib
import os
import sys
from pathlib import Path

ROOT = Path(__file__).parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
problems = []


def ok(msg):
    print(f"  [ OK ] {msg}")


def bad(msg, fix=""):
    print(f"  [FAIL] {msg}" + (f"\n         fix: {fix}" if fix else ""))
    problems.append(msg)


def warn(msg):
    print(f"  [warn] {msg}")


print("\n1) Python")
if sys.version_info >= (3, 10):
    ok(f"Python {sys.version.split()[0]}")
else:
    bad(f"Python {sys.version.split()[0]} is too old", "install Python 3.10 or newer")

print("\n2) Packages")
for pkg, mod in [("streamlit", "streamlit"), ("openai", "openai"), ("pypdf", "pypdf"),
                 ("python-dotenv", "dotenv"), ("pillow", "PIL"), ("chromadb", "chromadb")]:
    try:
        m = importlib.import_module(mod)
        ok(f"{pkg} {getattr(m, '__version__', '')}".strip())
    except Exception as exc:
        if pkg == "chromadb":
            warn("chromadb not usable here: the built-in keyword retriever will be used (the game still works)")
        else:
            bad(f"{pkg} is missing ({type(exc).__name__})", "pip install -r requirements.txt")

print("\n3) .env file")
from dotenv import load_dotenv  # noqa: E402

if not (ROOT / ".env").exists():
    bad(".env not found", "copy .env.example to .env and fill in OPENAI_API_KEY")
load_dotenv()
key = os.getenv("OPENAI_API_KEY", "")
if not key or key == "your_key_here":
    bad("OPENAI_API_KEY is empty", "open .env and paste the key (no quotes)")
else:
    ok(f"OPENAI_API_KEY set ({key[:7]}...{key[-4:]})")
    if key.startswith(('"', "'")) or key.endswith(('"', "'")):
        bad("the key contains quotation marks", "remove the quotes in .env")
ok(f"MODEL_NAME = {os.getenv('MODEL_NAME', '(default gpt-4o-mini)')}")
ok(f"OPENAI_BASE_URL = {os.getenv('OPENAI_BASE_URL', '(default OpenAI)')}")

print("\n4) Rooms")
try:
    from room_loader import load_room
    rooms = sorted(p for p in (ROOT / "rooms").iterdir() if p.suffix.lower() in (".txt", ".md", ".pdf"))
    if not rooms:
        bad("no room files in the rooms/ folder")
    for f in rooms:
        try:
            r = load_room(str(f))
            ok(f"{f.name}: '{r.name}' with {len(r.puzzles)} puzzles")
        except Exception as exc:
            bad(f"{f.name}: {str(exc).splitlines()[0]}", "fix the room file (see README: room format)")
except Exception as exc:
    bad(f"could not read rooms ({type(exc).__name__}: {exc})")

print("\n5) Search index")
try:
    from room_loader import load_room
    from vector_store import SimpleStore, build_store
    store = build_store(load_room(str(rooms[0])))
    ok("using the built-in keyword retriever" if isinstance(store, SimpleStore) else "using ChromaDB embeddings")
except Exception as exc:
    bad(f"search index failed ({type(exc).__name__}: {exc})")

print("\n6) AI connection")
if "--no-ai" in sys.argv:
    warn("skipped (--no-ai)")
elif not key:
    warn("skipped (no key)")
else:
    try:
        from openai import OpenAI
        client = OpenAI(timeout=30, max_retries=0)
        r = client.chat.completions.create(model=os.getenv("MODEL_NAME", "gpt-4o-mini"),
                                           messages=[{"role": "user", "content": "Reply with the single word: ready"}])
        ok(f"AI replied: {(r.choices[0].message.content or '').strip()[:40]!r}")
    except Exception as exc:
        import engine_adapter
        bad(engine_adapter._explain(exc))

print("\n" + ("All good. Start the game with:  streamlit run app.py" if not problems
              else f"{len(problems)} problem(s) found. Fix the [FAIL] lines above and run this again."))
sys.exit(1 if problems else 0)
