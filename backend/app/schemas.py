"""Pydantic v2 contracts — the inter-agent + API shapes from docs/04_api_spec.md §7.

These are the single source of truth the optimizer and the frontend agree on. A
change here breaks builds loudly, which is the point (bug-prevention rule: the
contract cannot silently drift).
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Generic confidence-carrying field
# ---------------------------------------------------------------------------
class ConfField(BaseModel):
    value: str
    confidence: float = Field(ge=0.0, le=1.0)


class TaxField(BaseModel):
    value: str
    taxonomy_id: str
    confidence: float = Field(ge=0.0, le=1.0)


class RootCause(BaseModel):
    value: str
    confidence: float = Field(ge=0.0, le=1.0)


class PriorityField(BaseModel):
    value: Literal["P1", "P2", "P3", "P4"]
    confidence: float = Field(ge=0.0, le=1.0)
    drivers: list[str] = Field(default_factory=list)


class SLATarget(BaseModel):
    response_mins: int
    restore_mins: int


class SkillReq(BaseModel):
    code: str
    confidence: float = Field(ge=0.0, le=1.0)


class DurationEst(BaseModel):
    value: int
    range: list[int] = Field(default_factory=list)  # [min, max]
    confidence: float = Field(ge=0.0, le=1.0)


class SparePart(BaseModel):
    code: str
    confidence: float = Field(ge=0.0, le=1.0)


class NetworkImpact(BaseModel):
    estimated_customers_affected: int = 0
    enterprise_customers: int = 0
    tower_backhaul_impacted: bool = False
    revenue_risk: Literal["low", "medium", "high"] = "low"


class ImpactFactor(BaseModel):
    label: str
    value: str


class Impact(BaseModel):
    """Domain-neutral impact summary produced by the active domain pack's impact_fn.

    Telecom: customers affected; renewable: kW generation at risk; facilities:
    occupants / life-safety. The UI renders `factors` as a label/value grid.
    """
    headline: str = ""
    severity: Literal["low", "medium", "high"] = "low"
    factors: list[ImpactFactor] = Field(default_factory=list)


class DispatchReadiness(BaseModel):
    score: float = Field(ge=0.0, le=1.0)
    blockers: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# 7.1 Understanding contract (Agent 1 -> Agent 2)
# ---------------------------------------------------------------------------
class Understanding(BaseModel):
    issue_type: TaxField
    root_cause_candidates: list[RootCause] = Field(default_factory=list)
    priority: PriorityField
    sla_target: SLATarget
    required_skills: list[SkillReq] = Field(default_factory=list)
    est_duration_min: DurationEst
    spare_parts: list[SparePart] = Field(default_factory=list)
    network_impact: NetworkImpact = Field(default_factory=NetworkImpact)  # legacy/back-compat
    impact: Impact | None = None  # domain-neutral impact (preferred; rendered by the UI)
    repeat_failure_probability: float = Field(default=0.0, ge=0.0, le=1.0)
    dispatch_readiness: DispatchReadiness
    flags: list[str] = Field(default_factory=list)


class UnderstandingResponse(BaseModel):
    work_order_id: str
    source_channel: str
    language_detected: str | None = None
    understanding: Understanding
    overall_confidence: float = Field(ge=0.0, le=1.0)
    routing_decision: Literal["auto_proceed", "dispatcher_review", "human_triage"]


# ---------------------------------------------------------------------------
# 7.2 Dispatch Recommendation contract (Agent 2 -> UI)
# ---------------------------------------------------------------------------
class SubScores(BaseModel):
    travel_eta: float
    sla_risk_margin: float
    network_criticality: float
    workload_balance: float
    performance_tech_ftf: float
    skill_proficiency: float


class Recommendation(BaseModel):
    rank: int
    technician_id: str
    technician_name: str
    dispatch_score: float
    eta_mins: int
    expected_sla: Literal["met", "at_risk", "breach"]
    sub_scores: SubScores
    reason: str


class DispatchRecommendation(BaseModel):
    work_order_id: str
    weight_profile: str = "default"
    eligible_count: int
    candidate_count: int
    recommendations: list[Recommendation] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    infeasible_reason: str | None = None


# ---------------------------------------------------------------------------
# 7.3 Reschedule Options contract (Agent 3 -> UI)
# ---------------------------------------------------------------------------
class RescheduleOption(BaseModel):
    index: int
    label: str
    assignments_changed: int
    travel_saved_mins: int
    sla_improvement: str
    confidence: float = Field(ge=0.0, le=1.0)
    reason: str


class RescheduleOptions(BaseModel):
    run_id: str
    event_id: str
    options: list[RescheduleOption] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# API request bodies
# ---------------------------------------------------------------------------
class LoginRequest(BaseModel):
    email: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    role: str
    expires_in: int = 3600


class CreateWorkOrder(BaseModel):
    site_id: str
    source_channel: str  # domain-driven (telecom: web/ivr/...; renewable: scada/email/...)
    raw_text: str


class DispatchRequest(BaseModel):
    weight_profile: Literal["default", "sla_first", "travel_first"] = "default"


class CreateAssignment(BaseModel):
    work_order_id: str
    technician_id: str
    scheduled_start: str | None = None
    is_override: bool = False


class StatusUpdate(BaseModel):
    to_state: Literal[
        "notified", "accepted", "en_route", "on_site", "completed", "declined", "cancelled"
    ]
    reason: str | None = None


class DisruptionRequest(BaseModel):
    type: Literal["emergency", "delay", "absence", "overrun", "cancel", "declined", "traffic"]
    technician_id: str | None = None
    work_order_id: str | None = None
    impact_level: Literal["low", "medium", "high"] = "medium"
    payload: dict | None = None


class RescheduleRequest(BaseModel):
    event_id: str


class ApplyRescheduleRequest(BaseModel):
    option_index: int


class CreateOutcome(BaseModel):
    assignment_id: str
    first_time_fix: bool | None = None
    actual_duration_mins: int | None = None
    sla_met: bool | None = None
    customer_rating: float | None = None


class TechnicianLocation(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
