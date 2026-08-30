"""Prototype scoring assumptions — NOT clinically validated.

All thresholds below are synthetic competition-demo rules for Vigil.
They must never be presented as ESI, NEWS2, or any real triage standard.
"""

from __future__ import annotations

from dataclasses import dataclass


PEDIATRIC_MAX_AGE = 17
GERIATRIC_MIN_AGE = 65

# Score → simulated acuity (higher score = more urgent)
ACUITY_CUTOFFS = (
    (80, 1),
    (58, 2),
    (38, 3),
    (20, 4),
    (0, 5),
)

CONFIDENCE_HIGH = 80
CONFIDENCE_MODERATE = 60
CONFIDENCE_LOW = 40


@dataclass(frozen=True)
class AgeBandThresholds:
    label: str
    spo2_critical: float
    spo2_low: float
    spo2_mild: float
    hr_high: int
    hr_low: int
    rr_high: int
    rr_low: int
    sbp_low: int
    sbp_high: int
    temp_high: float
    temp_low: float


# Prototype bands only
THRESHOLDS = {
    "infant": AgeBandThresholds(
        "infant (<1y) prototype",
        spo2_critical=90,
        spo2_low=94,
        spo2_mild=96,
        hr_high=160,
        hr_low=90,
        rr_high=50,
        rr_low=24,
        sbp_low=70,
        sbp_high=110,
        temp_high=38.0,
        temp_low=36.0,
    ),
    "child": AgeBandThresholds(
        "child (1–12y) prototype",
        spo2_critical=90,
        spo2_low=94,
        spo2_mild=96,
        hr_high=140,
        hr_low=70,
        rr_high=34,
        rr_low=16,
        sbp_low=80,
        sbp_high=120,
        temp_high=38.5,
        temp_low=36.0,
    ),
    "adolescent": AgeBandThresholds(
        "adolescent (13–17y) prototype",
        spo2_critical=90,
        spo2_low=93,
        spo2_mild=96,
        hr_high=120,
        hr_low=55,
        rr_high=24,
        rr_low=12,
        sbp_low=90,
        sbp_high=140,
        temp_high=38.5,
        temp_low=36.0,
    ),
    "adult": AgeBandThresholds(
        "adult (18–64y) prototype",
        spo2_critical=88,
        spo2_low=92,
        spo2_mild=95,
        hr_high=120,
        hr_low=50,
        rr_high=24,
        rr_low=10,
        sbp_low=90,
        sbp_high=180,
        temp_high=38.5,
        temp_low=35.5,
    ),
    "geriatric": AgeBandThresholds(
        "geriatric (≥65y) prototype",
        spo2_critical=90,
        spo2_low=93,
        spo2_mild=95,
        hr_high=110,
        hr_low=50,
        rr_high=22,
        rr_low=10,
        sbp_low=100,
        sbp_high=180,
        temp_high=38.0,
        temp_low=36.0,
    ),
}

COMPLAINT_BASE_SCORES = {
    "chest_pain": 36,
    "respiratory_distress": 42,
    "stroke_like": 44,
    "allergic_reaction": 28,
    "trauma": 24,
    "abdominal_pain": 16,
    "fever": 10,
    "weakness": 14,
    "low_oxygen": 38,
    "pain": 12,
    "ambiguous": 8,
    "other": 10,
}

# Deterioration / RECHECK NOW (prototype)
RECHECK_SCORE_DELTA = 15
RECHECK_SPO2_DROP = 4
RECHECK_RR_RISE = 6
RECHECK_HR_RISE = 20
RECHECK_ACUITY_WORSEN = 1  # level number decrease (more urgent)

SURGE_MULTIPLIER = 3
SIMULATION_SEED = 2026


def age_band(age: int) -> str:
    if age < 1:
        return "infant"
    if age <= 12:
        return "child"
    if age <= PEDIATRIC_MAX_AGE:
        return "adolescent"
    if age >= GERIATRIC_MIN_AGE:
        return "geriatric"
    return "adult"


def population_label(age: int) -> str:
    band = age_band(age)
    if band in {"infant", "child", "adolescent"}:
        return "pediatric"
    return band
