"""RAG corpus + retrieval (04-AI §5, 05-DB §5).

Embeds the semi-static knowledge — technician profiles, resolved cases, SLA/policy docs —
so explanations can *cite* real sources rather than guess. Uses Chroma when installed
(persistent, with an offline bag-of-words embedding so no model download is needed);
otherwise an equivalent in-memory cosine store. Live structured facts (distance, load,
objective breakdown) are NOT stored here — they are passed directly to the LLM.
"""
from __future__ import annotations

import hashlib
import math
import re
from dataclasses import dataclass

EMBED_DIM = 384

try:  # optional upgrade
    import chromadb  # type: ignore
    from chromadb.api.types import EmbeddingFunction  # type: ignore

    _CHROMA = True
except Exception:  # pragma: no cover - optional dep
    _CHROMA = False
    EmbeddingFunction = object  # type: ignore


# ---------------------------------------------------------------------------
# Offline embedding: hashed bag-of-words -> L2-normalized vector.
# Deterministic, dependency-free, good enough for POC similarity (no model download).
# ---------------------------------------------------------------------------
_TOKEN = re.compile(r"[a-z0-9]+")


def _tokens(text: str) -> list[str]:
    return _TOKEN.findall((text or "").lower())


def embed_one(text: str) -> list[float]:
    vec = [0.0] * EMBED_DIM
    for tok in _tokens(text):
        h = int(hashlib.md5(tok.encode()).hexdigest(), 16)
        vec[h % EMBED_DIM] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def _cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


class _BowEmbedding(EmbeddingFunction):  # Chroma-compatible embedding function
    def __call__(self, input):  # noqa: A002 (chroma's param name)
        return [embed_one(t) for t in input]

    def name(self) -> str:  # required by newer chroma
        return "fieldmind-bow"


# ---------------------------------------------------------------------------
# Store abstraction
# ---------------------------------------------------------------------------
@dataclass
class Doc:
    id: str
    text: str
    metadata: dict


class _MemoryStore:
    def __init__(self) -> None:
        self._c: dict[str, list[tuple[list[float], Doc]]] = {}

    def reset(self, collection: str) -> None:
        self._c[collection] = []

    def add(self, collection: str, docs: list[Doc]) -> None:
        self._c.setdefault(collection, [])
        self._c[collection].extend((embed_one(d.text), d) for d in docs)

    def query(self, collection: str, text: str, k: int) -> list[tuple[float, Doc]]:
        q = embed_one(text)
        scored = [(_cosine(q, v), d) for v, d in self._c.get(collection, [])]
        scored.sort(key=lambda x: x[0], reverse=True)
        return [(s, d) for s, d in scored[:k] if s > 0]


class _ChromaStore:
    def __init__(self) -> None:
        self._client = chromadb.Client()  # in-process; ephemeral is fine for the POC
        self._ef = _BowEmbedding()
        self._cols: dict = {}

    def _col(self, name: str):
        if name not in self._cols:
            self._cols[name] = self._client.get_or_create_collection(
                name=name, embedding_function=self._ef)
        return self._cols[name]

    def reset(self, collection: str) -> None:
        try:
            self._client.delete_collection(collection)
        except Exception:
            pass
        self._cols.pop(collection, None)
        self._col(collection)

    def add(self, collection: str, docs: list[Doc]) -> None:
        if not docs:
            return
        self._col(collection).add(ids=[d.id for d in docs], documents=[d.text for d in docs],
                                  metadatas=[d.metadata for d in docs])

    def query(self, collection: str, text: str, k: int) -> list[tuple[float, Doc]]:
        res = self._col(collection).query(query_texts=[text], n_results=k)
        out = []
        ids = res.get("ids", [[]])[0]
        docs = res.get("documents", [[]])[0]
        metas = res.get("metadatas", [[]])[0]
        dists = res.get("distances", [[None] * len(ids)])[0]
        for i, did in enumerate(ids):
            score = 1.0 - (dists[i] if dists[i] is not None else 0.0)
            out.append((score, Doc(did, docs[i], metas[i] or {})))
        return out


_store = _ChromaStore() if _CHROMA else _MemoryStore()
COLLECTIONS = ("tech_profiles", "resolved_cases", "policies_sla")


def mode() -> str:
    return "chroma" if _CHROMA else "memory"


# ---------------------------------------------------------------------------
# Index build (called after seeding) + retrieval
# ---------------------------------------------------------------------------
def build_index(db) -> dict:
    from .. import models as m
    from ..verticals import get_pack

    for c in COLLECTIONS:
        _store.reset(c)

    # tech_profiles
    profiles: list[Doc] = []
    skills = {s.id: s for s in db.query(m.Skill).all()}
    for t in db.query(m.Technician).all():
        ts = db.query(m.TechSkill).filter_by(technician_id=t.id).all()
        skill_str = ", ".join(f"{skills[x.skill_id].name} (L{x.level}, {x.years:g}y)"
                              for x in ts if x.skill_id in skills)
        text = (f"{t.name} works zone {t.zone}. Skills: {skill_str or 'general'}. "
                f"First-time-fix rate {round(t.ftfr*100)}%, CSAT {t.csat}/5, "
                f"performance {round(t.perf_score)}/100.")
        profiles.append(Doc(f"tech-{t.id}", text,
                            {"tech_id": t.id, "name": t.name, "zone": t.zone, "source": "tech_profile"}))
    _store.add("tech_profiles", profiles)

    # resolved_cases (closed WOs with outcomes)
    cases: list[Doc] = []
    for w in (db.query(m.WorkOrder).filter(m.WorkOrder.status == "closed")
              .order_by(m.WorkOrder.created_at.desc()).limit(400).all()):
        outcome = "fixed first time" if w.fixed_first_time else "needed follow-up"
        text = (f"Case {w.wo_number}: {w.issue_category}/{w.issue_subtype}; "
                f"resolved in {w.actual_duration_min or w.est_duration_min} min, {outcome}.")
        cases.append(Doc(f"case-{w.id}", text,
                         {"wo_number": w.wo_number, "category": w.issue_category,
                          "source": "resolved_case"}))
    _store.add("resolved_cases", cases)

    # policies_sla (from the vertical pack)
    pack = get_pack(db.query(m.WorkOrder.vertical).first()[0] if db.query(m.WorkOrder).first() else "telecom")
    pol: list[Doc] = []
    for prio, (resp, onsite, restore) in pack.sla.items():
        text = (f"SLA for {prio}: respond within {resp} min, on-site within {onsite} min, "
                f"restore within {restore} min.")
        pol.append(Doc(f"sla-{prio}", text, {"priority": prio, "source": "policy_sla"}))
    _store.add("policies_sla", pol)

    return {"mode": mode(), "tech_profiles": len(profiles), "resolved_cases": len(cases),
            "policies_sla": len(pol)}


def retrieve(query: str, collections: tuple[str, ...] | None = None, k: int = 2) -> list[dict]:
    cols = collections or COLLECTIONS
    hits: list[dict] = []
    for c in cols:
        for score, doc in _store.query(c, query, k):
            hits.append({"text": doc.text, "metadata": doc.metadata,
                         "source": doc.metadata.get("source", c), "score": round(score, 3)})
    hits.sort(key=lambda h: h["score"], reverse=True)
    return hits[:k]
