import numpy as np
import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from gaitguard import Context, Placement, Scenario, Settings, SyntheticGaitSource, Terrain  # noqa: E402
from gaitguard.config import LiveConfig  # noqa: E402
from gaitguard.web import create_app  # noqa: E402


def batches(seconds, level=0.0, t0=0.0, chunk=0.25, seed=1):
    rec = SyntheticGaitSource(Scenario()).simulate(
        0, Context(Placement.POCKET, Terrain.FLAT), level, seconds, np.random.default_rng(seed)
    )
    t = t0 + np.arange(len(rec.signal)) / rec.fs
    step = int(chunk * rec.fs)
    for i in range(0, len(t), step):
        s = slice(i, i + step)
        yield {"t": t[s].tolist(), "x": rec.signal[s, 0].tolist(),
               "y": rec.signal[s, 1].tolist(), "z": rec.signal[s, 2].tolist()}


def collect(ws):
    """Lee mensajes hasta el pong: todo lo enviado antes ya fue respondido."""
    ws.send_json({"type": "ping"})
    messages = []
    while (message := ws.receive_json())["type"] != "pong":
        messages.append(message)
    return messages


@pytest.fixture
def client():
    return TestClient(create_app())


def test_index_and_health(client):
    page = client.get("/")
    assert page.status_code == 200 and "GaitGuard" in page.text and "/static/js/main.js" in page.text
    assert "devicemotion" in client.get("/static/js/live.js").text
    assert client.get("/health").json() == {"status": "ok"}


def test_websocket_streams_results(client):
    with client.websocket_connect("/ws") as ws:
        hello = ws.receive_json()
        assert hello["type"] == "hello" and hello["calibration_windows"] == 40
        for batch in batches(10):
            ws.send_json(batch)
        results = collect(ws)
    assert len(results) >= 3 and all(r["type"] == "result" for r in results)
    assert results[0]["status"] == "calibrating" and results[0]["context"] == "pocket/flat"
    assert 0 < results[0]["progress"] <= 1


def test_websocket_calibrates_then_flags_limp():
    client = TestClient(create_app(Settings(live=LiveConfig(calibration_windows=15))))
    with client.websocket_connect("/ws") as ws:
        ws.receive_json()
        for batch in batches(60, 0.0, seed=1):
            ws.send_json(batch)
        for batch in batches(40, 0.9, t0=60.02, seed=2):
            ws.send_json(batch)
        results = collect(ws)
    assert any(r["status"] == "scoring" for r in results)
    assert results[-1]["level"] == "alert" and results[-1]["drivers"]


def test_websocket_reports_bad_messages_and_keeps_going(client):
    with client.websocket_connect("/ws") as ws:
        ws.receive_json()
        ws.send_text("esto no es json")
        ws.send_json({"t": [0], "x": [0]})
        ws.send_json({"type": "reset"})
        for batch in batches(5):
            ws.send_json(batch)
        messages = collect(ws)
    kinds = [m["type"] for m in messages]
    assert kinds[:2] == ["error", "error"] and "result" in kinds


def test_context_off_merges_everything_into_one_context():
    client = TestClient(create_app())
    with client.websocket_connect("/ws?context=off") as ws:
        ws.receive_json()
        for batch in batches(5):
            ws.send_json(batch)
        results = collect(ws)
    assert results and all(r["context"] == "pocket/flat" for r in results)


# ---------------------------------------------------------------- API REST, estaticos e historial
def test_static_assets_are_served(client):
    for path in ("/static/css/app.css", "/static/js/main.js", "/static/js/live.js",
                 "/static/js/home.js", "/static/js/icons.js", "/static/js/gauge.js"):
        assert client.get(path).status_code == 200


def test_architecture_endpoint(client):
    data = client.get("/api/architecture").json()
    assert data["stats"]["classes"] > 50 and len(data["concepts"]) >= 15 and data["trees"]


def test_simulate_endpoint_validates_and_runs(client):
    bad = client.post("/api/simulate", json={"n_days": 5})
    assert bad.status_code == 422 and "n_days" in bad.json()["detail"]
    ok = client.post("/api/simulate", json={"n_days": 30, "drift_start": 15, "drift_end": 28, "acute_day": None})
    assert ok.status_code == 200 and ok.json()["series"]


def test_finishing_a_live_session_saves_it_in_the_history():
    from gaitguard.storage import InMemoryRepository
    repo = InMemoryRepository()
    client = TestClient(create_app(Settings(live=LiveConfig(calibration_windows=5)), repository=repo))
    with client.websocket_connect("/ws") as ws:
        ws.receive_json()
        for batch in batches(30):
            ws.send_json(batch)
        ws.send_json({"type": "ping"})
        kinds = []
        while (m := ws.receive_json())["type"] != "pong":
            kinds.append(m["type"])
        assert "event" in kinds                     # "referencia lista" al terminar de calibrar
        ws.send_json({"type": "finish"})
        saved = ws.receive_json()
    assert saved["type"] == "saved" and saved["id"] == 1
    listed = client.get("/api/sessions").json()
    assert len(listed) == 1 and listed[0]["windows"] > 0 and listed[0]["events"]
    assert client.get("/api/sessions/1").json()["id"] == 1
    assert client.get("/api/sessions/99").status_code == 404
    client.delete("/api/sessions")
    assert client.get("/api/sessions").json() == []


def test_disconnecting_also_saves_the_session():
    from gaitguard.storage import InMemoryRepository
    repo = InMemoryRepository()
    client = TestClient(create_app(repository=repo))
    with client.websocket_connect("/ws") as ws:
        ws.receive_json()
        for batch in batches(10):
            ws.send_json(batch)
        collect(ws)
    assert len(repo) == 1


def test_models_endpoint_and_unknown_model(client):
    assert "autoencoder" in client.get("/api/models").json()
    bad = client.post("/api/simulate", json={"model": "nope"})
    assert bad.status_code == 422 and "modelo desconocido" in bad.json()["detail"]


def test_self_signed_certificate_covers_local_ips_and_is_reused(tmp_path):
    from gaitguard.web.tls import SelfSignedCertificate
    cert = SelfSignedCertificate(tmp_path, ("127.0.0.1", "10.0.0.5")).ensure()
    assert cert.cert_path.exists() and cert.key_path.exists()
    first = cert.cert_path.read_bytes()
    SelfSignedCertificate(tmp_path, ("10.0.0.5",)).ensure()                  # ya cubierta: no se regenera
    assert cert.cert_path.read_bytes() == first
    SelfSignedCertificate(tmp_path, ("192.168.1.9",)).ensure()               # IP nueva: se regenera
    assert cert.cert_path.read_bytes() != first
