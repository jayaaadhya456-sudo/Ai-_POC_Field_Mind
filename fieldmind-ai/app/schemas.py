"""Pydantic request/response models for the public API (06-API-Design.md)."""
from __future__ import annotations

from pydantic import BaseModel, Field


class CreateRequest(BaseModel):
    customer_id: str | None = None
    location_id: str | None = None
    asset_id: str | None = None
    channel: str = "app"
    raw_text: str = Field(..., min_length=3)
    vertical: str | None = None


class TriageRequest(BaseModel):
    raw_text: str = Field(..., min_length=3)
    customer_id: str | None = None
    asset_id: str | None = None
    vertical: str | None = None


class BestTechRequest(BaseModel):
    work_order_id: str
    constraints: dict | None = None
    weights: dict | None = None


class AssignRequest(BaseModel):
    technician_id: str
    mode: str = "approved"  # approved|manual


class OverrideRequest(BaseModel):
    technician_id: str
    reason: str = Field(..., min_length=3)


class FeedbackRequest(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    comment: str = ""


class RescheduleRequest(BaseModel):
    preferred_windows: list[str] = []


class StatusRequest(BaseModel):
    status: str
    location: dict | None = None


class ReportRequest(BaseModel):
    work_performed: str = ""
    diagnosis: str = ""
    parts_used: list[dict] = []
    checklist: list[dict] = []
    notes: str = ""
    signature_data_url: str = ""
    ai_assist: bool = False


class PartsRequest(BaseModel):
    part_sku: str
    qty: int = 1
    urgency: str = "today"


class AssistantQuery(BaseModel):
    query: str


class PredictEtaRequest(BaseModel):
    technician_id: str
    destination: dict  # {lat, lng}


class ReoptimizeRequest(BaseModel):
    scope: str = "region"
    region: str | None = None
    trigger: str = "manual"
    weights: dict | None = None


class ForecastRequest(BaseModel):
    region: str = "north"
    skill: str = ""
    horizon_days: int = 7


class DisruptionRequest(BaseModel):
    type: str  # traffic_incident|sick_leave|emergency|reschedule
    region: str | None = None
    raw_text: str | None = None  # for emergency


class WeightsConfig(BaseModel):
    travel: float | None = None
    sla: float | None = None
    balance: float | None = None
    cost: float | None = None
    skill: float | None = None
    continuity: float | None = None
