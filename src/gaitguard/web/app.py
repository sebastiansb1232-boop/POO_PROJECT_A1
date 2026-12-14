"""Servidor web: una pagina, una API REST y un WebSocket por celular.

    celular --JSON--> [receptor] --asyncio.Queue--> [procesador] --JSON--> celular
                      (lee y valida)   (acotada)    (LiveSession en un hilo)

La cola acotada desacopla la lectura del análisis: si el análisis se atrasa, el
receptor deja de leer y el control de flujo de TCP frena al cliente. Solo el
procesador toca la sesión y escribe en el socket, asi no hay carreras.

``create_app`` recibe el repositorio y los servicios como argumentos: las pruebas
inyectan versiones en memoria y el servidor real una base SQLite.
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from gaitguard.config import Settings
from gaitguard.exceptions import ProtocolError
from gaitguard.introspection import ArchitectureInspector
from gaitguard.live import LiveSession, SensorBatch, SessionTracker
from gaitguard.simulation import SimulationService
from gaitguard.storage import InMemoryRepository, Repository

from .api import build_router

STATIC = Path(__file__).parent / "static"
_RESET, _PING, _FINISH = object(), object(), object()
_QUEUE_SIZE = 64


def _parse(raw: str, max_samples: int) -> object:
    """Convierte un mensaje de texto en un lote, una orden o un error."""
    commands = {"reset": _RESET, "ping": _PING, "finish": _FINISH}
    try:
        message = json.loads(raw)
        if not isinstance(message, dict):
            raise ProtocolError("el mensaje debe ser un objeto JSON")
        if message.get("type") in commands:
            return commands[message["type"]]
        return SensorBatch.from_message(message, max_samples)
    except json.JSONDecodeError:
        return ProtocolError("JSON inválido")
    except ProtocolError as exc:
        return exc


async def _receive(websocket: WebSocket, inbox: asyncio.Queue, max_samples: int) -> None:
    try:
        while True:
            await inbox.put(_parse(await websocket.receive_text(), max_samples))
    except WebSocketDisconnect:
        pass
    finally:
        await inbox.put(None)


class LiveConnection:
    """Una conexión en vivo: une la sesión de análisis, el rastreador y el repositorio."""

    def __init__(self, websocket: WebSocket, settings: Settings, repository: Repository) -> None:
        self.websocket = websocket
        self.settings = settings
        self.repository = repository
        self.session = LiveSession(settings)
        self.tracker = self._new_tracker()

    def _new_tracker(self) -> SessionTracker:
        sig = self.settings.signal
        return SessionTracker(hop_s=sig.window_s * (1 - sig.overlap))

    async def hello(self) -> None:
        live, sig = self.settings.live, self.settings.signal
        await self.websocket.send_json({
            "type": "hello", "calibration_windows": live.calibration_windows,
            "watch_z": live.watch_z, "alert_z": live.alert_z, "window_s": sig.window_s,
            "hop_s": sig.window_s * (1 - sig.overlap),
        })

    async def run(self) -> None:
        inbox: asyncio.Queue = asyncio.Queue(maxsize=_QUEUE_SIZE)
        receiver = asyncio.create_task(_receive(self.websocket, inbox, self.settings.live.max_batch_samples))
        try:
            while (item := await inbox.get()) is not None:
                await self._handle(item)
        except (WebSocketDisconnect, RuntimeError):
            pass  # el celular se fue mientras se enviaba una respuesta
        finally:
            receiver.cancel()
            self._save()

    async def _handle(self, item: object) -> None:
        send = self.websocket.send_json
        if item is _RESET:
            self._save()
            self.session.reset()
        elif item is _PING:
            # la cola es FIFO: el pong llega después de los resultados de todo lo enviado antes
            await send({"type": "pong"})
        elif item is _FINISH:
            saved = self._save()
            await send({"type": "saved", "id": saved.id if saved else None})
        elif isinstance(item, ProtocolError):
            await send({"type": "error", "message": str(item)})
        else:
            for result in await asyncio.to_thread(self.session.push, item.t, item.xyz):
                await send(result.to_dict())
                for event in self.tracker.observe(result):
                    await send({"type": "event", **event.to_dict()})

    def _save(self):
        """Guarda la sesión si llego a analizar algo y empieza un rastreador nuevo."""
        if not self.tracker.windows:
            return None
        saved = self.repository.add(self.tracker.to_record())
        self.tracker = self._new_tracker()
        return saved


def create_app(
    settings: Settings | None = None,
    repository: Repository | None = None,
    simulator: SimulationService | None = None,
    inspector: ArchitectureInspector | None = None,
) -> FastAPI:
    base = settings or Settings()
    repository = repository if repository is not None else InMemoryRepository()
    simulator = simulator or SimulationService(base)
    app = FastAPI(title="GaitGuard")
    app.include_router(build_router(simulator, repository, inspector or ArchitectureInspector()))
    app.mount("/static", StaticFiles(directory=STATIC), name="static")

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(STATIC / "index.html")

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.websocket("/ws")
    async def live(websocket: WebSocket, context: str = "on") -> None:
        await websocket.accept()
        cfg = base if context != "off" else base.without_context()
        connection = LiveConnection(websocket, cfg, repository)
        await connection.hello()
        await connection.run()

    return app
