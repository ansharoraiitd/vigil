# Vigil — Right Care. Right Time. Every Patient.

## Contents of this file

 - Introduction
 - The clinical problem & challenge
 - Solution approach & paradigm shift
 - Technical architecture & engineering design
 - AI safety & explainable decision support
 - Key capabilities & clinical features
 - Requirements
 - Installation
 - Configuration & demo execution
 - Troubleshooting & FAQ
 - Project maintainers


## Introduction

Vigil is an AI-assisted emergency department (ED) triage and continuous
waiting-room monitoring system built on a core clinical principle:

> Traditional triage makes a decision once. Vigil makes the first
> recommendation — and never stops watching.

In emergency medicine, triage is historically treated as a single, one-time
gatekeeping event. Once assigned an acuity level and sent to wait, patients
are rarely monitored continuously. Physiological deterioration — such as
silent hypoxemia, developing stroke, or occult sepsis — often goes unnoticed
until acute decompensation occurs.

Vigil redefines ED safety through dynamic decision support, pairing initial
multidimensional triage with continuous surveillance, vital trajectory
analysis, epistemic uncertainty modeling, and real-time clinical alerts.

Core operating tenets:
 - Vigil recommends. Clinicians decide.
 - Continuous surveillance over static intake snapshots.
 - Deterministic, transparent, and auditable governance.


## The clinical problem & challenge

Emergency departments face persistent overcrowding, tight staffing, and surge
pressures, resulting in three major clinical failure modes:

 - The waiting-room blind spot:
    Patients triaged as non-emergent frequently deteriorate while waiting
    without staff visibility.
 - False precision in early triage:
    Conventional algorithms force ambiguous or pediatric cases into rigid
    buckets without exposing epistemic uncertainty.
 - Communication barriers & alarm fatigue:
    Existing setups either provide no patient communication or rely on panic
    buttons that trigger false alarms and fatigue.


## Solution approach & paradigm shift

Vigil introduces a closed-loop clinical intelligence system designed to
eliminate waiting-room blind spots through three innovations:

1. Multidimensional intake intelligence:
    Evaluates demographics, age-stratified vitals (pediatric to geriatric),
    chief complaints, and medical history. Calculates both Acuity (Level 1-5)
    and an explicit Epistemic Confidence Metric (0-100%) with uncertainty
    factors (e.g. missing vitals, discordant readings).

1. Deterioration detection & automated "RECHECK NOW" escalation:
    Tracks vital trajectories and delta velocities (SpO2 drops >=4%, RR rises
    >=6, HR spikes >=20, altered mental status). When deterioration occurs,
    Vigil triggers a "RECHECK NOW" alert, breaks down clinical changes, and
    prioritizes the patient at the top of the queue.

1. Bidirectional patient-to-care-team communication:
    Provides a wearable communication interface for patients to report
    symptom changes. Notes are reviewed and acknowledged by operators,
    reassuring patients ("Seen by care team") with zero false alarm loops.


## Technical architecture & engineering design

Vigil is engineered with a modular, decoupled architecture prioritizing
local execution, low latency, testability, and clinical reliability:

 - Presentation & clinical workstation (frontend):
    - Framework: React 19 with TypeScript and Vite.
    - Design system: Tailwind CSS, IBM Plex typography, and alert states.
    - Data visualization: Recharts time-series telemetry for SpO2, HR, and RR.
    - Workflows: Clinical Priority Queue, KPI banner, Patient Drawer, Intake
      Modal, and Wearable Interface.

 - REST API & orchestration layer (backend):
    - Framework: Python with FastAPI and Pydantic validation schemas.
    - Async performance: High-throughput async request dispatching for
      telemetry updates, clinician actions, and simulation ticks.

 - Hybrid triage & safety decision engine:
    - Rule-based safety guardrails: Deterministic cutoff matrices evaluating
      age-banded physiology and forcing Level 1 immediate alerts.
    - Medical history correlation: Synthesizes chronic illnesses with acute
      complaints for context-aware scoring adjustments.
    - Auxiliary ML model: LightGBM gradient-boosted classifier providing
      probabilistic multi-class acuity distribution (L1-L5).

 - Discrete-event simulation & surge engine:
    - Time-advancement model simulating minute-by-minute patient wait times.
    - Scripted physiological decay engine for reproducible demo scenarios.
    - 3x Surge Mode multiplier scaling waiting volume and queue pressure.

 - Immutable audit persistence:
    - Relational database: SQLite powered by SQLAlchemy 2.0 ORM.
    - Append-only audit log recording arrivals, recommendations, clinician
      overrides with mandatory rationale, vital shifts, and notes.


## AI safety & explainable decision support

Vigil is explicitly designed as a Clinical Decision Support (CDS) system:

 - Transparent scoring:
    Outputs contributing point components, vital breaches, and assumptions.
 - Epistemic uncertainty disclosure:
    When data is incomplete or discordant, Vigil lowers confidence and warns
    clinicians to favor bedside reassessment over false certainty.
 - Clinician override governance:
    The original AI recommendation is permanently preserved. Clinicians can
    accept or override recommendations with mandatory audit logging.


## Key capabilities & clinical features

 - 40 Comprehensive synthetic cases (22 core cohort + 18 surge cases):
    Deterministic cases covering adult chest pain, pediatric distress,
    geriatric weakness, stroke, trauma, zero-history, and deterioration.
 - Deterministic five-level acuity scoring:
    Calculates acuity from Level 1 (immediate) to Level 5 (non-urgent) with
    numeric score, confidence percentage, and explainable summary.
 - Contextual medical history integration:
    Maps pre-existing chronic conditions to acute complaint categories for
    calibrated clinical weighting.
 - Real-time deterioration detection ("RECHECK NOW"):
    Vital delta monitoring that flags deteriorating waiting patients with
    detailed "What changed" clinical explanations.
 - Bidirectional wearable messaging & acknowledgement:
    Enables patient communication with two-way operator acknowledgement.
 - 3x Surge simulation:
    Demonstrates ED operational resilience under severe volume pressure.
 - Full forensic audit trail:
    End-to-end event logging enabling clinical reconstruction of timelines.


## Requirements

Vigil runs self-contained and locally without cloud APIs or keys:

 - Python >= 3.9 (Python 3.11+ recommended)
 - Node.js >= 18.0 (Node.js 20+ recommended)
 - npm >= 9.0


## Installation

Clone the repository and install dependencies for both layers:

1. Backend setup:
    ```bash
    cd backend
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    ```

1. Frontend setup:
    ```bash
    cd frontend
    npm install
    ```


## Configuration & demo execution

1. Start backend server:
    ```bash
    cd backend
    source .venv/bin/activate
    uvicorn app.main:app --reload --port 8000
    ```
    - API root: http://127.0.0.1:8000
    - Interactive docs: http://127.0.0.1:8000/docs

1. Start frontend client:
    ```bash
    cd frontend
    npm run dev
    ```
    - Dashboard workstation: http://127.0.0.1:5173

1. Demo walkthrough script:
    - Step 1 (Intake Review): Open dashboard. Inspect incoming patients
      marked "NEEDS DECISION". Open VIG-001 or VIG-006 to inspect scoring,
      confidence percentages, and medical history.
    - Step 2 (Clinician Action): Accept recommendation or submit Override
      with mandatory clinical rationale. Patient moves to waiting room.
    - Step 3 (Continuous Monitoring): Click "Start monitoring" or "+5 min /
      +10 min" to advance time. Patients accumulate wait time.
    - Step 4 (Deterioration Detection): Select VIG-014 (Avery Quinn) or click
      "Trigger deterioration". Observe SpO2 drop (97% -> 91%) and RR spike
      (18 -> 28). Vigil triggers "RECHECK NOW" and reprioritizes the queue.
    - Step 5 (Wearable Messaging): Click "Send Note (Wearable)" to simulate
      patient reporting worsening symptoms. Staff clicks "Acknowledge".
    - Step 6 (Surge Mode): Click "Activate surge mode" to test 3x volume
      conditions and elevated queue pressure.


## Troubleshooting & FAQ

 - Database initialization:
    The SQLite database (`backend/vigil.db`) is automatically initialized and
    seeded on launch. To reset, click "Reset simulation" in the dashboard.
 - Port availability:
    Verify that ports 8000 (backend) and 5173 (frontend) are free.
 - Privacy & offline operation:
    Vigil runs 100% locally and offline with zero cloud API dependencies.


## Project maintainers

 - Isha Kumari (ch1230468@iitd.ac.in)
 - Aastik Wagadre (am1230491@iitd.ac.in)
 - Ansh Arora (ch1230433@iitd.ac.in)
