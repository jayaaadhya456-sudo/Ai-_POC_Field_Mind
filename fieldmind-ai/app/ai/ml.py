"""Predictive ML models (04-AI §3).

POC strategy: every model has a deterministic heuristic that always works (cold-start /
graceful-degradation path). When scikit-learn is installed AND there is enough seeded
history, `train_models()` fits a real duration regressor that supersedes the heuristic.
Each prediction is traceable via the returned `model_version`.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from ..verticals import IssueType, VerticalPack, get_pack

try:  # optional upgrade
    from sklearn.ensemble import GradientBoostingRegressor  # type: ignore

    _SKLEARN = True
except Exception:  # pragma: no cover - optional dep
    _SKLEARN = False

# in-memory model registry (a real deployment uses a model registry service)
_DURATION_MODEL = None
_DURATION_VERSION = "heuristic-1"


# ---------------------------------------------------------------------------
# Classification (skill-requirement / issue NLU heuristic)
# ---------------------------------------------------------------------------
@dataclass
class Classification:
    category: str
    subtype: str
    entities: list[str]
    confidence: float
    issue: IssueType | None = field(default=None, repr=False)


def classify_issue(text: str, vertical: str) -> Classification:
    """Keyword/feature classifier over the vertical's issue taxonomy.

    Deterministic and offline. The LLM agent may call this as a tool and/or refine it.
    Confidence is derived from match strength + margin over the runner-up.
    """
    pack = get_pack(vertical)
    low = (text or "").lower()
    tokens = set(re.findall(r"[a-z]+", low))

    scored: list[tuple[float, IssueType, list[str]]] = []
    for issue in pack.issues:
        hits: list[str] = []
        score = 0.0
        for kw in issue.keywords:
            if " " in kw:
                if kw in low:
                    score += 2.0
                    hits.append(kw)
            elif kw in tokens:
                score += 1.0
                hits.append(kw)
        # priority-laden words nudge urgent categories
        scored.append((score, issue, hits))

    scored.sort(key=lambda x: x[0], reverse=True)
    best_score, best_issue, best_hits = scored[0]
    runner = scored[1][0] if len(scored) > 1 else 0.0

    if best_score == 0:
        # nothing matched -> low-confidence generic fallback
        fallback = pack.issues[0]
        return Classification(fallback.category, fallback.subtype, [], 0.35, fallback)

    # squashing function -> [0.55, 0.97]; margin over runner-up adds confidence
    base = 1 - math.exp(-best_score / 2.0)
    margin = min(0.2, (best_score - runner) * 0.06)
    confidence = round(min(0.97, 0.55 + 0.42 * base + margin), 2)
    return Classification(best_issue.category, best_issue.subtype, best_hits, confidence, best_issue)


# ---------------------------------------------------------------------------
# Requirement prediction (skills + parts)
# ---------------------------------------------------------------------------
def predict_requirements(issue: IssueType) -> dict:
    skills = [{"code": issue.skill_code, "min_level": issue.min_level, "mandatory": True}]
    parts = [{"sku": sku, "qty": 1} for sku in issue.parts]
    return {"required_skills": skills, "predicted_parts": parts, "required_cert": issue.required_cert}


# ---------------------------------------------------------------------------
# Duration prediction (regression; XGBoost/GBR if available, else heuristic)
# ---------------------------------------------------------------------------
def _duration_features(issue: IssueType, hour: int, vip: bool) -> list[float]:
    return [
        float(issue.base_duration_min),
        float(issue.min_level),
        float(len(issue.parts)),
        float(hour),
        1.0 if vip else 0.0,
    ]


def predict_duration(issue: IssueType, when: datetime | None = None, vip: bool = False) -> dict:
    when = when or datetime.now(timezone.utc)
    feats = _duration_features(issue, when.hour, vip)
    if _DURATION_MODEL is not None:
        try:
            pred = float(_DURATION_MODEL.predict([feats])[0])
            est = max(20, round(pred))
            return {"est_duration_min": est, "interval": [round(est * 0.8), round(est * 1.25)],
                    "model_version": _DURATION_VERSION}
        except Exception:
            pass
    # heuristic: base, longer at peak hours and for complex (high level, many parts) jobs
    base = issue.base_duration_min
    peak = 1.15 if when.hour in (8, 9, 17, 18) else 1.0
    complexity = 1.0 + 0.04 * (issue.min_level - 1) + 0.05 * len(issue.parts)
    est = max(20, round(base * peak * complexity))
    return {"est_duration_min": est, "interval": [round(est * 0.8), round(est * 1.3)],
            "model_version": _DURATION_VERSION}


# ---------------------------------------------------------------------------
# Priority + SLA
# ---------------------------------------------------------------------------
_VIP_BUMP = {"vip": 2, "priority": 1, "standard": 0}
_TIER_BUMP = {"platinum": 1, "gold": 1, "silver": 0, "bronze": 0}
_ORDER = ["p1_critical", "p2_high", "p3_normal", "p4_low"]


def predict_priority(issue: IssueType, vip_tier: str, contract_tier: str) -> str:
    idx = _ORDER.index(issue.base_priority)
    bump = _VIP_BUMP.get(vip_tier, 0) + _TIER_BUMP.get(contract_tier, 0)
    idx = max(0, idx - bump)
    return _ORDER[idx]


def sla_due(pack: VerticalPack, priority: str, created: datetime | None = None) -> datetime:
    created = created or datetime.now(timezone.utc)
    _, _, restore = pack.sla.get(priority, (60, 480, 1440))
    return created + timedelta(minutes=restore)


def sla_breach_probability(sla_due_at: datetime, est_duration_min: int, travel_min: float,
                           now: datetime | None = None) -> float:
    """Probability the job misses SLA = f(slack vs work needed)."""
    now = now or datetime.now(timezone.utc)
    if sla_due_at.tzinfo is None:  # SQLite returns naive UTC
        sla_due_at = sla_due_at.replace(tzinfo=timezone.utc)
    slack_min = (sla_due_at - now).total_seconds() / 60.0
    needed = est_duration_min + travel_min
    if slack_min <= 0:
        return 0.99
    ratio = needed / slack_min
    # logistic around ratio=1
    prob = 1 / (1 + math.exp(-6 * (ratio - 0.9)))
    return round(min(0.99, max(0.01, prob)), 2)


# ---------------------------------------------------------------------------
# Training (optional) + model registry view
# ---------------------------------------------------------------------------
def train_models(history: list[dict]) -> dict:
    """Fit a duration regressor from historical (features -> actual_duration) pairs.

    `history` rows: {issue, hour, vip, actual_duration_min}. No-op without sklearn or data.
    """
    global _DURATION_MODEL, _DURATION_VERSION
    if not _SKLEARN or len(history) < 80:
        return {"trained": False, "reason": "sklearn missing or insufficient history",
                "duration_model": _DURATION_VERSION}
    X = [_duration_features(h["issue"], h["hour"], h["vip"]) for h in history]
    y = [h["actual_duration_min"] for h in history]
    model = GradientBoostingRegressor(n_estimators=120, max_depth=3, random_state=42)
    model.fit(X, y)
    _DURATION_MODEL = model
    _DURATION_VERSION = f"gbr-{len(history)}"
    return {"trained": True, "n": len(history), "duration_model": _DURATION_VERSION}


# ---------------------------------------------------------------------------
# Sentiment (FR-7.5) — lexicon model over feedback text (LLM-free, offline)
# ---------------------------------------------------------------------------
_POS = {"great", "fast", "professional", "excellent", "perfect", "friendly", "helpful", "quick",
        "good", "happy", "amazing", "thanks", "thank", "polite", "efficient", "fixed", "resolved"}
_NEG = {"late", "rude", "slow", "broken", "angry", "terrible", "awful", "bad", "worst", "unhappy",
        "delay", "delayed", "missed", "again", "still", "poor", "waiting", "useless", "damaged"}


def sentiment_score(text: str) -> float:
    """Return sentiment in [-1, 1] from feedback text (FR-7.5)."""
    toks = re.findall(r"[a-z']+", (text or "").lower())
    if not toks:
        return 0.0
    pos = sum(1 for t in toks if t in _POS)
    neg = sum(1 for t in toks if t in _NEG)
    if pos == neg == 0:
        return 0.0
    return round((pos - neg) / max(1, pos + neg), 2)


# ---------------------------------------------------------------------------
# Repeat-failure (FR-7.4 / UC-6) — chronic-asset detection from history
# ---------------------------------------------------------------------------
def repeat_failure_risk(prior_failures_30d: int, asset_age_days: int | None = None) -> dict:
    """Probability of recurring failure given recent repeat count + asset age."""
    base = min(0.95, 0.25 * prior_failures_30d)
    if asset_age_days and asset_age_days > 2000:
        base = min(0.97, base + 0.1)
    return {"repeat_failure": prior_failures_30d >= 2, "risk": round(base, 2),
            "prior_failures_30d": prior_failures_30d,
            "recommend_replacement": prior_failures_30d >= 2}


def performance_score(ftfr: float, on_time_pct: float, csat: float, productivity: float,
                      rework_rate: float = 0.1) -> float:
    """Composite technician performance score 0-100 (FR-7.6)."""
    score = (0.35 * ftfr + 0.2 * on_time_pct + 0.2 * (csat / 5.0)
             + 0.15 * min(1.0, productivity / 7.0) + 0.1 * (1 - rework_rate)) * 100
    return round(max(0, min(100, score)), 1)


def model_versions() -> dict:
    return {
        "agent": "react-poc-1",
        "duration": _DURATION_VERSION,
        "sla_breach": "logistic-1",
        "skill_classifier": "keyword-1",
        "sentiment": "lexicon-1",
        "repeat_failure": "heuristic-1",
        "performance": "composite-1",
        "sklearn_available": _SKLEARN,
    }
