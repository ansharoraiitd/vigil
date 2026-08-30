from __future__ import annotations

import json

from app.models import Assessment, AuditEvent, Patient, SimulationState, VitalEvent
from app.services.queue import effective_acuity, wait_minutes


def patient_summary(p: Patient, sim_minute: int, surge: bool) -> dict:
    wait = wait_minutes(p, sim_minute)
    display_wait = wait
    if surge and p.status == "waiting":
        display_wait = int(wait * 1.15)  # modest extra delay from overcrowding (prototype)
    return {
        "id": p.id,
        "display_id": p.display_id,
        "case_key": p.case_key,
        "name": p.name,
        "age": p.age,
        "sex": p.sex,
        "chief_complaint": p.chief_complaint,
        "complaint_category": p.complaint_category,
        "symptoms": json.loads(p.symptoms_json or "[]"),
        "history_available": p.history_available,
        "history_notes": p.history_notes,
        "medical_history": json.loads(p.medical_history_json or "[]"),
        "voice_message_transcript": p.voice_message_transcript,
        "data_reliability": p.data_reliability,
        "notes": p.notes,
        "status": p.status,
        "is_surge_only": p.is_surge_only,
        "demo_highlight": p.demo_highlight,
        "wait_minutes": display_wait,
        "true_wait_minutes": wait,
        "vitals": {
            "temperature_c": p.temperature_c,
            "heart_rate": p.heart_rate,
            "respiratory_rate": p.respiratory_rate,
            "sbp": p.sbp,
            "dbp": p.dbp,
            "spo2": p.spo2,
            "pain_score": p.pain_score,
            "mental_status": p.mental_status,
            "observed_distress": p.observed_distress,
        },
        "original_vigil_acuity": p.original_vigil_acuity,
        "original_vigil_score": p.original_vigil_score,
        "original_vigil_explanation": p.original_vigil_explanation,
        "ml_acuity": p.ml_acuity,
        "ml_probabilities": json.loads(p.ml_probabilities_json or "{}"),
        "ml_confidence": p.ml_confidence,
        "current_vigil_acuity": p.current_vigil_acuity,
        "current_vigil_score": p.current_vigil_score,
        "current_confidence": p.current_confidence,
        "current_confidence_label": p.current_confidence_label,
        "current_explanation": p.current_explanation,
        "current_recommended_action": p.current_recommended_action,
        "risk_factors": json.loads(p.risk_factors_json or "[]"),
        "uncertainty_reasons": json.loads(p.uncertainty_json or "[]"),
        "risk_trend": p.risk_trend,
        "clinician_decision": p.clinician_decision,
        "clinician_acuity": p.clinician_acuity,
        "override_reason": p.override_reason,
        "clinician_note": p.clinician_note,
        "effective_acuity": effective_acuity(p),
        "recheck_now": p.recheck_now,
        "recheck_explanation": p.recheck_explanation,
        "alert_changes": json.loads(p.alert_changes_json or "[]"),
        "has_active_alert": any(
            not a.acknowledged for a in p.alerts
        ) if hasattr(p, 'alerts') and p.alerts else False,
        "synthetic": True,
        "disclaimer": "Synthetic prototype data. Not a real patient. Scoring is not clinically validated.",
    }


def patient_detail(p: Patient, sim_minute: int, surge: bool) -> dict:
    data = patient_summary(p, sim_minute, surge)
    assessments = sorted(p.assessments, key=lambda a: (a.sim_minute, a.id))
    vitals = sorted(p.vital_events, key=lambda v: (v.sim_minute, v.id))
    audits = sorted(p.audit_events, key=lambda e: (e.sim_minute, e.id))
    data["assessments"] = [_assessment(a) for a in assessments]
    data["vital_timeline"] = [_vital(v) for v in vitals]
    data["audit"] = [_audit(e) for e in audits]
    data["alerts"] = [
        {
            "id": a.id,
            "patient_id": a.patient_id,
            "sim_minute": a.sim_minute,
            "alert_type": a.alert_type,
            "message": a.message,
            "severity": a.severity,
            "acknowledged": a.acknowledged,
            "acknowledged_by": a.acknowledged_by,
            "acknowledged_at_minute": a.acknowledged_at_minute,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        }
        for a in sorted(p.alerts, key=lambda a: (a.sim_minute, a.id), reverse=True)
    ] if hasattr(p, 'alerts') and p.alerts is not None else []
    return data


def _assessment(a: Assessment) -> dict:
    return {
        "id": a.id,
        "sim_minute": a.sim_minute,
        "kind": a.kind,
        "ml_acuity": a.ml_acuity,
        "ml_probabilities": json.loads(a.ml_probabilities_json or "{}"),
        "ml_confidence": a.ml_confidence,
        "acuity": a.acuity,
        "score": a.score,
        "confidence": a.confidence,
        "confidence_label": a.confidence_label,
        "explanation": a.explanation,
        "recommended_action": a.recommended_action,
        "risk_factors": json.loads(a.risk_factors_json or "[]"),
        "uncertainty_reasons": json.loads(a.uncertainty_json or "[]"),
        "vitals": json.loads(a.vitals_json or "{}"),
    }


def _vital(v: VitalEvent) -> dict:
    return {
        "id": v.id,
        "sim_minute": v.sim_minute,
        "temperature_c": v.temperature_c,
        "heart_rate": v.heart_rate,
        "respiratory_rate": v.respiratory_rate,
        "sbp": v.sbp,
        "dbp": v.dbp,
        "spo2": v.spo2,
        "pain_score": v.pain_score,
        "mental_status": v.mental_status,
        "observed_distress": v.observed_distress,
        "note": v.note,
    }


def _audit(e: AuditEvent) -> dict:
    return {
        "id": e.id,
        "patient_id": e.patient_id,
        "sim_minute": e.sim_minute,
        "event_type": e.event_type,
        "message": e.message,
        "payload": json.loads(e.payload_json or "{}"),
        "created_at": e.created_at.isoformat() if e.created_at else None,
    }


def sim_public(s: SimulationState) -> dict:
    return {
        "sim_minute": s.sim_minute,
        "monitoring": s.monitoring,
        "surge_active": s.surge_active,
        "seed": s.seed,
        "queue_pressure": s.queue_pressure,
        "clock_label": _clock(s.sim_minute),
    }


def _clock(minute: int) -> str:
    h = 8 + (minute // 60)
    m = minute % 60
    return f"{h:02d}:{m:02d}"
