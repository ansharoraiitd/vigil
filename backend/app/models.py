from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SimulationState(Base):
    __tablename__ = "simulation_state"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sim_minute: Mapped[int] = mapped_column(Integer, default=0)
    monitoring: Mapped[bool] = mapped_column(Boolean, default=False)
    surge_active: Mapped[bool] = mapped_column(Boolean, default=False)
    seed: Mapped[int] = mapped_column(Integer, default=2026)
    queue_pressure: Mapped[float] = mapped_column(Float, default=1.0)
    notes: Mapped[str] = mapped_column(Text, default="")


class Patient(Base):
    __tablename__ = "patients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    display_id: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    case_key: Mapped[str] = mapped_column(String(64), index=True)
    name: Mapped[str] = mapped_column(String(128))
    age: Mapped[int] = mapped_column(Integer)
    sex: Mapped[str] = mapped_column(String(8))
    chief_complaint: Mapped[str] = mapped_column(Text)
    complaint_category: Mapped[str] = mapped_column(String(64))
    symptoms_json: Mapped[str] = mapped_column(Text, default="[]")
    history_available: Mapped[bool] = mapped_column(Boolean, default=True)
    history_notes: Mapped[str] = mapped_column(Text, default="")
    medical_history_json: Mapped[str] = mapped_column(Text, default="[]")
    voice_message_transcript: Mapped[str | None] = mapped_column(Text, nullable=True)
    data_reliability: Mapped[str] = mapped_column(String(32), default="reliable")
    notes: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(24), default="held", index=True)
    is_surge_only: Mapped[bool] = mapped_column(Boolean, default=False)
    demo_highlight: Mapped[bool] = mapped_column(Boolean, default=False)

    arrival_minute: Mapped[int] = mapped_column(Integer, default=0)
    wait_start_minute: Mapped[int | None] = mapped_column(Integer, nullable=True)
    last_reassess_minute: Mapped[int] = mapped_column(Integer, default=0)
    applied_deterioration_step: Mapped[int] = mapped_column(Integer, default=0)
    deterioration_json: Mapped[str] = mapped_column(Text, default="[]")

    temperature_c: Mapped[float | None] = mapped_column(Float, nullable=True)
    heart_rate: Mapped[int | None] = mapped_column(Integer, nullable=True)
    respiratory_rate: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sbp: Mapped[int | None] = mapped_column(Integer, nullable=True)
    dbp: Mapped[int | None] = mapped_column(Integer, nullable=True)
    spo2: Mapped[float | None] = mapped_column(Float, nullable=True)
    pain_score: Mapped[int] = mapped_column(Integer, default=0)
    mental_status: Mapped[str] = mapped_column(String(32), default="alert")
    observed_distress: Mapped[str] = mapped_column(String(32), default="none")

    original_vigil_acuity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    original_vigil_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    original_vigil_explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    ml_acuity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ml_probabilities_json: Mapped[str] = mapped_column(Text, default="{}")
    ml_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    
    current_vigil_acuity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    current_vigil_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    current_confidence: Mapped[int | None] = mapped_column(Integer, nullable=True)
    current_confidence_label: Mapped[str | None] = mapped_column(String(32), nullable=True)
    current_explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    current_recommended_action: Mapped[str | None] = mapped_column(Text, nullable=True)
    risk_factors_json: Mapped[str] = mapped_column(Text, default="[]")
    uncertainty_json: Mapped[str] = mapped_column(Text, default="[]")
    risk_trend: Mapped[str] = mapped_column(String(24), default="stable")

    clinician_decision: Mapped[str] = mapped_column(String(24), default="pending")
    clinician_acuity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    override_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    clinician_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    recheck_now: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    recheck_explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    alert_changes_json: Mapped[str] = mapped_column(Text, default="[]")

    assessments: Mapped[list["Assessment"]] = relationship(back_populates="patient", cascade="all, delete-orphan")
    vital_events: Mapped[list["VitalEvent"]] = relationship(back_populates="patient", cascade="all, delete-orphan")
    audit_events: Mapped[list["AuditEvent"]] = relationship(back_populates="patient", cascade="all, delete-orphan")
    alerts: Mapped[list["PatientAlert"]] = relationship(back_populates="patient", cascade="all, delete-orphan")


class Assessment(Base):
    __tablename__ = "assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), index=True)
    sim_minute: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(String(32))  # initial | monitoring | reassess
    
    ml_acuity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ml_probabilities_json: Mapped[str] = mapped_column(Text, default="{}")
    ml_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    
    acuity: Mapped[int] = mapped_column(Integer)
    score: Mapped[float] = mapped_column(Float)
    confidence: Mapped[int] = mapped_column(Integer)
    confidence_label: Mapped[str] = mapped_column(String(32))
    explanation: Mapped[str] = mapped_column(Text)
    recommended_action: Mapped[str] = mapped_column(Text)
    risk_factors_json: Mapped[str] = mapped_column(Text, default="[]")
    uncertainty_json: Mapped[str] = mapped_column(Text, default="[]")
    vitals_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    patient: Mapped[Patient] = relationship(back_populates="assessments")


class VitalEvent(Base):
    __tablename__ = "vital_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), index=True)
    sim_minute: Mapped[int] = mapped_column(Integer)
    temperature_c: Mapped[float | None] = mapped_column(Float, nullable=True)
    heart_rate: Mapped[int | None] = mapped_column(Integer, nullable=True)
    respiratory_rate: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sbp: Mapped[int | None] = mapped_column(Integer, nullable=True)
    dbp: Mapped[int | None] = mapped_column(Integer, nullable=True)
    spo2: Mapped[float | None] = mapped_column(Float, nullable=True)
    pain_score: Mapped[int] = mapped_column(Integer, default=0)
    mental_status: Mapped[str] = mapped_column(String(32), default="alert")
    observed_distress: Mapped[str] = mapped_column(String(32), default="none")
    note: Mapped[str] = mapped_column(Text, default="")

    patient: Mapped[Patient] = relationship(back_populates="vital_events")


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    patient_id: Mapped[int | None] = mapped_column(ForeignKey("patients.id"), nullable=True, index=True)
    sim_minute: Mapped[int] = mapped_column(Integer, default=0)
    event_type: Mapped[str] = mapped_column(String(48), index=True)
    message: Mapped[str] = mapped_column(Text)
    payload_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    patient: Mapped[Patient | None] = relationship(back_populates="audit_events")


class PatientAlert(Base):
    __tablename__ = "patient_alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), index=True)
    sim_minute: Mapped[int] = mapped_column(Integer, default=0)
    alert_type: Mapped[str] = mapped_column(String(32))  # note | symptom_update | pain_increase | assistance
    message: Mapped[str] = mapped_column(Text, default="")
    severity: Mapped[str] = mapped_column(String(24), default="informational")  # urgent | informational
    acknowledged: Mapped[bool] = mapped_column(Boolean, default=False)
    acknowledged_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    acknowledged_at_minute: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    patient: Mapped[Patient] = relationship(back_populates="alerts")
