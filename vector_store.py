"""RAG layer: stores room chunks (with metadata) and retrieves them.

Primary backend: ChromaDB (embeddings). If ChromaDB can't start on this computer
(e.g. the Rust engine error on some Windows setups, or the embedding model can't
download), it automatically falls back to a built-in keyword (TF-IDF) retriever
with the SAME behaviour: tagged chunks, metadata filtering, top-N retrieval.

IMPORTANT: SOLUTIONS ARE NEVER STORED HERE. They stay in Python (room_loader.Puzzle),
so the AI can never retrieve or leak them. Hint 3 is the only chunk that reveals an
answer, and it is only fetched when the player has asked for three hints.
"""

import math
import os
import re
import uuid


def chunk_id(puzzle_id, kind, level=0):
    return f"{puzzle_id}:{kind}{level or ''}"


def _make_chunks(room):
    """Returns a list of (id, text, metadata) for every chunk in the room."""
    chunks = []

    def add(puzzle_id, kind, text, level=0):
        if text:
            chunks.append((chunk_id(puzzle_id, kind, level), text,
                           {"puzzle_id": puzzle_id, "type": kind, "level": level}))

    for p in room.puzzles:
        add(p.id, "description", f"{p.title}. {p.description}")
        for level, hint in enumerate(p.hints, start=1):
            add(p.id, "hint", hint, level)
        add(p.id, "wrong", p.wrong)
        add(p.id, "success", p.success)
    return chunks


# ------------------------------------------------------------------ fallback
_STOP = set("""a an the and or but of to in on at by for with from into is are was were be been it its this that
these those i you we they he she my your our their me do does did can could would should will just so as if
then there here what which who how look looks looking see examine inspect check open try use take go""".split())


def _stem(w):
    for suf in ("ing", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[: -len(suf)]
    return w


def _tokens(text):
    return [_stem(w) for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in _STOP]


class SimpleStore:
    """Tiny in-memory keyword retriever (TF-IDF cosine). No downloads, no native code."""

    kind = "simple"

    def __init__(self, room):
        self.docs = {}  # id -> {"text", "meta", "vec", "norm"}
        chunks = _make_chunks(room)
        df = {}
        toks = {}
        for cid, text, meta in chunks:
            toks[cid] = _tokens(text)
            for t in set(toks[cid]):
                df[t] = df.get(t, 0) + 1
        n = max(len(chunks), 1)
        self.idf = {t: math.log((n + 1) / (c + 1)) + 1 for t, c in df.items()}
        for cid, text, meta in chunks:
            tf = {}
            for t in toks[cid]:
                tf[t] = tf.get(t, 0) + 1
            vec = {t: c * self.idf[t] for t, c in tf.items()}
            norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
            self.docs[cid] = {"text": text, "meta": meta, "vec": vec, "norm": norm}

    def search(self, query, puzzle_ids, n, min_score=None):
        q = {}
        for t in _tokens(query):
            if t in self.idf:
                q[t] = q.get(t, 0) + self.idf[t]
        qnorm = math.sqrt(sum(v * v for v in q.values())) or 1.0
        scored = []
        for order, d in enumerate(self.docs.values()):
            m = d["meta"]
            if m["type"] != "description" or m["puzzle_id"] not in puzzle_ids:
                continue
            score = sum(w * d["vec"].get(t, 0) for t, w in q.items()) / (qnorm * d["norm"])
            scored.append((-score, order, m["puzzle_id"], d["text"]))
        scored.sort()
        hits = [{"puzzle_id": pid, "text": text, "score": -neg} for neg, _, pid, text in scored]
        if min_score is not None:  # similarity cutoff: vague messages match nothing
            hits = [h for h in hits if h["score"] >= min_score]
        return hits[:n]

    def get(self, cid):
        d = self.docs.get(cid)
        return d["text"] if d else ""


# ------------------------------------------------------------------ main API
def build_store(room):
    try:
        return _build_chroma(room)
    except Exception as exc:  # ChromaDB missing, Rust engine failed, model download failed...
        print(f"[vector_store] ChromaDB unavailable ({type(exc).__name__}). "
              f"Using the built-in keyword retriever instead.")
        return SimpleStore(room)


def _build_chroma(room):
    import chromadb  # imported here so the fallback still works if it is not installed

    client = chromadb.EphemeralClient()  # in-memory; rebuilt whenever a room is loaded
    collection = client.create_collection(name="room_" + uuid.uuid4().hex[:12])
    chunks = _make_chunks(room)
    collection.add(ids=[c[0] for c in chunks], documents=[c[1] for c in chunks],
                   metadatas=[c[2] for c in chunks])
    # Test query now, so any embedding-model problem shows up here (and triggers the fallback)
    collection.query(query_texts=["test"], n_results=1)
    return collection


def default_cutoff(store):
    """Minimum similarity (0-1) for a message to count as 'about' a puzzle.
    Override with MIN_SIMILARITY in .env (higher = stricter)."""
    env = os.getenv("MIN_SIMILARITY")
    if env:
        try:
            return float(env)
        except ValueError:
            pass
    return 0.05 if isinstance(store, SimpleStore) else 0.12


def search_descriptions(store, query, puzzle_ids, n=2, min_score=None):
    """Search description chunks, limited to the given puzzles.
    Passing only unlocked puzzle IDs is what stops locked content from leaking.
    min_score drops weak matches (similarity cutoff); None keeps the top-n regardless."""
    if not puzzle_ids:
        return []
    if isinstance(store, SimpleStore):
        return store.search(query, set(puzzle_ids), n, min_score)
    res = store.query(
        query_texts=[query],
        n_results=min(n, len(puzzle_ids)),
        where={"$and": [
            {"type": "description"},
            {"puzzle_id": {"$in": list(puzzle_ids)}},
        ]},
    )
    dists = (res.get("distances") or [[]])[0]
    hits = []
    for i, (meta, doc) in enumerate(zip(res["metadatas"][0], res["documents"][0])):
        # Chroma returns squared L2 distance on unit vectors: cosine = 1 - d/2
        score = 1 - dists[i] / 2 if i < len(dists) else 1.0
        hits.append({"puzzle_id": meta["puzzle_id"], "text": doc, "score": score})
    if min_score is not None:
        hits = [h for h in hits if h["score"] >= min_score]
    return hits


def get_chunk(store, puzzle_id, kind, level=0):
    """Exact lookup by ID (used for hints, wrong-answer reactions, descriptions)."""
    cid = chunk_id(puzzle_id, kind, level)
    if isinstance(store, SimpleStore):
        return store.get(cid)
    res = store.get(ids=[cid])
    return res["documents"][0] if res["documents"] else ""
