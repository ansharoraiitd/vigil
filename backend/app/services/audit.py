from __future__ import annotations

import json

from sqlalchemy.orm import Session

from app.models import AuditEvent


def log_event(
    db: Session,
    event_type: str,
    message: str,
    *,
    patient_id: int | None = None,
    sim_minute: int = 0,
    payload: dict | None = None,
) -> AuditEvent:
    ev = AuditEvent(
        patient_id=patient_id,
        sim_minute=sim_minute,
        event_type=event_type,
        message=message,
        payload_json=json.dumps(payload or {}),
    )
    db.add(ev)
    db.flush()
    return ev
