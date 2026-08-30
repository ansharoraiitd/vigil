from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.database import Base, engine
from app.models import Patient  # noqa: F401 — register metadata
from app.routers.patients import router as patients_router
from app.routers.simulation import router as simulation_router
from app.routers.alerts import router as alerts_router
from app.seed import seed_db
from app.database import SessionLocal


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        from app.models import SimulationState

        if db.get(SimulationState, 1) is None:
            seed_db(db)
            db.commit()
    finally:
        db.close()
    yield


app = FastAPI(
    title="Vigil",
    description=(
        "Prototype AI-assisted ED triage and waiting-room monitoring. "
        "Decision support only. Not clinically validated. Not a medical device. "
        "Vigil recommends. A clinician decides. Synthetic data only."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(patients_router)
app.include_router(simulation_router)
app.include_router(alerts_router)


@app.get("/api/health")
def health():
    return {
        "ok": True,
        "product": "Vigil",
        "mode": "prototype",
        "disclaimer": "Not clinically validated. Synthetic data. Vigil recommends; a clinician decides.",
    }


DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{full_path:path}")
    def spa(full_path: str):
        index = DIST / "index.html"
        candidate = DIST / full_path
        if candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(index)
