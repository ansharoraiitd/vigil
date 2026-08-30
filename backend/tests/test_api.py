from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from app.seed import reset_database


def setup_module(_mod=None):
    reset_database()


client = TestClient(app)


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["ok"] is True


def test_seeded_cohort_size_and_queue():
    r = client.get("/api/patients")
    assert r.status_code == 200
    data = r.json()
    assert data["metrics"]["patients_waiting"] >= 8
    ids = {p["display_id"] for p in data["patients"]}
    assert "VIG-014" in ids
    assert any(p["age"] <= 17 for p in data["patients"])
    assert any(p["age"] >= 65 for p in data["patients"])


def test_patient_detail_has_reasoning_and_confidence():
    listing = client.get("/api/patients").json()["patients"]
    pid = listing[0]["id"]
    d = client.get(f"/api/patients/{pid}").json()
    assert d["current_vigil_acuity"] in {1, 2, 3, 4, 5}
    assert d["current_confidence"] is not None
    assert d["current_explanation"]
    assert d["assessments"]
    assert d["audit"]
    assert d["synthetic"] is True


def test_clinician_override_preserves_original_and_stores_reason():
    listing = client.get("/api/patients").json()["patients"]
    target = next(p for p in listing if p["case_key"] == "clinician_override")
    original = target["current_vigil_acuity"]
    r = client.post(
        f"/api/patients/{target['id']}/decision",
        json={"action": "override", "acuity": 2, "reason": "Clinician concerned about atypical cardiac symptoms (prototype)."},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["original_vigil_acuity"] == original
    assert body["clinician_decision"] == "overridden"
    assert body["clinician_acuity"] == 2
    assert "atypical" in body["override_reason"].lower()
    assert body["status"] == "waiting"
    audit = client.get(f"/api/patients/{target['id']}/audit").json()
    types = {e["event_type"] for e in audit}
    assert "clinician_override" in types
    override_event = next(e for e in audit if e["event_type"] == "clinician_override")
    assert "reason" in override_event["payload"]


def test_accept_moves_intake_to_waiting():
    listing = client.get("/api/patients").json()["patients"]
    target = next(p for p in listing if p["status"] == "intake")
    r = client.post(f"/api/patients/{target['id']}/decision", json={"action": "accept"})
    assert r.status_code == 200
    assert r.json()["status"] == "waiting"
    assert r.json()["clinician_decision"] == "accepted"


def test_deterioration_sets_recheck_now():
    reset_database()
    before = client.get("/api/patients").json()
    vig014 = next(p for p in before["patients"] if p["display_id"] == "VIG-014")
    assert vig014["recheck_now"] is False
    start_acuity = vig014["current_vigil_acuity"]
    r = client.post("/api/simulation/deteriorate")
    assert r.status_code == 200
    body = r.json()
    assert body["recheck_now"] is True
    assert "RECHECK NOW" in (body["recheck_explanation"] or "")
    assert body["current_vigil_acuity"] < start_acuity or body["risk_trend"] == "deteriorating"
    assert body["current_vigil_acuity"] <= 3


def test_advance_time_triggers_scripted_deterioration():
    reset_database()
    client.post("/api/simulation/advance", json={"minutes": 20})
    listing = client.get("/api/patients").json()["patients"]
    vig014 = next(p for p in listing if p["display_id"] == "VIG-014")
    assert vig014["recheck_now"] is True
    assert vig014["risk_trend"] == "deteriorating"


def test_surge_roughly_triples_waiting():
    reset_database()
    before = client.get("/api/patients").json()["metrics"]["patients_waiting"]
    client.post("/api/simulation/surge")
    after = client.get("/api/patients").json()
    waiting = after["metrics"]["patients_waiting"]
    assert waiting >= before * 2.5
    assert after["metrics"]["surge_active"] is True
    assert after["metrics"]["longest_wait"] >= client.get("/api/simulation/state").json().get("sim_minute", 0) or waiting > before
    assert after["metrics"]["queue_pressure"] >= 2.5


def test_reset_restores_cohort():
    client.post("/api/simulation/surge")
    client.post("/api/simulation/reset")
    m = client.get("/api/patients").json()["metrics"]
    assert m["surge_active"] is False
    assert m["recheck_now"] == 0


def test_override_requires_reason():
    reset_database()
    listing = client.get("/api/patients").json()["patients"]
    target = next(p for p in listing if p["status"] == "intake")
    r = client.post(
        f"/api/patients/{target['id']}/decision",
        json={"action": "override", "acuity": 2, "reason": ""},
    )
    assert r.status_code == 400
