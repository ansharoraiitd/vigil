from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class VitalPlan:
    temperature_c: float | None
    heart_rate: int | None
    respiratory_rate: int | None
    sbp: int | None
    dbp: int | None
    spo2: float | None
    pain_score: int
    mental_status: str
    observed_distress: str


@dataclass
class DeteriorationStep:
    at_wait_minutes: int
    vitals: VitalPlan
    note: str


@dataclass
class SyntheticCase:
    display_id: str
    case_key: str
    name: str
    age: int
    sex: str
    chief_complaint: str
    complaint_category: str
    symptoms: list[str]
    history_available: bool
    history_notes: str
    data_reliability: str  # reliable | unreliable | unknown
    incomplete_vitals: bool
    initial_status: str  # waiting | intake | held
    initial_wait_minutes: int
    is_surge_only: bool
    demo_highlight: bool
    notes: str
    vitals: VitalPlan
    deterioration: list[DeteriorationStep] = field(default_factory=list)
    extra: dict[str, Any] = field(default_factory=dict)
    medical_history: list[str] = field(default_factory=list)
    voice_message_transcript: str | None = None


def _v(
    temp: float | None,
    hr: int | None,
    rr: int | None,
    sbp: int | None,
    dbp: int | None,
    spo2: float | None,
    pain: int,
    mental: str = "alert",
    distress: str = "none",
) -> VitalPlan:
    return VitalPlan(temp, hr, rr, sbp, dbp, spo2, pain, mental, distress)


def designed_cases() -> list[SyntheticCase]:
    """Twenty-two deterministic synthetic cases covering all required scenarios."""
    cases = [
        SyntheticCase(
            "VIG-001",
            "adult_chest_pain",
            "Jordan Hale (synthetic)",
            54,
            "M",
            "Pressure-like chest pain radiating to left arm",
            "chest_pain",
            ["chest pressure", "left arm radiation", "diaphoresis"],
            True,
            "Synthetic history: hypertension. No confirmed diagnoses in this prototype.",
            "reliable",
            False,
            "waiting",
            8,
            False,
            False,
            "Required case: adult chest pain",
            _v(36.8, 108, 20, 152, 92, 96, 7, "alert", "moderate"),
        ),
        SyntheticCase(
            "VIG-002",
            "severe_respiratory_distress",
            "Sam Okonkwo (synthetic)",
            47,
            "F",
            "Severe shortness of breath at rest",
            "respiratory_distress",
            ["severe dyspnea", "accessory muscle use", "inability to speak full sentences"],
            True,
            "Synthetic history: asthma.",
            "reliable",
            False,
            "waiting",
            4,
            False,
            False,
            "Required case: severe respiratory distress",
            _v(37.1, 132, 34, 148, 88, 86, 6, "alert", "severe"),
        ),
        SyntheticCase(
            "VIG-003",
            "mild_fever",
            "Riley Chen (synthetic)",
            29,
            "F",
            "Mild fever and sore throat",
            "fever",
            ["sore throat", "mild myalgia"],
            True,
            "Otherwise well. Synthetic.",
            "reliable",
            False,
            "waiting",
            42,
            False,
            False,
            "Required case: mild fever / stable long wait",
            _v(38.1, 88, 16, 118, 74, 98, 2, "alert", "none"),
        ),
        SyntheticCase(
            "VIG-004",
            "pediatric_fever",
            "Mia Santos (synthetic)",
            4,
            "F",
            "Fever for 1 day, drinking less",
            "fever",
            ["fever", "decreased intake"],
            True,
            "Pediatric synthetic case. Vaccination history unknown in prototype.",
            "reliable",
            False,
            "waiting",
            18,
            False,
            False,
            "Required case: pediatric fever",
            _v(39.2, 132, 28, 96, 58, 97, 4, "alert", "mild"),
        ),
        SyntheticCase(
            "VIG-005",
            "geriatric_weakness",
            "Evelyn Ward (synthetic)",
            82,
            "F",
            "Generalized weakness since this morning",
            "weakness",
            ["weakness", "poor appetite"],
            True,
            "Geriatric synthetic case. Lives alone.",
            "reliable",
            False,
            "waiting",
            22,
            False,
            False,
            "Required case: geriatric weakness",
            _v(36.4, 92, 18, 118, 70, 95, 3, "alert", "mild"),
        ),
        SyntheticCase(
            "VIG-006",
            "stroke_like",
            "Noah Patel (synthetic)",
            68,
            "M",
            "Sudden facial droop and slurred speech",
            "stroke_like",
            ["facial asymmetry", "dysarthria", "right arm weakness"],
            True,
            "Symptom onset ~40 minutes (synthetic clock).",
            "reliable",
            False,
            "intake",
            0,
            False,
            True,
            "Required case: stroke-like symptoms — intake for demo arrival/review",
            _v(36.7, 96, 16, 168, 94, 97, 1, "confused", "moderate"),
        ),
        SyntheticCase(
            "VIG-007",
            "abdominal_pain",
            "Casey Nguyen (synthetic)",
            36,
            "F",
            "Right lower quadrant abdominal pain",
            "abdominal_pain",
            ["RLQ pain", "nausea"],
            True,
            "No prior imaging in prototype.",
            "reliable",
            False,
            "held",
            31,
            False,
            False,
            "Required case: abdominal pain",
            _v(37.4, 102, 18, 128, 80, 98, 7, "alert", "moderate"),
        ),
        SyntheticCase(
            "VIG-008",
            "trauma",
            "Chris Alvarez (synthetic)",
            22,
            "M",
            "Fall from bicycle, left wrist deformity",
            "trauma",
            ["wrist deformity", "swelling"],
            True,
            "Isolated limb injury (synthetic). Helmeted.",
            "reliable",
            False,
            "held",
            15,
            False,
            False,
            "Required case: trauma",
            _v(36.6, 98, 16, 130, 78, 99, 8, "alert", "mild"),
        ),
        SyntheticCase(
            "VIG-009",
            "allergic_reaction",
            "Taylor Brooks (synthetic)",
            19,
            "F",
            "Hives and throat tightness after unknown food",
            "allergic_reaction",
            ["urticaria", "throat tightness", "anxiety"],
            True,
            "Possible food allergen (synthetic).",
            "reliable",
            False,
            "intake",
            0,
            False,
            True,
            "Required case: allergic reaction",
            _v(36.9, 124, 22, 108, 68, 93, 5, "alert", "moderate"),
        ),
        SyntheticCase(
            "VIG-010",
            "low_oxygen",
            "Priya Raman (synthetic)",
            71,
            "F",
            "Worsening cough with low oxygen reading",
            "low_oxygen",
            ["cough", "exertional dyspnea"],
            True,
            "Geriatric respiratory synthetic case.",
            "reliable",
            False,
            "waiting",
            11,
            False,
            False,
            "Required case: low oxygen saturation",
            _v(37.8, 118, 26, 142, 84, 89, 4, "alert", "moderate"),
        ),
        SyntheticCase(
            "VIG-011",
            "ambiguous_complaint",
            "Morgan Lee (synthetic)",
            41,
            "M",
            "I just don't feel right",
            "ambiguous",
            ["malaise", "nonspecific discomfort"],
            True,
            "Ambiguous presentation — high uncertainty by design.",
            "reliable",
            False,
            "intake",
            0,
            False,
            True,
            "Required case: ambiguous complaint",
            _v(37.0, 90, 16, 124, 76, 97, 3, "alert", "none"),
        ),
        SyntheticCase(
            "VIG-012",
            "zero_history",
            "Unknown Visitor (synthetic)",
            33,
            "U",
            "Dizziness after standing",
            "weakness",
            ["dizziness", "near-syncope"],
            False,
            "First-time / zero-history patient. No prior records in prototype.",
            "unknown",
            False,
            "intake",
            0,
            False,
            False,
            "Required case: zero-history / first-time patient",
            _v(36.5, 112, 18, 102, 64, 96, 2, "alert", "mild"),
        ),
        SyntheticCase(
            "VIG-013",
            "unreliable_vitals",
            "Harper Diaz (synthetic)",
            58,
            "M",
            "Palpitations",
            "other",
            ["palpitations"],
            True,
            "Pulse oximeter tracing poor; motion artifact noted (synthetic).",
            "unreliable",
            False,
            "held",
            14,
            False,
            False,
            "Required case: unreliable vital reading",
            _v(36.8, 128, 20, 136, 82, 91, 3, "alert", "mild"),
        ),
        SyntheticCase(
            "VIG-014",
            "deterioration_waiting",
            "Avery Quinn (synthetic)",
            45,
            "M",
            "Mild shortness of breath after a viral illness",
            "other",
            ["mild dyspnea", "dry cough"],
            True,
            "DEMO STAR: starts lower acuity, then deteriorates while waiting.",
            "reliable",
            False,
            "waiting",
            6,
            False,
            True,
            "Required case: deterioration while waiting (strong deterministic demo)",
            _v(37.2, 88, 18, 128, 78, 95, 4, "alert", "none"),
            deterioration=[
                DeteriorationStep(
                    12,
                    _v(37.4, 104, 22, 130, 80, 94, 4, "alert", "mild"),
                    "Early increase in work of breathing (prototype script).",
                ),
                DeteriorationStep(
                    18,
                    _v(37.6, 118, 26, 136, 82, 92, 5, "alert", "moderate"),
                    "SpO2 falling, respiratory rate rising (prototype script).",
                ),
                DeteriorationStep(
                    22,
                    _v(37.7, 122, 28, 138, 84, 91, 6, "alert", "moderate"),
                    "Material deterioration — RECHECK NOW expected (Level 4 → Level 2 prototype path).",
                ),
            ],
        ),
        SyntheticCase(
            "VIG-015",
            "stable_long_wait",
            "Jamie Foster (synthetic)",
            26,
            "M",
            "Ankle sprain, able to walk",
            "trauma",
            ["ankle pain", "able to bear weight"],
            True,
            "Stable musculoskeletal complaint.",
            "reliable",
            False,
            "waiting",
            68,
            False,
            False,
            "Required case: stable patient with long wait",
            _v(36.6, 72, 14, 122, 76, 99, 5, "alert", "none"),
        ),
        SyntheticCase(
            "VIG-016",
            "high_pain_stable_vitals",
            "Blair Okada (synthetic)",
            38,
            "F",
            "Severe dental pain",
            "pain",
            ["severe localized dental pain"],
            True,
            "Pain-vital discordance by design.",
            "reliable",
            False,
            "held",
            27,
            False,
            False,
            "Required case: high pain with relatively stable vitals",
            _v(36.7, 86, 16, 126, 78, 99, 9, "alert", "none"),
        ),
        SyntheticCase(
            "VIG-017",
            "subtle_geriatric_deterioration",
            "Harold Kim (synthetic)",
            79,
            "M",
            "Lightheaded, 'a bit off'",
            "weakness",
            ["lightheaded", "fatigue"],
            True,
            "Subtle geriatric deterioration script.",
            "reliable",
            False,
            "held",
            16,
            False,
            False,
            "Required case: subtle geriatric deterioration",
            _v(36.3, 78, 16, 132, 74, 96, 2, "alert", "none"),
            deterioration=[
                DeteriorationStep(
                    20,
                    _v(36.1, 96, 20, 108, 64, 93, 3, "confused", "mild"),
                    "Quiet change: BP down, new confusion (prototype).",
                ),
            ],
        ),
        SyntheticCase(
            "VIG-018",
            "pediatric_respiratory",
            "Leo Bakker (synthetic)",
            2,
            "M",
            "Wheeze and fast breathing",
            "respiratory_distress",
            ["wheeze", "tachypnea", "poor feeding"],
            True,
            "Pediatric respiratory synthetic case.",
            "reliable",
            False,
            "waiting",
            7,
            False,
            False,
            "Required case: pediatric respiratory case",
            _v(37.9, 148, 42, 88, 52, 92, 4, "alert", "moderate"),
        ),
        SyntheticCase(
            "VIG-019",
            "incomplete_information",
            "Dana Rossi (synthetic)",
            51,
            "F",
            "Headache and neck stiffness unclear",
            "ambiguous",
            ["headache"],
            False,
            "Incomplete information: BP not captured; history unavailable.",
            "unknown",
            True,
            "intake",
            0,
            False,
            True,
            "Required case: incomplete-information",
            _v(37.2, 100, 18, None, None, 96, 6, "alert", "mild"),
        ),
        SyntheticCase(
            "VIG-020",
            "clinician_override",
            "Robin Shah (synthetic)",
            61,
            "M",
            "Epigastric burning, thinks it is indigestion",
            "chest_pain",
            ["epigastric burning", "possible indigestion"],
            True,
            "Designed so Vigil may under-weight cardiac concern vs clinician gestalt.",
            "reliable",
            False,
            "intake",
            0,
            False,
            True,
            "Required case: clinician-override",
            _v(36.8, 82, 16, 138, 84, 98, 4, "alert", "none"),
        ),
        SyntheticCase(
            "VIG-021",
            "pediatric_trauma_held",
            "Sofia Grant (synthetic)",
            9,
            "F",
            "Head bump at playground, brief cry, now playing",
            "trauma",
            ["head bump", "no loss of consciousness reported"],
            True,
            "Held until demo arrival / surge.",
            "reliable",
            False,
            "held",
            0,
            False,
            False,
            "Additional pediatric case",
            _v(36.6, 96, 20, 108, 64, 99, 3, "alert", "none"),
        ),
        SyntheticCase(
            "VIG-022",
            "geriatric_fall_held",
            "Walter Singh (synthetic)",
            86,
            "M",
            "Ground-level fall, hip pain",
            "trauma",
            ["hip pain", "unable to weight bear"],
            True,
            "Held geriatric trauma.",
            "reliable",
            False,
            "held",
            0,
            False,
            False,
            "Additional geriatric case",
            _v(36.4, 88, 18, 150, 82, 96, 8, "alert", "moderate"),
        ),
    ]

    cases[0].medical_history = ["Essential Hypertension", "Hyperlipidemia", "Type 2 Diabetes"]
    cases[0].voice_message_transcript = "Uh, yeah, hi. I've had this really heavy pressure in my chest for the last hour. It feels like an elephant is sitting on me, and it's going down my left arm. I'm sweating a lot too."

    cases[1].medical_history = ["Asthma", "Allergic Rhinitis"]
    cases[1].voice_message_transcript = "I... can't... breathe... my inhaler... isn't working..."

    cases[5].medical_history = ["Atrial Fibrillation", "Hypertension", "Previous TIA (2021)"]
    cases[5].voice_message_transcript = "M-my face feels weird... my arm is heavy... I can't... *slurred speech*"
    
    cases[8].medical_history = ["Peanut Allergy"]
    cases[8].voice_message_transcript = "My throat is getting tight... I ate something at the party and I have hives everywhere... it's hard to swallow."

    return cases


def surge_cases() -> list[SyntheticCase]:
    """Sixteen extra synthetic patients (~3× waiting volume when activated)."""
    templates = [
        ("cough and congestion", "fever", _v(37.6, 84, 16, 120, 76, 98, 2)),
        ("low back pain", "pain", _v(36.7, 78, 14, 128, 80, 99, 6)),
        ("urinary burning", "other", _v(37.3, 90, 16, 122, 74, 98, 4)),
        ("laceration finger", "trauma", _v(36.5, 80, 14, 118, 72, 99, 5)),
        ("migraine typical", "pain", _v(36.6, 76, 14, 126, 78, 99, 7)),
        ("anxiety and tingling", "ambiguous", _v(36.8, 104, 18, 130, 82, 99, 3)),
        ("rash itchy", "other", _v(36.7, 82, 14, 118, 70, 99, 3)),
        ("ear pain", "pain", _v(37.1, 88, 16, 116, 72, 99, 5)),
        ("sprain knee", "trauma", _v(36.6, 74, 14, 124, 76, 99, 6)),
        ("vomiting after meal", "abdominal_pain", _v(36.9, 96, 18, 118, 74, 97, 5)),
        ("sore throat", "fever", _v(37.8, 92, 16, 120, 76, 98, 3)),
        ("insomnia and panic", "ambiguous", _v(36.5, 100, 16, 134, 84, 99, 2)),
        ("gout flare toe", "pain", _v(36.8, 80, 14, 140, 86, 98, 8)),
        ("minor burn hand", "trauma", _v(36.7, 86, 16, 122, 76, 99, 6)),
        ("constipation pain", "abdominal_pain", _v(36.6, 72, 14, 128, 78, 99, 4)),
        ("hay fever", "other", _v(36.5, 78, 16, 118, 72, 98, 2)),
        ("wrist splint check", "trauma", _v(36.6, 76, 14, 120, 74, 99, 4)),
        ("sinus pressure", "other", _v(37.0, 82, 16, 122, 76, 98, 3)),
    ]
    first = [
        "Alex", "Blair", "Cameron", "Drew", "Eden", "Finley", "Gray", "Harper",
        "Indigo", "Jules", "Kai", "Logan", "Marley", "Noa", "Oakley", "Parker",
        "Quinn", "Reese",
    ]
    last = [
        "Cole", "Das", "Ellis", "Farah", "Green", "Hunt", "Iyer", "Jones",
        "Khan", "Lopez", "Moss", "Nair", "Ortiz", "Park", "Quinn", "Reed",
        "Shah", "Trent",
    ]
    cases: list[SyntheticCase] = []
    for i, ((complaint, cat, vitals), fn, ln) in enumerate(zip(templates, first, last), start=1):
        age = 21 + (i * 7) % 50
        cases.append(
            SyntheticCase(
                f"SRG-{i:03d}",
                f"surge_{i:03d}",
                f"{fn} {ln} (synthetic)",
                age,
                "F" if i % 2 == 0 else "M",
                complaint,
                cat,
                [complaint],
                True,
                "Surge-mode synthetic extra volume only.",
                "reliable",
                False,
                "held",
                5 + i * 3,
                True,
                False,
                "Surge extra patient",
                vitals,
            )
        )
    return cases


def all_cases() -> list[SyntheticCase]:
    return designed_cases() + surge_cases()
