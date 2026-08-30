from __future__ import annotations

import json
from dataclasses import asdict, dataclass

from app.data import (
    ACUITY_CUTOFFS,
    COMPLAINT_BASE_SCORES,
    CONFIDENCE_HIGH,
    CONFIDENCE_LOW,
    CONFIDENCE_MODERATE,
    THRESHOLDS,
    age_band,
    population_label,
)
from app.models import Patient
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
from ml.predict import predict_triage


ACUITY_LABELS = {
    1: "Level 1 — immediate / emergent",
    2: "Level 2 — very urgent",
    3: "Level 3 — urgent",
    4: "Level 4 — less urgent",
    5: "Level 5 — non-urgent",
}


# Prototype history-complaint relevance mapping.
# When a patient's medical history contains a condition relevant to their
# current complaint, a small additive score adjustment is applied.
# These are simulated prototype assumptions, NOT clinical rules.
HISTORY_COMPLAINT_RELEVANCE: dict[str, set[str]] = {
    "hypertension": {"chest_pain", "stroke_like", "weakness"},
    "diabetes": {"chest_pain", "weakness", "ambiguous"},
    "asthma": {"respiratory_distress", "low_oxygen"},
    "copd": {"respiratory_distress", "low_oxygen"},
    "heart_disease": {"chest_pain", "respiratory_distress", "weakness"},
    "cardiac_history": {"chest_pain", "respiratory_distress", "weakness"},
    "seizure_disorder": {"stroke_like", "ambiguous"},
    "allergy": {"allergic_reaction"},
    "anaphylaxis": {"allergic_reaction"},
    "blood_thinner": {"trauma", "abdominal_pain"},
    "anticoagulant": {"trauma", "abdominal_pain"},
}
HISTORY_RELEVANCE_SCORE = 4  # prototype points added per relevant condition (max 1 application)


@dataclass
class TriageResult:
    ml_acuity: int | None
    ml_probabilities: dict[str, float]
    ml_confidence: float | None
    acuity: int
    score: float
    confidence: int
    confidence_label: str
    risk_factors: list[str]
    uncertainty_reasons: list[str]
    explanation: str
    recommended_action: str
    population: str
    age_band: str
    forced_critical: bool
    score_parts: dict[str, float]

    def as_dict(self) -> dict:
        return asdict(self)


def score_to_acuity(score: float) -> int:
    for cutoff, level in ACUITY_CUTOFFS:
        if score >= cutoff:
            return level
    return 5


def confidence_label(value: int) -> str:
    if value >= CONFIDENCE_HIGH:
        return "High confidence"
    if value >= CONFIDENCE_MODERATE:
        return "Moderate confidence"
    if value >= CONFIDENCE_LOW:
        return "Low confidence"
    return "Very low confidence"


def recommended_action(acuity: int, confidence: int, uncertainty: list[str]) -> str:
    if acuity <= 2:
        action = "Clinician should see this patient immediately. Vigil recommends; a clinician decides."
    elif acuity == 3:
        action = "Place in urgent queue and reassess if symptoms change. Vigil recommends; a clinician decides."
    else:
        action = "May wait with continuous monitoring. Reassess if new concerning signs appear. Vigil recommends; a clinician decides."
    if confidence < CONFIDENCE_MODERATE and acuity >= 3:
        action = (
            "Uncertainty is material. Prefer bedside reassessment rather than false precision. "
            + action
        )
    if uncertainty and "unreliable vital reading" in " ".join(uncertainty).lower():
        action += " Repeat vitals with a reliable tracing before relying on SpO₂/HR."
    return action


def assess_patient(patient: Patient) -> TriageResult:
    band_key = age_band(patient.age)
    th = THRESHOLDS[band_key]
    pop = population_label(patient.age)
    parts: dict[str, float] = {}
    factors: list[str] = []
    uncertainty: list[str] = []
    forced = False
    score = 0.0

    # Call ML model
    ml_data = vitals_dict(patient)
    ml_data['age'] = patient.age
    ml_data['age_group'] = band_key
    ml_data['chief_complaint_system'] = patient.complaint_category
    
    ml_result = None
    try:
        ml_result = predict_triage(ml_data)
    except Exception as e:
        print(f"ML Model Error: {e}")
        pass
        
    ml_acuity = ml_result["ml_acuity"] if ml_result else None
    ml_probabilities = ml_result["ml_probabilities"] if ml_result else {}
    ml_confidence = ml_result["ml_confidence"] if ml_result else None
    ml_explanation = ml_result["explanation"] if ml_result else []

    base = COMPLAINT_BASE_SCORES.get(patient.complaint_category, COMPLAINT_BASE_SCORES["other"])
    parts["complaint"] = base
    score += base
    factors.append(f"Chief complaint category '{patient.complaint_category}' (prototype weight {base}).")

    pain = patient.pain_score or 0
    pain_pts = min(18.0, pain * 1.6)
    parts["pain"] = pain_pts
    score += pain_pts
    if pain >= 8:
        factors.append(f"High reported pain ({pain}/10) — prototype pain weight only.")

    spo2 = patient.spo2
    if spo2 is None:
        uncertainty.append("Oxygen saturation not captured.")
        parts["spo2"] = 6
        score += 6
    else:
        if spo2 < th.spo2_critical:
            parts["spo2"] = 42
            score += 42
            factors.append(f"SpO₂ {spo2}% below prototype critical threshold ({th.spo2_critical}%) for {th.label}.")
            forced = True
        elif spo2 < th.spo2_low:
            parts["spo2"] = 22
            score += 22
            factors.append(f"SpO₂ {spo2}% below prototype low threshold ({th.spo2_low}%).")
        elif spo2 < th.spo2_mild:
            parts["spo2"] = 8
            score += 8
            factors.append(f"SpO₂ {spo2}% mildly reduced vs prototype ({th.spo2_mild}%).")
        else:
            parts["spo2"] = 0

    hr = patient.heart_rate
    if hr is None:
        uncertainty.append("Heart rate not captured.")
        score += 4
        parts["hr"] = 4
    else:
        if hr >= th.hr_high:
            pts = 12 if hr < th.hr_high + 20 else 20
            parts["hr"] = pts
            score += pts
            factors.append(f"Heart rate {hr} above prototype high ({th.hr_high}) for {th.label}.")
        elif hr <= th.hr_low:
            parts["hr"] = 10
            score += 10
            factors.append(f"Heart rate {hr} below prototype low ({th.hr_low}).")
        else:
            parts["hr"] = 0

    rr = patient.respiratory_rate
    if rr is None:
        uncertainty.append("Respiratory rate not captured.")
        score += 4
        parts["rr"] = 4
    else:
        if rr >= th.rr_high:
            pts = 14 if rr < th.rr_high + 8 else 24
            parts["rr"] = pts
            score += pts
            factors.append(f"Respiratory rate {rr} above prototype high ({th.rr_high}).")
        elif rr <= th.rr_low:
            parts["rr"] = 8
            score += 8
            factors.append(f"Respiratory rate {rr} below prototype low ({th.rr_low}).")
        else:
            parts["rr"] = 0

    if patient.sbp is None:
        uncertainty.append("Blood pressure not captured.")
        score += 5
        parts["bp"] = 5
    else:
        if patient.sbp < th.sbp_low:
            pts = 18 if pop != "geriatric" else 22
            parts["bp"] = pts
            score += pts
            factors.append(f"SBP {patient.sbp} below prototype low ({th.sbp_low}) for {th.label}.")
        elif patient.sbp > th.sbp_high:
            parts["bp"] = 8
            score += 8
            factors.append(f"SBP {patient.sbp} above prototype high ({th.sbp_high}).")
        else:
            parts["bp"] = 0

    temp = patient.temperature_c
    if temp is None:
        uncertainty.append("Temperature not captured.")
        parts["temp"] = 2
        score += 2
    else:
        if temp >= th.temp_high + 1.0:
            parts["temp"] = 10
            score += 10
            factors.append(f"Temperature {temp}°C substantially above prototype febrile cutoff.")
        elif temp >= th.temp_high:
            parts["temp"] = 5
            score += 5
            factors.append(f"Temperature {temp}°C above prototype febrile cutoff ({th.temp_high}°C).")
        elif temp <= th.temp_low:
            parts["temp"] = 10
            score += 10
            factors.append(f"Temperature {temp}°C at/below prototype low cutoff.")
        else:
            parts["temp"] = 0

    mental = (patient.mental_status or "alert").lower()
    if mental in {"unresponsive", "unconscious"}:
        parts["mental"] = 40
        score += 40
        factors.append("Mental status unresponsive — prototype critical flag.")
        forced = True
    elif mental in {"confused", "lethargic"}:
        pts = 16 if pop == "geriatric" else 12
        parts["mental"] = pts
        score += pts
        factors.append("Altered mental status (prototype).")
    else:
        parts["mental"] = 0

    distress = (patient.observed_distress or "none").lower()
    if distress == "severe":
        parts["distress"] = 18
        score += 18
        factors.append("Severe observed distress (prototype).")
        if patient.complaint_category in {"respiratory_distress", "allergic_reaction", "low_oxygen"}:
            forced = True
            factors.append("Severe distress plus airway/breathing complaint — prototype emergent flag.")
    elif distress == "moderate":
        parts["distress"] = 8
        score += 8
        factors.append("Moderate observed distress (prototype).")
    else:
        parts["distress"] = 0

    if patient.complaint_category == "stroke_like":
        score += 8
        parts["stroke_bonus"] = 8
        factors.append("Stroke-like features: time-sensitive prototype escalation.")
        if mental != "alert":
            forced = True

    if patient.complaint_category == "chest_pain" and (
        (patient.heart_rate and patient.heart_rate >= 100)
        or distress in {"moderate", "severe"}
        or pain >= 7
    ):
        score += 8
        parts["chest_bonus"] = 8
        factors.append("Chest-pain plus concerning associated features (prototype, not a diagnosis).")

    if pop == "geriatric" and patient.complaint_category in {"weakness", "ambiguous"}:
        score += 6
        parts["geriatric_nonspecific"] = 6
        factors.append("Geriatric nonspecific complaint — prototype extra caution, not a diagnosis.")

    if pop == "pediatric" and patient.complaint_category in {"respiratory_distress", "fever"}:
        score += 4
        parts["pediatric_caution"] = 4
        factors.append("Pediatric physiology uses separate prototype thresholds.")

    if pain >= 8 and (spo2 is None or spo2 >= 96) and (rr is None or rr < th.rr_high) and distress in {"none", "mild"}:
        uncertainty.append("High pain with relatively stable vitals (discordance).")

    if not patient.history_available:
        uncertainty.append("Incomplete / unavailable history (zero-history or first-time patient).")
        score += 4
        parts["no_history"] = 4

    # --- Medical history relevance (additive prototype scoring) ---
    history_conditions = json.loads(patient.medical_history_json or "[]")
    history_matched = False
    for condition in history_conditions:
        condition_lower = condition.lower().replace(" ", "_")
        for keyword, relevant_categories in HISTORY_COMPLAINT_RELEVANCE.items():
            if keyword in condition_lower and patient.complaint_category in relevant_categories:
                if not history_matched:
                    score += HISTORY_RELEVANCE_SCORE
                    parts["history_relevance"] = HISTORY_RELEVANCE_SCORE
                    history_matched = True
                factors.append(
                    f"Relevant medical history ('{condition}') noted for {patient.complaint_category} complaint "
                    f"— prototype history weighting (+{HISTORY_RELEVANCE_SCORE} points)."
                )
                break

    rel = (patient.data_reliability or "reliable").lower()
    if rel == "unreliable":
        uncertainty.append("Unreliable vital reading — do not treat numbers as precise.")
        score += 6
        parts["unreliable"] = 6
    elif rel == "unknown":
        uncertainty.append("Data reliability unknown.")
        score += 3
        parts["unreliable"] = 3

    if patient.complaint_category == "ambiguous":
        uncertainty.append("Ambiguous chief complaint limits specificity of scoring.")

    if forced:
        acuity = 1
        parts["forced_critical"] = 0
        factors.append("Critical prototype flag applied — acuity forced to Level 1.")
    else:
        acuity = score_to_acuity(score)
        
    # ML integration logic
    if ml_acuity is not None:
        acuity = ml_acuity
        factors.append(f"Acuity scored entirely by ML Model (Level {acuity}). Safety engine overrides disabled by request.")
        factors.extend(ml_explanation)

    # Confidence: start high, subtract for uncertainty; never fabricate precision
    conf = 90
    conf -= 12 * sum(1 for u in uncertainty if "history" in u.lower() or "incomplete" in u.lower() or "unavailable" in u.lower())
    conf -= 18 * sum(1 for u in uncertainty if "unreliable" in u.lower())
    conf -= 10 * sum(1 for u in uncertainty if "ambiguous" in u.lower())
    conf -= 8 * sum(1 for u in uncertainty if "not captured" in u.lower())
    conf -= 6 * sum(1 for u in uncertainty if "discordance" in u.lower())
    if rel == "unknown":
        conf -= 6
    conf = max(34, min(94, conf))



    if acuity <= 2 and conf < CONFIDENCE_MODERATE:
        factors.append("High potential risk with limited confidence — prefer escalation over false certainty.")

    expl_lines = [
        f"Simulated acuity {ACUITY_LABELS[acuity]} (numeric score {score:.0f}/100-scale prototype).",
        f"Population band: {pop} / {th.label}. These cutoffs are competition prototype assumptions, not clinical standards.",
        "Vigil does not diagnose. A clinician decides disposition.",
    ]
    expl_lines.extend(factors[:8])
    if uncertainty:
        expl_lines.append("Uncertainty: " + "; ".join(uncertainty))

    result = TriageResult(
        ml_acuity=ml_acuity,
        ml_probabilities=ml_probabilities,
        ml_confidence=ml_confidence,
        acuity=acuity,
        score=round(score, 1),
        confidence=int(conf),
        confidence_label=confidence_label(int(conf)),
        risk_factors=factors,
        uncertainty_reasons=uncertainty,
        explanation=" ".join(expl_lines),
        recommended_action=recommended_action(acuity, int(conf), uncertainty),
        population=pop,
        age_band=band_key,
        forced_critical=forced,
        score_parts=parts,
    )
    return result


def vitals_dict(patient: Patient) -> dict:
    return {
        "temperature_c": patient.temperature_c,
        "heart_rate": patient.heart_rate,
        "respiratory_rate": patient.respiratory_rate,
        "sbp": patient.sbp,
        "dbp": patient.dbp,
        "spo2": patient.spo2,
        "pain_score": patient.pain_score,
        "mental_status": patient.mental_status,
        "observed_distress": patient.observed_distress,
    }


def apply_result_to_patient(patient: Patient, result: TriageResult, *, is_original: bool) -> None:
    if is_original or patient.original_vigil_acuity is None:
        patient.original_vigil_acuity = result.acuity
        patient.original_vigil_score = result.score
        patient.original_vigil_explanation = result.explanation
    patient.ml_acuity = result.ml_acuity
    patient.ml_probabilities_json = json.dumps(result.ml_probabilities)
    patient.ml_confidence = result.ml_confidence
    patient.current_vigil_acuity = result.acuity
    patient.current_vigil_score = result.score
    patient.current_confidence = result.confidence
    patient.current_confidence_label = result.confidence_label
    patient.current_explanation = result.explanation
    patient.current_recommended_action = result.recommended_action
    patient.risk_factors_json = json.dumps(result.risk_factors)
    patient.uncertainty_json = json.dumps(result.uncertainty_reasons)
