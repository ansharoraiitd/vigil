from __future__ import annotations

import json
from dataclasses import asdict

from sqlalchemy.orm import Session

from app.data import SIMULATION_SEED
from app.data.synthetic_patients import all_cases
from app.database import Base, SessionLocal, engine
from app.models import Patient, SimulationState
from app.services.audit import log_event
from app.services.simulation import get_state, record_assessment, snapshot_vitals
from app.services.triage import apply_result_to_patient, assess_patient


def reset_database() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_db(db)
        db.commit()
    finally:
        db.close()


def seed_db(db: Session) -> None:
    state = SimulationState(id=1, sim_minute=0, monitoring=False, surge_active=False, seed=SIMULATION_SEED, queue_pressure=1.0)
    db.add(state)
    db.flush()

    log_event(db, "system", "Database initialized with synthetic cohort (prototype, not real patients).", sim_minute=0)

    for case in all_cases():
        det = [ {"at_wait_minutes": s.at_wait_minutes, "vitals": asdict(s.vitals), "note": s.note} for s in case.deterioration]
        p = Patient(
            display_id=case.display_id,
            case_key=case.case_key,
            name=case.name,
            age=case.age,
            sex=case.sex,
            chief_complaint=case.chief_complaint,
            complaint_category=case.complaint_category,
            symptoms_json=json.dumps(case.symptoms),
            history_available=case.history_available,
            history_notes=case.history_notes,
            medical_history_json=json.dumps(case.medical_history),
            voice_message_transcript=case.voice_message_transcript,
            data_reliability=case.data_reliability,
            notes=case.notes,
            status=case.initial_status,
            is_surge_only=case.is_surge_only,
            demo_highlight=case.demo_highlight,
            arrival_minute=0 if case.initial_status != "held" else 0,
            wait_start_minute=(-case.initial_wait_minutes) if case.initial_status == "waiting" else None,
            deterioration_json=json.dumps(det),
            temperature_c=case.vitals.temperature_c,
            heart_rate=case.vitals.heart_rate,
            respiratory_rate=case.vitals.respiratory_rate,
            sbp=case.vitals.sbp,
            dbp=case.vitals.dbp,
            spo2=case.vitals.spo2,
            pain_score=case.vitals.pain_score,
            mental_status=case.vitals.mental_status,
            observed_distress=case.vitals.observed_distress,
        )
        db.add(p)
        db.flush()

        result = assess_patient(p)
        apply_result_to_patient(p, result, is_original=True)
        record_assessment(db, p, result, "initial", 0)
        snapshot_vitals(db, p, 0, "seed vitals")

        log_event(
            db,
            "patient_arrival" if p.status != "held" else "seed",
            f"{p.display_id} loaded ({p.status}): {p.chief_complaint}",
            patient_id=p.id,
            sim_minute=0,
        )
        log_event(
            db,
            "initial_assessment",
            f"Initial assessment {p.display_id}: Level {result.acuity}, confidence {result.confidence}%.",
            patient_id=p.id,
            sim_minute=0,
        )
        log_event(
            db,
            "vigil_recommendation",
            f"Vigil recommends Level {result.acuity} for {p.display_id}. Original recommendation is retained even if later overridden.",
            patient_id=p.id,
            sim_minute=0,
        )

        if p.status == "waiting":
            p.clinician_decision = "accepted"
            p.clinician_acuity = result.acuity
            log_event(
                db,
                "clinician_confirmation",
                f"Seed: clinician accepted Level {result.acuity} for {p.display_id}; patient in waiting room.",
                patient_id=p.id,
                sim_minute=0,
            )

    log_event(
        db,
        "system",
        "Seed complete. Continuous monitoring is available for waiting patients. Vigil recommends. Humans decide.",
        sim_minute=0,
    )
    get_state(db)
