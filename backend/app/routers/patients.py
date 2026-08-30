from __future__ import annotations

import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Patient, Assessment
from app.schemas import DecisionIn, PatientIntakeIn
from app.serializers import patient_detail, patient_summary, _audit
from app.services.audit import log_event
from app.services.simulation import get_state
from app.services.queue import queue_sort_key
from app.services.triage import assess_patient, apply_result_to_patient, vitals_dict

router = APIRouter(prefix="/api/patients", tags=["patients"])

@router.get("")
def get_queue(db: Session = Depends(get_db)):
    state = get_state(db)
    patients = db.query(Patient).filter(
        Patient.status.in_(["intake", "waiting"])
    ).all()
    
    patients.sort(key=lambda p: queue_sort_key(p, state.sim_minute, state.surge_active))
    
    summaries = [patient_summary(p, state.sim_minute, state.surge_active) for p in patients]
    
    waiting = sum(1 for p in patients if p.status == "waiting")
    intake = sum(1 for p in patients if p.status == "intake")
    critical = sum(1 for p in summaries if p["effective_acuity"] <= 2)
    urgent = sum(1 for p in summaries if p["effective_acuity"] == 3)
    recheck_now = sum(1 for p in patients if p.recheck_now)
    
    waits = [s["wait_minutes"] for s in summaries if s["status"] == "waiting"]
    avg_wait = sum(waits) / len(waits) if waits else 0
    longest_wait = max(waits) if waits else 0
    
    metrics = {
        "patients_waiting": waiting,
        "intake_pending": intake,
        "critical": critical,
        "urgent": urgent,
        "recheck_now": recheck_now,
        "average_wait": int(avg_wait),
        "longest_wait": longest_wait,
        "surge_active": state.surge_active,
        "queue_pressure": state.queue_pressure,
        "sim_minute": state.sim_minute,
        "monitoring": state.monitoring,
    }
    
    return {"patients": summaries, "metrics": metrics}

@router.get("/{patient_id}")
def get_patient(patient_id: int, db: Session = Depends(get_db)):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    state = get_state(db)
    return patient_detail(patient, state.sim_minute, state.surge_active)

@router.get("/{patient_id}/audit")
def get_patient_audit(patient_id: int, db: Session = Depends(get_db)):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    audits = sorted(patient.audit_events, key=lambda e: (e.sim_minute, e.id))
    return [_audit(e) for e in audits]

@router.post("/{patient_id}/decision")
def make_decision(patient_id: int, body: DecisionIn, db: Session = Depends(get_db)):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    state = get_state(db)
    
    if body.action == "override":
        if not body.reason:
            raise HTTPException(status_code=400, detail="Override reason is required")
        patient.clinician_decision = "overridden"
        patient.clinician_acuity = body.acuity
        patient.override_reason = body.reason
        patient.clinician_note = body.note
        
        log_event(
            db,
            "clinician_override",
            f"Clinician overrode Vigil recommendation to Level {body.acuity}. Reason: {body.reason}",
            patient_id=patient.id,
            sim_minute=state.sim_minute,
            payload={"acuity": body.acuity, "reason": body.reason, "note": body.note}
        )
        
        if patient.status == "intake":
            patient.status = "waiting"
            patient.wait_start_minute = state.sim_minute
            
    elif body.action == "accept":
        patient.clinician_decision = "accepted"
        patient.clinician_acuity = patient.current_vigil_acuity
        patient.clinician_note = body.note
        
        log_event(
            db,
            "clinician_accept",
            "Clinician accepted Vigil recommendation.",
            patient_id=patient.id,
            sim_minute=state.sim_minute,
            payload={"acuity": patient.current_vigil_acuity, "note": body.note}
        )
        
        if patient.status == "intake":
            patient.status = "waiting"
            patient.wait_start_minute = state.sim_minute
            
    else:
        raise HTTPException(status_code=400, detail="Invalid action")
        
    db.commit()
    db.refresh(patient)
    return patient_detail(patient, state.sim_minute, state.surge_active)

@router.post("/{patient_id}/reassess")
def reassess_patient(patient_id: int, db: Session = Depends(get_db)):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
        
    state = get_state(db)
    
    result = assess_patient(patient)
    apply_result_to_patient(patient, result, is_original=False)
    
    a = Assessment(
        patient_id=patient.id,
        sim_minute=state.sim_minute,
        kind="reassess",
        acuity=result.acuity,
        score=result.score,
        confidence=result.confidence,
        confidence_label=result.confidence_label,
        explanation=result.explanation,
        recommended_action=result.recommended_action,
        risk_factors_json=patient.risk_factors_json,
        uncertainty_json=patient.uncertainty_json,
        vitals_json=json.dumps(vitals_dict(patient))
    )
    db.add(a)
    
    patient.recheck_now = False
    patient.recheck_explanation = None
    patient.last_reassess_minute = state.sim_minute
    
    log_event(
        db,
        "clinician_reassess",
        f"Clinician reassessed patient. New acuity: Level {result.acuity}",
        patient_id=patient.id,
        sim_minute=state.sim_minute,
        payload={"acuity": result.acuity}
    )
    
    db.commit()
    db.refresh(patient)
    return patient_detail(patient, state.sim_minute, state.surge_active)


@router.post("")
def create_patient(body: PatientIntakeIn, db: Session = Depends(get_db)):
    """Create a new patient via the intake form with medical history."""
    state = get_state(db)

    # Generate next display ID
    last = db.query(Patient).order_by(Patient.id.desc()).first()
    next_num = (last.id if last else 0) + 1
    display_id = f"VIG-{next_num:03d}"

    p = Patient(
        display_id=display_id,
        case_key="manual_intake",
        name=body.name,
        age=body.age,
        sex=body.sex,
        chief_complaint=body.chief_complaint,
        complaint_category=body.complaint_category,
        symptoms_json=json.dumps(body.symptoms),
        history_available=body.history_available,
        history_notes=body.history_notes,
        medical_history_json=json.dumps(body.medical_history),
        data_reliability=body.data_reliability,
        notes="Manual intake via patient form",
        status="intake",
        is_surge_only=False,
        demo_highlight=False,
        arrival_minute=state.sim_minute,
        temperature_c=body.temperature_c,
        heart_rate=body.heart_rate,
        respiratory_rate=body.respiratory_rate,
        sbp=body.sbp,
        dbp=body.dbp,
        spo2=body.spo2,
        pain_score=body.pain_score,
        mental_status=body.mental_status,
        observed_distress=body.observed_distress,
    )
    db.add(p)
    db.flush()

    from app.services.simulation import record_assessment, snapshot_vitals
    from app.services.triage import assess_patient as run_triage, apply_result_to_patient, vitals_dict as get_vitals

    result = run_triage(p)
    apply_result_to_patient(p, result, is_original=True)
    record_assessment(db, p, result, "initial", state.sim_minute)
    snapshot_vitals(db, p, state.sim_minute, "manual intake")

    log_event(
        db,
        "patient_arrival",
        f"{p.display_id} arrived via manual intake — {p.chief_complaint}",
        patient_id=p.id,
        sim_minute=state.sim_minute,
    )
    log_event(
        db,
        "initial_assessment",
        f"Initial assessment {p.display_id}: Level {result.acuity}, confidence {result.confidence}%.",
        patient_id=p.id,
        sim_minute=state.sim_minute,
    )
    log_event(
        db,
        "vigil_recommendation",
        f"Vigil recommends Level {result.acuity} for {p.display_id}.",
        patient_id=p.id,
        sim_minute=state.sim_minute,
        payload=result.as_dict(),
    )

    db.commit()
    db.refresh(p)
    return patient_detail(p, state.sim_minute, state.surge_active)
