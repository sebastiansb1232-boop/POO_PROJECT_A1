"""Rutas REST. Reciben sus dependencias ya construidas (inyección de dependencias)."""
from __future__ import annotations

import asyncio

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from gaitguard.exceptions import SimulationError
from gaitguard.introspection import ArchitectureInspector
from gaitguard.models import MODELS
from gaitguard.simulation import SimulationRequest, SimulationService
from gaitguard.storage import Repository


class SimulationBody(BaseModel):
    """Validación de forma (tipos); los limites de negocio los valida ``SimulationRequest``."""

    n_days: int = Field(50)
    drift_start: int = Field(20)
    drift_end: int = Field(45)
    max_deterioration: float = Field(0.6)
    acute_day: int | None = Field(12)
    seed: int = Field(7)
    mix_variation: float = Field(0.0)
    use_context: bool = Field(True)
    model: str = Field("pca")


def build_router(service: SimulationService, repository: Repository, inspector: ArchitectureInspector) -> APIRouter:
    router = APIRouter(prefix="/api")
    architecture = inspector.report()          # no cambia mientras el servidor vive

    @router.get("/architecture")
    def get_architecture() -> dict:
        return architecture

    @router.post("/simulate")
    async def simulate(body: SimulationBody) -> dict:
        try:
            request = SimulationRequest(**body.model_dump())
        except SimulationError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        result = await asyncio.to_thread(service.run, request)    # CPU: fuera del hilo del servidor
        return result.to_dict()

    @router.get("/models")
    def list_models() -> list[str]:
        return MODELS.names()

    @router.get("/sessions")
    def list_sessions(limit: int = 30) -> list[dict]:
        return [r.to_dict() for r in repository.list(limit=min(limit, 100))]

    @router.get("/sessions/{session_id}")
    def get_session(session_id: int) -> dict:
        record = repository.get(session_id)
        if record is None:
            raise HTTPException(status_code=404, detail="sesión no encontrada")
        return record.to_dict()

    @router.delete("/sessions")
    def clear_sessions() -> dict:
        repository.clear()
        return {"deleted": True}

    return router
