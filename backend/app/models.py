"""ORM models — mirror of docs/03_data_model.md.

All timestamps are timezone-aware UTC (bug-prevention rule #1). UUID primary
keys are generated in Python (uuid4) for portability. JSONB / TIMESTAMPTZ are
the Postgres-native column types the design specifies.
"""
from __future__ import annotations

import uuid
from datetime import datetime, time, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Double,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    Time,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


def _uuid() -> uuid.UUID:
    return uuid.uuid4()


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# --- Auth -------------------------------------------------------------------
class User(Base):
    __tablename__ = "users"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str] = mapped_column(Text, nullable=False)  # dispatcher | technician | admin
    technician_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))  # link for technician logins
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


# --- Reference / taxonomy ---------------------------------------------------
class Skill(Base):
    __tablename__ = "skills"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    code: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(Text, nullable=False)  # fiber|enterprise|tower|core|power|general


class PartsCatalog(Base):
    __tablename__ = "parts_catalog"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    code: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str | None] = mapped_column(Text)


class SLAPolicy(Base):
    __tablename__ = "sla_policies"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    customer_tier: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[str] = mapped_column(Text, nullable=False)  # P1|P2|P3|P4
    response_mins: Mapped[int] = mapped_column(Integer, nullable=False)
    restore_mins: Mapped[int] = mapped_column(Integer, nullable=False)
    __table_args__ = (UniqueConstraint("customer_tier", "priority", name="uq_sla_tier_priority"),)


class CriticalityWeight(Base):
    __tablename__ = "criticality_weights"
    customer_tier: Mapped[str] = mapped_column(Text, primary_key=True)
    weight: Mapped[float] = mapped_column(Numeric(3, 2), nullable=False)


# --- Customers & sites ------------------------------------------------------
class Customer(Base):
    __tablename__ = "customers"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    tier: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class Site(Base):
    __tablename__ = "sites"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    customer_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("customers.id"), nullable=False)
    address: Mapped[str] = mapped_column(Text, nullable=False)
    zone: Mapped[str] = mapped_column(Text, nullable=False)
    lat: Mapped[float] = mapped_column(Double, nullable=False)
    lng: Mapped[float] = mapped_column(Double, nullable=False)
    equipment: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    downstream_customers: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    is_backhaul: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


# --- Technicians ------------------------------------------------------------
class Technician(Base):
    __tablename__ = "technicians"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    zone: Mapped[str] = mapped_column(Text, nullable=False)
    home_lat: Mapped[float] = mapped_column(Double, nullable=False)
    home_lng: Mapped[float] = mapped_column(Double, nullable=False)
    shift_start: Mapped[time] = mapped_column(Time, nullable=False)
    shift_end: Mapped[time] = mapped_column(Time, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    ftf_rate: Mapped[float] = mapped_column(Numeric(4, 3), nullable=False, default=0.800)
    tech_ftf: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    avg_rating: Mapped[float] = mapped_column(Numeric(3, 2), nullable=False, default=4.00)
    sla_hit_rate: Mapped[float] = mapped_column(Numeric(4, 3), nullable=False, default=0.850)
    cur_lat: Mapped[float | None] = mapped_column(Double)
    cur_lng: Mapped[float | None] = mapped_column(Double)
    cur_pos_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class TechnicianSkill(Base):
    __tablename__ = "technician_skills"
    technician_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("technicians.id"), primary_key=True)
    skill_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("skills.id"), primary_key=True)
    certified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    proficiency: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    cert_expiry: Mapped[Date | None] = mapped_column(Date)
    last_performed: Mapped[Date | None] = mapped_column(Date)
    __table_args__ = (CheckConstraint("proficiency BETWEEN 1 AND 5", name="ck_proficiency_range"),)


class VanInventory(Base):
    __tablename__ = "van_inventory"
    technician_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("technicians.id"), primary_key=True)
    part_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("parts_catalog.id"), primary_key=True)
    qty: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


# --- Work orders ------------------------------------------------------------
class WorkOrder(Base):
    __tablename__ = "work_orders"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    site_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("sites.id"), nullable=False)
    source_channel: Mapped[str] = mapped_column(Text, nullable=False)  # web|ivr|email|chatbot|noc
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="received")
    understanding: Mapped[dict | None] = mapped_column(JSONB)
    overall_confidence: Mapped[float | None] = mapped_column(Numeric(4, 3))
    routing_decision: Mapped[str | None] = mapped_column(Text)
    parent_incident_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    idempotency_key: Mapped[str | None] = mapped_column(Text, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    understood_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (
        Index("idx_wo_status", "status"),
        Index("idx_wo_parent", "parent_incident_id"),
    )


# --- Network alarms (synthetic, for correlation demo) -----------------------
class NetworkAlarm(Base):
    __tablename__ = "network_alarms"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    alarm_type: Mapped[str] = mapped_column(Text, nullable=False)  # OLT_DOWN|FIBER_BREAK|POWER_FAIL|LOS|TOWER_RF
    zone: Mapped[str] = mapped_column(Text, nullable=False)
    site_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("sites.id"))
    raised_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    cleared: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


# --- Assignments (state machine) -------------------------------------------
class Assignment(Base):
    __tablename__ = "assignments"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    work_order_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("work_orders.id"), nullable=False)
    technician_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("technicians.id"), nullable=False)
    state: Mapped[str] = mapped_column(Text, nullable=False, default="proposed")
    scheduled_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    scheduled_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    eta_mins: Mapped[int | None] = mapped_column(Integer)
    dispatch_score: Mapped[float | None] = mapped_column(Numeric(5, 4))
    confidence: Mapped[float | None] = mapped_column(Numeric(4, 3))
    reason: Mapped[str | None] = mapped_column(Text)
    is_override: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )
    __table_args__ = (
        Index("idx_assign_tech_state", "technician_id", "state"),
        Index(
            "uq_active_slot",
            "technician_id",
            "scheduled_start",
            unique=True,
            postgresql_where=text(
                "state IN ('proposed','notified','accepted','en_route','on_site')"
            ),
        ),
    )


# --- Disruptions & reschedules ---------------------------------------------
class DisruptionEvent(Base):
    __tablename__ = "disruption_events"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    type: Mapped[str] = mapped_column(Text, nullable=False)  # emergency|delay|absence|overrun|cancel|declined|traffic
    technician_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("technicians.id"))
    work_order_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("work_orders.id"))
    impact_level: Mapped[str] = mapped_column(Text, nullable=False)  # low|medium|high
    payload: Mapped[dict | None] = mapped_column(JSONB)
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    resolved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class RescheduleRun(Base):
    __tablename__ = "reschedule_runs"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    event_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("disruption_events.id"))
    options: Mapped[dict] = mapped_column(JSONB, nullable=False)
    applied_option: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    applied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


# --- Outcomes (learning loop) ----------------------------------------------
class Outcome(Base):
    __tablename__ = "outcomes"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    assignment_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("assignments.id"), nullable=False)
    first_time_fix: Mapped[bool | None] = mapped_column(Boolean)
    actual_duration_mins: Mapped[int | None] = mapped_column(Integer)
    estimated_duration_mins: Mapped[int | None] = mapped_column(Integer)
    sla_met: Mapped[bool | None] = mapped_column(Boolean)
    customer_rating: Mapped[float | None] = mapped_column(Numeric(3, 2))
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


# --- Audit (compliance) -----------------------------------------------------
class DecisionAudit(Base):
    __tablename__ = "decision_audit"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    agent: Mapped[str] = mapped_column(Text, nullable=False)  # understanding|dispatch|reschedule
    work_order_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    actor: Mapped[str | None] = mapped_column(Text)
    inputs: Mapped[dict | None] = mapped_column(JSONB)
    scores: Mapped[dict | None] = mapped_column(JSONB)
    chosen: Mapped[dict | None] = mapped_column(JSONB)
    action: Mapped[str | None] = mapped_column(Text)  # auto|confirmed|overridden|applied
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
