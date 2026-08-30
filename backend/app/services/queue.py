from __future__ import annotations

from app.models import Patient


def effective_acuity(patient: Patient) -> int:
    vigil = patient.current_vigil_acuity or 5
    if patient.recheck_now:
        return vigil
    if patient.clinician_decision in {"accepted", "overridden"} and patient.clinician_acuity:
        return min(patient.clinician_acuity, vigil)
    return vigil


def wait_minutes(patient: Patient, sim_minute: int) -> int:
    if patient.status != "waiting" or patient.wait_start_minute is None:
        if patient.status == "intake":
            return max(0, sim_minute - patient.arrival_minute)
        return 0
    return max(0, sim_minute - patient.wait_start_minute)


def queue_sort_key(patient: Patient, sim_minute: int, surge: bool) -> tuple:
    """Clinical priority first, not arrival order. Surge boosts high-risk visibility."""
    acu = effective_acuity(patient)
    recheck = 0 if patient.recheck_now else 1
    pending = 0 if patient.clinician_decision == "pending" and patient.status == "intake" else 1
    score = -(patient.current_vigil_score or 0)
    wait = -wait_minutes(patient, sim_minute)
    high_risk_boost = 0
    if surge and (patient.recheck_now or acu <= 2):
        high_risk_boost = -1
    return (high_risk_boost, recheck, pending, acu, score, wait, patient.display_id)
