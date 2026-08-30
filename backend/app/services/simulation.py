from __future__ import annotations

import json
from dataclasses import asdict

from sqlalchemy.orm import Session

from app.data import (
    RECHECK_ACUITY_WORSEN,
    RECHECK_HR_RISE,
    RECHECK_RR_RISE,
    RECHECK_SCORE_DELTA,
    RECHECK_SPO2_DROP,
    SIMULATION_SEED,
)
from app.data.synthetic_patients import VitalPlan, all_cases
from app.models import Assessment, Patient, SimulationState, VitalEvent
from app.services.audit import log_event
from app.services.triage import apply_result_to_patient, assess_patient, vitals_dict


def get_state(db: Session) -> SimulationState:
    state = db.get(SimulationState, 1)
    if state is None:
        state = SimulationState(id=1, sim_minute=0, seed=SIMULATION_SEED)
        db.add(state)
        db.flush()
    return state


def snapshot_vitals(db: Session, patient: Patient, sim_minute: int, note: str = "") -> None:
    db.add(
        VitalEvent(
            patient_id=patient.id,
            sim_minute=sim_minute,
            temperature_c=patient.temperature_c,
            heart_rate=patient.heart_rate,
            respiratory_rate=patient.respiratory_rate,
            sbp=patient.sbp,
            dbp=patient.dbp,
            spo2=patient.spo2,
            pain_score=patient.pain_score,
            mental_status=patient.mental_status,
            observed_distress=patient.observed_distress,
            note=note,
        )
    )


def record_assessment(db: Session, patient: Patient, result, kind: str, sim_minute: int) -> Assessment:
    row = Assessment(
        patient_id=patient.id,
        sim_minute=sim_minute,
        kind=kind,
        acuity=result.acuity,
        score=result.score,
        confidence=result.confidence,
        confidence_label=result.confidence_label,
        explanation=result.explanation,
        recommended_action=result.recommended_action,
        risk_factors_json=json.dumps(result.risk_factors),
        uncertainty_json=json.dumps(result.uncertainty_reasons),
        vitals_json=json.dumps(vitals_dict(patient)),
    )
    db.add(row)
    db.flush()
    return row


def apply_vitals(patient: Patient, plan: VitalPlan) -> dict[str, str]:
    changes: dict[str, str] = {}

    def _chg(label: str, old, new) -> None:
        if old != new:
            changes[label] = f"{old} → {new}"

    _chg("Temperature", patient.temperature_c, plan.temperature_c)
    _chg("Heart rate", patient.heart_rate, plan.heart_rate)
    _chg("Respiratory rate", patient.respiratory_rate, plan.respiratory_rate)
    _chg("SBP", patient.sbp, plan.sbp)
    _chg("DBP", patient.dbp, plan.dbp)
    _chg("SpO₂", patient.spo2, plan.spo2)
    _chg("Pain", patient.pain_score, plan.pain_score)
    _chg("Mental status", patient.mental_status, plan.mental_status)
    _chg("Distress", patient.observed_distress, plan.observed_distress)
    patient.temperature_c = plan.temperature_c
    patient.heart_rate = plan.heart_rate
    patient.respiratory_rate = plan.respiratory_rate
    patient.sbp = plan.sbp
    patient.dbp = plan.dbp
    patient.spo2 = plan.spo2
    patient.pain_score = plan.pain_score
    patient.mental_status = plan.mental_status
    patient.observed_distress = plan.observed_distress
    return changes


def _should_recheck(prev_acuity: int, prev_score: float, prev_vitals: dict, patient: Patient, new_score: float, new_acuity: int) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    if prev_acuity - new_acuity >= RECHECK_ACUITY_WORSEN:
        reasons.append(f"Previous acuity: Level {prev_acuity} → Current acuity: Level {new_acuity}")
    if new_score - prev_score >= RECHECK_SCORE_DELTA:
        reasons.append(f"Prototype risk score rose {prev_score:.0f} → {new_score:.0f}")
    old_spo2 = prev_vitals.get("spo2")
    if old_spo2 is not None and patient.spo2 is not None and (old_spo2 - patient.spo2) >= RECHECK_SPO2_DROP:
        reasons.append(f"SpO₂: {old_spo2}% → {patient.spo2}%")
    old_rr = prev_vitals.get("respiratory_rate")
    if old_rr is not None and patient.respiratory_rate is not None and (patient.respiratory_rate - old_rr) >= RECHECK_RR_RISE:
        reasons.append(f"Respiratory rate: {old_rr} → {patient.respiratory_rate}")
    old_hr = prev_vitals.get("heart_rate")
    if old_hr is not None and patient.heart_rate is not None and (patient.heart_rate - old_hr) >= RECHECK_HR_RISE:
        reasons.append(f"Heart rate: {old_hr} → {patient.heart_rate}")
    if (patient.mental_status or "").lower() != (prev_vitals.get("mental_status") or "").lower() and (
        patient.mental_status or ""
    ).lower() in {"confused", "lethargic", "unresponsive"}:
        reasons.append(f"Mental status: {prev_vitals.get('mental_status')} → {patient.mental_status}")
    return (len(reasons) > 0, reasons)


def reassess_patient(db: Session, patient: Patient, kind: str, sim_minute: int, *, compare: bool = True) -> None:
    prev_acuity = patient.current_vigil_acuity or 5
    prev_score = patient.current_vigil_score or 0
    prev_vitals = vitals_dict(patient)
    # vitals already updated; prev_vitals is current unless caller saved old — for compare we need old.
    # Callers that change vitals should pass previous snapshot via patient fields after apply.
    result = assess_patient(patient)
    apply_result_to_patient(patient, result, is_original=False)
    record_assessment(db, patient, result, kind, sim_minute)
    patient.last_reassess_minute = sim_minute

    if not compare:
        log_event(
            db,
            "vigil_recommendation",
            f"{patient.display_id}: Vigil recommends Level {result.acuity} (confidence {result.confidence}%).",
            patient_id=patient.id,
            sim_minute=sim_minute,
            payload=result.as_dict(),
        )
        return

    worsened = (result.acuity < prev_acuity) or (result.score > prev_score + 5)
    improved = result.acuity > prev_acuity and result.score < prev_score - 5
    if worsened:
        patient.risk_trend = "deteriorating"
    elif improved:
        patient.risk_trend = "improving"
    else:
        patient.risk_trend = "stable"

    fire, reasons = _should_recheck(prev_acuity, prev_score, getattr(patient, "_prev_vitals", prev_vitals), patient, result.score, result.acuity)
    # Fix: use stored previous vitals if present
    stored = getattr(patient, "_prev_vitals", None)
    if stored is not None:
        fire, reasons = _should_recheck(prev_acuity, prev_score, stored, patient, result.score, result.acuity)

    if fire:
        wait = 0
        if patient.wait_start_minute is not None:
            wait = max(0, sim_minute - patient.wait_start_minute)
        reasons.append(f"Wait time: {wait} minutes (simulated)")
        body = (
            "RECHECK NOW\n"
            + "\n".join(reasons)
            + "\nRecommended action: Reassess patient now. Vigil recommends; a clinician decides."
        )
        patient.recheck_now = True
        patient.recheck_explanation = body
        patient.alert_changes_json = json.dumps(reasons)
        log_event(
            db,
            "deterioration",
            f"{patient.display_id} material risk increase (prototype).",
            patient_id=patient.id,
            sim_minute=sim_minute,
            payload={"reasons": reasons},
        )
        log_event(
            db,
            "alert",
            f"RECHECK NOW — {patient.display_id}",
            patient_id=patient.id,
            sim_minute=sim_minute,
            payload={"explanation": body},
        )
        log_event(
            db,
            "queue_change",
            f"{patient.display_id} moved to top of priority queue due to RECHECK NOW.",
            patient_id=patient.id,
            sim_minute=sim_minute,
        )


def apply_plan_and_reassess(db: Session, patient: Patient, plan: VitalPlan, sim_minute: int, note: str) -> None:
    prev = vitals_dict(patient)
    changes = apply_vitals(patient, plan)
    if not changes:
        return
    patient._prev_vitals = prev  # type: ignore[attr-defined]
    snapshot_vitals(db, patient, sim_minute, note)
    log_event(
        db,
        "vital_change",
        f"{patient.display_id} vitals updated: " + "; ".join(f"{k} {v}" for k, v in changes.items()),
        patient_id=patient.id,
        sim_minute=sim_minute,
        payload=changes,
    )
    reassess_patient(db, patient, "monitoring", sim_minute, compare=True)


def _wait_of(patient: Patient, sim_minute: int) -> int:
    if patient.wait_start_minute is None:
        return 0
    return max(0, sim_minute - patient.wait_start_minute)


def tick_waiting_room(db: Session, minutes: int) -> dict:
    state = get_state(db)
    start = state.sim_minute
    end = start + minutes
    # In surge, the clock still advances 1:1, but extra volume is already present.
    # Queue pressure inflates displayed wait via extra patients + pressure factor used by dashboard.
    if state.surge_active:
        state.queue_pressure = 3.0
    else:
        state.queue_pressure = 1.0

    for patient in db.query(Patient).filter(Patient.status == "waiting").all():
        steps = json.loads(patient.deterioration_json or "[]")
        for idx, step in enumerate(steps):
            if idx < patient.applied_deterioration_step:
                continue
            trigger = int(step["at_wait_minutes"])
            wait_at_end = _wait_of(patient, end)
            if wait_at_end >= trigger:
                plan = VitalPlan(**step["vitals"])
                # Apply at the simulated minute when the wait threshold is crossed
                apply_at = patient.wait_start_minute + trigger if patient.wait_start_minute is not None else end
                apply_at = min(max(apply_at, start + 1), end)
                apply_plan_and_reassess(db, patient, plan, apply_at, step.get("note", "scripted change"))
                patient.applied_deterioration_step = idx + 1

    state.sim_minute = end
    log_event(
        db,
        "time_advance",
        f"Simulation advanced {minutes} minute(s) to t={end}.",
        sim_minute=end,
        payload={"from": start, "to": end},
    )
    db.commit()
    db.refresh(state)
    return {"sim_minute": state.sim_minute, "minutes": minutes}


def trigger_deterioration(db: Session, display_id: str | None = None) -> Patient:
    state = get_state(db)
    q = db.query(Patient).filter(Patient.status == "waiting")
    if display_id:
        patient = q.filter(Patient.display_id == display_id).one()
    else:
        patient = q.filter(Patient.case_key == "deterioration_waiting").one()
    steps = json.loads(patient.deterioration_json or "[]")
    if not steps:
        raise ValueError("No deterioration script on this patient")
    # Jump to final scripted step for a strong demo
    last_idx = len(steps) - 1
    step = steps[last_idx]
    plan = VitalPlan(**step["vitals"])
    apply_plan_and_reassess(db, patient, plan, state.sim_minute, step.get("note", "manual trigger"))
    patient.applied_deterioration_step = last_idx + 1
    db.commit()
    db.refresh(patient)
    return patient


def set_monitoring(db: Session, running: bool) -> SimulationState:
    state = get_state(db)
    state.monitoring = running
    log_event(
        db,
        "monitoring",
        "Waiting-room monitoring started." if running else "Waiting-room monitoring paused.",
        sim_minute=state.sim_minute,
    )
    db.commit()
    db.refresh(state)
    return state


def activate_surge(db: Session) -> SimulationState:
    state = get_state(db)
    if state.surge_active:
        return state
    state.surge_active = True
    state.queue_pressure = 3.0
    waiting_before = db.query(Patient).filter(Patient.status == "waiting").count()
    extras = db.query(Patient).filter(Patient.is_surge_only.is_(True), Patient.status == "held").all()
    for i, p in enumerate(extras):
        p.status = "waiting"
        p.arrival_minute = state.sim_minute
        p.wait_start_minute = state.sim_minute - (8 + i * 2)
        p.clinician_decision = "accepted"
        p.clinician_acuity = p.current_vigil_acuity
        snapshot_vitals(db, p, state.sim_minute, "surge arrival")
        log_event(
            db,
            "patient_arrival",
            f"Surge arrival {p.display_id} — {p.chief_complaint}",
            patient_id=p.id,
            sim_minute=state.sim_minute,
        )
    waiting_after = db.query(Patient).filter(Patient.status == "waiting").count()
    log_event(
        db,
        "surge",
        f"Surge mode ON. Waiting {waiting_before} → {waiting_after} (~{waiting_after / max(waiting_before, 1):.1f}×). "
        "Queue pressure, waits, and high-risk visibility increased — not a label-only change.",
        sim_minute=state.sim_minute,
        payload={"waiting_before": waiting_before, "waiting_after": waiting_after},
    )
    log_event(db, "queue_change", "Queue rebuilt under surge volume.", sim_minute=state.sim_minute)
    db.commit()
    db.refresh(state)
    return state


def deactivate_surge(db: Session) -> SimulationState:
    state = get_state(db)
    state.surge_active = False
    state.queue_pressure = 1.0
    for p in db.query(Patient).filter(Patient.is_surge_only.is_(True)).all():
        p.status = "held"
        p.recheck_now = False
        p.wait_start_minute = None
        p.clinician_decision = "pending"
    log_event(db, "surge", "Surge mode OFF. Extra volume returned to held pool.", sim_minute=state.sim_minute)
    db.commit()
    db.refresh(state)
    return state


def arrive_next_held(db: Session) -> Patient | None:
    state = get_state(db)
    patient = (
        db.query(Patient)
        .filter(Patient.status == "held", Patient.is_surge_only.is_(False))
        .order_by(Patient.display_id)
        .first()
    )
    if patient is None:
        return None
    patient.status = "intake"
    patient.arrival_minute = state.sim_minute
    patient.wait_start_minute = None
    patient.clinician_decision = "pending"
    patient.clinician_acuity = None
    patient.override_reason = None
    result = assess_patient(patient)
    apply_result_to_patient(patient, result, is_original=True)
    record_assessment(db, patient, result, "initial", state.sim_minute)
    snapshot_vitals(db, patient, state.sim_minute, "arrival")
    log_event(
        db,
        "patient_arrival",
        f"{patient.display_id} arrived — {patient.chief_complaint}",
        patient_id=patient.id,
        sim_minute=state.sim_minute,
    )
    log_event(
        db,
        "initial_assessment",
        f"Initial assessment {patient.display_id}: Level {result.acuity}, confidence {result.confidence}%.",
        patient_id=patient.id,
        sim_minute=state.sim_minute,
    )
    log_event(
        db,
        "vigil_recommendation",
        f"Vigil recommends Level {result.acuity} for {patient.display_id}.",
        patient_id=patient.id,
        sim_minute=state.sim_minute,
        payload=result.as_dict(),
    )
    db.commit()
    db.refresh(patient)
    return patient


def apply_clinician_decision(
    db: Session,
    patient: Patient,
    action: str,
    acuity: int | None,
    reason: str | None,
    note: str | None,
) -> Patient:
    state = get_state(db)
    if action == "accept":
        patient.clinician_decision = "accepted"
        patient.clinician_acuity = patient.current_vigil_acuity
        patient.override_reason = None
        patient.clinician_note = note
        log_event(
            db,
            "clinician_confirmation",
            f"Clinician accepted Vigil Level {patient.current_vigil_acuity} for {patient.display_id}.",
            patient_id=patient.id,
            sim_minute=state.sim_minute,
        )
    elif action == "override":
        if not reason or not reason.strip():
            raise ValueError("Override reason is required")
        if acuity is None:
            raise ValueError("Override acuity is required")
        patient.clinician_decision = "overridden"
        patient.clinician_acuity = acuity
        patient.override_reason = reason.strip()
        patient.clinician_note = note
        log_event(
            db,
            "clinician_override",
            f"Clinician overrode Vigil Level {patient.current_vigil_acuity} → Level {acuity} for {patient.display_id}.",
            patient_id=patient.id,
            sim_minute=state.sim_minute,
            payload={"vigil": patient.current_vigil_acuity, "clinician": acuity, "reason": reason},
        )
        log_event(
            db,
            "override_reason",
            f"Override reason for {patient.display_id}: {reason.strip()}",
            patient_id=patient.id,
            sim_minute=state.sim_minute,
        )
    else:
        raise ValueError("action must be accept or override")

    if patient.status == "intake":
        patient.status = "waiting"
        patient.wait_start_minute = state.sim_minute
        log_event(
            db,
            "queue_change",
            f"{patient.display_id} entered waiting room after clinician decision.",
            patient_id=patient.id,
            sim_minute=state.sim_minute,
        )
    patient.recheck_now = False
    db.commit()
    db.refresh(patient)
    return patient


def clinician_reassess(db: Session, patient: Patient) -> Patient:
    state = get_state(db)
    prev = vitals_dict(patient)
    patient._prev_vitals = prev  # type: ignore[attr-defined]
    result = assess_patient(patient)
    apply_result_to_patient(patient, result, is_original=False)
    record_assessment(db, patient, result, "reassess", state.sim_minute)
    patient.last_reassess_minute = state.sim_minute
    patient.recheck_now = False
    patient.clinician_decision = "pending"
    patient.status = "intake" if patient.status == "waiting" else patient.status
    log_event(
        db,
        "reassessment",
        f"Clinician requested reassessment for {patient.display_id}: Vigil now Level {result.acuity} ({result.confidence}%).",
        patient_id=patient.id,
        sim_minute=state.sim_minute,
        payload=result.as_dict(),
    )
    db.commit()
    db.refresh(patient)
    return patient


def plan_to_dict(plan: VitalPlan) -> dict:
    return asdict(plan)


# silence unused import warning in some linters
_ALL_CASES = all_cases
