from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AuditEvent
from app.schemas import AdvanceIn
from app.seed import reset_database
from app.serializers import patient_detail, sim_public
from app.services.simulation import (
    activate_surge,
    arrive_next_held,
    deactivate_surge,
    get_state,
    set_monitoring,
    tick_waiting_room,
    trigger_deterioration,
)

router = APIRouter(prefix="/api/simulation", tags=["simulation"])


@router.get("/state")
def state(db: Session = Depends(get_db)):
    return sim_public(get_state(db))


@router.post("/start")
def start(db: Session = Depends(get_db)):
    return sim_public(set_monitoring(db, True))


@router.post("/pause")
def pause(db: Session = Depends(get_db)):
    return sim_public(set_monitoring(db, False))


@router.post("/advance")
def advance(body: AdvanceIn, db: Session = Depends(get_db)):
    minutes = max(1, min(body.minutes, 60))
    tick_waiting_room(db, minutes)
    return sim_public(get_state(db))


@router.post("/advance/5")
def advance5(db: Session = Depends(get_db)):
    tick_waiting_room(db, 5)
    return sim_public(get_state(db))


@router.post("/advance/10")
def advance10(db: Session = Depends(get_db)):
    tick_waiting_room(db, 10)
    return sim_public(get_state(db))


@router.post("/deteriorate")
def deteriorate(db: Session = Depends(get_db)):
    try:
        p = trigger_deterioration(db)
    except Exception as exc:
        raise HTTPException(400, str(exc)) from exc
    state = get_state(db)
    return patient_detail(p, state.sim_minute, state.surge_active)


@router.post("/surge")
def surge_on(db: Session = Depends(get_db)):
    return sim_public(activate_surge(db))


@router.post("/surge/off")
def surge_off(db: Session = Depends(get_db)):
    return sim_public(deactivate_surge(db))


@router.post("/arrive")
def arrive(db: Session = Depends(get_db)):
    p = arrive_next_held(db)
    if p is None:
        raise HTTPException(400, "No held designed patients remain. Reset simulation to restore the cohort.")
    state = get_state(db)
    return patient_detail(p, state.sim_minute, state.surge_active)


@router.post("/reset")
def reset():
    reset_database()
    from app.database import SessionLocal

    db = SessionLocal()
    try:
        return sim_public(get_state(db))
    finally:
        db.close()


@router.get("/audit")
def global_audit(limit: int = 200, db: Session = Depends(get_db)):
    from app.serializers import _audit

    rows = db.query(AuditEvent).order_by(AuditEvent.id.desc()).limit(limit).all()
    return [_audit(e) for e in reversed(rows)]
