from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Patient, PatientAlert
from app.schemas import AlertAcknowledgeIn, PatientAlertIn
from app.serializers import patient_detail
from app.services.audit import log_event
from app.services.simulation import get_state

router = APIRouter(tags=["alerts"])


def _alert_dict(a: PatientAlert) -> dict:
    return {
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


@router.post("/api/patients/{patient_id}/alerts")
def send_patient_alert(patient_id: int, body: PatientAlertIn, db: Session = Depends(get_db)):
    """Patient sends a note/message to the care team via the Vigil wearable interface."""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    state = get_state(db)

    alert = PatientAlert(
        patient_id=patient.id,
        sim_minute=state.sim_minute,
        alert_type=body.alert_type,
        message=body.message,
        severity=body.severity,
    )
    db.add(alert)
    db.flush()

    log_event(
        db,
        "patient_note",
        f"Patient {patient.display_id} sent note ({body.alert_type}): {body.message}",
        patient_id=patient.id,
        sim_minute=state.sim_minute,
        payload={"alert_type": body.alert_type, "severity": body.severity, "message": body.message},
    )

    db.commit()
    db.refresh(patient)
    return patient_detail(patient, state.sim_minute, state.surge_active)


@router.get("/api/patients/{patient_id}/alerts")
def get_patient_alerts(patient_id: int, db: Session = Depends(get_db)):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    alerts = sorted(patient.alerts, key=lambda a: (a.sim_minute, a.id), reverse=True)
    return [_alert_dict(a) for a in alerts]


@router.post("/api/patients/{patient_id}/alerts/{alert_id}/acknowledge")
def acknowledge_alert(patient_id: int, alert_id: int, body: AlertAcknowledgeIn, db: Session = Depends(get_db)):
    alert = db.query(PatientAlert).filter(
        PatientAlert.id == alert_id, PatientAlert.patient_id == patient_id
    ).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    state = get_state(db)

    alert.acknowledged = True
    alert.acknowledged_by = body.acknowledged_by
    alert.acknowledged_at_minute = state.sim_minute

    log_event(
        db,
        "note_acknowledged",
        f"Patient note #{alert.id} for {alert.patient.display_id} acknowledged by {body.acknowledged_by}.",
        patient_id=patient_id,
        sim_minute=state.sim_minute,
        payload={
            "note_id": alert.id,
            "patient_id": patient_id,
            "message": alert.message,
            "sent_minute": alert.sim_minute,
            "acknowledged_at_minute": state.sim_minute,
            "acknowledged_by": body.acknowledged_by,
            "status": "ACKNOWLEDGED",
        },
    )

    db.commit()
    return _alert_dict(alert)


@router.post("/api/wearable/{patient_id}/note")
def wearable_note(patient_id: int, body: PatientAlertIn, db: Session = Depends(get_db)):
    """Patient sends a note through the Vigil wearable interface."""
    return send_patient_alert(patient_id, body, db)
