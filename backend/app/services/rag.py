"""RAG grounding for Agent 1 (docs/03 §5, docs/05 §2.2).

Production / full-ML path: ChromaDB + sentence-transformers (`all-MiniLM-L6-v2`)
over historically resolved tickets and the skills catalogue. If those optional
packages aren't installed (they're in requirements-ml.txt), this degrades to a
deterministic keyword retriever so the POC still runs end-to-end — the LLM is in
`stub` mode by default anyway, so retrieval quality isn't on the critical path.

Public surface:
    get_retriever() -> object with .add_tickets(...) and .similar(text, k) -> list[dict]
"""
from __future__ import annotations

import os

import structlog

log = structlog.get_logger()

_CHROMA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "chroma_db")


class _KeywordRetriever:
    """Zero-dependency fallback: scores by shared lowercase tokens."""

    def __init__(self) -> None:
        self._docs: list[dict] = []

    def add_tickets(self, tickets: list[dict]) -> None:
        self._docs.extend(tickets)

    def similar(self, text: str, k: int = 3) -> list[dict]:
        q = set(text.lower().split())
        scored = []
        for d in self._docs:
            toks = set(str(d.get("text", "")).lower().split())
            overlap = len(q & toks)
            if overlap:
                scored.append((overlap, d))
        scored.sort(key=lambda x: -x[0])
        return [d for _, d in scored[:k]]


class _ChromaRetriever:  # pragma: no cover - exercised only with ML extras
    def __init__(self) -> None:
        import chromadb
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer("all-MiniLM-L6-v2")
        self._client = chromadb.PersistentClient(path=os.path.abspath(_CHROMA_DIR))
        self._col = self._client.get_or_create_collection("historical_tickets")

    def add_tickets(self, tickets: list[dict]) -> None:
        if not tickets:
            return
        embs = self._model.encode([t["text"] for t in tickets]).tolist()
        self._col.add(
            ids=[str(t["id"]) for t in tickets],
            embeddings=embs,
            documents=[t["text"] for t in tickets],
            metadatas=[{k: v for k, v in t.items() if k != "text"} for t in tickets],
        )

    def similar(self, text: str, k: int = 3) -> list[dict]:
        emb = self._model.encode([text]).tolist()
        res = self._col.query(query_embeddings=emb, n_results=k)
        out = []
        for doc, meta in zip(res.get("documents", [[]])[0], res.get("metadatas", [[]])[0]):
            out.append({"text": doc, **(meta or {})})
        return out


_retriever = None


def get_retriever():
    global _retriever
    if _retriever is None:
        try:
            _retriever = _ChromaRetriever()
            log.info("rag.backend", impl="chromadb")
        except Exception as e:
            _retriever = _KeywordRetriever()
            log.info("rag.backend", impl="keyword_fallback", reason=str(e)[:120])
    return _retriever
