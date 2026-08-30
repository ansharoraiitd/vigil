from __future__ import annotations

from fastapi.testclient import TestClient

from app.services.triage import assess_patient, score_to_acuity
from app.models import Patient
from app.data.synthetic_patients import designed_cases, all_cases


def test_score_cutoffs():
    assert score_to_acuity(80) == 1
    assert score_to_acuity(58) == 2
    assert score_to_acuity(38) == 3
    assert score_to_acuity(20) == 4
    assert score_to_acuity(5) == 5


def _patient_from_case(case) -> Patient:
    import json

    return Patient(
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
        data_reliability=case.data_reliability,
        notes=case.notes,
        status=case.initial_status,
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


def test_required_case_count():
    assert len(designed_cases()) >= 20
    assert len(all_cases()) >= 20


def test_severe_respiratory_is_emergent():
    case = next(c for c in designed_cases() if c.case_key == "severe_respiratory_distress")
    r = assess_patient(_patient_from_case(case))
    assert r.acuity <= 4
    assert r.forced_critical is True


def test_mild_fever_not_emergent():
    case = next(c for c in designed_cases() if c.case_key == "mild_fever")
    r = assess_patient(_patient_from_case(case))
    assert r.acuity >= 4


def test_deterioration_case_starts_less_urgent_than_after_script():
    case = next(c for c in designed_cases() if c.case_key == "deterioration_waiting")
    p = _patient_from_case(case)
    start = assess_patient(p)
    last = case.deterioration[-1].vitals
    p.temperature_c = last.temperature_c
    p.heart_rate = last.heart_rate
    p.respiratory_rate = last.respiratory_rate
    p.sbp = last.sbp
    p.dbp = last.dbp
    p.spo2 = last.spo2
    p.pain_score = last.pain_score
    p.mental_status = last.mental_status
    p.observed_distress = last.observed_distress
    end = assess_patient(p)
    assert end.acuity <= 3
    assert end.score > start.score + 15


def test_zero_history_and_unreliable_reduce_confidence():
    zh = next(c for c in designed_cases() if c.case_key == "zero_history")
    un = next(c for c in designed_cases() if c.case_key == "unreliable_vitals")
    mild = next(c for c in designed_cases() if c.case_key == "mild_fever")
    assert assess_patient(_patient_from_case(zh)).confidence < assess_patient(_patient_from_case(mild)).confidence
    assert assess_patient(_patient_from_case(un)).uncertainty_reasons
    assert any("unreliable" in u.lower() for u in assess_patient(_patient_from_case(un)).uncertainty_reasons)


def test_pediatric_and_geriatric_bands():
    ped = next(c for c in designed_cases() if c.case_key == "pediatric_fever")
    ger = next(c for c in designed_cases() if c.case_key == "geriatric_weakness")
    assert assess_patient(_patient_from_case(ped)).population == "pediatric"
    assert assess_patient(_patient_from_case(ger)).population == "geriatric"


def test_ambiguous_has_uncertainty():
    case = next(c for c in designed_cases() if c.case_key == "ambiguous_complaint")
    r = assess_patient(_patient_from_case(case))
    assert r.uncertainty_reasons
    assert r.confidence < 85
