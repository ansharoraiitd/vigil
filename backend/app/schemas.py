from __future__ import annotations

from pydantic import BaseModel, Field


class DecisionIn(BaseModel):
    action: str = Field(description="accept | override")
    acuity: int | None = None
    reason: str | None = None
    note: str | None = None


class AdvanceIn(BaseModel):
    minutes: int = 1


class PatientIntakeIn(BaseModel):
    name: str
    age: int
    sex: str = "U"
    chief_complaint: str
    complaint_category: str = "other"
    symptoms: list[str] = Field(default_factory=list)
    history_available: bool = True
    history_notes: str = ""
    medical_history: list[str] = Field(default_factory=list)
    temperature_c: float | None = None
    heart_rate: int | None = None
    respiratory_rate: int | None = None
    sbp: int | None = None
    dbp: int | None = None
    spo2: float | None = None
    pain_score: int = 0
    mental_status: str = "alert"
    observed_distress: str = "none"
    data_reliability: str = "reliable"


class PatientAlertIn(BaseModel):
    alert_type: str = Field(default="note", description="note | symptom_update | pain_increase | assistance")
    message: str = ""
    severity: str = Field(default="informational", description="urgent | informational")


class AlertAcknowledgeIn(BaseModel):
    acknowledged_by: str = "clinician"
