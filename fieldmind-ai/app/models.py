"""SQLAlchemy models — operational data model from 05-Database-Design.md.

Faithful to the documented schema with two POC simplifications:
  * geography(Point,4326) -> (lat, lng) float pairs (see geo.py).
  * performance_scores folded onto `Technician` columns for demo simplicity.
UUID PKs are stored as strings; timestamps are timezone-aware UTC.
"""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def _uuid() -> str:
    return str(uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# Customer domain
# ---------------------------------------------------------------------------
class Customer(Base):
    __tablename__ = "customers"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String)
    customer_type: Mapped[str] = mapped_column(String, default="residential")  # residential|business
    vip_tier: Mapped[str] = mapped_column(String, default="standard")  # standard|priority|vip
    primary_phone: Mapped[str] = mapped_column(String, default="")
    email: Mapped[str] = mapped_column(String, default="")
    preferred_channel: Mapped[str] = mapped_column(String, default="app")
    language: Mapped[str] = mapped_column(String, default="en")
    churn_risk: Mapped[float] = mapped_column(Float, default=0.1)
    contract_tier: Mapped[str] = mapped_column(String, default="silver")  # bronze|silver|gold|platinum
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    locations: Mapped[list["ServiceLocation"]] = relationship(back_populates="customer")


class ServiceLocation(Base):
    __tablename__ = "service_locations"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.id"))
    label: Mapped[str] = mapped_column(String, default="Home")
    address: Mapped[str] = mapped_column(String, default="")
    lat: Mapped[float] = mapped_column(Float)
    lng: Mapped[float] = mapped_column(Float)
    zone: Mapped[str] = mapped_column(String, default="central")
    access_notes: Mapped[str] = mapped_column(Text, default="")

    customer: Mapped["Customer"] = relationship(back_populates="locations")


class Asset(Base):
    __tablename__ = "assets"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.id"))
    location_id: Mapped[str] = mapped_column(ForeignKey("service_locations.id"))
    asset_type: Mapped[str] = mapped_column(String)
    make: Mapped[str] = mapped_column(String, default="")
    model: Mapped[str] = mapped_column(String, default="")
    serial: Mapped[str] = mapped_column(String, default="")
    installed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_service_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


# ---------------------------------------------------------------------------
# Catalogs
# ---------------------------------------------------------------------------
class Skill(Base):
    __tablename__ = "skills"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    code: Mapped[str] = mapped_column(String, unique=True)
    name: Mapped[str] = mapped_column(String)
    category: Mapped[str] = mapped_column(String, default="")
    vertical: Mapped[str] = mapped_column(String, default="telecom")


class Part(Base):
    __tablename__ = "parts"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    sku: Mapped[str] = mapped_column(String, unique=True)
    name: Mapped[str] = mapped_column(String)
    category: Mapped[str] = mapped_column(String, default="")
    cost: Mapped[float] = mapped_column(Float, default=0.0)
    vertical: Mapped[str] = mapped_column(String, default="telecom")


# ---------------------------------------------------------------------------
# Technician domain
# ---------------------------------------------------------------------------
class Technician(Base):
    __tablename__ = "technicians"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String)
    phone: Mapped[str] = mapped_column(String, default="")
    email: Mapped[str] = mapped_column(String, default="")
    home_lat: Mapped[float] = mapped_column(Float)
    home_lng: Mapped[float] = mapped_column(Float)
    employment_type: Mapped[str] = mapped_column(String, default="employee")  # employee|contractor
    zone: Mapped[str] = mapped_column(String, default="central")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    shift_start_hour: Mapped[int] = mapped_column(Integer, default=8)
    shift_end_hour: Mapped[int] = mapped_column(Integer, default=18)
    # current live location (also cached in Redis in production)
    cur_lat: Mapped[float] = mapped_column(Float)
    cur_lng: Mapped[float] = mapped_column(Float)
    location_updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    # performance_scores folded inline for the POC
    perf_score: Mapped[float] = mapped_column(Float, default=80.0)  # 0-100
    ftfr: Mapped[float] = mapped_column(Float, default=0.8)          # first-time-fix rate
    on_time_pct: Mapped[float] = mapped_column(Float, default=0.9)
    csat: Mapped[float] = mapped_column(Float, default=4.5)          # 1-5
    productivity: Mapped[float] = mapped_column(Float, default=5.0)  # jobs/day
    # rolling load for the day (minutes of assigned work)
    assigned_minutes_today: Mapped[int] = mapped_column(Integer, default=0)
    photo_url: Mapped[str] = mapped_column(String, default="")


class TechSkill(Base):
    __tablename__ = "tech_skills"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    technician_id: Mapped[str] = mapped_column(ForeignKey("technicians.id"))
    skill_id: Mapped[str] = mapped_column(ForeignKey("skills.id"))
    level: Mapped[int] = mapped_column(Integer, default=3)  # 1-5
    years: Mapped[float] = mapped_column(Float, default=2.0)


class TechCertification(Base):
    __tablename__ = "tech_certifications"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    technician_id: Mapped[str] = mapped_column(ForeignKey("technicians.id"))
    cert_code: Mapped[str] = mapped_column(String)
    name: Mapped[str] = mapped_column(String, default="")
    issued_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class VanInventory(Base):
    __tablename__ = "van_inventory"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    technician_id: Mapped[str] = mapped_column(ForeignKey("technicians.id"))
    part_id: Mapped[str] = mapped_column(ForeignKey("parts.id"))
    qty: Mapped[int] = mapped_column(Integer, default=0)


class DepotInventory(Base):
    __tablename__ = "depot_inventory"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    depot_id: Mapped[str] = mapped_column(String, default="depot-1")
    lat: Mapped[float] = mapped_column(Float)
    lng: Mapped[float] = mapped_column(Float)
    part_id: Mapped[str] = mapped_column(ForeignKey("parts.id"))
    qty: Mapped[int] = mapped_column(Integer, default=0)


# ---------------------------------------------------------------------------
# Service request & work order domain
# ---------------------------------------------------------------------------
class ServiceRequest(Base):
    __tablename__ = "service_requests"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.id"))
    location_id: Mapped[str] = mapped_column(ForeignKey("service_locations.id"))
    asset_id: Mapped[str | None] = mapped_column(ForeignKey("assets.id"), nullable=True)
    channel: Mapped[str] = mapped_column(String, default="app")
    raw_text: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String, default="new")  # new|triaged|converted|rejected
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class WorkOrder(Base):
    __tablename__ = "work_orders"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    wo_number: Mapped[str] = mapped_column(String, unique=True)
    request_id: Mapped[str | None] = mapped_column(ForeignKey("service_requests.id"), nullable=True)
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.id"))
    location_id: Mapped[str] = mapped_column(ForeignKey("service_locations.id"))
    asset_id: Mapped[str | None] = mapped_column(ForeignKey("assets.id"), nullable=True)
    vertical: Mapped[str] = mapped_column(String, default="telecom")
    issue_category: Mapped[str] = mapped_column(String, default="")
    issue_subtype: Mapped[str] = mapped_column(String, default="")
    description: Mapped[str] = mapped_column(Text, default="")
    priority: Mapped[str] = mapped_column(String, default="p3_normal")
    sla_due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    est_duration_min: Mapped[int] = mapped_column(Integer, default=60)
    classification_confidence: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String, default="new")
    assigned_tech_id: Mapped[str | None] = mapped_column(ForeignKey("technicians.id"), nullable=True)
    scheduled_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    scheduled_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # flags / routing
    is_warranty: Mapped[bool] = mapped_column(Boolean, default=False)   # bill manufacturer (UC-5)
    repeat_failure: Mapped[bool] = mapped_column(Boolean, default=False)  # chronic asset (UC-6)
    multi_visit: Mapped[bool] = mapped_column(Boolean, default=False)   # parent of job_visits (FR-2.5)
    route_seq: Mapped[int | None] = mapped_column(Integer, nullable=True)  # position in tech route (FR-4.3)
    # outcome fields (used by history for ML training + analytics)
    actual_duration_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fixed_first_time: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)


class WorkOrderSkill(Base):
    __tablename__ = "work_order_skills"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    work_order_id: Mapped[str] = mapped_column(ForeignKey("work_orders.id"))
    skill_id: Mapped[str] = mapped_column(ForeignKey("skills.id"))
    min_level: Mapped[int] = mapped_column(Integer, default=3)
    mandatory: Mapped[bool] = mapped_column(Boolean, default=True)


class WorkOrderPart(Base):
    __tablename__ = "work_order_parts"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    work_order_id: Mapped[str] = mapped_column(ForeignKey("work_orders.id"))
    part_id: Mapped[str] = mapped_column(ForeignKey("parts.id"))
    qty: Mapped[int] = mapped_column(Integer, default=1)
    source: Mapped[str] = mapped_column(String, default="predicted")  # predicted|confirmed


class WOStatusHistory(Base):
    __tablename__ = "wo_status_history"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    work_order_id: Mapped[str] = mapped_column(ForeignKey("work_orders.id"))
    from_status: Mapped[str] = mapped_column(String, default="")
    to_status: Mapped[str] = mapped_column(String, default="")
    actor_type: Mapped[str] = mapped_column(String, default="system")  # ai|dispatcher|technician|customer|system
    actor_id: Mapped[str] = mapped_column(String, default="")
    reason: Mapped[str] = mapped_column(Text, default="")
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class ServiceReport(Base):
    __tablename__ = "service_reports"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    work_order_id: Mapped[str] = mapped_column(ForeignKey("work_orders.id"))
    technician_id: Mapped[str] = mapped_column(ForeignKey("technicians.id"))
    work_performed: Mapped[str] = mapped_column(Text, default="")
    diagnosis: Mapped[str] = mapped_column(Text, default="")
    time_on_site_min: Mapped[int] = mapped_column(Integer, default=0)
    signature_url: Mapped[str] = mapped_column(String, default="")
    ai_drafted: Mapped[bool] = mapped_column(Boolean, default=False)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class WOAttachment(Base):
    __tablename__ = "wo_attachments"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    work_order_id: Mapped[str] = mapped_column(ForeignKey("work_orders.id"))
    kind: Mapped[str] = mapped_column(String, default="photo")  # photo|doc|signature
    url: Mapped[str] = mapped_column(String, default="")
    uploaded_by: Mapped[str] = mapped_column(String, default="")
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


# ---------------------------------------------------------------------------
# AI & dispatch domain (the differentiator)
# ---------------------------------------------------------------------------
class AIRecommendation(Base):
    __tablename__ = "ai_recommendations"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    work_order_id: Mapped[str] = mapped_column(ForeignKey("work_orders.id"))
    recommended_tech_id: Mapped[str | None] = mapped_column(ForeignKey("technicians.id"), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    objective_breakdown: Mapped[str] = mapped_column(Text, default="{}")  # JSON
    explanation_text: Mapped[str] = mapped_column(Text, default="")
    model_versions: Mapped[str] = mapped_column(Text, default="{}")  # JSON
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class AIRecCandidate(Base):
    __tablename__ = "ai_rec_candidates"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    recommendation_id: Mapped[str] = mapped_column(ForeignKey("ai_recommendations.id"))
    technician_id: Mapped[str] = mapped_column(ForeignKey("technicians.id"))
    rank: Mapped[int] = mapped_column(Integer, default=1)
    score: Mapped[float] = mapped_column(Float, default=0.0)
    reason_not_chosen: Mapped[str] = mapped_column(Text, default="")
    travel_min: Mapped[float] = mapped_column(Float, default=0.0)
    skill_match: Mapped[float] = mapped_column(Float, default=0.0)
    load_pct: Mapped[float] = mapped_column(Float, default=0.0)


class DispatchDecision(Base):
    __tablename__ = "dispatch_decisions"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    work_order_id: Mapped[str] = mapped_column(ForeignKey("work_orders.id"))
    recommendation_id: Mapped[str | None] = mapped_column(ForeignKey("ai_recommendations.id"), nullable=True)
    final_tech_id: Mapped[str] = mapped_column(ForeignKey("technicians.id"))
    decision_mode: Mapped[str] = mapped_column(String, default="auto_commit")  # auto_commit|approved|overridden|manual
    overridden: Mapped[bool] = mapped_column(Boolean, default=False)
    override_reason: Mapped[str] = mapped_column(Text, default="")
    decided_by: Mapped[str] = mapped_column(String, default="ai")  # ai|dispatcher
    decided_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class DispatchEvent(Base):
    __tablename__ = "dispatch_events"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    work_order_id: Mapped[str | None] = mapped_column(ForeignKey("work_orders.id"), nullable=True)
    event_type: Mapped[str] = mapped_column(String)
    payload: Mapped[str] = mapped_column(Text, default="{}")  # JSON
    impact: Mapped[str] = mapped_column(Text, default="{}")   # JSON
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class CustomerFeedback(Base):
    __tablename__ = "customer_feedback"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    work_order_id: Mapped[str] = mapped_column(ForeignKey("work_orders.id"))
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.id"))
    rating: Mapped[int] = mapped_column(Integer, default=5)
    comment: Mapped[str] = mapped_column(Text, default="")
    sentiment: Mapped[float] = mapped_column(Float, default=0.0)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class PredictionLog(Base):
    __tablename__ = "predictions_log"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    model_name: Mapped[str] = mapped_column(String)
    model_version: Mapped[str] = mapped_column(String, default="poc-1")
    work_order_id: Mapped[str | None] = mapped_column(ForeignKey("work_orders.id"), nullable=True)
    input_features: Mapped[str] = mapped_column(Text, default="{}")
    output: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    actor: Mapped[str] = mapped_column(String, default="system")
    action: Mapped[str] = mapped_column(String)
    entity_type: Mapped[str] = mapped_column(String, default="")
    entity_id: Mapped[str] = mapped_column(String, default="")
    before: Mapped[str] = mapped_column(Text, default="{}")
    after: Mapped[str] = mapped_column(Text, default="{}")
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


# ---------------------------------------------------------------------------
# Extended domain (multi-visit, warranty, notifications, checklists)
# ---------------------------------------------------------------------------
class JobVisit(Base):
    """Child visit of a multi-day/multi-visit work order (FR-2.5)."""
    __tablename__ = "job_visits"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    work_order_id: Mapped[str] = mapped_column(ForeignKey("work_orders.id"))
    visit_no: Mapped[int] = mapped_column(Integer, default=1)
    label: Mapped[str] = mapped_column(String, default="")  # survey | install | inspection
    technician_id: Mapped[str | None] = mapped_column(ForeignKey("technicians.id"), nullable=True)
    required_skill: Mapped[str] = mapped_column(String, default="")
    scheduled_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    scheduled_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String, default="planned")
    notes: Mapped[str] = mapped_column(Text, default="")


class Warranty(Base):
    """Asset warranty coverage (FR-1.4) — drives billing routing (UC-5)."""
    __tablename__ = "warranties"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id"))
    type: Mapped[str] = mapped_column(String, default="manufacturer")  # manufacturer|extended|service_plan
    covers: Mapped[str] = mapped_column(Text, default="parts,labor")
    start_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    end_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Notification(Base):
    """Outbound message across a (simulated) channel (FR-10.x, FR-11.6)."""
    __tablename__ = "notifications"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    work_order_id: Mapped[str | None] = mapped_column(ForeignKey("work_orders.id"), nullable=True)
    recipient_type: Mapped[str] = mapped_column(String, default="customer")  # customer|technician|manager
    recipient_id: Mapped[str] = mapped_column(String, default="")
    recipient_name: Mapped[str] = mapped_column(String, default="")
    channel: Mapped[str] = mapped_column(String, default="sms")  # sms|email|whatsapp|app|push
    kind: Mapped[str] = mapped_column(String, default="info")  # confirmation|eta|delay|emergency|feedback
    subject: Mapped[str] = mapped_column(String, default="")
    body: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String, default="sent")  # queued|sent|delivered
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class WOChecklistResult(Base):
    """Per-job dynamic checklist result (FR-9.4)."""
    __tablename__ = "wo_checklist_results"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    work_order_id: Mapped[str] = mapped_column(ForeignKey("work_orders.id"))
    checklist_item: Mapped[str] = mapped_column(String)
    result: Mapped[str] = mapped_column(String, default="na")  # pass|fail|na
    note: Mapped[str] = mapped_column(Text, default="")
